from functools import lru_cache

from app.config.settings import get_settings
from app.integrations.llm.base import LLMProvider


@lru_cache
def get_llm_provider(provider_name: str | None = None) -> LLMProvider:
    """The single switch point between providers. provider_name overrides
    settings.llm_provider, used when benchmarking both providers side by side."""
    settings = get_settings()
    name = (provider_name or settings.llm_provider).lower()

    if name == "anthropic":
        from app.integrations.llm.anthropic_provider import AnthropicProvider

        return AnthropicProvider(api_key=settings.anthropic_api_key, model=settings.anthropic_model)
    if name == "gemini":
        from app.integrations.llm.gemini_provider import GeminiProvider

        return GeminiProvider(api_key=settings.gemini_api_key, model=settings.gemini_model)

    raise ValueError(f"Unknown LLM_PROVIDER: {name!r} (expected 'anthropic' or 'gemini')")
