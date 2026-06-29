"""Tests for reflection compressor."""

import pytest

from app.memory.disk_archive import DiskArchiveStore
from app.memory.mongodb_store import MongoMemoryStore
from app.memory.reflection_compressor import ReflectionCompressor


@pytest.fixture
async def compressor(tmp_path):
    mongo = MongoMemoryStore()
    await mongo.connect()
    disk = DiskArchiveStore(base_dir=str(tmp_path))
    return ReflectionCompressor(mongo, disk, compress_after_count=3)


@pytest.mark.asyncio
async def test_compress_creates_summary(compressor):
    for i in range(5):
        await compressor.mongo.insert_reflection({
            "user_id": "u1",
            "task_type": "resume",
            "findings": [f"finding {i}"],
            "improvements": ["improve"],
            "score_before": 80,
            "score_after": 85,
            "compressed": False,
        })
    compressed = await compressor.maybe_compress("u1")
    assert len(compressed) >= 1
    assert "summary" in compressed[0]
    assert compressed[0]["disk_path"]


def test_compress_summary_format(compressor):
    summary = compressor._compress({
        "task_type": "resume_improvement",
        "findings": ["Added keywords"],
        "improvements": ["Promoted Python"],
        "score_before": 80,
        "score_after": 92,
    })
    assert "resume_improvement" in summary
    assert "80" in summary and "92" in summary
