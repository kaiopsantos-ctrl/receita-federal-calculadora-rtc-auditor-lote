"""Exportadores CSV (compatível Excel PT-BR com BOM UTF-8) e JSON."""

from __future__ import annotations

import csv
import io

from rfb_batch_auditor.models import AuditJobResult


def export_job_to_csv(job: AuditJobResult, delimiter: str = ";") -> bytes:
    """Exporta todos os itens auditados do job para CSV com BOM UTF-8."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=delimiter, quoting=csv.QUOTE_MINIMAL)

    writer.writerow(
        [
            "job_id",
            "documento",
            "tipo_documento",
            "numero_item",
            "descricao",
            "setor",
            "natureza",
            "ncm",
            "nbs",
            "cst",
            "cClassTrib",
            "regime",
            "cAtivSN",
            "estado_item",
            "engine_mode",
            "base_calculo",
            "reducao_beneficio_pct",
            "beneficio",
            "valor_is",
            "valor_cbs",
            "valor_ibs_uf",
            "valor_ibs_mun",
            "valor_iva_dual_total",
            "valor_legado_pleno",
            "valor_legado_residual",
            "carga_total_ano_ref",
            "aliquota_efetiva_ano_ref_pct",
            "delta_ano_ref_vs_legado",
            "valor_iva_2033",
            "aliquota_efetiva_2033_pct",
            "delta_2033_vs_legado",
            "simples_das",
            "simples_hibrido",
            "codigos_erro_alerta",
            "remediacao",
        ]
    )

    for res in job.itens:
        it = res.item
        t = res.tributos
        diags = [*res.erros, *res.alertas]
        codes = " | ".join(d.codigo for d in diags)
        rems = " | ".join(d.remediacao for d in diags)
        writer.writerow(
            [
                job.job_id,
                it.documento,
                it.tipo_documento,
                it.numero_item,
                it.descricao,
                it.setor,
                it.natureza,
                it.ncm or "",
                it.nbs or "",
                it.cst,
                it.c_class_trib,
                it.regime,
                it.c_ativ_sn or "",
                res.estado_item,
                res.engine_mode,
                f"{t.base_original:.2f}",
                f"{t.reducao_beneficio_pct:.2f}",
                t.beneficio_descricao,
                f"{t.valor_is:.2f}",
                f"{t.valor_cbs:.2f}",
                f"{t.valor_ibs_uf:.2f}",
                f"{t.valor_ibs_mun:.2f}",
                f"{t.valor_iva_dual_total:.2f}",
                f"{t.valor_legado_pleno:.2f}",
                f"{t.valor_legado_residual:.2f}",
                f"{t.carga_total_ano_ref:.2f}",
                f"{t.aliquota_efetiva_ano_ref_pct:.2f}",
                f"{t.delta_vs_legado_pleno:.2f}",
                f"{t.valor_iva_2033:.2f}",
                f"{t.aliquota_efetiva_2033_pct:.2f}",
                f"{t.delta_2033_vs_legado:.2f}",
                f"{t.valor_simples_das:.2f}",
                f"{t.valor_simples_hibrido:.2f}",
                codes,
                rems,
            ]
        )

    return buffer.getvalue().encode("utf-8-sig")


def export_job_to_json(job: AuditJobResult) -> bytes:
    """Exporta o resultado completo do job em JSON formatado UTF-8."""
    return job.model_dump_json(indent=2).encode("utf-8")
