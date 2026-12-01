"""Motor híbrido RFB (auto|live|sandbox) compatível com os contratos oficiais LC 214/2025 & NT 2026.005."""

from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass
from typing import Any

import httpx

logger = logging.getLogger(__name__)

from rfb_batch_auditor.config import Settings, get_settings
from rfb_batch_auditor.models import (
    AuditItemResult,
    BatchItemInput,
    EngineMode,
    EstadoItem,
    FiscalDiagnostic,
    MemoriaCalculoStep,
    ResolvedEngineMode,
    TaxBreakdown,
)
from rfb_batch_auditor.transition_model import compute_item_year_projection

# --- Tabelas Oficiais de Referência LC 214/2025 & NT 2026.005 ---

VALID_CSTS: set[str] = {
    "000", "010", "011", "200", "210", "220", "221", "222",
    "400", "410", "510", "550", "620", "800", "810",
}

@dataclass(frozen=True)
class ClassTribInfo:
    codigo: str
    descricao: str
    reducao_pct: float
    cst_esperado: str
    fundamentacao: str


CCLASS_TRIB_CATALOG: dict[str, ClassTribInfo] = {
    "000001": ClassTribInfo("000001", "Tributação Integral IBS/CBS", 0.0, "000", "Art. 12 LC 214/2025"),
    "200003": ClassTribInfo("200003", "Cesta Básica Nacional de Alimentos (-100%)", 100.0, "200", "Art. 125 & Anexo I LC 214/2025"),
    "200028": ClassTribInfo("200028", "Serviços de Educação (-60%)", 60.0, "200", "Art. 129 & Anexo II LC 214/2025"),
    "200029": ClassTribInfo("200029", "Serviços de Saúde (-60%)", 60.0, "200", "Art. 130 & Anexo III LC 214/2025"),
    "200030": ClassTribInfo("200030", "Dispositivos Médicos (-60%)", 60.0, "200", "Art. 131 & Anexo IV LC 214/2025"),
    "200031": ClassTribInfo("200031", "Medicamentos (-60%)", 60.0, "200", "Art. 133 & Anexo XIV LC 214/2025"),
    "200035": ClassTribInfo("200035", "Produtos Agropecuários / Insumos Específicos (-60%)", 60.0, "200", "Art. 138 & Anexo IX LC 214/2025"),
    "200038": ClassTribInfo("200038", "Profissões Intelectuais Regulamentadas (-30%)", 30.0, "200", "Art. 127 LC 214/2025"),
    "410001": ClassTribInfo("410001", "Exportação / Imunidade Constitucional (0%)", 100.0, "410", "Art. 79 LC 214/2025"),
}

CESTA_BASICA_NCMS: set[str] = {
    "10063021",  # Arroz beneficiado
    "10063011",  # Arroz parboilizado
    "07133399",  # Feijão comum
    "04022110",  # Leite em pó
    "04012010",  # Leite UHT
    "11010010",  # Farinha de trigo
    "09012100",  # Café torrado
    "15079011",  # Óleo de soja refinado
    "04072100",  # Ovos frescos
    "02071400",  # Carnes de aves (cesta básica estendida LC 214)
    "02013000",  # Carnes bovinas desossadas (compatível com 200003, INCOMPATÍVEL com 200035!)
}

# Combinações explicitamente incompatíveis conforme documentação oficial RFB (REG-011)
INCOMPATIBLE_NCM_CCLASS: dict[tuple[str, str], str] = {
    ("02013000", "200035"): (
        "NCM 02013000 (Carnes bovinas desossadas) é incompatível com cClassTrib 200035 "
        "(insumos agropecuários). Utilize cClassTrib 200003 (Cesta Básica Nacional, Anexo I LC 214/2025)."
    ),
}

EDUCACAO_NBS: set[str] = {"122011200", "122011100", "122021000", "122031000"}
SAUDE_NBS: set[str] = {"123011100", "123012100", "123021000", "123031000"}
SAUDE_NCMS: set[str] = {"30049099", "30039099", "90189099", "90213999"}

IS_NCM_DEFAULT_RATES: dict[str, float] = {
    "22030000": 14.0,  # Cerveja de malte
    "22021000": 12.0,  # Refrigerantes e bebidas açucaradas
    "24022000": 25.0,  # Cigarros contendo tabaco
    "22083020": 20.0,  # Bebidas destiladas
    "87032310": 8.0,   # Automóveis de passageiros a combustão
    "27090010": 1.0,   # Óleos brutos de petróleo / extração mineral
}

