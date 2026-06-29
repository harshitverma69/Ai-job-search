from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Career OS"
    app_env: Literal["development", "staging", "production"] = "development"
    app_secret_key: str = Field(default="change-me")
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000"

    # PostgreSQL (transactional)
    database_url: str = "postgresql+asyncpg://jobagent:jobagent@localhost:5432/jobagent"

    # MongoDB Atlas (memory metadata)
    mongodb_uri: str = ""
    mongodb_database: str = "ai_career_os_memory"

    # Qdrant (embeddings only)
    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "memory_embeddings"

    # Redis (event bus + cache)
    redis_url: str = "redis://localhost:6379/0"
    event_bus_use_redis: bool = False
    event_bus_redis_consume: bool = False

    # n8n + connectors
    indeed_publisher: str = ""

    # Memory optimization
    memory_top_k: int = 5
    max_active_context_chars: int = 8000
    memory_archive_dir: str = "storage/archives"

    # AI
    ai_default_provider: Literal["openai", "gemini"] = "openai"
    openai_api_key: str = ""
    gemini_api_key: str = ""

    # Agent loops
    ats_target_score: float = 95.0
    max_improvement_iterations: int = 5

    # n8n workflow automation
    n8n_webhook_url: str = "http://localhost:5678/webhook"

    # Event bus
    event_bus_max_retries: int = 3
    event_bus_retry_delay_seconds: float = 0.05
    event_bus_idempotency_cache_size: int = 10_000
    event_bus_handler_timeout_seconds: float = 30.0

    # Observability
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    # Security
    rate_limit_per_minute: int = 60
    clerk_secret_key: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
