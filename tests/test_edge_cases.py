"""Testes complementares de regras REG-*/VSN-*, modo live mockado, segurança e XSS."""

from __future__ import annotations

import httpx
import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from rfb_batch_auditor.auditor_service import BatchAuditorService
from rfb_batch_auditor.cli import app as cli_app
from rfb_batch_auditor.config import Settings
from rfb_batch_auditor.models import BatchItemInput
from rfb_batch_auditor.reporters import generate_html_report
from rfb_batch_auditor.rfb_engine import RFBEngine


@pytest.mark.asyncio
async def test_additional_reg_and_vsn_rules(sandbox_settings: Settings) -> None:
    engine = RFBEngine(sandbox_settings)

    # REG-001 (base <= 0) + REG-005 (CST inválido)
    item1 = BatchItemInput(documento="D1", base_calculo=-100.0, cst="999")
    r1 = await engine.audit_item(item1, ano_referencia=2027, resolved_mode="sandbox")
    codes1 = {e.codigo for e in r1.erros}
    assert "REG-001" in codes1
    assert "REG-005" in codes1

    # REG-012 (serviço sem NBS) + REG-018 (IS em cesta básica)
    item2 = BatchItemInput(
        documento="D2",
        tipo_documento="91",
        natureza="servico",
        nbs=None,
        cst="200",
        c_class_trib="200003",
        base_calculo=5000.0,
        imposto_seletivo=True,
    )
    r2 = await engine.audit_item(item2, ano_referencia=2027, resolved_mode="sandbox")
    codes2 = {e.codigo for e in r2.erros}
    assert "REG-012" in codes2
    assert "REG-018" in codes2
    assert "REG-011" in codes2

    # VSN-012 (Simples com CRT=3) + VSN-031 (sublimite)
    item3 = BatchItemInput(
        documento="D3",
        ncm="84571000",
        base_calculo=10000.0,
        regime="simples_nacional",
        crt=3,
        c_ativ_sn="ANEXO_I",
        impedimento_sublimite=True,
    )
    r3 = await engine.audit_item(item3, ano_referencia=2027, resolved_mode="sandbox")
    assert any(e.codigo == "VSN-012" for e in r3.erros)
    assert any(a.codigo == "VSN-031" for a in r3.alertas)


@pytest.mark.asyncio
async def test_live_rfb_engine_with_mock_transport() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/v1/regime-geral/observabilidade")
        return httpx.Response(
            200,
            json={
                "objetos": [
                    {
                        "nObj": 1,
                        "estadoItem": "CALCULADO",
                        "tribCalc": {
                            "vCBS": 880.50,
                            "vIBSUF": 5.00,
                            "vIBSMun": 5.00,
                            "vIS": 0.0,
                        },
                        "erros": [],
                    }
                ]
            },
        )

    settings = Settings(RFB_MODE="live", RFB_GATEWAY_URL="http://mock-gateway.local")
    engine = RFBEngine(settings)
    item = BatchItemInput(documento="NF-LIVE-1", ncm="84571000", base_calculo=10000.0)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        res = await engine.audit_item(
            item=item,
            ano_referencia=2027,
            resolved_mode="live",
            http_client=client,
            strict_live=True,
        )

    assert res.engine_mode == "live"
    assert res.estado_item == "CALCULADO"
    assert res.tributos.valor_cbs == 880.50


@pytest.mark.asyncio
async def test_html_report_escapes_user_input(sandbox_settings: Settings) -> None:
    service = BatchAuditorService(settings=sandbox_settings)
    item = BatchItemInput(
        documento="NF-<script>alert(1)</script>",
        descricao="Produto <img src=x onerror=alert(1)>",
        ncm="84571000",
        base_calculo=1000.0,
    )
    job = await service.audit_items([item], nome_lote="<b>Teste XSS</b>", arquivo_origem="xss.csv")
    html_out = generate_html_report(job)
    assert "<script>alert(1)</script>" not in html_out
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_out


def test_api_sample_not_found_and_cli_samples(api_client: TestClient) -> None:
    not_found = api_client.post("/api/audit/sample/inexistente.csv")
    assert not_found.status_code == 404

    runner = CliRunner()
    res = runner.invoke(cli_app, ["samples"])
    assert res.exit_code == 0
    assert "lote_operacoes_2027.csv" in res.output
