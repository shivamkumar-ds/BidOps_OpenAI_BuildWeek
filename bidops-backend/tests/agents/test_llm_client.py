"""
Committed offline verification harness for the LLM provider layer.

Covers the OpenAI provider, the Mock provider, and the factory that
selects between them. No network access is used anywhere in this file.
Every provider SDK exception is constructed using the *real* exception
classes from the installed `openai` package (not hand-rolled fakes), so
these tests exercise the exact `except` clauses in llm_client.py against
the exact types those clauses are written to catch.
"""

import httpx
import openai
import pytest

from app.agents import llm_client
from app.agents.llm_exceptions import (
    LLMAuthenticationError,
    LLMConnectionError,
    LLMProviderResponseError,
    LLMRateLimitError,
    LLMTimeoutError,
)
from app.core.config import Settings, get_settings


# ---------------------------------------------------------------------------
# Fixtures: fast, isolated settings per test
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def fast_settings(monkeypatch):
    """
    Every test gets its own cache-cleared Settings with tiny backoff values
    (so retry-exhaustion tests run in milliseconds, not real seconds) and
    dummy credentials (never used -- every test substitutes a fake
    underlying SDK client, so no real network call is ever attempted).
    """
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("OPENAI_MAX_RETRIES", "2")
    monkeypatch.setenv("OPENAI_RETRY_BACKOFF_SECONDS", "0.01")

    get_settings.cache_clear()
    llm_client._get_openai_http_client.cache_clear()
    # Re-bind the module-level `settings` reference every client class reads,
    # the same way the module itself binds it once at import time.
    llm_client.settings = get_settings()

    yield

    get_settings.cache_clear()
    llm_client._get_openai_http_client.cache_clear()


# ---------------------------------------------------------------------------
# OpenAI (GPT-5.6)
# ---------------------------------------------------------------------------


class FakeCompletions:
    def __init__(self, script):
        self.script = list(script)
        self.calls = 0

    async def create(self, **kwargs):
        self.calls += 1
        action = self.script.pop(0)
        if action == "ok":
            return type(
                "R", (), {"choices": [type("C", (), {"message": type("M", (), {"content": "hello from openai"})()})()]}
            )()
        raise action


def _install_fake_openai(client: "llm_client.OpenAIClient", script):
    fake = FakeCompletions(script)
    chat = type("Chat", (), {"completions": fake})()
    client._client = type("FakeOpenAIClient", (), {"chat": chat})()
    return fake


def _status_error(cls, code):
    req = httpx.Request("POST", "https://example.com")
    resp = httpx.Response(status_code=code, request=req)
    return cls("err", response=resp, body=None)


@pytest.mark.asyncio
async def test_openai_successful_completion():
    client = llm_client.OpenAIClient()
    fake = _install_fake_openai(client, ["ok"])
    result = await client.complete("system", "user")
    assert result == "hello from openai"


@pytest.mark.asyncio
async def test_openai_authentication_error_never_retried():
    client = llm_client.OpenAIClient()
    exc = _status_error(openai.AuthenticationError, 401)
    fake = _install_fake_openai(client, [exc])
    with pytest.raises(LLMAuthenticationError):
        await client.complete("system", "user")
    assert fake.calls == 1


@pytest.mark.asyncio
async def test_openai_rate_limit_recovers_on_retry():
    client = llm_client.OpenAIClient()
    exc = _status_error(openai.RateLimitError, 429)
    fake = _install_fake_openai(client, [exc, "ok"])
    result = await client.complete("system", "user")
    assert result == "hello from openai"
    assert fake.calls == 2


@pytest.mark.asyncio
async def test_openai_rate_limit_exhausts_retries():
    client = llm_client.OpenAIClient()
    exc = _status_error(openai.RateLimitError, 429)
    fake = _install_fake_openai(client, [exc, exc, exc])
    with pytest.raises(LLMRateLimitError):
        await client.complete("system", "user")
    assert fake.calls == 3  # max_retries=2 -> 3 total attempts


@pytest.mark.asyncio
async def test_openai_timeout_exhausts_retries():
    client = llm_client.OpenAIClient()
    exc = openai.APITimeoutError(request=httpx.Request("POST", "https://example.com"))
    fake = _install_fake_openai(client, [exc, exc, exc])
    with pytest.raises(LLMTimeoutError):
        await client.complete("system", "user")


