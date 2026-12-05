"""Provider-independent AI abstraction and explicit error hierarchy."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class ProviderError(Exception):
    """Base error for AI provider failures."""

    def __init__(self, message: str, *, retryable: bool = False, status_code: int | None = None) -> None:
        super().__init__(message)
        self.retryable = retryable
        self.status_code = status_code


class ProviderAuthError(ProviderError):
    """Invalid or missing credentials."""


class ProviderQuotaError(ProviderError):
    """Quota exhausted or payment/billing required (e.g. HTTP 402)."""


class ProviderRateLimitError(ProviderError):
    """Transient HTTP 429 rate-limit error."""


class ProviderTimeoutError(ProviderError):
    """Network or generation timeout."""


class ProviderResponseError(ProviderError):
    """Malformed JSON or schema validation failure from provider output."""


class ProviderUnavailableError(ProviderError):
    """Upstream provider outage or HTTP 5xx."""


class ProviderHealth(BaseModel):
    provider: str
    model: str
    configured: bool
    status: str  # ready | unconfigured | degraded


class AIProvider(ABC):
    """Abstract interface decoupling tutoring intelligence from model vendors."""

    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Identifier for the active provider implementation."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Configured model identifier."""

    @abstractmethod
    def is_configured(self) -> bool:
        """Whether required credentials/endpoint are configured."""

    @abstractmethod
    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        temperature: float = 0.2,
    ) -> T:
        """Generate and strictly validate a typed JSON response."""

    async def stream_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> AsyncIterator[str]:
        """Yield incremental text deltas from the model provider.

        Subclasses supporting native HTTP streaming override this method.
        """
        raise ProviderUnavailableError(
            f"Streaming not natively implemented for {self.provider_name}.",
            retryable=False,
        )
        yield ""  # pragma: no cover

    def health(self) -> ProviderHealth:
        configured = self.is_configured()
        return ProviderHealth(
            provider=self.provider_name,
            model=self.model_name,
            configured=configured,
            status="ready" if configured else "unconfigured",
        )
