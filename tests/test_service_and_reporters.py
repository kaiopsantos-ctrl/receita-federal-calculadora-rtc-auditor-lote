"""Testes do serviço de auditoria concorrente e dos geradores de relatórios HTML/PDF/CSV/JSON."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from rfb_batch_auditor.auditor_service import BatchAuditorService
from rfb_batch_auditor.config import Settings
from rfb_batch_auditor.reporters import (
    export_job_to_csv,
    export_job_to_json,
    generate_html_report,
    generate_pdf_report,
)


@pytest.mark.asyncio
async def test_auditor_service_batch_kpis_top_ncm_and_errors(
    sandbox_settings: Settings,
    samples_dir: Path,
) -> None:
    service = BatchAuditorService(settings=sandbox_settings)
    job = await service.audit_path(samples_dir / "lote_operacoes_2027.csv", ano_referencia=2027)

    assert job.engine_mode == "sandbox"
    assert job.kpis.total_itens == 12
    assert job.kpis.itens_calculados == 10
    assert job.kpis.itens_inconsistentes == 2
    assert job.kpis.taxa_conformidade_pct == pytest.approx(83.33, abs=0.05)

    error_codes = {e.codigo for e in job.erros_agregados}
    assert "REG-011" in error_codes
    assert "VSN-001" in error_codes
    assert "VSN-024" in error_codes

    assert len(job.curva_transicao) == 8
    assert len(job.top_impactados) >= 5
    # Ordenado por impacto absoluto decrescente
    abs_deltas = [abs(g.delta_2033) for g in job.top_impactados]
    assert abs_deltas == sorted(abs_deltas, reverse=True)


@pytest.mark.asyncio
async def test_html_pdf_csv_json_reporters(
    sandbox_settings: Settings,
    samples_dir: Path,
) -> None:
    service = BatchAuditorService(settings=sandbox_settings)
    job = await service.audit_path(samples_dir / "lote_operacoes_2027.csv", ano_referencia=2027)

    # HTML Executive Report
    html_out = generate_html_report(job)
    assert "<!DOCTYPE html>" in html_out
    assert "chart.js" in html_out.lower()
    assert "REG-011" in html_out
    assert "VSN-001" in html_out
    assert "tableSearch" in html_out
    assert "2033" in html_out

    # PDF Executive Report (%PDF-)
    pdf_bytes = generate_pdf_report(job)
    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 2500

    # CSV Export (UTF-8 BOM + header + 12 linhas)
    csv_bytes = export_job_to_csv(job)
    assert csv_bytes.startswith(b"\xef\xbb\xbf")
    csv_lines = csv_bytes.decode("utf-8-sig").strip().splitlines()
    assert len(csv_lines) == 13  # header + 12 itens
    assert "REG-011" in csv_bytes.decode("utf-8-sig")

    # JSON Export
    json_bytes = export_job_to_json(job)
    parsed = json.loads(json_bytes.decode("utf-8"))
    assert parsed["job_id"] == job.job_id
    assert len(parsed["itens"]) == 12
