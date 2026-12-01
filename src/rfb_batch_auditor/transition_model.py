"""Curva Constitucional de Transição Tributária 2026–2033 (EC 132/2023 & LC 214/2025)."""

from __future__ import annotations

from dataclasses import dataclass

from rfb_batch_auditor.models import (
    AuditItemResult,
    BatchItemInput,
    RegimeComparisonSummary,
    TransitionYearMetrics,
)


@dataclass(frozen=True)
class TransitionRule:
    """Parâmetros constitucionais de cada exercício fiscal da transição."""

    ano: int
    fase: str
    cbs_modo: str  # "teste_09" | "plena"
    ibs_modo: str  # "teste_01" | "rampa" | "plena"
    fator_cbs: float  # % da alíquota CBS plena (para exibição; em 2026 aplica taxa teste 0,9%)
    fator_ibs: float  # % da alíquota IBS plena (0.10, 0.20, 0.30, 0.40, 1.00; em 2026-2028 taxa teste 0,1%)
    fator_is: float  # 0.0 em 2026; 1.0 a partir de 2027
    fator_pis_cofins: float  # 1.0 em 2026; 0.0 a partir de 2027
    fator_icms_iss: float  # 1.0 até 2028; 0.90..0.60 em 2029..2032; 0.0 em 2033
    compensavel_pis_cofins: bool = False


TRANSITION_SCHEDULE: dict[int, TransitionRule] = {
    2026: TransitionRule(
        ano=2026,
        fase="Ano-Teste (0,9% CBS + 0,1% IBS compensáveis)",
        cbs_modo="teste_09",
        ibs_modo="teste_01",
        fator_cbs=0.1023,
        fator_ibs=0.0056,
        fator_is=0.0,
        fator_pis_cofins=1.0,
        fator_icms_iss=1.0,
        compensavel_pis_cofins=True,
    ),
    2027: TransitionRule(
        ano=2027,
        fase="CBS Plena + Entrada IS / Extinção PIS-COFINS",
        cbs_modo="plena",
        ibs_modo="teste_01",
        fator_cbs=1.0,
        fator_ibs=0.0056,
        fator_is=1.0,
        fator_pis_cofins=0.0,
        fator_icms_iss=1.0,
    ),
    2028: TransitionRule(
        ano=2028,
        fase="Consolidação CBS Plena + IS + IBS Teste",
        cbs_modo="plena",
        ibs_modo="teste_01",
        fator_cbs=1.0,
        fator_ibs=0.0056,
        fator_is=1.0,
        fator_pis_cofins=0.0,
        fator_icms_iss=1.0,
    ),
    2029: TransitionRule(
        ano=2029,
        fase="Rampa IBS 10% vs ICMS/ISS 90%",
        cbs_modo="plena",
        ibs_modo="rampa",
        fator_cbs=1.0,
        fator_ibs=0.10,
        fator_is=1.0,
        fator_pis_cofins=0.0,
        fator_icms_iss=0.90,
    ),
    2030: TransitionRule(
        ano=2030,
        fase="Rampa IBS 20% vs ICMS/ISS 80%",
        cbs_modo="plena",
        ibs_modo="rampa",
        fator_cbs=1.0,
        fator_ibs=0.20,
        fator_is=1.0,
        fator_pis_cofins=0.0,
        fator_icms_iss=0.80,
    ),
    2031: TransitionRule(
        ano=2031,
        fase="Rampa IBS 30% vs ICMS/ISS 70%",
        cbs_modo="plena",
        ibs_modo="rampa",
        fator_cbs=1.0,
        fator_ibs=0.30,
        fator_is=1.0,
        fator_pis_cofins=0.0,
        fator_icms_iss=0.70,
    ),
    2032: TransitionRule(
        ano=2032,
        fase="Rampa IBS 40% vs ICMS/ISS 60%",
        cbs_modo="plena",
        ibs_modo="rampa",
        fator_cbs=1.0,
        fator_ibs=0.40,
        fator_is=1.0,
        fator_pis_cofins=0.0,
        fator_icms_iss=0.60,
    ),
    2033: TransitionRule(
        ano=2033,
        fase="IVA Dual Pleno (100% CBS + 100% IBS)",
        cbs_modo="plena",
        ibs_modo="plena",
        fator_cbs=1.0,
        fator_ibs=1.0,
        fator_is=1.0,
        fator_pis_cofins=0.0,
        fator_icms_iss=0.0,
    ),
}

TRANSITION_YEARS: list[int] = [2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033]


def get_transition_rule(year: int) -> TransitionRule:
    """Retorna a regra constitucional para o ano solicitado (clamp entre 2026 e 2033)."""
    if year <= 2026:
        return TRANSITION_SCHEDULE[2026]
    if year >= 2033:
        return TRANSITION_SCHEDULE[2033]
    return TRANSITION_SCHEDULE[year]


