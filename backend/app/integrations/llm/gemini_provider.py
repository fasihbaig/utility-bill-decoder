import time

from google import genai
from google.genai import errors, types

from app.integrations.llm.base import LLMProvider, LLMRateLimitError

_MAX_RETRIES = 6
_RETRYABLE_CODES = {429, 503}
_DEFAULT_RETRY_DELAY_SECONDS = 30.0
# A 429's RetryInfo.retryDelay can be the free tier's per-minute throttle (seconds) OR its
# per-day quota (hours) - e.g. "Generate content requests per day limit exceeded", retryDelay
# "68525s". Only the former is worth sleeping through; past this cap, fail fast instead of
# blocking the request for up to ~19 hours.
_MAX_WORTHWHILE_RETRY_DELAY_SECONDS = 90.0


def _retry_delay_seconds(exc: errors.APIError, attempt: int) -> float | None:
    """Reads the server-supplied RetryInfo.retryDelay (e.g. "45s") off a 429. Returns None if
    the delay is too long to be worth retrying for (see _MAX_WORTHWHILE_RETRY_DELAY_SECONDS)."""
    details = (exc.details or {}).get("error", {}).get("details", [])
    for detail in details:
        if detail.get("@type") == "type.googleapis.com/google.rpc.RetryInfo":
            delay = detail.get("retryDelay", "")
            if delay.endswith("s"):
                try:
                    delay_seconds = float(delay[:-1])
                except ValueError:
                    return _DEFAULT_RETRY_DELAY_SECONDS * (attempt + 1)
                return delay_seconds if delay_seconds <= _MAX_WORTHWHILE_RETRY_DELAY_SECONDS else None
    # No RetryInfo at all (e.g. a 503) - safe to assume it's transient, back off and retry.
    return _DEFAULT_RETRY_DELAY_SECONDS * (attempt + 1)


def _is_daily_quota_error(exc: errors.APIError) -> bool:
    details = (exc.details or {}).get("error", {}).get("details", [])
    return any(
        "PerDay" in v.get("quotaId", "")
        for d in details
        if d.get("@type") == "type.googleapis.com/google.rpc.QuotaFailure"
        for v in d.get("violations", [])
    )


def _call_with_retry(fn):
    last_exc: errors.APIError | None = None
    for attempt in range(_MAX_RETRIES):
        try:
            return fn()
        except errors.APIError as exc:
            if exc.code not in _RETRYABLE_CODES:
                raise
            last_exc = exc
            delay = _retry_delay_seconds(exc, attempt)
            if delay is None:
                break  # retry window is too long (e.g. a daily quota) to be worth waiting for
            if attempt == _MAX_RETRIES - 1:
                break
            time.sleep(delay)

    if _is_daily_quota_error(last_exc):
        raise LLMRateLimitError(
            "Gemini's free-tier DAILY request quota for this model has been used up. This does not "
            "reset for hours (not minutes) - switch GEMINI_MODEL, use a different API key, or wait "
            "for the daily quota to reset."
        ) from last_exc
    raise LLMRateLimitError(
        f"Gemini is rate-limited or overloaded (HTTP {last_exc.code}) and did not recover after "
        f"{_MAX_RETRIES} retries. This is usually the free tier's per-minute quota - wait a "
        "minute and try again."
    ) from last_exc


class GeminiProvider(LLMProvider):
    def __init__(self, api_key: str, model: str):
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set")
        self._client = genai.Client(api_key=api_key)
        self._model = model

    def complete_with_image(self, system_prompt: str, user_prompt: str, image_bytes: bytes, media_type: str) -> str:
        response = _call_with_retry(
            lambda: self._client.models.generate_content(
                model=self._model,
                contents=[
                    types.Part.from_bytes(data=image_bytes, mime_type=media_type),
                    user_prompt,
                ],
                config=types.GenerateContentConfig(system_instruction=system_prompt),
            )
        )
        return response.text or ""

    def complete_text(self, system_prompt: str, user_prompt: str) -> str:
        response = _call_with_retry(
            lambda: self._client.models.generate_content(
                model=self._model,
                contents=user_prompt,
                config=types.GenerateContentConfig(system_instruction=system_prompt),
            )
        )
        return response.text or ""
