"""Centralised settings. All env vars enter the app here."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # LLM
    anthropic_api_key: str
    orchestrator_model: str = "claude-sonnet-4-5"
    synthesiser_model: str = "claude-sonnet-4-5"  # swap to haiku for cost

    # Google Places API New
    google_places_api_key: str
    google_places_endpoint: str = "https://places.googleapis.com/v1"

    # Reddit (PRAW)
    reddit_client_id: str
    reddit_client_secret: str
    reddit_user_agent: str = "AgentHero/0.1 (by /u/agenthero)"

    # Cache
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl_seconds: int = 60 * 60 * 24  # 24h

    # App
    cors_origins: list[str] = ["http://localhost:5173"]
    request_timeout_seconds: int = 60


@lru_cache
def get_settings() -> Settings:
    return Settings()
