"""OpenAI-compatible & Mistral Chat Completions provider implementation."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel

from app.config import redact_secrets
from app.providers.base import (
    AIProvider,
    ProviderAuthError,
    ProviderResponseError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from app.providers.http_utils import (
    map_http_status_error,
    run_with_retries,
    validate_structured_output,
)

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class OpenAICompatChatProvider(AIProvider):
    """Shared async client for Mistral API and OpenAI-compatible open-weight endpoints."""

    def __init__(
        self,
        *,
        provider_id: str,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: float = 25.0,
        max_retries: int = 2,
        prefer_json_schema: bool = True,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._provider_id = provider_id
        self._api_key = api_key.strip()
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout_seconds = timeout_seconds
        self._max_retries = max_retries
        self._prefer_json_schema = prefer_json_schema
        self._external_client = client

    @property
    def provider_name(self) -> str:
        return self._provider_id

    @property
    def model_name(self) -> str:
        return self._model

    def is_configured(self) -> bool:
        if self._api_key:
            return True
        return "localhost" in self._base_url or "127.0.0.1" in self._base_url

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
                f"{self._provider_id} API key is not configured on the backend.",
                retryable=False,
            )

        schema = response_model.model_json_schema()
        schema_prompt = (
            f"{system_prompt}\n\n"
            "Respond strictly with a single valid JSON object matching this JSON Schema:\n"
            f"{schema}"
        )

        async def _call(use_json_schema: bool) -> T:
            response_format: dict[str, Any]
            if use_json_schema:
                response_format = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": response_model.__name__,
                        "schema": schema,
                    },
                }
            else:
                response_format = {"type": "json_object"}

            payload = {
                "model": self._model,
                "messages": [
                    {"role": "system", "content": schema_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
                "response_format": response_format,
            }
            headers = {"Content-Type": "application/json"}
            if self._api_key:
                headers["Authorization"] = f"Bearer {self._api_key}"

            endpoint = f"{self._base_url}/chat/completions"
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
                raise ProviderTimeoutError(
                    f"{self._provider_id} request timed out.",
                    retryable=True,
                ) from exc
            except httpx.HTTPError as exc:
                safe_msg = redact_secrets(str(exc), [self._api_key])
                raise ProviderUnavailableError(
                    f"{self._provider_id} connection failed: {safe_msg}",
                    retryable=True,
                ) from exc

            if resp.status_code >= 400:
                if resp.status_code == 400 and use_json_schema:
                    return await _call(False)
                raise map_http_status_error(resp.status_code, resp.text, [self._api_key])

            try:
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise ProviderResponseError(
                    f"Unexpected chat completions envelope from {self._provider_id}: {exc}"
                ) from exc

            if not isinstance(content, str):
                raise ProviderResponseError("Expected string message content from provider.")
            return validate_structured_output(content, response_model)

        return await run_with_retries(
            lambda: _call(self._prefer_json_schema),
            max_retries=self._max_retries,
        )

    async def stream_text(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.3,
    ) -> AsyncIterator[str]:
        if not self.is_configured():
            raise ProviderAuthError(
                f"{self._provider_id} API key is not configured on the backend.",
                retryable=False,
            )

        payload = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "stream": True,
        }
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        endpoint = f"{self._base_url}/chat/completions"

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
                        if raw == "[DONE]":
                            break
                        try:
                            chunk = json.loads(raw)
                            delta = chunk["choices"][0].get("delta", {}).get("content")
                            if isinstance(delta, str) and delta:
                                yield delta
                        except (ValueError, KeyError, IndexError, TypeError):
                            continue
            except httpx.TimeoutException as exc:
                raise ProviderTimeoutError(
                    f"{self._provider_id} stream timed out.", retryable=True
                ) from exc
            except httpx.HTTPError as exc:
                safe_msg = redact_secrets(str(exc), [self._api_key])
                raise ProviderUnavailableError(
                    f"{self._provider_id} stream failed: {safe_msg}", retryable=True
                ) from exc

        if self._external_client is not None:
            async for piece in _consume(self._external_client):
                yield piece
        else:
            async with httpx.AsyncClient(timeout=self._timeout_seconds) as client:
                async for piece in _consume(client):
                    yield piece


class MistralProvider(OpenAICompatChatProvider):
    """Mistral API / Mistral-compatible open-weight provider."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://api.mistral.ai/v1",
        model: str = "mistral-small-latest",
        timeout_seconds: float = 25.0,
        max_retries: int = 2,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        super().__init__(
            provider_id="mistral",
            api_key=api_key,
            base_url=base_url,
            model=model,
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
            prefer_json_schema=True,
            client=client,
        )
