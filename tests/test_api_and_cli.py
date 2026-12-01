"""Testes de integração da API FastAPI e da CLI Typer (`rfb-auditor`)."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from rfb_batch_auditor.cli import app as cli_app


def test_api_health_and_samples(api_client: TestClient) -> None:
    health = api_client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["engine_resolved"] == "sandbox"

    samples = api_client.get("/api/samples")
    assert samples.status_code == 200
    names = {s["name"] for s in samples.json()}
    assert {
        "lote_operacoes_2027.csv",
        "lote_operacoes_2027.xlsx",
        "nfe_exemplo_55.xml",
        "nfse_exemplo_91.xml",
    }.issubset(names)


def test_api_audit_all_samples_and_reports(api_client: TestClient) -> None:
    resp = api_client.post("/api/audit/sample/lote_operacoes_2027.csv?ano=2027")
    assert resp.status_code == 200
    assert resp.headers.get("X-RFB-Engine-Mode") == "sandbox"
    data = resp.json()
    job_id = data["job_id"]
    assert data["kpis"]["total_itens"] == 12
    assert data["kpis"]["itens_inconsistentes"] == 2

    # Lista e consulta job salvo
    jobs_list = api_client.get("/api/audit/jobs")
    assert jobs_list.status_code == 200
    assert any(j["job_id"] == job_id for j in jobs_list.json())

    job_get = api_client.get(f"/api/audit/jobs/{job_id}")
    assert job_get.status_code == 200
    assert job_get.json()["job_id"] == job_id

    # Downloads HTML, PDF, CSV e JSON
    html_resp = api_client.get(f"/api/audit/jobs/{job_id}/report.html")
    assert html_resp.status_code == 200
    assert "text/html" in html_resp.headers["content-type"]
    assert "REG-011" in html_resp.text

    pdf_resp = api_client.get(f"/api/audit/jobs/{job_id}/report.pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.content.startswith(b"%PDF-")

    csv_resp = api_client.get(f"/api/audit/jobs/{job_id}/export.csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "NF-2027-0001" in csv_resp.text

    json_resp = api_client.get(f"/api/audit/jobs/{job_id}/export.json")
    assert json_resp.status_code == 200
    assert json_resp.json()["job_id"] == job_id

    # Demais amostras também auditam 100%
    for sample_name in ("lote_operacoes_2027.xlsx", "nfe_exemplo_55.xml", "nfse_exemplo_91.xml"):
        s_resp = api_client.post(f"/api/audit/sample/{sample_name}")
        assert s_resp.status_code == 200
        assert s_resp.json()["kpis"]["total_itens"] >= 1


def test_api_upload_zip_and_error_handling(api_client: TestClient, samples_dir: Path) -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("nfe.xml", (samples_dir / "nfe_exemplo_55.xml").read_bytes())
        zf.writestr("nfse.xml", (samples_dir / "nfse_exemplo_91.xml").read_bytes())

    resp = api_client.post(
        "/api/audit/upload",
        files={"file": ("pacote_fiscal.zip", buf.getvalue(), "application/zip")},
        data={"ano": "2029", "regime_padrao": "regime_geral"},
    )
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["ano_referencia"] == 2029
    assert payload["kpis"]["total_itens"] == 5

    # Formato não suportado retorna 422
    bad = api_client.post(
        "/api/audit/upload",
        files={"file": ("nota.exe", b"binary", "application/octet-stream")},
    )
    assert bad.status_code == 422

    # Job inexistente retorna 404
    missing = api_client.get("/api/audit/jobs/job-inexistente")
    assert missing.status_code == 404


def test_cli_run_generates_reports(samples_dir: Path, tmp_path: Path) -> None:
    runner = CliRunner()
    result = runner.invoke(
        cli_app,
        [
            "run",
            str(samples_dir / "lote_operacoes_2027.csv"),
            "--ano",
            "2027",
            "--mode",
            "sandbox",
            "--out-dir",
            str(tmp_path),
            "--format",
            "all",
        ],
    )
    assert result.exit_code == 0, result.output
    assert "Auditoria concluida" in result.output

    html_files = list(tmp_path.glob("*.html"))
    pdf_files = list(tmp_path.glob("*.pdf"))
    csv_files = list(tmp_path.glob("*.csv"))
    json_files = list(tmp_path.glob("*.json"))

    assert len(html_files) == 1
    assert len(pdf_files) == 1
    assert len(csv_files) == 1
    assert len(json_files) == 1
    assert pdf_files[0].read_bytes().startswith(b"%PDF-")
