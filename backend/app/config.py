"""Application configuration with strict server-side secret isolation."""

from __future__ import annotations

import logging
import re
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_SECRET_PATTERNS = [
    re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]{8,}", re.IGNORECASE),
    re.compile(r"(key|token|secret|password)=([^&\s]+)", re.IGNORECASE),
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"AQ\.[0-9A-Za-z._\-]{20,}"),
    re.compile(r"mstrl_[0-9A-Za-z\-_]{10,}"),
]


def redact_secrets(text: str, extra_secrets: list[str] | None = None) -> str:
    """Mask known secret patterns and configured API keys from log strings."""
    masked = text
    for secret in extra_secrets or []:
        if secret and len(secret) >= 4:
            masked = masked.replace(secret, "[REDACTED]")
    for pattern in _SECRET_PATTERNS:
        if pattern.groups >= 2 or pattern.groups == 1:
            masked = pattern.sub(r"\1[REDACTED]", masked)
        else:
            masked = pattern.sub("[REDACTED]", masked)
    return masked


class SecretRedactingFilter(logging.Filter):
    """Logging filter that redacts configured secrets before log emission."""

    def __init__(self, secrets: list[str]) -> None:
        super().__init__()
        self._secrets = [s for s in secrets if s]

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = redact_secrets(record.msg, self._secrets)
        if record.args:
            if isinstance(record.args, tuple):
                record.args = tuple(
                    redact_secrets(a, self._secrets) if isinstance(a, str) else a
                    for a in record.args
                )
            elif isinstance(record.args, dict):
                record.args = {
                    k: redact_secrets(v, self._secrets) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
        return True


class Settings(BaseSettings):
    """Server-side application settings loaded from environment / .env."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: Literal["development", "test", "production"] = "development"
    enable_swagger_docs: bool = True

    ai_provider: Literal["mistral", "gemini", "openai_compat", "mock"] = "gemini"

    mistral_api_key: str = Field(default="", repr=False)
    mistral_base_url: str = "https://api.mistral.ai/v1"
    mistral_model: str = "mistral-small-latest"

    gemini_api_key: str = Field(default="", repr=False)
    gemini_model: str = "gemini-3.5-flash"

    openai_compat_api_key: str = Field(default="", repr=False)
    openai_compat_base_url: str = "http://localhost:11434/v1"
    openai_compat_model: str = "mistral:7b"

    ai_timeout_seconds: float = 25.0
    ai_max_retries: int = 2
    enable_critique_escalation: bool = True

    active_module_id: str = "binary_search"
    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Persistence
    database_url: str = "sqlite:///./ai_tutor.db"
    auto_seed_on_startup: bool = True

    # Authentication & Ownership
    auth_secret_key: str = Field(
        default="dev-only-change-in-production-ai-tutor-secret",
        repr=False,
    )
    auth_token_ttl_hours: int = 168

    # Code Execution Isolation
    # "disabled": safe default when container isolation is not active; returns evaluation_unavailable / 503.
    # "docker": executes code inside ephemeral --network=none --read-only Docker containers.
    # "local_restricted": AST/regex + resource-limited subprocess (trusted dev/test ONLY, not for untrusted public traffic).
    code_execution_mode: Literal["disabled", "docker", "local_restricted"] = "disabled"
    docker_sandbox_image: str = "ai-tutor-sandbox:latest"
    code_execution_timeout_seconds: float = 4.0

    # Rate limiting (requests per minute per user/IP)
    rate_limit_enabled: bool = True
    rate_limit_ai_rpm: int = 30
    rate_limit_code_rpm: int = 20
    rate_limit_default_rpm: int = 120

    def configured_secrets(self) -> list[str]:
        """Return non-empty secret values for log redaction."""
        return [
            s
            for s in (
                self.mistral_api_key,
                self.gemini_api_key,
                self.openai_compat_api_key,
                self.auth_secret_key,
            )
            if s
        ]

    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    def public_provider_info(self) -> dict[str, object]:
        """Return safe, non-secret provider metadata for health/status responses."""
        model_map = {
            "mistral": self.mistral_model,
            "gemini": self.gemini_model,
            "openai_compat": self.openai_compat_model,
            "mock": "mock-tutor-v1",
        }
        has_key_map = {
            "mistral": bool(self.mistral_api_key.strip())
            or "localhost" in self.mistral_base_url
            or "127.0.0.1" in self.mistral_base_url,
            "gemini": bool(self.gemini_api_key.strip()),
            "openai_compat": True,
            "mock": True,
        }
        return {
            "provider": self.ai_provider,
            "model": model_map[self.ai_provider],
            "configured": has_key_map[self.ai_provider],
            "active_module_id": self.active_module_id,
        }


def configure_logging(settings: Settings) -> None:
    """Configure root logger with secret redaction."""
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )
    redactor = SecretRedactingFilter(settings.configured_secrets())
    for handler in root.handlers:
        handler.addFilter(redactor)
