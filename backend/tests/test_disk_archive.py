"""Tests for disk archive store."""

import json
import pytest

from app.memory.disk_archive import DiskArchiveStore


@pytest.fixture
def archive(tmp_path):
    return DiskArchiveStore(base_dir=str(tmp_path / "archives"))


@pytest.mark.asyncio
async def test_archive_and_load_resume(archive):
    content = {"summary": "Engineer", "skills": ["Python"]}
    path = await archive.archive_resume("user1", "job1", 1, content, {"ats_score": 85.0})
    loaded = await archive.load_resume(path)
    assert loaded["content"]["summary"] == "Engineer"
    assert loaded["metadata"]["ats_score"] == 85.0


@pytest.mark.asyncio
async def test_list_archived_versions(archive):
    await archive.archive_resume("u", "j", 1, {"v": 1}, {"ats_score": 80})
    await archive.archive_resume("u", "j", 2, {"v": 2}, {"ats_score": 92})
    versions = archive.list_archived_versions("u", "j")
    assert versions == [1, 2]


@pytest.mark.asyncio
async def test_load_best_resume_metadata(archive):
    await archive.archive_resume("u", "j", 1, {"v": 1}, {"ats_score": 80})
    await archive.archive_resume("u", "j", 2, {"v": 2}, {"ats_score": 95})
    best = await archive.load_best_resume_metadata("u", "j")
    assert best["ats_score"] == 95
    assert best["version_number"] == 2


@pytest.mark.asyncio
async def test_archive_reflection(archive):
    path = await archive.archive_reflection("u", "r1", {"findings": ["good"]})
    assert path.endswith("r1.json")


@pytest.mark.asyncio
async def test_archive_memory_blob(archive):
    path = await archive.archive_memory_blob("u", "m1", {"data": "large payload"})
    assert "memories" in path
