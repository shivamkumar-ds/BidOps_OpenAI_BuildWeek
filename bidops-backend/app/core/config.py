"""
BidOps AI — application settings.

Centralizes all configuration in one place, loaded from environment
variables (and a local .env file in development). No other module
should read os.environ directly — everything goes through `get_settings()`.

DATABASE_URL is defined here now, ahead of Step 4, so that Postgres
wiring later is "read an existing setting" rather than a second,
separate configuration decision.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


# NOTE:
# All application configuration must be defined in this Settings class.
# Do not access environment variables directly (os.getenv / os.environ)
# anywhere else in the codebase — every setting flows through get_settings().
class Settings(BaseSettings):
    app_name: str = "BidOps AI"
    app_env: str = "development"
    debug: bool = False

    database_url: str = "postgresql+psycopg2://bidops:bidops@localhost:5432/bidops"

    # JWT auth (M1). The default secret_key is dev-only — any real
    # deployment must override this via the environment, never ship
    # the default.
    secret_key: str = "dev-only-insecure-secret-change-me"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # Document storage (M2). Local disk for MVP — see storage.py for why.
    storage_root: str = "storage"
    max_upload_size_mb: int = 50

    # LLM provider. "mock" (default, local testing without credentials) or
    # "openai" (real OpenAI API, GPT-5.6) — the only real production
    # provider in this codebase. Opt-in via explicit configuration; "mock"
    # never changes as the silent default.
    llm_provider: str = "mock"

    # OpenAI provider — real OpenAI API, used for GPT-5.6. Uses the official
    # `openai` SDK against OpenAI's own endpoint. openai_base_url is left
    # overridable for local testing against a proxy/mock server, but
    # defaults to None so the SDK's own default endpoint is used untouched
    # in real usage.
    openai_api_key: str = ""
    openai_model: str = "gpt-5.6"
    openai_base_url: str | None = None

    # OpenAI provider robustness. Conservative, production-reasonable
    # defaults — not aggressive. 30s covers realistic completion latency
    # for chat-completion-sized responses without masking a genuinely hung
    # connection. 3 retries with exponential backoff (base 1.0s -> waits of
    # 1s/2s/4s) absorbs momentary rate-limiting or network blips without
    # turning a real outage into a long hang; see llm_client.py's
    # _backoff() docstring for why exponential over fixed.
    openai_timeout_seconds: float = 30.0
    openai_max_retries: int = 3
    openai_retry_backoff_seconds: float = 1.0

    # Freshness (M4). No document specifies a number — 180 days (6 months)
    # is the proposed default, configurable rather than hardcoded.
    capability_staleness_days: int = 180

    # Tender chunking (M5). No document specifies a number — 5 pages per
    # chunk is the proposed default, configurable rather than hardcoded.
    tender_chunk_page_size: int = 5

    # Decision Intelligence (M6). No document specifies a number — 2 is
    # the proposed default, configurable rather than hardcoded.
    max_optional_review_items: int = 2

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance — environment is read once per process, not per request."""
    return Settings()
