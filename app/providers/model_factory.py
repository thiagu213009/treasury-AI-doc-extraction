"""
model_factory — the single switch point.

This is the one place that knows the concrete providers exist. Everything else in
the app depends only on the LLMProvider interface. Change MODEL_PROVIDER in config
(one env var) and the entire service swaps backend — no other file changes.

    MODEL_PROVIDER=ollama   -> local, free, offline (default)
    MODEL_PROVIDER=openai   -> OpenAI cloud
    MODEL_PROVIDER=azure    -> Azure OpenAI / Foundry
"""
from functools import lru_cache

from app.core.config import settings
from app.providers.base import LLMProvider


@lru_cache(maxsize=1)
def get_provider() -> LLMProvider:
    """Build the configured provider once and reuse it (cached)."""
    provider = settings.MODEL_PROVIDER.lower()

    if provider == "ollama":
        from app.providers.openai_compatible import OllamaProvider
        return OllamaProvider()
    if provider == "openai":
        from app.providers.openai_compatible import OpenAIProvider
        return OpenAIProvider()
    if provider == "azure":
        from app.providers.azure_provider import AzureProvider
        return AzureProvider()

    raise ValueError(
        f"Unknown MODEL_PROVIDER '{settings.MODEL_PROVIDER}'. "
        f"Use one of: ollama, openai, azure."
    )