def compute_year_rates_for_item(
    item: BatchItemInput,
    year: int,
    reducao_beneficio_pct: float,
    aliquota_is_pct: float,
) -> tuple[float, float, float, float]:
    """
    Calcula as alíquotas efetivas (cbs_pct, ibs_uf_pct, ibs_mun_pct, is_pct)
    para um item específico em determinado exercício fiscal (2026–2033).
    """
    rule = get_transition_rule(year)
    fator_retencao_beneficio = max(0.0, 1.0 - (reducao_beneficio_pct / 100.0))

    # CBS
    if rule.cbs_modo == "teste_09":
        cbs_base = 0.90
    else:
        cbs_base = item.aliquota_cbs_plena
    cbs_efetiva = round(cbs_base * fator_retencao_beneficio, 4)

    # IBS (UF + Municipal)
    if rule.ibs_modo == "teste_01":
        ibs_uf_base = 0.05
        ibs_mun_base = 0.05
    else:
        ibs_uf_base = item.aliquota_ibs_uf_plena * rule.fator_ibs
        ibs_mun_base = item.aliquota_ibs_mun_plena * rule.fator_ibs

    ibs_uf_efetiva = round(ibs_uf_base * fator_retencao_beneficio, 4)
    ibs_mun_efetiva = round(ibs_mun_base * fator_retencao_beneficio, 4)

    # Imposto Seletivo (entra em 2027; não sofre redução da cesta básica)
    is_efetiva = round(aliquota_is_pct * rule.fator_is, 4) if item.imposto_seletivo else 0.0

    return cbs_efetiva, ibs_uf_efetiva, ibs_mun_efetiva, is_efetiva


def compute_item_year_projection(
    item: BatchItemInput,
    year: int,
    reducao_beneficio_pct: float,
    aliquota_is_pct: float,
    aliq_pis_cofins_legado: float,
    aliq_icms_iss_legado: float,
    aliq_simples_das_pct: float,
) -> dict[str, float]:
    """Calcula a projeção financeira completa de um item válido em um determinado ano."""
    rule = get_transition_rule(year)
    base = max(0.0, item.base_calculo)

    cbs_pct, ibs_uf_pct, ibs_mun_pct, is_pct = compute_year_rates_for_item(
        item=item,
        year=year,
        reducao_beneficio_pct=reducao_beneficio_pct,
        aliquota_is_pct=aliquota_is_pct,
    )

    # Art. 12, §1º, IV LC 214/2025: Imposto Seletivo integra a base de IBS e CBS
    valor_is = round(base * (is_pct / 100.0), 2)
    base_ibs_cbs = round(base + valor_is, 2)

    valor_cbs = round(base_ibs_cbs * (cbs_pct / 100.0), 2)
    valor_ibs_uf = round(base_ibs_cbs * (ibs_uf_pct / 100.0), 2)
    valor_ibs_mun = round(base_ibs_cbs * (ibs_mun_pct / 100.0), 2)
    valor_ibs = round(valor_ibs_uf + valor_ibs_mun, 2)
    valor_iva_bruto = round(valor_cbs + valor_ibs + valor_is, 2)

    # Tributos Legados (pleno e residual conforme fase-out constitucional)
    pis_cofins_pleno = round(base * (aliq_pis_cofins_legado / 100.0), 2)
    icms_iss_pleno = round(base * (aliq_icms_iss_legado / 100.0), 2)
    legado_pleno = round(pis_cofins_pleno + icms_iss_pleno, 2)

    pis_cofins_res = round(pis_cofins_pleno * rule.fator_pis_cofins, 2)
    icms_iss_res = round(icms_iss_pleno * rule.fator_icms_iss, 2)
    legado_res = round(pis_cofins_res + icms_iss_res, 2)

    # Art. 348 LC 214/2025: em 2026 a CBS/IBS teste (1%) é compensável com PIS/COFINS
    compensado_2026 = 0.0
    if rule.compensavel_pis_cofins:
        compensado_2026 = round(min(valor_cbs + valor_ibs, pis_cofins_res), 2)

    carga_rg = round(legado_res + valor_iva_bruto - compensado_2026, 2)

    # Simples Nacional:
    # 1) DAS Integral (mantém recolhimento unificado; IS incide por fora se produto sujeito)
    simples_das = round(base * (aliq_simples_das_pct / 100.0) + valor_is, 2)

    # 2) Simples Híbrido (Art. 41 LC 214/2025 — recolhe IBS/CBS por fora para transferir crédito pleno B2B;
    #    abate parcela aproximada de 42% do DAS referente a PIS/COFINS/ICMS/ISS conforme fase-out)
    parcela_tributos_substituidos = 0.42 * (1.0 - (0.35 * rule.fator_pis_cofins + 0.65 * rule.fator_icms_iss))
    das_residual_hibrido = round(base * (aliq_simples_das_pct / 100.0) * (1.0 - parcela_tributos_substituidos), 2)
    simples_hibrido = round(das_residual_hibrido + valor_iva_bruto - compensado_2026, 2)

    return {
        "base": base,
        "valor_is": valor_is,
        "base_ibs_cbs": base_ibs_cbs,
        "cbs_pct": cbs_pct,
        "ibs_uf_pct": ibs_uf_pct,
        "ibs_mun_pct": ibs_mun_pct,
        "is_pct": is_pct,
        "valor_cbs": valor_cbs,
        "valor_ibs_uf": valor_ibs_uf,
        "valor_ibs_mun": valor_ibs_mun,
        "valor_ibs": valor_ibs,
        "valor_iva_bruto": valor_iva_bruto,
        "legado_pleno": legado_pleno,
        "pis_cofins_res": pis_cofins_res,
        "icms_iss_res": icms_iss_res,
        "legado_res": legado_res,
        "compensado_2026": compensado_2026,
        "carga_rg": carga_rg,
        "simples_das": simples_das,
        "simples_hibrido": simples_hibrido,
    }


