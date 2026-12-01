"""Fixtures compartilhadas da suíte de testes do RFB RTC Batch Auditor."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from rfb_batch_auditor.api import create_app
from rfb_batch_auditor.config import Settings


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def samples_dir(repo_root: Path) -> Path:
    return repo_root / "samples"


@pytest.fixture()
def sandbox_settings() -> Settings:
    return Settings(RFB_MODE="sandbox")


@pytest.fixture()
def api_client(sandbox_settings: Settings) -> TestClient:
    app = create_app(settings=sandbox_settings)
    return TestClient(app)
