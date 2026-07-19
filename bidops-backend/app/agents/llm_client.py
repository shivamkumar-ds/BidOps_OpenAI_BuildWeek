"""
LLM client abstraction for the Capability Builder Agent.

One interface, selected by LLM_PROVIDER in Settings. The caller
(capability_builder.py, tender_analyzer.py, decision_engine.py) never
needs to know or care which one it's using.

- OpenAIClient: calls the real OpenAI API (GPT-5.6) via the `openai` SDK.
  The only real, production LLM provider in this codebase.
- MockLLMClient: sandbox-only stand-in, for local testing without
  credentials -- never used unless LLM_PROVIDER=mock.

OpenAIClient translates every `openai` SDK exception it can encounter
into the shared, provider-agnostic types in llm_exceptions.py before it
leaves this module -- callers may catch those types without ever
importing `openai` directly.
"""

import asyncio
import logging
from functools import lru_cache
from typing import Protocol

from app.agents.llm_exceptions import (
    LLMAuthenticationError,
    LLMConnectionError,
    LLMProviderResponseError,
    LLMRateLimitError,
    LLMTimeoutError,
)
from app.core.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)


@lru_cache
def _get_openai_http_client():
    """
    Shared, process-lifetime AsyncOpenAI client.

    AsyncOpenAI wraps httpx.AsyncClient, whose own docstring states it
    "can be shared between tasks" -- it's a pooled resource meant to be
    instantiated once and reused, the same way `get_settings()` below it
    and `engine` in app/core/database.py are already cached/module-level
    singletons in this codebase. Constructing a new client per
    OpenAIClient() instantiation would mean a fresh, never-closed HTTP
    client -- and its own connection pool -- on every single capability
    build, tender analysis chunk, and requirement match, since
    decision_engine.py calls get_llm_client() once per requirement.
    Caching this at module level, via the same `@lru_cache` idiom
    `get_settings()` already uses, means exactly one real HTTP client
    exists per process regardless of how many times OpenAIClient() is
    instantiated.

    No base_url override in normal use -- this client talks to OpenAI
    directly. settings.openai_base_url exists only as an escape hatch
    (e.g. pointing at a local proxy in tests) and is None by default.
    """
    from openai import AsyncOpenAI

    kwargs = {
        "api_key": settings.openai_api_key,
        "timeout": settings.openai_timeout_seconds,
    }
    if settings.openai_base_url:
        kwargs["base_url"] = settings.openai_base_url
    return AsyncOpenAI(**kwargs)


class LLMClient(Protocol):
    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        """Returns the raw text completion for a given system/user prompt pair."""
        ...


class OpenAIClient:
    """
    Real implementation. Calls the real OpenAI API's chat completions
    endpoint via the `openai` SDK, using GPT-5.6.

    Robustness: a request timeout is set on the underlying SDK client.
    Transient failures -- timeouts, connection errors, and rate limits --
    are retried a bounded number of times with exponential backoff.
    Authentication failures are never retried (a bad key doesn't become
    a good one on attempt two), and malformed-response handling is
    deliberately NOT this module's job -- that's
    json_utils.parse_json_response / schema validation, downstream of
    here.
    """

    def __init__(self) -> None:
        self._client = _get_openai_http_client()

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        import openai

        max_attempts = settings.openai_max_retries + 1
        last_exception: Exception | None = None

        for attempt in range(1, max_attempts + 1):
            try:
                # No `temperature` override -- GPT-5-series models (5.6
                # included) reject any non-default temperature outright
                # ("Unsupported value: 'temperature' does not support N
                # with this model. Only the default (1) value is
                # supported."), which surfaced as a 400 from every real
                # call. Determinism for extraction/matching is achieved
                # structurally (schema-constrained prompts), not via
                # temperature, so omitting it entirely is correct here,
                # not just a workaround.
                response = await self._client.chat.completions.create(
                    model=settings.openai_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                )
                return response.choices[0].message.content or ""

            except openai.AuthenticationError as exc:
                # Never retried -- a bad key doesn't become a good one on
                # attempt two.
                raise LLMAuthenticationError(
                    "OpenAI rejected the provided API key. Check OPENAI_API_KEY."
                ) from exc

            except openai.RateLimitError as exc:
                last_exception = exc
                if attempt == max_attempts:
                    raise LLMRateLimitError(
                        f"OpenAI rate limit exceeded after {attempt} attempt(s)."
                    ) from exc
                await self._backoff(attempt)

            except openai.APITimeoutError as exc:
                last_exception = exc
                if attempt == max_attempts:
                    raise LLMTimeoutError(
                        f"OpenAI did not respond within "
                        f"{settings.openai_timeout_seconds}s after {attempt} attempt(s)."
                    ) from exc
                await self._backoff(attempt)

            except openai.APIConnectionError as exc:
                last_exception = exc
                if attempt == max_attempts:
                    raise LLMConnectionError(
                        f"Could not reach OpenAI after {attempt} attempt(s) "
                        f"(network/DNS/TLS failure)."
                    ) from exc
                await self._backoff(attempt)

            except openai.APIStatusError as exc:
                # Any other non-2xx response (e.g. 5xx, or a 4xx that isn't
                # auth/rate-limiting). Treated as non-retryable -- retrying a
                # request the provider has already rejected is not
                # "reasonable timeout handling."
                raise LLMProviderResponseError(
                    f"OpenAI returned an error response (status {exc.status_code})."
                ) from exc

            except openai.OpenAIError as exc:
                # Catch-all for any other `openai` SDK exception not
                # individually enumerated above -- guarantees every failure
                # the SDK can raise is translated before it leaves this
                # module, per this module's documented guarantee. Not
                # retried: an exception type we don't specifically
                # recognize is not one we can safely assume is transient.
                raise LLMProviderResponseError(
                    f"OpenAI call failed with an unexpected provider error: {exc}"
                ) from exc

        # Unreachable in practice (the loop always returns or raises), but
        # keeps type-checkers honest and avoids an implicit None return.
        raise LLMProviderResponseError(
            f"OpenAI call failed after {max_attempts} attempt(s)."
        ) from last_exception

    async def _backoff(self, attempt: int) -> None:
        """
        Exponential backoff: openai_retry_backoff_seconds * 2^(attempt-1),
        so attempt 1's failure waits one base interval, attempt 2's waits
        two, attempt 3's waits four, etc. Chosen over fixed-interval retry
        because the failures worth retrying here (rate limits, transient
        network issues, momentary timeouts) are exactly the cases where
        hammering the provider again immediately makes things worse, not
        better. Bounded by openai_max_retries, so this can never become an
        infinite loop.
        """
        delay = settings.openai_retry_backoff_seconds * (2 ** (attempt - 1))
        logger.warning(
            "OpenAI call failed on attempt %d, retrying in %.1fs", attempt, delay
        )
        await asyncio.sleep(delay)


class MockLLMClient:
    """
    Sandbox-only stand-in -- never used unless LLM_PROVIDER=mock. Reads
    the actual parsed document text out of the prompt and extracts
    plausible values via simple pattern matching (see mock_extraction.py)
    rather than returning fantasy data, so the surrounding pipeline is
    genuinely exercised against real (if synthetic) test documents.
    """

    async def complete(self, system_prompt: str, user_prompt: str) -> str:
        from app.agents.mock_extraction import generate_mock_response

        return generate_mock_response(system_prompt, user_prompt)


def get_llm_client() -> LLMClient:
    if settings.llm_provider == "openai":
        return OpenAIClient()
    return MockLLMClient()