def simulate_transition_curve(audited_items: list[AuditItemResult]) -> list[TransitionYearMetrics]:
    """Gera a curva financeira completa 2026–2033 para todos os itens válidos do lote."""
    valid_items = [r for r in audited_items if r.estado_item != "INCONSISTENCIA_ENTRADA"]
    curve: list[TransitionYearMetrics] = []

    for year in TRANSITION_YEARS:
        rule = get_transition_rule(year)

        base_total = 0.0
        legado_pleno_total = 0.0
        pis_cofins_res_total = 0.0
        icms_iss_res_total = 0.0
        legado_res_total = 0.0
        cbs_total = 0.0
        ibs_uf_total = 0.0
        ibs_mun_total = 0.0
        ibs_total = 0.0
        is_total = 0.0
        iva_bruta_total = 0.0
        comp_2026_total = 0.0
        rg_total = 0.0
        sn_das_total = 0.0
        sn_hib_total = 0.0

        for res in valid_items:
            t = res.tributos
            proj = compute_item_year_projection(
                item=res.item,
                year=year,
                reducao_beneficio_pct=t.reducao_beneficio_pct,
                aliquota_is_pct=t.aliquota_is_pct,
                aliq_pis_cofins_legado=t.aliquota_pis_cofins_legado_pct,
                aliq_icms_iss_legado=t.aliquota_icms_iss_legado_pct,
                aliq_simples_das_pct=t.aliquota_simples_das_pct,
            )
            base_total += proj["base"]
            legado_pleno_total += proj["legado_pleno"]
            pis_cofins_res_total += proj["pis_cofins_res"]
            icms_iss_res_total += proj["icms_iss_res"]
            legado_res_total += proj["legado_res"]
            cbs_total += proj["valor_cbs"]
            ibs_uf_total += proj["valor_ibs_uf"]
            ibs_mun_total += proj["valor_ibs_mun"]
            ibs_total += proj["valor_ibs"]
            is_total += proj["valor_is"]
            iva_bruta_total += proj["valor_iva_bruto"]
            comp_2026_total += proj["compensado_2026"]
            rg_total += proj["carga_rg"]
            sn_das_total += proj["simples_das"]
            sn_hib_total += proj["simples_hibrido"]

        base_total = round(base_total, 2)
        legado_pleno_total = round(legado_pleno_total, 2)
        rg_total = round(rg_total, 2)
        sn_das_total = round(sn_das_total, 2)
        sn_hib_total = round(sn_hib_total, 2)

        delta = round(rg_total - legado_pleno_total, 2)
        delta_pct = round((delta / legado_pleno_total) * 100.0, 2) if legado_pleno_total > 0 else 0.0

        aliq_rg = round((rg_total / base_total) * 100.0, 2) if base_total > 0 else 0.0
        aliq_sn_das = round((sn_das_total / base_total) * 100.0, 2) if base_total > 0 else 0.0
        aliq_sn_hib = round((sn_hib_total / base_total) * 100.0, 2) if base_total > 0 else 0.0

        regimes = {
            "regime_geral": rg_total,
            "simples_nacional": sn_das_total,
            "simples_hibrido": sn_hib_total,
        }
        melhor = min(regimes, key=regimes.get)  # type: ignore[arg-type]

        curve.append(
            TransitionYearMetrics(
                ano=year,
                fase=rule.fase,
                fator_cbs_pct=round(rule.fator_cbs * 100.0, 2),
                fator_ibs_pct=round(rule.fator_ibs * 100.0, 2),
                fator_is_pct=round(rule.fator_is * 100.0, 2),
                fator_pis_cofins_pct=round(rule.fator_pis_cofins * 100.0, 2),
                fator_icms_iss_pct=round(rule.fator_icms_iss * 100.0, 2),
                base_calculo_total=base_total,
                carga_legado_pleno=legado_pleno_total,
                carga_pis_cofins_residual=round(pis_cofins_res_total, 2),
                carga_icms_iss_residual=round(icms_iss_res_total, 2),
                carga_legado_residual=round(legado_res_total, 2),
                carga_cbs=round(cbs_total, 2),
                carga_ibs_uf=round(ibs_uf_total, 2),
                carga_ibs_mun=round(ibs_mun_total, 2),
                carga_ibs_total=round(ibs_total, 2),
                carga_is=round(is_total, 2),
                carga_iva_bruta=round(iva_bruta_total, 2),
                valor_compensado_2026=round(comp_2026_total, 2),
                carga_total_regime_geral=rg_total,
                aliquota_efetiva_regime_geral_pct=aliq_rg,
                delta_vs_legado=delta,
                delta_vs_legado_pct=delta_pct,
                carga_simples_das=sn_das_total,
                aliquota_efetiva_simples_das_pct=aliq_sn_das,
                carga_simples_hibrido=sn_hib_total,
                aliquota_efetiva_simples_hibrido_pct=aliq_sn_hib,
                melhor_regime=melhor,  # type: ignore[arg-type]
            )
        )

    return curve


