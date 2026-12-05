"""Shared JSON extraction, retry, and HTTP error mapping helpers for AI providers."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from collections.abc import Awaitable, Callable
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.config import redact_secrets
from app.providers.base import (
    ProviderAuthError,
    ProviderError,
    ProviderQuotaError,
    ProviderRateLimitError,
    ProviderResponseError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


def extract_json_payload(raw_text: str) -> dict:
    """Parse JSON from raw model text, stripping optional markdown code fences."""
    cleaned = raw_text.strip()
    fence_match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```$", cleaned, re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        # Try locating the outermost JSON object if extra commentary slipped in
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            try:
                parsed = json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError as inner_exc:
                raise ProviderResponseError(
                    f"Model returned invalid JSON: {inner_exc}"
                ) from inner_exc
        else:
            raise ProviderResponseError(f"Model returned non-JSON output: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ProviderResponseError("Expected top-level JSON object from AI provider.")
    return parsed


def validate_structured_output(raw_text: str, response_model: type[T]) -> T:
    """Extract JSON and validate against the target Pydantic schema."""
    payload = extract_json_payload(raw_text)
    try:
        return response_model.model_validate(payload)
    except ValidationError as exc:
        raise ProviderResponseError(
            f"Provider output failed schema validation for {response_model.__name__}: {exc}"
        ) from exc


def map_http_status_error(status_code: int, body_preview: str, secrets: list[str]) -> ProviderError:
    """Translate provider HTTP errors into explicit, secret-redacted ProviderError types."""
    safe_preview = redact_secrets(body_preview[:300], secrets)
    if status_code in (401, 403):
        return ProviderAuthError(
            f"Provider authentication failed (HTTP {status_code}).",
            retryable=False,
            status_code=status_code,
        )
    if status_code == 402:
        return ProviderQuotaError(
            "Provider returned HTTP 402 (credits/quota limit reached on current tier).",
            retryable=False,
            status_code=status_code,
        )
    if status_code == 429:
        return ProviderRateLimitError(
            f"Provider rate limit exceeded (HTTP 429): {safe_preview}",
            retryable=True,
            status_code=status_code,
        )
    if status_code >= 500:
        return ProviderUnavailableError(
            f"Provider service error (HTTP {status_code}): {safe_preview}",
            retryable=True,
            status_code=status_code,
        )
    return ProviderResponseError(
        f"Provider rejected request (HTTP {status_code}): {safe_preview}",
        retryable=False,
        status_code=status_code,
    )


async def run_with_retries(
    operation: Callable[[], Awaitable[T]],
    *,
    max_retries: int,
    base_delay: float = 0.5,
) -> T:
    """Retry transient provider errors with bounded exponential backoff."""
    attempt = 0
    while True:
        try:
            return await operation()
        except ProviderError as exc:
            if not exc.retryable or attempt >= max_retries:
                raise
            delay = base_delay * (2**attempt)
            logger.warning(
                "Transient provider failure (%s), retrying in %.2fs (attempt %d/%d)",
                type(exc).__name__,
                delay,
                attempt + 1,
                max_retries,
            )
            await asyncio.sleep(delay)
            attempt += 1
        except TimeoutError as exc:
            err = ProviderTimeoutError(f"AI request timed out: {exc}", retryable=True)
            if attempt >= max_retries:
                raise err from exc
            delay = base_delay * (2**attempt)
            await asyncio.sleep(delay)
            attempt += 1
