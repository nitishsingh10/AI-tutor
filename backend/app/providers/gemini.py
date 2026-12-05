"""Google Gemini API provider implementation via REST API."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel

from app.config import redact_secrets
from app.providers.base import (
    AIProvider,
    ProviderAuthError,
    ProviderError,
    ProviderResponseError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from app.providers.http_utils import (
    map_http_status_error,
    run_with_retries,
    validate_structured_output,
)

T = TypeVar("T", bound=BaseModel)


def _extract_candidate_text(parts: list[dict[str, Any]]) -> str:
    """Join visible non-thought text parts returned by Gemini candidates."""
    return "".join(
        str(part["text"])
        for part in parts
        if isinstance(part, dict)
        and isinstance(part.get("text"), str)
        and part["text"]
        and not part.get("thought")
    )


class GeminiProvider(AIProvider):
    """Async Gemini generateContent & SSE streaming provider using server-side API key."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gemini-3.5-flash",
        timeout_seconds: float = 25.0,
        max_retries: int = 2,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._api_key = api_key.strip()
        self._model = model
        self._timeout_seconds = timeout_seconds
        self._max_retries = max_retries
        self._external_client = client

    @property
    def provider_name(self) -> str:
        return "gemini"

    @property
    def model_name(self) -> str:
        return self._model

    def is_configured(self) -> bool:
        return bool(self._api_key)

    async def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_model: type[T],
        temperature: float = 0.2,
    ) -> T:
        if not self.is_configured():
            raise ProviderAuthError(
                "Gemini API key is not configured on the backend.",
                retryable=False,
            )

        schema = response_model.model_json_schema()
        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self._model}:generateContent"
        )
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }
        payload = {
            "systemInstruction": {
                "parts": [
                    {
                        "text": (
                            f"{system_prompt}\n\n"
                            "Return strictly valid JSON matching this schema:\n"
                            f"{schema}"
                        )
                    }
                ]
            },
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }

        async def _call() -> T:
            try:
                if self._external_client is not None:
                    resp = await self._external_client.post(
                        endpoint,
                        json=payload,
                        headers=headers,
                        timeout=self._timeout_seconds,
                    )
                else:
                    async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
                        resp = await client.post(endpoint, json=payload, headers=headers)
            except httpx.TimeoutException as exc:
                raise ProviderTimeoutError("Gemini request timed out.", retryable=True) from exc
            except httpx.HTTPError as exc:
                safe_msg = redact_secrets(str(exc), [self._api_key])
                raise ProviderUnavailableError(
                    f"Gemini connection failed: {safe_msg}",
                    retryable=True,
                ) from exc

            if resp.status_code >= 400:
                raise map_http_status_error(resp.status_code, resp.text, [self._api_key])

            try:
                data = resp.json()
                parts = data["candidates"][0]["content"]["parts"]
                text = _extract_candidate_text(parts)
                if not text:
                    raise ValueError("Empty candidate parts")
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise ProviderResponseError(f"Unexpected Gemini payload: {exc}") from exc

            return validate_structured_output(text, response_model)

        return await run_with_retries(_call, max_retries=self._max_retries)

    async def stream_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> AsyncIterator[str]:
        if not self.is_configured():
            raise ProviderAuthError(
                "Gemini API key is not configured on the backend.",
                retryable=False,
            )

        endpoint = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self._model}:streamGenerateContent?alt=sse"
        )
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": temperature},
        }

        async def _consume(client: httpx.AsyncClient) -> AsyncIterator[str]:
            try:
                async with client.stream(
                    "POST",
                    endpoint,
                    json=payload,
                    headers=headers,
                    timeout=self._timeout_seconds,
                ) as resp:
                    if resp.status_code >= 400:
                        body = await resp.aread()
                        raise map_http_status_error(
                            resp.status_code,
                            body.decode("utf-8", errors="ignore"),
                            [self._api_key],
                        )
                    async for line in resp.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        raw = line[5:].strip()
                        try:
                            chunk = json.loads(raw)
                            parts = chunk["candidates"][0]["content"]["parts"]
                            text = _extract_candidate_text(parts)
                            if text:
                                yield text
                        except (ValueError, KeyError, IndexError, TypeError):
                            continue
            except httpx.TimeoutException as exc:
                raise ProviderTimeoutError("Gemini stream timed out.", retryable=True) from exc
            except httpx.HTTPError as exc:
                safe_msg = redact_secrets(str(exc), [self._api_key])
                raise ProviderUnavailableError(
                    f"Gemini stream failed: {safe_msg}", retryable=True
                ) from exc

        async def _consume_with_retry(client: httpx.AsyncClient) -> AsyncIterator[str]:
            attempt = 0
            while True:
                emitted = False
                try:
                    async for piece in _consume(client):
                        emitted = True
                        yield piece
                    return
                except ProviderError as exc:
                    if emitted or not exc.retryable or attempt >= self._max_retries:
                        raise
                    await asyncio.sleep(0.5 * (2**attempt))
                    attempt += 1

        if self._external_client is not None:
            async for piece in _consume_with_retry(self._external_client):
                yield piece
        else:
            async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
                async for piece in _consume_with_retry(client):
                    yield piece
