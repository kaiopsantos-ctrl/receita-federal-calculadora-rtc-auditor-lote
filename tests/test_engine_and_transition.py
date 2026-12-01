"""Testes do motor híbrido RFB (LC 214/2025), validações REG-*/VSN-* e curva 2026–2033."""

from __future__ import annotations

import pytest

from rfb_batch_auditor.config import Settings
from rfb_batch_auditor.models import BatchItemInput
from rfb_batch_auditor.rfb_engine import RFBEngine
from rfb_batch_auditor.transition_model import build_regime_comparison, simulate_transition_curve


@pytest.mark.asyncio
async def test_cesta_basica_zero_rate_and_memoria(sandbox_settings: Settings) -> None:
    engine = RFBEngine(sandbox_settings)
    item = BatchItemInput(
        documento="NF-CB-1",
        descricao="Arroz Branco Tipo 1",
        ncm="10063021",
        cst="200",
        c_class_trib="200003",
        base_calculo=10000.0,
        aliquota_pis_cofins_legado=0.0,
        aliquota_icms_iss_legado=7.0,
    )
    res = await engine.audit_item(item, ano_referencia=2027, resolved_mode="sandbox")

    assert res.estado_item == "CALCULADO"
    assert res.tributos.reducao_beneficio_pct == 100.0
    assert res.tributos.valor_cbs == 0.0
    assert res.tributos.valor_ibs_total == 0.0
    assert res.tributos.valor_iva_2033 == 0.0
    assert res.tributos.delta_2033_vs_legado == -700.0
    assert len(res.memoria_calculo) >= 5


@pytest.mark.asyncio
async def test_educacao_saude_60_percent_reduction(sandbox_settings: Settings) -> None:
    engine = RFBEngine(sandbox_settings)
    item = BatchItemInput(
        documento="NFSe-EDU-1",
        tipo_documento="91",
        natureza="servico",
        descricao="Mensalidade Ensino Superior",
        nbs="122011200",
        cst="200",
        c_class_trib="200028",
        base_calculo=50000.0,
    )
    res = await engine.audit_item(item, ano_referencia=2033, resolved_mode="sandbox")

    assert res.estado_item == "CALCULADO"
    assert res.tributos.reducao_beneficio_pct == 60.0
    # 26.5% * 40% = 10.60% efetivo em 2033 -> 5300.00
    assert res.tributos.aliquota_efetiva_2033_pct == pytest.approx(10.60, abs=0.02)
    assert res.tributos.valor_iva_2033 == pytest.approx(5300.0, abs=1.0)


@pytest.mark.asyncio
async def test_imposto_seletivo_integrates_cbs_ibs_base(sandbox_settings: Settings) -> None:
    engine = RFBEngine(sandbox_settings)
    item = BatchItemInput(
        documento="NF-IS-1",
        descricao="Cerveja Pilsen",
        ncm="22030000",
        cst="000",
        c_class_trib="000001",
        base_calculo=10000.0,
        imposto_seletivo=True,
        aliquota_is=14.0,
    )
    # Em 2026 IS ainda não vigora
    res_2026 = await engine.audit_item(item, ano_referencia=2026, resolved_mode="sandbox")
    assert res_2026.tributos.valor_is == 0.0
    assert res_2026.tributos.base_ibs_cbs == 10000.0

    # Em 2027+ IS = 1400.00 e integra base IBS/CBS = 11400.00
    res_2027 = await engine.audit_item(item, ano_referencia=2027, resolved_mode="sandbox")
    assert res_2027.tributos.valor_is == 1400.0
    assert res_2027.tributos.base_ibs_cbs == 11400.0
    assert res_2027.tributos.valor_cbs == pytest.approx(11400.0 * 0.088, abs=0.05)


@pytest.mark.asyncio
async def test_reg_011_ncm_cclasstrib_mismatch(sandbox_settings: Settings) -> None:
    engine = RFBEngine(sandbox_settings)
    item = BatchItemInput(
        documento="NF-ERR-1",
        descricao="Carne Bovina Desossada",
        ncm="02013000",
        cst="200",
        c_class_trib="200035",
        base_calculo=25000.0,
    )
    res = await engine.audit_item(item, ano_referencia=2027, resolved_mode="sandbox")

    assert res.estado_item == "INCONSISTENCIA_ENTRADA"
    codes = [e.codigo for e in res.erros]
    assert "REG-011" in codes
    assert "200003" in res.erros[0].remediacao