@pytest.mark.asyncio
async def test_openai_connection_error_exhausts_retries():
    client = llm_client.OpenAIClient()
    exc = openai.APIConnectionError(request=httpx.Request("POST", "https://example.com"))
    fake = _install_fake_openai(client, [exc, exc, exc])
    with pytest.raises(LLMConnectionError):
        await client.complete("system", "user")


@pytest.mark.asyncio
async def test_openai_api_response_validation_error_caught_by_catchall():
    client = llm_client.OpenAIClient()
    resp = httpx.Response(status_code=200, request=httpx.Request("POST", "https://example.com"))
    exc = openai.APIResponseValidationError(response=resp, body=None)
    fake = _install_fake_openai(client, [exc])
    with pytest.raises(LLMProviderResponseError):
        await client.complete("system", "user")


def test_openai_client_is_a_shared_singleton():
    instances = [llm_client.OpenAIClient() for _ in range(5)]
    assert all(inst._client is instances[0]._client for inst in instances)


def test_openai_client_construction_uses_real_endpoint_by_default():
    """
    OpenAIClient must not point at any override base_url unless one is
    explicitly configured -- confirms the SDK is left to use its own real
    default endpoint.
    """
    client = llm_client._get_openai_http_client()
    assert str(client.base_url).rstrip("/") == "https://api.openai.com/v1"


def test_openai_client_construction_respects_base_url_override(monkeypatch):
    monkeypatch.setenv("OPENAI_BASE_URL", "https://example-proxy.test/v1")
    get_settings.cache_clear()
    llm_client._get_openai_http_client.cache_clear()
    llm_client.settings = get_settings()

    client = llm_client._get_openai_http_client()
    assert str(client.base_url).rstrip("/") == "https://example-proxy.test/v1"

    llm_client._get_openai_http_client.cache_clear()


# ---------------------------------------------------------------------------
# Mock provider regression
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_mock_provider_still_functions():
    client = llm_client.MockLLMClient()
    # mock_extraction pattern-matches "Label: Value" lines out of the
    # embedded document text; a minimal prompt shape is enough to confirm
    # the call path itself works without asserting on extraction content,
    # which is mock_extraction.py's own concern, not this module's.
    result = await client.complete("system prompt", 'Document text:\n"""\nName: Test Person\n"""')
    assert isinstance(result, str)


# ---------------------------------------------------------------------------
# Factory selection
# ---------------------------------------------------------------------------


def test_factory_defaults_to_mock(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    get_settings.cache_clear()
    llm_client.settings = get_settings()
    assert isinstance(llm_client.get_llm_client(), llm_client.MockLLMClient)


def test_factory_selects_openai(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    get_settings.cache_clear()
    llm_client.settings = get_settings()
    assert isinstance(llm_client.get_llm_client(), llm_client.OpenAIClient)


def test_factory_unknown_provider_falls_back_to_mock(monkeypatch):
    """
    Documents existing, unchanged behavior: get_llm_client() only special-
    cases "openai"; anything else (including a typo) silently falls back
    to Mock.
    """
    monkeypatch.setenv("LLM_PROVIDER", "not-a-real-provider")
    get_settings.cache_clear()
    llm_client.settings = get_settings()
    assert isinstance(llm_client.get_llm_client(), llm_client.MockLLMClient)


# ---------------------------------------------------------------------------
# Configuration validation
# ---------------------------------------------------------------------------


def test_settings_openai_defaults(monkeypatch):
    monkeypatch.delenv("OPENAI_MAX_RETRIES", raising=False)
    monkeypatch.delenv("OPENAI_RETRY_BACKOFF_SECONDS", raising=False)
    monkeypatch.delenv("OPENAI_BASE_URL", raising=False)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    get_settings.cache_clear()
    settings = Settings(_env_file=None)
    assert settings.llm_provider == "mock"  # mock stays the code default
    assert settings.openai_model == "gpt-5.6"
    assert settings.openai_timeout_seconds == 30.0
    assert settings.openai_max_retries == 3
    assert settings.openai_retry_backoff_seconds == 1.0
    assert settings.openai_base_url is None
