"""Configurações centrais do RFB RTC Batch Auditor."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações carregadas de variáveis de ambiente ou arquivo .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    rfb_mode: Literal["auto", "live", "sandbox"] = Field(default="auto", alias="RFB_MODE")
    rfb_gateway_url: str | None = Field(default=None, alias="RFB_GATEWAY_URL")
    rfb_gateway_api_key: str | None = Field(default=None, alias="RFB_GATEWAY_API_KEY")

    rfb_regime_regular_url: str = Field(
        default="http://localhost:8080/api/calculadora",
        alias="RFB_REGIME_REGULAR_URL",
    )
    rfb_simples_nacional_url: str = Field(
        default="http://localhost:8082/api",
        alias="RFB_SIMPLES_NACIONAL_URL",
    )
    rfb_danfse_url: str = Field(
        default="http://localhost:8081",
        alias="RFB_DANFSE_URL",
    )

    rfb_http_timeout_seconds: float = Field(default=2.0, alias="RFB_HTTP_TIMEOUT_SECONDS")
    rfb_max_concurrency: int = Field(default=12, alias="RFB_MAX_CONCURRENCY")

    auditor_host: str = Field(default="0.0.0.0", alias="AUDITOR_HOST")
    auditor_port: int = Field(default=8010, alias="AUDITOR_PORT")
    auditor_cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://localhost:8088",
        alias="AUDITOR_CORS_ORIGINS",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.auditor_cors_origins.split(",") if o.strip()]

    @property
    def samples_dir(self) -> Path:
        # Resolve samples/ relative to repository root (two levels above src/rfb_batch_auditor)
        pkg_root = Path(__file__).resolve().parents[2]
        candidate = pkg_root / "samples"
        if candidate.exists():
            return candidate
        cwd_candidate = Path.cwd() / "samples"
        return cwd_candidate


def get_settings() -> Settings:
    return Settings()
