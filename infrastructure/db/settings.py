"""Database-layer settings — isolated from business services."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    mongodb_uri: str = Field(default="mongodb://localhost:27017", alias="MONGODB_URI")
    mongodb_database: str = Field(default="ai_career_os", alias="MONGODB_DATABASE")

    qdrant_url: str = Field(default="http://localhost:6333", alias="QDRANT_URL")
    qdrant_vector_size: int = Field(default=1536, alias="QDRANT_VECTOR_SIZE")

    # File storage root (local/S3-compatible paths stored as URLs in documents)
    storage_base_url: str = Field(default="storage", alias="STORAGE_BASE_URL")


@lru_cache
def get_db_settings() -> DatabaseSettings:
    return DatabaseSettings()
