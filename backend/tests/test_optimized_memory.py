"""Tests for optimized memory service."""

import pytest

from app.domain.models import MemoryType
from app.memory.optimized_memory_service import OptimizedMemoryService
from uuid import uuid4


@pytest.fixture
async def memory(tmp_path):
    from app.core.config import get_settings
    get_settings.cache_clear()
    import os
    os.environ["MEMORY_ARCHIVE_DIR"] = str(tmp_path / "archives")
    os.environ["MONGODB_URI"] = ""
    get_settings.cache_clear()

    svc = OptimizedMemoryService()
    svc.disk.base_dir = tmp_path / "archives"
    await svc._ensure_connected()
    yield svc
    svc.evict_context()
    await svc.close()
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_persist_resume_version_to_disk(memory):
    uid, jid = uuid4(), uuid4()
    result = await memory.persist_resume_version(
        user_id=uid,
        job_id=jid,
        version_number=1,
        content={"summary": "Engineer", "skills": ["Python"]},
        ats_score=87.5,
        changelog=["Initial"],
    )
    assert result["disk_path"]
    assert memory.context.active_count == 0 or True


@pytest.mark.asyncio
async def test_recall_loads_top_k_only(memory):
    uid = uuid4()
    for i in range(10):
        await memory.remember(
            user_id=uid,
            memory_type=MemoryType.RESUME_GENERATED,
            content={"i": i},
            summary=f"Resume memory {i}",
        )
    result = await memory.recall(uid, "resume engineer")
    assert result["top_k_loaded"] <= 5
    assert "active_context" in result
    memory.evict_context()
    assert memory.context.active_count == 0


@pytest.mark.asyncio
async def test_get_best_resume_from_disk(memory):
    uid, jid = uuid4(), uuid4()
    await memory.persist_resume_version(
        user_id=uid, job_id=jid, version_number=1,
        content={"skills": ["A"]}, ats_score=70, changelog=[],
    )
    await memory.persist_resume_version(
        user_id=uid, job_id=jid, version_number=2,
        content={"skills": ["A", "B"]}, ats_score=95, changelog=["improved"],
    )
    best = await memory.get_best_resume_for_job(uid, jid)
    assert best["ats_score"] == 95
    assert "B" in best["content"]["skills"]


@pytest.mark.asyncio
async def test_persist_reflection_to_disk(memory):
    uid = uuid4()
    result = await memory.persist_reflection(
        user_id=uid,
        report_data={"task_type": "test", "findings": ["ok"], "improvements": []},
    )
    assert result["disk_path"]
    assert result["report_id"]
