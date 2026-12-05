"""Helper factory for isolated v1 API TestClients backed by temporary SQLite databases."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.providers.base import AIProvider


def make_v1_app(
    tmp_path: Path,
    *,
    ai_provider: Literal["mistral", "gemini", "openai_compat", "mock"] = "mock",
    provider_override: AIProvider | None = None,
    code_execution_mode: Literal["disabled", "docker", "local_restricted"] = "local_restricted",
    rate_limit_enabled: bool = False,
    rate_limit_ai_rpm: int = 30,
    rate_limit_code_rpm: int = 20,
    db_name: str = "test_v1.db",
):
    db_file = tmp_path / db_name
    settings = Settings(
        app_env="test",
        ai_provider=ai_provider,
        database_url=f"sqlite:///{db_file}",
        code_execution_mode=code_execution_mode,
        rate_limit_enabled=rate_limit_enabled,
        rate_limit_ai_rpm=rate_limit_ai_rpm,
        rate_limit_code_rpm=rate_limit_code_rpm,
        auto_seed_on_startup=True,
    )
    return create_app(settings=settings, provider=provider_override)


def auth_guest(client: TestClient, display_name: str = "Test Learner") -> tuple[str, dict[str, str]]:
    res = client.post("/api/v1/auth/guest", json={"display_name": display_name})
    assert res.status_code == 201
    payload = res.json()["data"]
    return payload["user"]["user_id"], {"Authorization": f"Bearer {payload['access_token']}"}
