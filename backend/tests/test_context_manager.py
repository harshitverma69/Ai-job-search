"""Tests for memory context manager — top-k and eviction."""

import pytest

from app.memory.context_manager import MemoryContextManager


@pytest.fixture
def ctx():
    return MemoryContextManager()


def test_load_top_k_limits_count(ctx):
    ctx.top_k = 3
    candidates = [{"id": str(i), "summary": f"mem {i}"} for i in range(10)]
    loaded = ctx.load_top_k(candidates)
    assert len(loaded) <= 3


def test_load_top_k_respects_scores(ctx):
    ctx.top_k = 2
    candidates = [{"id": "a", "summary": "low"}, {"id": "b", "summary": "high"}, {"id": "c", "summary": "mid"}]
    loaded = ctx.load_top_k(candidates, scores=[0.1, 0.9, 0.5])
    assert loaded[0]["id"] == "b"


def test_evict_clears_context(ctx):
    ctx.load_top_k([{"id": "1", "summary": "test"}])
    assert ctx.active_count == 1
    ctx.evict_all()
    assert ctx.active_count == 0
    assert ctx.char_count == 0


def test_summary_only_strips_heavy_content(ctx):
    item = {"id": "1", "summary": "short", "content": {"huge": "x" * 5000}, "disk_path": "/disk/1.json"}
    loaded = ctx.load_top_k([item])
    assert "content" not in loaded[0] or loaded[0].get("content_preview")


def test_context_prompt_builds(ctx):
    ctx.load_top_k([{"memory_type": "resume", "summary": "Prior resume v2"}])
    prompt = ctx.build_context_prompt()
    assert "Prior resume" in prompt


def test_max_context_chars_enforced(ctx):
    ctx.max_chars = 100
    big = [{"id": str(i), "summary": "x" * 50} for i in range(10)]
    loaded = ctx.load_top_k(big)
    assert len(loaded) <= 2
