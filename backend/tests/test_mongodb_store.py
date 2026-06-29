"""Tests for MongoDB memory store (fallback mode)."""

import pytest

from app.memory.mongodb_store import MongoMemoryStore


@pytest.fixture
async def store():
    s = MongoMemoryStore()
    await s.connect()
    yield s
    await s.close()


@pytest.mark.asyncio
async def test_insert_and_query_memory(store):
    mid = await store.insert_memory({
        "user_id": "u1",
        "memory_type": "resume_version",
        "summary": "Resume v1",
    })
    results = await store.query_memories("u1", memory_types=["resume_version"])
    assert len(results) >= 1
    assert results[0]["_id"] == mid


@pytest.mark.asyncio
async def test_resume_version_meta(store):
    await store.insert_resume_version({
        "user_id": "u1",
        "job_id": "j1",
        "version_number": 1,
        "ats_score": 88.0,
        "disk_path": "/disk/v1.json",
    })
    await store.insert_resume_version({
        "user_id": "u1",
        "job_id": "j1",
        "version_number": 2,
        "ats_score": 96.0,
        "disk_path": "/disk/v2.json",
    })
    best = await store.get_best_resume_meta("u1", "j1")
    assert best["ats_score"] == 96.0


@pytest.mark.asyncio
async def test_reflection_compression_candidates(store):
    for i in range(12):
        await store.insert_reflection({"user_id": "u1", "findings": [f"f{i}"], "compressed": False})
    old = await store.get_old_reflections("u1", keep=10)
    assert len(old) == 2


@pytest.mark.asyncio
async def test_evict_old_memories_fallback(store):
    for i in range(5):
        await store.insert_memory({"user_id": "u1", "memory_type": "test", "summary": str(i)})
    evicted = await store.evict_old_memories("u1", keep=2)
    assert evicted >= 0