# Mapeamento de códigos de atividade Simples Nacional (cAtivSN -> Anexo & Alíquota efetiva média DAS)
SIMPLES_ANEXO_MAP: dict[str, tuple[str, float]] = {
    "ANEXO_I": ("ANEXO_I", 9.50),
    "I": ("ANEXO_I", 9.50),
    "1": ("ANEXO_I", 9.50),
    "0101": ("ANEXO_I", 9.50),
    "0102": ("ANEXO_I", 8.80),
    "ANEXO_II": ("ANEXO_II", 11.20),
    "II": ("ANEXO_II", 11.20),
    "2": ("ANEXO_II", 11.20),
    "0201": ("ANEXO_II", 11.20),
    "ANEXO_III": ("ANEXO_III", 12.40),
    "III": ("ANEXO_III", 12.40),
    "3": ("ANEXO_III", 12.40),
    "0301": ("ANEXO_III", 12.40),
    "0302": ("ANEXO_III", 11.80),
    "ANEXO_IV": ("ANEXO_IV", 13.50),
    "IV": ("ANEXO_IV", 13.50),
    "4": ("ANEXO_IV", 13.50),
    "0401": ("ANEXO_IV", 13.50),
    "ANEXO_V": ("ANEXO_V", 19.50),
    "V": ("ANEXO_V", 19.50),
    "5": ("ANEXO_V", 19.50),
    "0501": ("ANEXO_V", 19.50),
}


def _default_legacy_rates(item: BatchItemInput, reducao_pct: float) -> tuple[float, float]:
    """Determina alíquotas legadas (PIS/COFINS, ICMS/ISS) caso não informadas no documento."""
    pis_cofins = item.aliquota_pis_cofins_legado
    icms_iss = item.aliquota_icms_iss_legado

    if item.natureza == "servico":
        if pis_cofins is None:
            # Educação/Saúde e serviços no Lucro Presumido (3,65%) como baseline padrão
            pis_cofins = 3.65
        if icms_iss is None:
            icms_iss = 5.00
    else:
        # Bens / Mercadorias
        if pis_cofins is None:
            if reducao_pct >= 100.0 and item.c_class_trib == "200003":
                pis_cofins = 0.0  # Cesta básica atual já possui alíquota zero de PIS/COFINS
            else:
                pis_cofins = 9.25
        if icms_iss is None:
            if reducao_pct >= 100.0 and item.c_class_trib == "200003":
                icms_iss = 7.00  # ICMS cesta básica estadual médio
            elif item.imposto_seletivo:
                icms_iss = 20.00  # Bebidas / itens seletivos têm ICMS majorado
            else:
                icms_iss = 18.00

    return round(pis_cofins, 4), round(icms_iss, 4)


def _resolve_simples_profile(item: BatchItemInput) -> tuple[str, float, list[FiscalDiagnostic], list[FiscalDiagnostic]]:
    """Valida regras VSN-* do Simples Nacional e retorna (anexo, aliq_das_pct, erros, alertas)."""
    erros: list[FiscalDiagnostic] = []
    alertas: list[FiscalDiagnostic] = []

    anexo = "ANEXO_I"
    aliq_das = 9.50

    if item.c_ativ_sn:
        key = item.c_ativ_sn.strip().upper().replace(" ", "_")
        if key in SIMPLES_ANEXO_MAP:
            anexo, aliq_das = SIMPLES_ANEXO_MAP[key]
        else:
            erros.append(
                FiscalDiagnostic(
                    codigo="VSN-001",
                    severidade="ERRO",
                    campo="cAtivSN",
                    mensagem=(
                        f"Código de atividade do Simples Nacional '{item.c_ativ_sn}' inválido "
                        "ou não encontrado na Tabela de Atividades RFB."
                    ),
                    remediacao=(
                        "Corrija cAtivSN para um código válido da tabela RFB (ex: 0101/ANEXO_I Comércio, "
                        "0201/ANEXO_II Indústria, 0301/ANEXO_III Serviços, 0401/ANEXO_IV, 0501/ANEXO_V)."
                    ),
                    fundamentacao="LC 123/2006 & Especificação RFB Calculadora Simples Nacional (VSN-001)",
                )
            )
    else:
        if item.natureza == "servico":
            anexo, aliq_das = "ANEXO_III", 12.40
        elif "ind" in item.setor.lower():
            anexo, aliq_das = "ANEXO_II", 11.20
        elif item.c_class_trib == "200003":
            anexo, aliq_das = "ANEXO_I", 5.40
        else:
            anexo, aliq_das = "ANEXO_I", 9.50

    if item.regime == "simples_nacional":
        if item.crt == 3:
            erros.append(
                FiscalDiagnostic(
                    codigo="VSN-012",
                    severidade="ERRO",
                    campo="CRT",
                    mensagem="CRT=3 (Regime Normal) é incompatível com apuração no Simples Nacional.",
                    remediacao="Ajuste CRT para 1 (Simples Nacional) ou 2 (Simples - Excesso de Sublimite), ou altere o regime para Regime Geral.",
                    fundamentacao="NT 2026.005 / Regra VSN-012",
                )
            )

        if item.fator_r is not None and item.natureza == "servico":
            if item.fator_r < 28.0 and anexo == "ANEXO_III":
                anexo, aliq_das = "ANEXO_V", 19.50
                alertas.append(
                    FiscalDiagnostic(
                        codigo="VSN-024",
                        severidade="ALERTA",
                        campo="fatorR",
                        mensagem=(
                            f"Fator R informado ({item.fator_r:.1f}%) está abaixo do piso de 28%. "
                            "Tributação desenquadrada do Anexo III para o Anexo V (alíquota maior)."
                        ),
                        remediacao=(
                            "Revise a folha de salários + pró-labore dos últimos 12 meses para atingir Fator R >= 28% "
                            "ou simule migração para Regime Geral / Lucro Presumido."
                        ),
                        fundamentacao="Art. 18, §5º-J LC 123/2006 & Regra VSN-024",
                    )
                )
            elif item.fator_r >= 28.0 and anexo == "ANEXO_V":
                anexo, aliq_das = "ANEXO_III", 12.40

        if item.impedimento_sublimite:
            alertas.append(
                FiscalDiagnostic(
                    codigo="VSN-031",
                    severidade="ALERTA",
                    campo="impedimentoSublimite",
                    mensagem="Empresa com impedimento por sublimite estadual (RBT12 > R$ 3,6M): IBS/CBS recolhidos por fora do DAS.",
                    remediacao="Configure apuração híbrida (regApIBSCBSSN=2) para recolher IBS/CBS segundo regras do Regime Regular.",
                    fundamentacao="Art. 13-A LC 123/2006 & Art. 41 LC 214/2025 (VSN-031)",
                )
            )

    return anexo, aliq_das, erros, alertas


