"""Orquestrador concorrente de auditoria fiscal em lote, KPIs, agregação de erros e armazenamento de jobs."""

from __future__ import annotations

import asyncio
import time
import uuid
from collections import OrderedDict, defaultdict
from pathlib import Path

import httpx

from rfb_batch_auditor.config import Settings, get_settings
from rfb_batch_auditor.models import (
    AggregatedError,
    AuditItemResult,
    AuditJobResult,
    AuditJobSummary,
    AuditKPIs,
    BatchItemInput,
    EngineMode,
    ResolvedEngineMode,
    SampleFileInfo,
    TopImpactedGroup,
)
from rfb_batch_auditor.parsers import parse_input_path, parse_uploaded_bytes
from rfb_batch_auditor.rfb_engine import RFBEngine
from rfb_batch_auditor.transition_model import build_regime_comparison, simulate_transition_curve

SAMPLE_CATALOG_META: dict[str, tuple[str, str, str]] = {
    "lote_operacoes_2027.csv": (
        "Lote Misto 2027 (CSV — 12 Operações)",
        "10 operações reais (Cesta Básica, Cerveja c/ IS, Educação, Software/TI, Indústria, Saúde) + 2 erros intencionais (REG-011 e VSN-001).",
        "Ideal para testar curva 2026–2033 e detecção REG-011 / VSN-001",
    ),
    "lote_operacoes_2027.xlsx": (
        "Lote Misto 2027 (Excel XLSX — 12 Operações)",
        "Planilha Excel formatada equivalente ao lote CSV de 12 operações multissetoriais com inconsistências controladas.",
        "Valida leitura openpyxl com cabeçalhos PT-BR",
    ),
    "nfe_exemplo_55.xml": (
        "NF-e Modelo 55 (XML Oficial — 4 Itens)",
        "Nota Fiscal Eletrônica com namespace SEFAZ contendo Arroz (Cesta Básica), Cerveja (IS), Equipamento CNC e Medicamento (-60%).",
        "Parse namespace-aware lxml de <det>, <IBSCBS>, <IS> e legado",
    ),
    "nfse_exemplo_91.xml": (
        "NFS-e Nacional Modelo 91 (XML — Serviço TI/SaaS)",
        "Nota Fiscal de Serviço Eletrônica padrão nacional (SPED) para licenciamento de software SaaS com NBS 115021000.",
        "Simula impacto da Reforma no setor de Serviços e Comparativo Simples",
    ),
}


class JobStore:
    """Armazenamento em memória ordenado dos jobs de auditoria (FIFO com limite)."""

    def __init__(self, max_jobs: int = 100) -> None:
        self._jobs: OrderedDict[str, AuditJobResult] = OrderedDict()
        self._max_jobs = max_jobs

    def save(self, job: AuditJobResult) -> None:
        if job.job_id in self._jobs:
            self._jobs.move_to_end(job.job_id)
        self._jobs[job.job_id] = job
        while len(self._jobs) > self._max_jobs:
            self._jobs.popitem(last=False)

    def get(self, job_id: str) -> AuditJobResult | None:
        return self._jobs.get(job_id)

    def list_summaries(self) -> list[AuditJobSummary]:
        summaries: list[AuditJobSummary] = []
        for job in reversed(self._jobs.values()):
            summaries.append(
                AuditJobSummary(
                    job_id=job.job_id,
                    nome_lote=job.nome_lote,
                    arquivo_origem=job.arquivo_origem,
                    criado_em=job.criado_em,
                    ano_referencia=job.ano_referencia,
                    engine_mode=job.engine_mode,
                    total_itens=job.kpis.total_itens,
                    itens_calculados=job.kpis.itens_calculados,
                    itens_inconsistentes=job.kpis.itens_inconsistentes,
                    base_calculo_total=job.kpis.base_calculo_total,
                    delta_2033_vs_legado=job.kpis.delta_2033_vs_legado,
                    delta_2033_vs_legado_pct=job.kpis.delta_2033_vs_legado_pct,
                )
            )
        return summaries

    def count(self) -> int:
        return len(self._jobs)


