"""MongoDB index definitions and creation."""

from typing import Any

from pymongo import ASCENDING, IndexModel

from infrastructure.db.connection.mongodb import get_database
from infrastructure.db.schemas import (
    COLLECTION_APPLICATIONS,
    COLLECTION_ATS_SCORES,
    COLLECTION_JOBS,
    COLLECTION_MEMORY_ENTRIES,
    COLLECTION_REFLECTION_LOGS,
    COLLECTION_RESUMES,
    COLLECTION_USERS,
)

INDEX_DEFINITIONS: dict[str, list[IndexModel]] = {
    COLLECTION_USERS: [
        IndexModel([("email", ASCENDING)], unique=True, name="users_email_unique"),
        IndexModel([("deleted_at", ASCENDING)], name="users_deleted_at"),
    ],
    COLLECTION_JOBS: [
        IndexModel([("company", ASCENDING), ("title", ASCENDING)], name="jobs_company_title"),
        IndexModel([("deleted_at", ASCENDING)], name="jobs_deleted_at"),
        IndexModel([("embedding_id", ASCENDING)], name="jobs_embedding_id"),
    ],
    COLLECTION_APPLICATIONS: [
        IndexModel([("user_id", ASCENDING), ("job_id", ASCENDING)], name="applications_user_job"),
        IndexModel([("user_id", ASCENDING), ("status", ASCENDING)], name="applications_user_status"),
        IndexModel([("deleted_at", ASCENDING)], name="applications_deleted_at"),
    ],
    COLLECTION_RESUMES: [
        IndexModel([("user_id", ASCENDING), ("version", ASCENDING)], name="resumes_user_version"),
        IndexModel([("user_id", ASCENDING), ("type", ASCENDING)], name="resumes_user_type"),
        IndexModel([("deleted_at", ASCENDING)], name="resumes_deleted_at"),
        IndexModel([("embedding_id", ASCENDING)], name="resumes_embedding_id"),
    ],
    COLLECTION_ATS_SCORES: [
        IndexModel([("resume_id", ASCENDING)], name="ats_scores_resume_id"),
        IndexModel([("job_id", ASCENDING)], name="ats_scores_job_id"),
    ],
    COLLECTION_REFLECTION_LOGS: [
        IndexModel([("entity_id", ASCENDING)], name="reflection_entity_id"),
        IndexModel([("entity_type", ASCENDING), ("created_at", ASCENDING)], name="reflection_type_created"),
    ],
    COLLECTION_MEMORY_ENTRIES: [
        IndexModel([("type", ASCENDING), ("created_at", ASCENDING)], name="memory_type_created"),
        IndexModel([("embedding_id", ASCENDING)], name="memory_embedding_id"),
        IndexModel([("deleted_at", ASCENDING)], name="memory_deleted_at"),
    ],
}


async def ensure_indexes() -> dict[str, list[str]]:
    """Apply all index definitions. Returns mapping of collection → index names."""
    db = get_database()
    applied: dict[str, list[str]] = {}

    for collection_name, models in INDEX_DEFINITIONS.items():
        result = await db[collection_name].create_indexes(models)
        applied[collection_name] = result

    return applied


async def list_indexes() -> dict[str, list[dict[str, Any]]]:
    db = get_database()
    output: dict[str, list[dict[str, Any]]] = {}
    for collection_name in INDEX_DEFINITIONS:
        indexes = await db[collection_name].index_information()
        output[collection_name] = list(indexes.values())
    return output