def validate_item_rules(item: BatchItemInput) -> tuple[list[FiscalDiagnostic], list[FiscalDiagnostic]]:
    """Executa todas as regras de validação fiscal RFB (REG-* e VSN-*)."""
    erros: list[FiscalDiagnostic] = []
    alertas: list[FiscalDiagnostic] = []

    # REG-001: Base de cálculo <= 0
    if item.base_calculo <= 0:
        erros.append(
            FiscalDiagnostic(
                codigo="REG-001",
                severidade="ERRO",
                campo="baseCalculo",
                mensagem=f"Base de cálculo inválida (R$ {item.base_calculo:.2f}). O valor deve ser estritamente positivo.",
                remediacao="Informe vProd/vServ ou base_calculo > 0,00 no documento ou planilha de entrada.",
                fundamentacao="NT 2026.005 — Regra REG-001",
            )
        )

    # REG-005: CST válido
    if item.cst not in VALID_CSTS:
        erros.append(
            FiscalDiagnostic(
                codigo="REG-005",
                severidade="ERRO",
                campo="cst",
                mensagem=f"CST IBS/CBS '{item.cst}' não pertence à tabela oficial NT 2026.005.",
                remediacao="Utilize CST válido: 000 (Tributação Integral), 200 (Alíquota Reduzida/Zero) ou 410 (Imunidade/Exportação).",
                fundamentacao="NT 2026.005 — Tabela CST IBS/CBS (REG-005)",
            )
        )

    # REG-011: Compatibilidade NCM/NBS x cClassTrib
    cclass = item.c_class_trib
    ncm = item.ncm or ""
    nbs = item.nbs or ""

    if cclass not in CCLASS_TRIB_CATALOG:
        erros.append(
            FiscalDiagnostic(
                codigo="REG-011",
                severidade="ERRO",
                campo="cClassTrib",
                mensagem=f"Código cClassTrib '{cclass}' não encontrado no catálogo oficial LC 214/2025.",
                remediacao="Consulte a tabela cClassTrib vigente (ex: 000001 integral, 200003 cesta básica, 200028 educação, 200029 saúde).",
                fundamentacao="LC 214/2025 & Regra RFB REG-011",
            )
        )
    else:
        # 1) Pares explicitamente incompatíveis (ex: 02013000 + 200035 do guia RFB)
        if (ncm, cclass) in INCOMPATIBLE_NCM_CCLASS:
            erros.append(
                FiscalDiagnostic(
                    codigo="REG-011",
                    severidade="ERRO",
                    campo="cClassTrib",
                    mensagem=f"Incompatibilidade NCM/cClassTrib: NCM {ncm} não permitido para cClassTrib {cclass}.",
                    remediacao=INCOMPATIBLE_NCM_CCLASS[(ncm, cclass)],
                    fundamentacao="Anexo I & Anexo IX LC 214/2025 — Validação RFB REG-011",
                )
            )
        # 2) Cesta Básica 200003 aplicada a NCM fora da cesta básica ou a serviço
        elif cclass == "200003":
            if item.natureza == "servico" or (ncm and ncm not in CESTA_BASICA_NCMS):
                erros.append(
                    FiscalDiagnostic(
                        codigo="REG-011",
                        severidade="ERRO",
                        campo="cClassTrib",
                        mensagem=(
                            f"NCM/NBS '{ncm or nbs}' não elegível ao benefício da Cesta Básica Nacional "
                            "(cClassTrib 200003 — redução de 100%)."
                        ),
                        remediacao=(
                            "Altere cClassTrib para 000001 (CST 000) caso seja tributação integral, "
                            "ou valide o enquadramento do NCM no Anexo I da LC 214/2025."
                        ),
                        fundamentacao="Art. 125 & Anexo I LC 214/2025 — Regra REG-011",
                    )
                )
        # 3) Educação 200028 aplicada a bens ou NBS não educacional
        elif cclass == "200028":
            if item.natureza == "bem" or (nbs and nbs not in EDUCACAO_NBS):
                erros.append(
                    FiscalDiagnostic(
                        codigo="REG-011",
                        severidade="ERRO",
                        campo="cClassTrib",
                        mensagem=(
                            f"Operação com código '{ncm or nbs}' incompatível com cClassTrib 200028 "
                            "(Serviços de Educação -60%)."
                        ),
                        remediacao="Aplique cClassTrib 200028 exclusivamente a serviços educacionais com NBS do grupo 1.2201/1.2202.",
                        fundamentacao="Art. 129 & Anexo II LC 214/2025 — Regra REG-011",
                    )
                )
        # 4) Saúde 200029 aplicada a bens (para medicamentos usar 200031, dispositivos 200030)
        elif cclass == "200029" and item.natureza == "bem":
            erros.append(
                FiscalDiagnostic(
                    codigo="REG-011",
                    severidade="ERRO",
                    campo="cClassTrib",
                    mensagem="cClassTrib 200029 destina-se a serviços de saúde (NBS), não a mercadorias (NCM).",
                    remediacao="Para medicamentos utilize cClassTrib 200031; para dispositivos médicos utilize 200030.",
                    fundamentacao="Art. 130-133 LC 214/2025 — Regra REG-011",
                )
            )
        # 5) CST divergente do cClassTrib (alerta orientativo)
        expected_cst = CCLASS_TRIB_CATALOG[cclass].cst_esperado
        if item.cst in VALID_CSTS and item.cst != expected_cst:
            alertas.append(
                FiscalDiagnostic(
                    codigo="REG-014",
                    severidade="ALERTA",
                    campo="cst",
                    mensagem=f"CST '{item.cst}' difere do CST usual '{expected_cst}' para cClassTrib {cclass}.",
                    remediacao=f"Alinhe o CST para '{expected_cst}' no ERP fiscal para evitar rejeição na SEFAZ.",
                    fundamentacao="NT 2026.005 — Correlação CST × cClassTrib (REG-014)",
                )
            )

    # REG-012: Serviço sem NBS
    if item.natureza == "servico" and not item.nbs:
        erros.append(
            FiscalDiagnostic(
                codigo="REG-012",
                severidade="ERRO",
                campo="nbs",
                mensagem="Operação de serviço (NFS-e/tpDoc=91) sem código NBS informado.",
                remediacao="Preencha o código NBS de 9 dígitos (ex: 115021000 Software/SaaS, 122011200 Educação, 123011100 Saúde).",
                fundamentacao="NFS-e Nacional Padrão ABRASF/RFB — Regra REG-012",
            )
        )

    # REG-018: Imposto Seletivo incompatível com Cesta Básica / Imunidade ou alíquota inválida
    if item.imposto_seletivo:
        if cclass in {"200003", "410001"}:
            erros.append(
                FiscalDiagnostic(
                    codigo="REG-018",
                    severidade="ERRO",
                    campo="impostoSeletivo",
                    mensagem=f"Incidência de Imposto Seletivo (IS) incompatível com cClassTrib {cclass} (imune/cesta básica).",
                    remediacao="Desmarque imposto_seletivo ou corrija a classificação tributária do produto.",
                    fundamentacao="Art. 409 & Art. 125 LC 214/2025 — Regra REG-018",
                )
            )
        if item.aliquota_is is not None and (item.aliquota_is < 0 or item.aliquota_is > 100):
            erros.append(
                FiscalDiagnostic(
                    codigo="REG-018",
                    severidade="ERRO",
                    campo="aliquotaIs",
                    mensagem=f"Alíquota de Imposto Seletivo fora da faixa válida ({item.aliquota_is}%).",
                    remediacao="Informe alíquota IS entre 0% e 100% conforme tabela de alíquotas do IS.",
                    fundamentacao="Art. 419 LC 214/2025 — Regra REG-018",
                )
            )

    return erros, alertas


