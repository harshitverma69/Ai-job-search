"""Development seed data structure and loader."""

from datetime import datetime
from typing import Any

from bson import ObjectId

from infrastructure.db.connection.mongodb import connect_mongodb, get_database
from infrastructure.db.indexes import ensure_indexes
from infrastructure.db.qdrant_collections import setup_qdrant_collections
from infrastructure.db.repositories import (
    ApplicationRepository,
    JobRepository,
    MemoryEntryRepository,
    ResumeRepository,
    UserRepository,
)
from infrastructure.db.schemas import (
    ApplicationDocument,
    ApplicationStatus,
    JobDocument,
    MemoryEntryDocument,
    MemoryEntryType,
    ResumeDocument,
    ResumeType,
    UserDocument,
)
from infrastructure.db.schemas.base import MemoryMetadata, UserPreferences, UserProfile

SEED_MARKER = "seed_v001"


def get_seed_data() -> dict[str, Any]:
    """Return canonical seed document payloads (no DB writes)."""
    master_resume_id = ObjectId()

    return {
        "user": {
            "name": "Demo User",
            "email": "demo@aicareeros.dev",
            "password_hash": "REPLACE_WITH_BCRYPT_HASH",
            "profile": UserProfile(
                headline="Senior Software Engineer",
                skills=["Python", "FastAPI", "MongoDB", "Qdrant", "LLMs"],
                experience_years=8,
                current_role="Staff Engineer",
                preferred_roles=["Senior Software Engineer", "Staff Engineer"],
                preferred_locations=["Remote", "San Francisco, CA"],
                salary_expectation="$180k–$220k",
                resume_master_id=master_resume_id,
            ),
            "preferences": UserPreferences(
                remote=True,
                job_types=["FULL_TIME", "CONTRACT"],
                notice_period="30 days",
            ),
        },
        "job": {
            "title": "Senior Backend Engineer",
            "company": "Acme AI Labs",
            "location": "Remote",
            "description": "Build autonomous AI systems with Python, FastAPI, and vector search.",
            "skills_required": ["Python", "FastAPI", "MongoDB"],
            "nice_to_have": ["Qdrant", "LLMs", "Kubernetes"],
            "salary_range": "$170k–$210k",
            "job_type": "FULL_TIME",
            "source": "seed",
            "apply_url": "https://example.com/jobs/senior-backend",
            "posted_at": datetime.utcnow(),
        },
        "master_resume": {
            "_id": master_resume_id,
            "version": 1,
            "type": ResumeType.MASTER,
            "content_markdown": "# Demo User\n\n## Experience\n- Built AI Career OS data layer",
            "pdf_url": "storage/resumes/demo_master.pdf",
            "ats_score": 88.0,
        },
        "memory_entry": {
            "type": MemoryEntryType.USER_PREFERENCE,
            "text": "Prefers remote roles with Python and vector DB experience.",
            "metadata": MemoryMetadata(source="seed", importance_score=0.9),
        },
    }


async def seed_database(force: bool = False) -> dict[str, str]:
    """Insert seed records if not already present. Returns created entity IDs."""
    await connect_mongodb()
    db = get_database()

    if not force:
        existing = await db["_seed_meta"].find_one({"marker": SEED_MARKER})
        if existing:
            return {"status": "skipped", "reason": "seed already applied"}

    await ensure_indexes()
    setup_qdrant_collections()

    payloads = get_seed_data()
    user_repo = UserRepository()
    job_repo = JobRepository()
    resume_repo = ResumeRepository()
    memory_repo = MemoryEntryRepository()
    application_repo = ApplicationRepository()

    user_doc = UserDocument(**payloads["user"])
    user_id = await user_repo.insert(user_doc)

    job_doc = JobDocument(**payloads["job"])
    job_id = await job_repo.insert(job_doc)

    resume_payload = {**payloads["master_resume"], "user_id": user_id}
    resume_doc = ResumeDocument(**resume_payload)
    resume_id = await resume_repo.insert(resume_doc)

    memory_doc = MemoryEntryDocument(**payloads["memory_entry"])
    memory_id = await memory_repo.insert(memory_doc)

    application_doc = ApplicationDocument(
        user_id=user_id,
        job_id=job_id,
        resume_id=resume_id,
        status=ApplicationStatus.SAVED,
        ats_score=88.0,
    )
    application_id = await application_repo.insert(application_doc)

    await db["_seed_meta"].insert_one(
        {
            "marker": SEED_MARKER,
            "applied_at": datetime.utcnow(),
            "entities": {
                "user_id": str(user_id),
                "job_id": str(job_id),
                "resume_id": str(resume_id),
                "memory_id": str(memory_id),
                "application_id": str(application_id),
            },
        }
    )

    return {
        "status": "applied",
        "user_id": str(user_id),
        "job_id": str(job_id),
        "resume_id": str(resume_id),
        "memory_id": str(memory_id),
        "application_id": str(application_id),
    }
