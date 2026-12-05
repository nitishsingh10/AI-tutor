"""Tests for AI provider robustness, error mapping, retries, fallback, and secret redaction."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings, redact_secrets
from app.engines.tutor import LLMTutorPayload
from app.main import create_app
from app.providers.base import (
    ProviderAuthError,
    ProviderQuotaError,
    ProviderResponseError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)
from app.providers.gemini import GeminiProvider
from app.providers.http_utils import validate_structured_output
from app.providers.mistral import MistralProvider
from tests.conftest import ScriptedMockProvider


def test_structured_output_handles_fences_and_rejects_malformed():
    fenced = '```json\n{"message": "Hello", "contains_clue": false}\n```'
    parsed = validate_structured_output(fenced, LLMTutorPayload)
    assert parsed.message == "Hello"

    with pytest.raises(ProviderResponseError):
        validate_structured_output("not json at all", LLMTutorPayload)

    with pytest.raises(ProviderResponseError):
        validate_structured_output('{"contains_clue": false}', LLMTutorPayload)


def test_mistral_provider_retries_on_429_and_recovers():
    attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        if attempts["count"] == 1:
            return httpx.Response(429, text="rate limit")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": json.dumps({"message": "Recovered", "contains_clue": False})}}
                ]
            },
        )

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            provider = MistralProvider(
                api_key="secret-mistral-key-12345",
                max_retries=2,
                client=client,
            )
            out = await provider.generate_structured(
                system_prompt="sys",
                user_prompt="usr",
                response_model=LLMTutorPayload,
            )
            assert out.message == "Recovered"
            assert attempts["count"] == 2

    import asyncio
    asyncio.run(_run())


@pytest.mark.parametrize(
    ("status_code", "expected_exc"),
    [
        (401, ProviderAuthError),
        (402, ProviderQuotaError),
        (503, ProviderUnavailableError),
    ],
)
def test_mistral_provider_maps_http_errors(status_code, expected_exc):
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, text="error body")

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            provider = MistralProvider(
                api_key="super-secret-token-9999",
                max_retries=0,
                client=client,
            )
            with pytest.raises(expected_exc):
                await provider.generate_structured(
                    system_prompt="sys",
                    user_prompt="usr",
                    response_model=LLMTutorPayload,
                )

    import asyncio
    asyncio.run(_run())


def test_provider_outage_triggers_transparent_fallback_and_secrets_never_leak():
    settings = Settings(mistral_api_key="mistral-live-secret-abcdef")
    client = TestClient(
        create_app(
            settings=settings,
            provider=ScriptedMockProvider(error_to_raise=ProviderTimeoutError("timeout", retryable=True)),
        )
    )

    health = client.get("/api/health").json()
    assert "mistral-live-secret-abcdef" not in json.dumps(health)

    sid = client.post("/api/sessions").json()["session_id"]
    resp = client.post(f"/api/sessions/{sid}/interact", json={"message": "It checks 3, 8, 12, 17, 23, 31 one by one."}).json()
    assert resp["is_fallback"] is True
    assert resp["provider_status"] == "fallback_active"
    assert resp["fallback_notice"] is not None
    assert "mistral-live-secret-abcdef" not in json.dumps(resp)


def test_secret_redaction_helper():
    raw = (
        "Authorization: Bearer my-secret-token-xyz "
        "key=AIzaSySecretKey1234567890 "
        "x-goog-api-key=AQ.Ab8RN6DummySecretKeyExample123456789"
    )
    redacted = redact_secrets(raw, ["my-secret-token-xyz"])
    assert "my-secret-token-xyz" not in redacted
    assert "AIzaSySecretKey1234567890" not in redacted
    assert "AQ.Ab8RN6DummySecretKeyExample123456789" not in redacted
    assert "[REDACTED]" in redacted


def test_gemini_provider_structured_and_stream_skip_thought_parts_and_redact_keys():
    import asyncio

    stream_attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith(":streamGenerateContent"):
            stream_attempts["count"] += 1
            if stream_attempts["count"] == 1:
                return httpx.Response(503, text="high demand")
            sse_body = (
                'data: {"candidates":[{"content":{"parts":[{"text":"Internal thinking","thought":true}]}}]}\n\n'
                'data: {"candidates":[{"content":{"parts":[{"text":"Binary search "}]}}]}\n\n'
                'data: {"candidates":[{"content":{"parts":[{"text":"halves the sorted range."}]}}]}\n\n'
            )
            return httpx.Response(200, text=sse_body, headers={"Content-Type": "text/event-stream"})
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": "Thinking step...", "thought": True},
                                {
                                    "text": json.dumps(
                                        {"message": "Check the midpoint first.", "contains_clue": True}
                                    )
                                },
                            ]
                        }
                    }
                ]
            },
        )

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            provider = GeminiProvider(
                api_key="AQ.Ab8RN6DummySecretKeyExample123456789",
                model="gemini-3.5-flash",
                max_retries=1,
                client=client,
            )
            structured = await provider.generate_structured(
                system_prompt="sys",
                user_prompt="usr",
                response_model=LLMTutorPayload,
            )
            assert structured.message == "Check the midpoint first."

            chunks = [
                piece
                async for piece in provider.stream_text(system_prompt="sys", user_prompt="usr")
            ]
            assert "".join(chunks) == "Binary search halves the sorted range."
            assert stream_attempts["count"] == 2

    asyncio.run(_run())
