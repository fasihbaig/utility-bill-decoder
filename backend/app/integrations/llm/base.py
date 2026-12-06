from abc import ABC, abstractmethod


class LLMRateLimitError(Exception):
    """Raised by a provider when it is rate-limited or overloaded and retries were exhausted.
    Provider-agnostic so callers (routes, services) can catch it without importing a provider SDK."""


class LLMProvider(ABC):
    """Provider-agnostic interface. Nothing outside this package should import
    a provider SDK directly — always go through LLMProviderFactory."""

    @abstractmethod
    def complete_with_image(self, system_prompt: str, user_prompt: str, image_bytes: bytes, media_type: str) -> str:
        """Send an image + prompt, return the raw text response (expected to be JSON)."""

    @abstractmethod
    def complete_text(self, system_prompt: str, user_prompt: str) -> str:
        """Send a text-only prompt, return the raw text response."""