class BatchAuditorService:
    """Serviço principal de auditoria concorrente em lote e simulação 2026–2033."""

    def __init__(
        self,
        settings: Settings | None = None,
        engine: RFBEngine | None = None,
        store: JobStore | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.engine = engine or RFBEngine(self.settings)
        self.store = store or JobStore()

    async def audit_items(
        self,
        items: list[BatchItemInput],
        nome_lote: str,
        arquivo_origem: str,
        ano_referencia: int = 2027,
        rfb_mode: EngineMode | None = None,
    ) -> AuditJobResult:
        """Executa auditoria concorrente (asyncio.Semaphore) sobre uma lista de itens fiscais."""
        if not items:
            raise ValueError("Nenhum item fornecido para auditoria.")

        started = time.perf_counter()
        requested: EngineMode = rfb_mode or self.settings.rfb_mode
        resolved_mode: ResolvedEngineMode = await self.engine.resolve_mode(requested)
        sem = asyncio.Semaphore(max(1, self.settings.rfb_max_concurrency))

        async def _worker(
            item: BatchItemInput,
            client: httpx.AsyncClient | None,
        ) -> AuditItemResult:
            async with sem:
                return await self.engine.audit_item(
                    item=item,
                    ano_referencia=ano_referencia,
                    resolved_mode=resolved_mode,
                    http_client=client,
                    strict_live=(requested == "live"),
                )

        if resolved_mode == "live":
            async with httpx.AsyncClient(timeout=self.settings.rfb_http_timeout_seconds) as client:
                results = await asyncio.gather(*(_worker(it, client) for it in items))
        else:
            results = await asyncio.gather(*(_worker(it, None) for it in items))

        final_mode: ResolvedEngineMode = (
            "live" if any(r.engine_mode == "live" for r in results) else "sandbox"
        )

        kpis = self._compute_kpis(results)
        curva = simulate_transition_curve(results)
        comparativo = build_regime_comparison(curva, ano_referencia=ano_referencia)
        top_impactados = self._compute_top_impactados(results)
        erros_agregados = self._aggregate_diagnostics(results)

        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        job = AuditJobResult(
            job_id=f"job-{uuid.uuid4().hex[:10]}",
            nome_lote=nome_lote,
            arquivo_origem=arquivo_origem,
            ano_referencia=ano_referencia,
            rfb_mode_solicitado=requested,
            engine_mode=final_mode,
            duracao_ms=elapsed_ms,
            kpis=kpis,
            curva_transicao=curva,
            comparativo_regimes=comparativo,
            top_impactados=top_impactados,
            erros_agregados=erros_agregados,
            itens=list(results),
        )
        self.store.save(job)
        return job

    async def audit_bytes(
        self,
        content: bytes,
        filename: str,
        ano_referencia: int = 2027,
        regime_padrao: str = "regime_geral",
        rfb_mode: EngineMode | None = None,
    ) -> AuditJobResult:
        items = parse_uploaded_bytes(
            content=content,
            filename=filename,
            default_year=ano_referencia,
            default_regime=regime_padrao,
        )
        nome_lote = Path(filename).stem.replace("_", " ").replace("-", " ").title()
        return await self.audit_items(
            items=items,
            nome_lote=nome_lote,
            arquivo_origem=filename,
            ano_referencia=ano_referencia,
            rfb_mode=rfb_mode,
        )

    async def audit_path(
        self,
        path: Path,
        ano_referencia: int = 2027,
        regime_padrao: str = "regime_geral",
        rfb_mode: EngineMode | None = None,
    ) -> AuditJobResult:
        items = parse_input_path(
            path=path,
            default_year=ano_referencia,
            default_regime=regime_padrao,
        )
        nome_lote = path.stem.replace("_", " ").replace("-", " ").title()
        return await self.audit_items(
            items=items,
            nome_lote=nome_lote,
            arquivo_origem=path.name,
            ano_referencia=ano_referencia,
            rfb_mode=rfb_mode,
        )

    def list_samples(self) -> list[SampleFileInfo]:
        samples_dir = self.settings.samples_dir
        if not samples_dir.exists():
            return []

        entries: list[SampleFileInfo] = []
        allowed_ext = {".csv", ".xlsx", ".xml", ".zip"}
        for file_path in sorted(samples_dir.iterdir()):
            if not file_path.is_file() or file_path.suffix.lower() not in allowed_ext:
                continue
            titulo, desc, destaque = SAMPLE_CATALOG_META.get(
                file_path.name,
                (
                    file_path.name,
                    f"Arquivo fiscal de exemplo ({file_path.suffix.upper().lstrip('.')}).",
                    "Amostra pronta para auditoria em 1 clique",
                ),
            )
            entries.append(
                SampleFileInfo(
                    name=file_path.name,
                    titulo=titulo,
                    descricao=desc,
                    formato=file_path.suffix.upper().lstrip("."),
                    tamanho_bytes=file_path.stat().st_size,
                    destaque=destaque,
                )
            )
        return entries

    async def audit_sample(
        self,
        sample_name: str,
        ano_referencia: int = 2027,
        regime_padrao: str = "regime_geral",
        rfb_mode: EngineMode | None = None,
    ) -> AuditJobResult:
        if "/" in sample_name or "\\" in sample_name or ".." in sample_name:
            raise ValueError("Nome de amostra inválido.")

        target = self.settings.samples_dir / sample_name
        if not target.exists() or not target.is_file():
            raise FileNotFoundError(f"Arquivo de amostra '{sample_name}' não encontrado.")

        return await self.audit_path(
            path=target,
            ano_referencia=ano_referencia,
            regime_padrao=regime_padrao,
            rfb_mode=rfb_mode,
        )

    @staticmethod
    def _compute_kpis(results: list[AuditItemResult]) -> AuditKPIs:
        total = len(results)
        inconsistentes = [r for r in results if r.estado_item == "INCONSISTENCIA_ENTRADA"]
        com_alerta = [r for r in results if r.estado_item == "ALERTA"]
        calculados = [r for r in results if r.estado_item != "INCONSISTENCIA_ENTRADA"]

        conformidade = round((len(calculados) / total) * 100.0, 2) if total > 0 else 0.0

        base_total = round(sum(r.tributos.base_original for r in calculados), 2)
        legado_total = round(sum(r.tributos.valor_legado_pleno for r in calculados), 2)
        aliq_legado = round((legado_total / base_total) * 100.0, 2) if base_total > 0 else 0.0

        carga_ref = round(sum(r.tributos.carga_total_ano_ref for r in calculados), 2)
        aliq_ref = round((carga_ref / base_total) * 100.0, 2) if base_total > 0 else 0.0
        cbs_ref = round(sum(r.tributos.valor_cbs for r in calculados), 2)
        ibs_ref = round(sum(r.tributos.valor_ibs_total for r in calculados), 2)
        is_ref = round(sum(r.tributos.valor_is for r in calculados), 2)
        legado_res_ref = round(sum(r.tributos.valor_legado_residual for r in calculados), 2)

        delta_ref = round(carga_ref - legado_total, 2)
        delta_ref_pct = round((delta_ref / legado_total) * 100.0, 2) if legado_total > 0 else 0.0

        carga_2033 = round(sum(r.tributos.valor_iva_2033 for r in calculados), 2)
        aliq_2033 = round((carga_2033 / base_total) * 100.0, 2) if base_total > 0 else 0.0
        delta_2033 = round(carga_2033 - legado_total, 2)
        delta_2033_pct = round((delta_2033 / legado_total) * 100.0, 2) if legado_total > 0 else 0.0

        return AuditKPIs(
            total_itens=total,
            itens_calculados=len(calculados),
            itens_inconsistentes=len(inconsistentes),
            itens_com_alerta=len(com_alerta),
            taxa_conformidade_pct=conformidade,
            base_calculo_total=base_total,
            carga_legado_pleno_total=legado_total,
            aliquota_efetiva_legado_pct=aliq_legado,
            carga_ano_ref_total=carga_ref,
            aliquota_efetiva_ano_ref_pct=aliq_ref,
            carga_cbs_ano_ref=cbs_ref,
            carga_ibs_ano_ref=ibs_ref,
            carga_is_ano_ref=is_ref,
            carga_legado_residual_ano_ref=legado_res_ref,
            delta_ano_ref_vs_legado=delta_ref,
            delta_ano_ref_vs_legado_pct=delta_ref_pct,
            carga_2033_total=carga_2033,
            aliquota_efetiva_2033_pct=aliq_2033,
            delta_2033_vs_legado=delta_2033,
            delta_2033_vs_legado_pct=delta_2033_pct,
        )

    @staticmethod
    def _compute_top_impactados(results: list[AuditItemResult], limit: int = 10) -> list[TopImpactedGroup]:
        buckets: dict[tuple[str, str], list[AuditItemResult]] = defaultdict(list)
        for res in results:
            if res.estado_item == "INCONSISTENCIA_ENTRADA":
                continue
            if res.item.ncm:
                key = ("NCM", res.item.ncm)
            elif res.item.nbs:
                key = ("NBS", res.item.nbs)
            else:
                key = ("NBS" if res.item.natureza == "servico" else "NCM", "SEM-COD")
            buckets[key].append(res)

        groups: list[TopImpactedGroup] = []
        for (tipo_cod, cod), items_group in buckets.items():
            base_sum = round(sum(r.tributos.base_original for r in items_group), 2)
            legado_sum = round(sum(r.tributos.valor_legado_pleno for r in items_group), 2)
            ref_sum = round(sum(r.tributos.carga_total_ano_ref for r in items_group), 2)
            y2033_sum = round(sum(r.tributos.valor_iva_2033 for r in items_group), 2)
            delta = round(y2033_sum - legado_sum, 2)
            delta_pct = round((delta / legado_sum) * 100.0, 2) if legado_sum > 0 else 0.0

            first = items_group[0]
            groups.append(
                TopImpactedGroup(
                    codigo=cod,
                    tipo_codigo=tipo_cod,  # type: ignore[arg-type]
                    descricao=first.item.descricao,
                    setor=first.item.setor,
                    beneficio=first.tributos.beneficio_descricao,
                    quantidade_itens=len(items_group),
                    base_calculo_total=base_sum,
                    carga_legado_pleno=legado_sum,
                    carga_ano_ref=ref_sum,
                    carga_2033=y2033_sum,
                    delta_2033=delta,
                    delta_2033_pct=delta_pct,
                )
            )

        groups.sort(key=lambda g: abs(g.delta_2033), reverse=True)
        return groups[:limit]

    @staticmethod
    def _aggregate_diagnostics(results: list[AuditItemResult]) -> list[AggregatedError]:
        agg: dict[str, dict] = {}
        for res in results:
            for diag in [*res.erros, *res.alertas]:
                if diag.codigo not in agg:
                    agg[diag.codigo] = {
                        "codigo": diag.codigo,
                        "severidade": diag.severidade,
                        "ocorrencias": 0,
                        "mensagem_padrao": diag.mensagem,
                        "remediacao": diag.remediacao,
                        "fundamentacao": diag.fundamentacao,
                        "documentos": [],
                        "itens": [],
                    }
                bucket = agg[diag.codigo]
                bucket["ocorrencias"] += 1
                if res.item.documento not in bucket["documentos"]:
                    bucket["documentos"].append(res.item.documento)
                item_label = f"{res.item.documento}#{res.item.numero_item}"
                if item_label not in bucket["itens"]:
                    bucket["itens"].append(item_label)

        output = [
            AggregatedError(
                codigo=v["codigo"],
                severidade=v["severidade"],
                ocorrencias=v["ocorrencias"],
                mensagem_padrao=v["mensagem_padrao"],
                remediacao=v["remediacao"],
                fundamentacao=v["fundamentacao"],
                documentos_afetados=v["documentos"],
                itens_afetados=v["itens"],
            )
            for v in agg.values()
        ]
        severity_rank = {"ERRO": 0, "ALERTA": 1, "INFO": 2}
        output.sort(key=lambda x: (severity_rank.get(x.severidade, 9), -x.ocorrencias, x.codigo))
        return output