class RFBEngine:
    """
    Motor Híbrido para auditoria fiscal integrada às Calculadoras RTC da Receita Federal.
    Suporta RFB_MODE=auto|live|sandbox e RFB_GATEWAY_URL opcional.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self._cached_live_ok: bool | None = None
        self._cached_probe_ts: float = 0.0
        self._probe_ttl_seconds: float = 30.0

    def _gateway_headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.settings.rfb_gateway_api_key:
            headers["X-API-Key"] = self.settings.rfb_gateway_api_key
        return headers

    async def probe_live_endpoints(self, force: bool = False) -> bool:
        """Verifica se o RFB Gateway ou as APIs oficiais da RFB estão acessíveis."""
        now = time.monotonic()
        if not force and self._cached_live_ok is not None and (now - self._cached_probe_ts) < self._probe_ttl_seconds:
            return self._cached_live_ok

        probe_urls: list[str] = []
        if self.settings.rfb_gateway_url:
            probe_urls.append(f"{self.settings.rfb_gateway_url.rstrip('/')}/health")
        else:
            probe_urls.append(f"{self.settings.rfb_regime_regular_url.rstrip('/')}/dados-abertos/versao")

        is_ok = False
        timeout = httpx.Timeout(min(self.settings.rfb_http_timeout_seconds, 1.5))
        async with httpx.AsyncClient(timeout=timeout) as client:
            for url in probe_urls:
                try:
                    resp = await client.get(url, headers=self._gateway_headers())
                    if resp.status_code < 500:
                        is_ok = True
                        break
                except (httpx.HTTPError, OSError) as exc:
                    logger.debug("Endpoint RFB indisponivel (%s): %s", url, exc)
                    continue

        self._cached_live_ok = is_ok
        self._cached_probe_ts = now
        return is_ok

    async def resolve_mode(self, requested_mode: EngineMode | None = None) -> ResolvedEngineMode:
        mode = requested_mode or self.settings.rfb_mode
        if mode == "sandbox":
            return "sandbox"
        if mode == "live":
            return "live"
        live_ok = await self.probe_live_endpoints()
        return "live" if live_ok else "sandbox"

    def _build_regime_geral_payload(self, item: BatchItemInput, ano: int) -> dict[str, Any]:
        """Monta payload oficial de observabilidade da Calculadora RTC Regime Regular RFB."""
        return {
            "id": f"aud-{uuid.uuid4().hex[:12]}",
            "versao": "1.0.0",
            "dhFatoGerador": f"{ano}-06-15T12:00:00-03:00",
            "municipio": int(item.municipio) if item.municipio.isdigit() else 3550308,
            "uf": item.uf,
            "itens": [
                {
                    "numero": item.numero_item,
                    "ncm": item.ncm,
                    "nbs": item.nbs,
                    "cst": item.cst,
                    "cClassTrib": item.c_class_trib,
                    "baseCalculo": item.base_calculo,
                    "quantidade": item.quantidade,
                    "unidade": item.unidade,
                    "impostoSeletivo": {
                        "cst": "000",
                        "cClassTrib": "000001",
                        "baseCalculo": item.base_calculo,
                    }
                    if item.imposto_seletivo
                    else None,
                }
            ],
        }

    def _build_simples_payload(self, item: BatchItemInput, ano: int) -> dict[str, Any]:
        """Monta payload oficial de observabilidade da Calculadora RTC Simples Nacional RFB."""
        return {
            "id": f"sn-{uuid.uuid4().hex[:12]}",
            "versao": "1.0.0",
            "data": f"{ano}-06-15",
            "tpDoc": int(item.tipo_documento) if item.tipo_documento.isdigit() else 55,
            "CRT": item.crt,
            "tpRegimeIBSCBS": 2 if item.impedimento_sublimite else 1,
            "itens": [
                {
                    "numero": item.numero_item,
                    "ncm": item.ncm,
                    "nbs": item.nbs,
                    "cAtivSN": item.c_ativ_sn,
                    "valor": item.base_calculo,
                }
            ],
        }

    async def _call_live_rfb(
        self,
        item: BatchItemInput,
        ano: int,
        client: httpx.AsyncClient,
    ) -> dict[str, Any] | None:
        """Executa chamada HTTP real à API oficial RFB (ou Gateway) retornando JSON bruto."""
        if item.regime == "simples_nacional":
            if self.settings.rfb_gateway_url:
                url = f"{self.settings.rfb_gateway_url.rstrip('/')}/v1/simples-nacional/observabilidade"
            else:
                url = f"{self.settings.rfb_simples_nacional_url.rstrip('/')}/observabilidade/simples-nacional"
            payload = self._build_simples_payload(item, ano)
        else:
            if self.settings.rfb_gateway_url:
                url = f"{self.settings.rfb_gateway_url.rstrip('/')}/v1/regime-geral/observabilidade"
            else:
                url = f"{self.settings.rfb_regime_regular_url.rstrip('/')}/observabilidade/regime-geral"
            payload = self._build_regime_geral_payload(item, ano)

        resp = await client.post(url, json=payload, headers=self._gateway_headers())
        resp.raise_for_status()
        return resp.json()

    async def audit_item(
        self,
        item: BatchItemInput,
        ano_referencia: int,
        resolved_mode: ResolvedEngineMode,
        http_client: httpx.AsyncClient | None = None,
        strict_live: bool = False,
    ) -> AuditItemResult:
        """Audita um item individual via motor live RFB ou sandbox determinístico LC 214/2025."""
        live_payload: dict[str, Any] | None = None
        actual_mode: ResolvedEngineMode = resolved_mode

        if resolved_mode == "live":
            try:
                if http_client is not None:
                    live_payload = await self._call_live_rfb(item, ano_referencia, http_client)
                else:
                    async with httpx.AsyncClient(timeout=self.settings.rfb_http_timeout_seconds) as client:
                        live_payload = await self._call_live_rfb(item, ano_referencia, client)
            except (httpx.HTTPError, OSError, ValueError) as exc:
                # Em modo explicitamente 'live', reporta falha de conectividade como diagnóstico
                if strict_live or self.settings.rfb_mode == "live":
                    return AuditItemResult(
                        item=item,
                        estado_item="INCONSISTENCIA_ENTRADA",
                        engine_mode="live",
                        tributos=TaxBreakdown(base_original=item.base_calculo),
                        erros=[
                            FiscalDiagnostic(
                                codigo="RFB-CONN",
                                severidade="ERRO",
                                mensagem=f"Falha na comunicação com o motor oficial RFB em modo live: {exc}",
                                remediacao="Verifique se os serviços RFB/Gateway estão ativos ou use RFB_MODE=auto|sandbox.",
                            )
                        ],
                    )
                actual_mode = "sandbox"

        return self._evaluate_deterministic(
            item=item,
            ano_referencia=ano_referencia,
            engine_mode=actual_mode,
            live_override=live_payload,
        )

    def _evaluate_deterministic(
        self,
        item: BatchItemInput,
        ano_referencia: int,
        engine_mode: ResolvedEngineMode,
        live_override: dict[str, Any] | None = None,
    ) -> AuditItemResult:
        erros, alertas = validate_item_rules(item)
        anexo_sn, aliq_sn_das, sn_erros, sn_alertas = _resolve_simples_profile(item)
        erros.extend(sn_erros)
        alertas.extend(sn_alertas)

        # Se houve resposta do serviço live RFB com erros adicionais, incorpora-os
        if live_override and isinstance(live_override.get("objetos"), list) and live_override["objetos"]:
            obj0 = live_override["objetos"][0]
            for live_err in obj0.get("erros") or []:
                code = str(live_err.get("codigo") or "RFB-LIVE")
                if not any(e.codigo == code for e in erros):
                    erros.append(
                        FiscalDiagnostic(
                            codigo=code,
                            severidade="ERRO",
                            mensagem=str(live_err.get("mensagem") or "Inconsistência reportada pela API RFB"),
                            remediacao="Verifique o enquadramento fiscal junto à calculadora oficial da RFB.",
                        )
                    )

        if erros:
            return AuditItemResult(
                item=item,
                estado_item="INCONSISTENCIA_ENTRADA",
                engine_mode=engine_mode,
                tributos=TaxBreakdown(
                    base_original=round(item.base_calculo, 2),
                    anexo_simples=anexo_sn,
                    aliquota_simples_das_pct=aliq_sn_das,
                ),
                erros=erros,
                alertas=alertas,
                memoria_calculo=[
                    MemoriaCalculoStep(
                        etapa="Validação de Entrada RFB",
                        formula=f"{len(erros)} erro(s) bloqueante(s): {', '.join(e.codigo for e in erros)}",
                        valor=0.0,
                        observacao="Cálculo interrompido até saneamento fiscal dos campos rejeitados.",
                    )
                ],
            )

        class_info = CCLASS_TRIB_CATALOG.get(item.c_class_trib, CCLASS_TRIB_CATALOG["000001"])
        reducao_pct = class_info.reducao_pct
        beneficio_desc = class_info.descricao

        # Alíquota IS
        aliq_is_pct = 0.0
        if item.imposto_seletivo:
            if item.aliquota_is is not None:
                aliq_is_pct = item.aliquota_is
            elif item.ncm and item.ncm in IS_NCM_DEFAULT_RATES:
                aliq_is_pct = IS_NCM_DEFAULT_RATES[item.ncm]
            else:
                aliq_is_pct = 14.0

        aliq_pis_cofins, aliq_icms_iss = _default_legacy_rates(item, reducao_pct)

        # Projeção no ano de referência e em 2033 (IVA Dual Pleno)
        proj_ref = compute_item_year_projection(
            item=item,
            year=ano_referencia,
            reducao_beneficio_pct=reducao_pct,
            aliquota_is_pct=aliq_is_pct,
            aliq_pis_cofins_legado=aliq_pis_cofins,
            aliq_icms_iss_legado=aliq_icms_iss,
            aliq_simples_das_pct=aliq_sn_das,
        )
        proj_2033 = compute_item_year_projection(
            item=item,
            year=2033,
            reducao_beneficio_pct=reducao_pct,
            aliquota_is_pct=aliq_is_pct,
            aliq_pis_cofins_legado=aliq_pis_cofins,
            aliq_icms_iss_legado=aliq_icms_iss,
            aliq_simples_das_pct=aliq_sn_das,
        )

        # Sobrescreve valores tributários diretos se vieram do motor Live RFB
        valor_cbs = proj_ref["valor_cbs"]
        valor_ibs_uf = proj_ref["valor_ibs_uf"]
        valor_ibs_mun = proj_ref["valor_ibs_mun"]
        valor_is = proj_ref["valor_is"]

        if live_override and isinstance(live_override.get("objetos"), list) and live_override["objetos"]:
            trib_calc = live_override["objetos"][0].get("tribCalc") or {}
            if isinstance(trib_calc.get("vCBS"), (int, float)):
                valor_cbs = round(float(trib_calc["vCBS"]), 2)
            if isinstance(trib_calc.get("vIBSUF"), (int, float)):
                valor_ibs_uf = round(float(trib_calc["vIBSUF"]), 2)
            if isinstance(trib_calc.get("vIBSMun"), (int, float)):
                valor_ibs_mun = round(float(trib_calc["vIBSMun"]), 2)
            if isinstance(trib_calc.get("vIS"), (int, float)):
                valor_is = round(float(trib_calc["vIS"]), 2)

        valor_ibs_total = round(valor_ibs_uf + valor_ibs_mun, 2)
        valor_iva_total = round(valor_cbs + valor_ibs_total + valor_is, 2)
        carga_ano_ref = round(
            proj_ref["legado_res"] + valor_iva_total - proj_ref["compensado_2026"], 2
        )

        base = proj_ref["base"]
        legado_pleno = proj_ref["legado_pleno"]
        delta_ref = round(carga_ano_ref - legado_pleno, 2)
        delta_ref_pct = round((delta_ref / legado_pleno) * 100.0, 2) if legado_pleno > 0 else 0.0
        aliq_efetiva_ref = round((carga_ano_ref / base) * 100.0, 2) if base > 0 else 0.0

        valor_iva_2033 = proj_2033["carga_rg"]
        aliq_efetiva_2033 = round((valor_iva_2033 / base) * 100.0, 2) if base > 0 else 0.0
        delta_2033 = round(valor_iva_2033 - legado_pleno, 2)
        delta_2033_pct = round((delta_2033 / legado_pleno) * 100.0, 2) if legado_pleno > 0 else 0.0

        tributos = TaxBreakdown(
            base_original=base,
            base_is=base if item.imposto_seletivo else 0.0,
            aliquota_is_pct=aliq_is_pct,
            valor_is=valor_is,
            base_ibs_cbs=proj_ref["base_ibs_cbs"],
            reducao_beneficio_pct=reducao_pct,
            beneficio_descricao=beneficio_desc,
            aliquota_cbs_efetiva_pct=proj_ref["cbs_pct"],
            valor_cbs=valor_cbs,
            aliquota_ibs_uf_efetiva_pct=proj_ref["ibs_uf_pct"],
            valor_ibs_uf=valor_ibs_uf,
            aliquota_ibs_mun_efetiva_pct=proj_ref["ibs_mun_pct"],
            valor_ibs_mun=valor_ibs_mun,
            valor_ibs_total=valor_ibs_total,
            valor_iva_dual_total=valor_iva_total,
            aliquota_pis_cofins_legado_pct=aliq_pis_cofins,
            aliquota_icms_iss_legado_pct=aliq_icms_iss,
            valor_legado_pleno=legado_pleno,
            valor_pis_cofins_residual=proj_ref["pis_cofins_res"],
            valor_icms_iss_residual=proj_ref["icms_iss_res"],
            valor_legado_residual=proj_ref["legado_res"],
            valor_compensado_2026=proj_ref["compensado_2026"],
            carga_total_ano_ref=carga_ano_ref,
            aliquota_efetiva_ano_ref_pct=aliq_efetiva_ref,
            delta_vs_legado_pleno=delta_ref,
            delta_vs_legado_pct=delta_ref_pct,
            valor_iva_2033=valor_iva_2033,
            aliquota_efetiva_2033_pct=aliq_efetiva_2033,
            delta_2033_vs_legado=delta_2033,
            delta_2033_vs_legado_pct=delta_2033_pct,
            anexo_simples=anexo_sn,
            aliquota_simples_das_pct=aliq_sn_das,
            valor_simples_das=proj_ref["simples_das"],
            valor_simples_hibrido=proj_ref["simples_hibrido"],
        )

        # Memória de cálculo detalhada (audit trail)
        memoria: list[MemoriaCalculoStep] = [
            MemoriaCalculoStep(
                etapa="1. Base de Cálculo Original",
                formula=f"Operação ({item.natureza.upper()}) {item.ncm or item.nbs or 'S/C'}",
                valor=base,
                observacao=f"cClassTrib {item.c_class_trib} — {beneficio_desc} ({class_info.fundamentacao})",
            )
        ]
        if item.imposto_seletivo:
            memoria.append(
                MemoriaCalculoStep(
                    etapa=f"2. Imposto Seletivo (IS — Ano {ano_referencia})",
                    formula=f"R$ {base:,.2f} × {proj_ref['is_pct']:.2f}%",
                    valor=valor_is,
                    observacao="IS integra a base de cálculo de CBS e IBS (Art. 12, §1º, IV LC 214/2025)",
                )
            )
        memoria.extend(
            [
                MemoriaCalculoStep(
                    etapa="3. Base IBS/CBS Composição",
                    formula=f"Base Original (R$ {base:,.2f}) + IS (R$ {valor_is:,.2f})",
                    valor=proj_ref["base_ibs_cbs"],
                    observacao=f"Redução de alíquota aplicada: {reducao_pct:.0f}%",
                ),
                MemoriaCalculoStep(
                    etapa=f"4. CBS Federal ({ano_referencia})",
                    formula=f"R$ {proj_ref['base_ibs_cbs']:,.2f} × {proj_ref['cbs_pct']:.2f}%",
                    valor=valor_cbs,
                ),
                MemoriaCalculoStep(
                    etapa=f"5. IBS Estadual + Municipal ({ano_referencia})",
                    formula=(
                        f"UF {proj_ref['ibs_uf_pct']:.2f}% (R$ {valor_ibs_uf:,.2f}) + "
                        f"Mun {proj_ref['ibs_mun_pct']:.2f}% (R$ {valor_ibs_mun:,.2f})"
                    ),
                    valor=valor_ibs_total,
                ),
                MemoriaCalculoStep(
                    etapa=f"6. Legado Residual ({ano_referencia}) vs Pleno",
                    formula=(
                        f"PIS/COFINS {aliq_pis_cofins:.2f}% + ICMS/ISS {aliq_icms_iss:.2f}% "
                        f"-> Residual R$ {proj_ref['legado_res']:,.2f} (Pleno R$ {legado_pleno:,.2f})"
                    ),
                    valor=proj_ref["legado_res"],
                    observacao=(
                        f"Compensação 2026: -R$ {proj_ref['compensado_2026']:,.2f}"
                        if proj_ref["compensado_2026"] > 0
                        else None
                    ),
                ),
                MemoriaCalculoStep(
                    etapa="7. Projeção Plena 2033 (IVA Dual 100%)",
                    formula=f"Alíquota efetiva 2033: {aliq_efetiva_2033:.2f}% (Delta vs Legado: {delta_2033:+,.2f})",
                    valor=valor_iva_2033,
                ),
            ]
        )

        estado: EstadoItem = "ALERTA" if alertas else "CALCULADO"
        return AuditItemResult(
            item=item,
            estado_item=estado,
            engine_mode=engine_mode,
            tributos=tributos,
            erros=[],
            alertas=alertas,
            memoria_calculo=memoria,
        )
