"""Factory to instantiate the configured runtime AI provider."""

from __future__ import annotations

from app.config import Settings
from app.providers.base import AIProvider
from app.providers.gemini import GeminiProvider
from app.providers.mistral import MistralProvider, OpenAICompatChatProvider
from app.providers.mock import MockTutorProvider


def create_provider(settings: Settings) -> AIProvider:
    """Create the configured runtime AI provider from server settings."""
    if settings.ai_provider == "mock":
        return MockTutorProvider()
    if settings.ai_provider == "mistral":
        return MistralProvider(
            api_key=settings.mistral_api_key,
            base_url=settings.mistral_base_url,
            model=settings.mistral_model,
            timeout_seconds=settings.ai_timeout_seconds,
            max_retries=settings.ai_max_retries,
        )
    if settings.ai_provider == "gemini":
        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
            timeout_seconds=settings.ai_timeout_seconds,
            max_retries=settings.ai_max_retries,
        )
    return OpenAICompatChatProvider(
        provider_id="openai_compat",
        api_key=settings.openai_compat_api_key,
        base_url=settings.openai_compat_base_url,
        model=settings.openai_compat_model,
        timeout_seconds=settings.ai_timeout_seconds,
        max_retries=settings.ai_max_retries,
        prefer_json_schema=False,
    )