def build_regime_comparison(
    curve: list[TransitionYearMetrics],
    ano_referencia: int,
) -> RegimeComparisonSummary:
    """Consolida o comparativo Regime Geral vs Simples Nacional (DAS & Híbrido) em 2026–2033."""
    ref_year = min(max(ano_referencia, 2026), 2033)
    ref_metrics = next((m for m in curve if m.ano == ref_year), curve[0])

    acum_rg = round(sum(m.carga_total_regime_geral for m in curve), 2)
    acum_sn_das = round(sum(m.carga_simples_das for m in curve), 2)
    acum_sn_hib = round(sum(m.carga_simples_hibrido for m in curve), 2)

    opcoes_ano = {
        "regime_geral": ref_metrics.carga_total_regime_geral,
        "simples_nacional": ref_metrics.carga_simples_das,
        "simples_hibrido": ref_metrics.carga_simples_hibrido,
    }
    recomendado = min(opcoes_ano, key=opcoes_ano.get)  # type: ignore[arg-type]
    menor_ano = opcoes_ano[recomendado]
    maior_ano = max(opcoes_ano.values())
    economia_anual = round(maior_ano - menor_ano, 2)

    opcoes_acum = {
        "regime_geral": acum_rg,
        "simples_nacional": acum_sn_das,
        "simples_hibrido": acum_sn_hib,
    }
    economia_acum = round(max(opcoes_acum.values()) - min(opcoes_acum.values()), 2)

    if recomendado == "simples_nacional":
        justificativa = (
            f"Em {ref_year}, o Simples Nacional (DAS Integral) apresenta a menor carga direta. "
            "Para clientes B2B que exigem crédito pleno de IBS/CBS, avalie o Simples Híbrido (Art. 41 LC 214/2025)."
        )
    elif recomendado == "simples_hibrido":
        justificativa = (
            f"Em {ref_year}, o Simples Nacional Híbrido equilibra carga competitiva com transferência "
            "integral de créditos de IBS/CBS na cadeia B2B."
        )
    else:
        justificativa = (
            f"Em {ref_year}, o Regime Geral (IBS/CBS não-cumulativo pleno) entrega a menor carga efetiva "
            "graças às reduções de alíquota (Cesta Básica/Saúde/Educação) e aproveitamento amplo de créditos."
        )

    return RegimeComparisonSummary(
        ano_referencia=ref_year,
        carga_ano_ref_regime_geral=ref_metrics.carga_total_regime_geral,
        carga_ano_ref_simples_das=ref_metrics.carga_simples_das,
        carga_ano_ref_simples_hibrido=ref_metrics.carga_simples_hibrido,
        carga_acumulada_2026_2033_regime_geral=acum_rg,
        carga_acumulada_2026_2033_simples_das=acum_sn_das,
        carga_acumulada_2026_2033_simples_hibrido=acum_sn_hib,
        regime_recomendado_ano_ref=recomendado,  # type: ignore[arg-type]
        economia_anual_estimada=economia_anual,
        economia_acumulada_2026_2033=economia_acum,
        justificativa=justificativa,
    )
