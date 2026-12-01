"""API REST FastAPI do RFB RTC Batch Auditor."""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, Query, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from rfb_batch_auditor import __version__
from rfb_batch_auditor.auditor_service import BatchAuditorService
from rfb_batch_auditor.config import Settings, get_settings
from rfb_batch_auditor.models import AuditJobResult, AuditJobSummary, EngineMode, SampleFileInfo
from rfb_batch_auditor.reporters import (
    export_job_to_csv,
    export_job_to_json,
    generate_html_report,
    generate_pdf_report,
)


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    service = BatchAuditorService(settings=cfg)

    app = FastAPI(
        title="RFB RTC Batch Auditor API",
        version=__version__,
        description=(
            "Auditor Fiscal em Lote e Simulador de Impacto Financeiro da Reforma Tributária (2026–2033) "
            "integrado às Calculadoras RTC da Receita Federal (EC 132/2023, LC 214/2025 e NT 2026.005)."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-RFB-Engine-Mode", "Content-Disposition"],
    )

    app.state.auditor_service = service

    @app.get("/api/health")
    async def health() -> dict:
        resolved = await service.engine.resolve_mode()
        return {
            "status": "ok",
            "service": "rfb-rtc-batch-auditor",
            "version": __version__,
            "rfb_mode": cfg.rfb_mode,
            "engine_resolved": resolved,
            "gateway_configured": bool(cfg.rfb_gateway_url),
            "endpoints": {
                "gateway": cfg.rfb_gateway_url,
                "regime_regular": cfg.rfb_regime_regular_url,
                "simples_nacional": cfg.rfb_simples_nacional_url,
                "danfse": cfg.rfb_danfse_url,
            },
            "jobs_stored": service.store.count(),
        }

    @app.get("/api/samples", response_model=list[SampleFileInfo])
    async def list_samples() -> list[SampleFileInfo]:
        return service.list_samples()

    @app.post("/api/audit/sample/{name}", response_model=AuditJobResult)
    async def audit_sample(
        name: str,
        response: Response,
        ano: int = Query(default=2027, ge=2026, le=2033),
        regime_padrao: Literal["regime_geral", "simples_nacional"] = Query(default="regime_geral"),
        rfb_mode: EngineMode | None = Query(default=None),
    ) -> AuditJobResult:
        try:
            job = await service.audit_sample(
                sample_name=name,
                ano_referencia=ano,
                regime_padrao=regime_padrao,
                rfb_mode=rfb_mode,
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        response.headers["X-RFB-Engine-Mode"] = job.engine_mode
        return job

    @app.post("/api/audit/upload", response_model=AuditJobResult)
    async def audit_upload(
        response: Response,
        file: UploadFile = File(...),
        ano: int = Form(default=2027),
        regime_padrao: Literal["regime_geral", "simples_nacional"] = Form(default="regime_geral"),
        rfb_mode: EngineMode | None = Form(default=None),
    ) -> AuditJobResult:
        if not file.filename:
            raise HTTPException(status_code=400, detail="Nome do arquivo não informado.")
        if ano < 2026 or ano > 2033:
            raise HTTPException(status_code=422, detail="O ano de referência deve estar entre 2026 e 2033.")

        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Arquivo enviado está vazio.")

        try:
            job = await service.audit_bytes(
                content=content,
                filename=file.filename,
                ano_referencia=ano,
                regime_padrao=regime_padrao,
                rfb_mode=rfb_mode,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

        response.headers["X-RFB-Engine-Mode"] = job.engine_mode
        return job

    @app.get("/api/audit/jobs", response_model=list[AuditJobSummary])
    async def list_jobs() -> list[AuditJobSummary]:
        return service.store.list_summaries()

    @app.get("/api/audit/jobs/{job_id}", response_model=AuditJobResult)
    async def get_job(job_id: str, response: Response) -> AuditJobResult:
        job = service.store.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail=f"Job '{job_id}' não encontrado.")
        response.headers["X-RFB-Engine-Mode"] = job.engine_mode
        return job

    @app.get("/api/audit/jobs/{job_id}/report.html")
    async def get_job_html_report(job_id: str, download: bool = Query(default=False)) -> Response:
        job = service.store.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail=f"Job '{job_id}' não encontrado.")
        html_content = generate_html_report(job)
        headers = {"X-RFB-Engine-Mode": job.engine_mode}
        if download:
            headers["Content-Disposition"] = f'attachment; filename="relatorio-{job.job_id}.html"'
        return HTMLResponse(content=html_content, headers=headers)

    @app.get("/api/audit/jobs/{job_id}/report.pdf")
    async def get_job_pdf_report(job_id: str) -> Response:
        job = service.store.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail=f"Job '{job_id}' não encontrado.")
        pdf_bytes = generate_pdf_report(job)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="relatorio-{job.job_id}.pdf"',
                "X-RFB-Engine-Mode": job.engine_mode,
            },
        )

    @app.get("/api/audit/jobs/{job_id}/export.csv")
    async def get_job_csv_export(job_id: str) -> Response:
        job = service.store.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail=f"Job '{job_id}' não encontrado.")
        csv_bytes = export_job_to_csv(job)
        return Response(
            content=csv_bytes,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="auditoria-{job.job_id}.csv"',
                "X-RFB-Engine-Mode": job.engine_mode,
            },
        )

    @app.get("/api/audit/jobs/{job_id}/export.json")
    async def get_job_json_export(job_id: str) -> Response:
        job = service.store.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail=f"Job '{job_id}' não encontrado.")
        json_bytes = export_job_to_json(job)
        return Response(
            content=json_bytes,
            media_type="application/json; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="auditoria-{job.job_id}.json"',
                "X-RFB-Engine-Mode": job.engine_mode,
            },
        )

    return app


app = create_app()
