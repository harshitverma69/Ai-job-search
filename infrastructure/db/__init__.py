"""
AI Career OS — MongoDB + Qdrant database layer.

Structured data in MongoDB; embeddings in Qdrant; files on disk/S3.
No business logic — schemas, connections, repositories, indexes only.
"""

from infrastructure.db.connection import (
    connect_mongodb,
    connect_qdrant,
    disconnect_mongodb,
    disconnect_qdrant,
    get_database,
    get_qdrant_client,
)
from infrastructure.db.indexes import ensure_indexes
from infrastructure.db.migrations.runner import run_migrations
from infrastructure.db.qdrant_collections import ALL_VECTOR_COLLECTIONS, setup_qdrant_collections
from infrastructure.db.repositories import (
    ApplicationRepository,
    AtsScoreRepository,
    CoverLetterRepository,
    JobRepository,
    MemoryEntryRepository,
    ReflectionLogRepository,
    ResumeRepository,
    SystemEventRepository,
    UserRepository,
    VectorRepository,
)
from infrastructure.db.schemas import (
    ApplicationDocument,
    ApplicationStatus,
    AtsScoreDocument,
    CoverLetterDocument,
    CoverLetterTone,
    JobDocument,
    JobType,
    MemoryEntryDocument,
    MemoryEntryType,
    ReflectionEntityType,
    ReflectionLogDocument,
    ResumeDocument,
    ResumeType,
    SystemEventDocument,
    SystemEventType,
    UserDocument,
)
from infrastructure.db.seed import get_seed_data, seed_database
from infrastructure.db.settings import DatabaseSettings, get_db_settings

__all__ = [
    "ALL_VECTOR_COLLECTIONS",
    "ApplicationDocument",
    "ApplicationRepository",
    "ApplicationStatus",
    "AtsScoreDocument",
    "AtsScoreRepository",
    "CoverLetterDocument",
    "CoverLetterRepository",
    "CoverLetterTone",
    "DatabaseSettings",
    "JobDocument",
    "JobRepository",
    "JobType",
    "MemoryEntryDocument",
    "MemoryEntryRepository",
    "MemoryEntryType",
    "ReflectionEntityType",
    "ReflectionLogDocument",
    "ReflectionLogRepository",
    "ResumeDocument",
    "ResumeRepository",
    "ResumeType",
    "SystemEventDocument",
    "SystemEventRepository",
    "SystemEventType",
    "UserDocument",
    "UserRepository",
    "VectorRepository",
    "connect_mongodb",
    "connect_qdrant",
    "disconnect_mongodb",
    "disconnect_qdrant",
    "ensure_indexes",
    "get_database",
    "get_db_settings",
    "get_qdrant_client",
    "get_seed_data",
    "run_migrations",
    "seed_database",
    "setup_qdrant_collections",
]
