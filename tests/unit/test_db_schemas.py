"""Unit tests for MongoDB database layer."""

import pytest
from bson import ObjectId

from infrastructure.db.schemas import (
    ApplicationDocument,
    ApplicationStatus,
    JobDocument,
    MemoryEntryType,
    ResumeDocument,
    ResumeType,
    UserDocument,
)
from infrastructure.db.schemas.base import MemoryMetadata, UserPreferences, UserProfile
from infrastructure.db.seed import get_seed_data


def test_user_document_validation():
    user = UserDocument(
        name="Test",
        email="test@example.com",
        password_hash="hash",
        profile=UserProfile(skills=["Python"]),
        preferences=UserPreferences(remote=True, job_types=["FULL_TIME"]),
    )
    mongo = user.to_mongo()
    assert mongo["email"] == "test@example.com"
    assert mongo["profile"]["skills"] == ["Python"]
    assert "_id" not in mongo


def test_user_document_roundtrip():
    oid = ObjectId()
    user = UserDocument(
        id=oid,
        name="Test",
        email="test@example.com",
        password_hash="hash",
    )
    restored = UserDocument.from_mongo(user.to_mongo())
    assert restored is not None
    assert restored.id == oid


def test_application_status_enum():
    app = ApplicationDocument(
        user_id=ObjectId(),
        job_id=ObjectId(),
        status=ApplicationStatus.SAVED,
    )
    assert app.status == ApplicationStatus.SAVED
    mongo = app.to_mongo()
    assert mongo["status"] == "SAVED"


def test_resume_version_immutable_fields():
    resume = ResumeDocument(
        user_id=ObjectId(),
        version=1,
        type=ResumeType.MASTER,
        content_markdown="# Resume",
    )
    assert resume.version == 1
    assert resume.type == ResumeType.MASTER


def test_job_document_skills():
    job = JobDocument(
        title="Engineer",
        company="Acme",
        skills_required=["Python"],
        nice_to_have=["Kubernetes"],
    )
    mongo = job.to_mongo()
    assert mongo["skills_required"] == ["Python"]
    assert mongo["nice_to_have"] == ["Kubernetes"]


def test_seed_data_structure():
    data = get_seed_data()
    assert "user" in data
    assert "job" in data
    assert "master_resume" in data
    assert "memory_entry" in data
    assert data["memory_entry"]["type"] == MemoryEntryType.USER_PREFERENCE
    assert data["user"]["profile"].resume_master_id is not None


@pytest.mark.asyncio
async def test_user_repository_with_mongomock():
    from mongomock_motor import AsyncMongoMockClient

    from infrastructure.db.connection.mongodb import _client, _database
    from infrastructure.db.repositories.user_repository import UserRepository

    import infrastructure.db.connection.mongodb as mongo_module

    client = AsyncMongoMockClient()
    mongo_module._client = client
    mongo_module._database = client["test_db"]

    repo = UserRepository()
    user = UserDocument(name="Repo Test", email="repo@example.com", password_hash="x")
    user_id = await repo.insert(user)

    found = await repo.find_by_id(user_id)
    assert found is not None
    assert found.email == "repo@example.com"

    by_email = await repo.find_by_email("repo@example.com")
    assert by_email is not None
    assert by_email.id == user_id

    deleted = await repo.soft_delete(user_id)
    assert deleted
    assert await repo.find_by_id(user_id) is None

    mongo_module._client = None
    mongo_module._database = None
