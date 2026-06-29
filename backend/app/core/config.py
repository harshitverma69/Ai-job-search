from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Literal["development", "staging", "production"] = "development"
    app_name: str = "AI Job Agent"
    app_secret_key: str = Field(default="change-me")
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:3000"

    database_url: str = "postgresql+asyncpg://jobagent:jobagent@localhost:5432/jobagent"
    database_sync_url: str = "postgresql://jobagent:jobagent@localhost:5432/jobagent"
    redis_url: str = "redis://localhost:6379/0"

    qdrant_url: str = "http://localhost:6333"
    qdrant_collection: str = "job_embeddings"

    supabase_url: str = ""
    supabase_key: str = ""
    supabase_bucket: str = "resumes"

    ai_default_provider: Literal["openai", "gemini"] = "openai"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"

    clerk_secret_key: str = ""
    encryption_key: str = Field(default="change-me-32-byte-base64-key")

    n8n_webhook_url: str = "http://localhost:5678/webhook"
    rate_limit_per_minute: int = 60

    playwright_headless: bool = True
    auto_apply_require_approval: bool = True

    # Self-improving agent settings
    ats_target_score: float = 95.0
    max_improvement_iterations: int = 5
    cover_letter_versions: int = 3
    memory_collection: str = "agent_memory"
    min_coverage_percent: float = 100.0

    # Memory optimization — disk + MongoDB Atlas + local Qdrant
    mongodb_uri: str = ""
    mongodb_database: str = "jobagent_memory"
    memory_top_k: int = 5
    max_active_context_chars: int = 8000
    memory_archive_dir: str = "storage/archives"
    reflection_compress_after_count: int = 10
    resume_archive_keep_in_mongo: int = 2
    qdrant_embeddings_collection: str = "memory_embeddings"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