@pytest.mark.asyncio
async def test_simples_nacional_vsn_001_and_fator_r_vsn_024(sandbox_settings: Settings) -> None:
    engine = RFBEngine(sandbox_settings)

    bad_sn = BatchItemInput(
        documento="NFSe-SN-ERR",
        tipo_documento="91",
        natureza="servico",
        nbs="115022000",
        base_calculo=15000.0,
        regime="simples_nacional",
        crt=1,
        c_ativ_sn="9999",
    )
    res_bad = await engine.audit_item(bad_sn, ano_referencia=2027, resolved_mode="sandbox")
    assert res_bad.estado_item == "INCONSISTENCIA_ENTRADA"
    assert any(e.codigo == "VSN-001" for e in res_bad.erros)

    fator_r_item = BatchItemInput(
        documento="NFSe-SN-FR",
        tipo_documento="91",
        natureza="servico",
        nbs="115011000",
        base_calculo=40000.0,
        regime="simples_nacional",
        crt=1,
        c_ativ_sn="0301",
        fator_r=22.0,
    )
    res_fr = await engine.audit_item(fator_r_item, ano_referencia=2027, resolved_mode="sandbox")
    assert res_fr.estado_item == "ALERTA"
    assert any(a.codigo == "VSN-024" for a in res_fr.alertas)
    assert res_fr.tributos.anexo_simples == "ANEXO_V"


@pytest.mark.asyncio
async def test_constitutional_transition_curve_2026_to_2033(sandbox_settings: Settings) -> None:
    engine = RFBEngine(sandbox_settings)
    item = BatchItemInput(
        documento="NF-IND-1",
        descricao="Maquina Industrial",
        ncm="84571000",
        cst="000",
        c_class_trib="000001",
        base_calculo=100000.0,
        aliquota_pis_cofins_legado=9.25,
        aliquota_icms_iss_legado=18.0,
    )
    audited = [await engine.audit_item(item, ano_referencia=2027, resolved_mode="sandbox")]
    curve = simulate_transition_curve(audited)

    assert [c.ano for c in curve] == [2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033]

    by_year = {c.ano: c for c in curve}

    # 2026: teste 0.9% CBS + 0.1% IBS compensável com PIS/COFINS
    assert by_year[2026].carga_cbs == 900.0
    assert by_year[2026].carga_ibs_total == 100.0
    assert by_year[2026].valor_compensado_2026 == 1000.0
    assert by_year[2026].carga_total_regime_geral == 27250.0  # neutro em 2026

    # 2027-2028: CBS plena (8800), PIS/COFINS zerados, ICMS 100% (18000)
    assert by_year[2027].carga_cbs == 8800.0
    assert by_year[2027].carga_pis_cofins_residual == 0.0
    assert by_year[2027].carga_icms_iss_residual == 18000.0

    # 2029-2032: IBS 10/20/30/40% vs ICMS 90/80/70/60%
    assert by_year[2029].fator_ibs_pct == 10.0 and by_year[2029].fator_icms_iss_pct == 90.0
    assert by_year[2030].fator_ibs_pct == 20.0 and by_year[2030].fator_icms_iss_pct == 80.0
    assert by_year[2031].fator_ibs_pct == 30.0 and by_year[2031].fator_icms_iss_pct == 70.0
    assert by_year[2032].fator_ibs_pct == 40.0 and by_year[2032].fator_icms_iss_pct == 60.0

    # 2033: IVA Dual pleno (8.8% + 17.7% = 26.5%) e legado = 0
    assert by_year[2033].carga_legado_residual == 0.0
    assert by_year[2033].carga_total_regime_geral == 26500.0
    assert by_year[2033].aliquota_efetiva_regime_geral_pct == 26.5

    comp = build_regime_comparison(curve, ano_referencia=2027)
    assert comp.carga_acumulada_2026_2033_regime_geral > 0
    assert comp.carga_acumulada_2026_2033_simples_das > 0


@pytest.mark.asyncio
async def test_hybrid_mode_auto_fallback_and_strict_live() -> None:
    auto_settings = Settings(
        RFB_MODE="auto",
        RFB_REGIME_REGULAR_URL="http://127.0.0.1:19999/api/calculadora",
        RFB_HTTP_TIMEOUT_SECONDS=0.3,
    )
    engine = RFBEngine(auto_settings)
    resolved = await engine.resolve_mode("auto")
    assert resolved == "sandbox"

    item = BatchItemInput(documento="NF-1", ncm="84571000", base_calculo=1000.0)
    res_strict = await engine.audit_item(item, ano_referencia=2027, resolved_mode="live", strict_live=True)
    assert res_strict.estado_item == "INCONSISTENCIA_ENTRADA"
    assert any(e.codigo == "RFB-CONN" for e in res_strict.erros)
