"""Coverage tests for job search pipeline and JobStore."""

from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from agents.job_search_agent.pipeline.deduplicator import (
    deduplicate_jobs,
    embedding_similarity,
    is_duplicate,
    title_similarity,
)
from agents.job_search_agent.pipeline.enricher import enrich_job, enrich_jobs, infer_category
from agents.job_search_agent.pipeline.filter import filter_jobs
from agents.job_search_agent.pipeline.normalizer import normalize_job, normalize_jobs
from agents.job_search_agent.schemas import NormalizedJob, RawJob, SearchQuery
from agents.job_search_agent.storage.job_store import JobStore


def test_normalizer_empty_posted_at_and_batch_filter():
    raw = RawJob(title="Eng", company="Acme", posted_at=None)
    normalized = normalize_job(raw)
    assert normalized.posted_at

    kept = normalize_jobs(
        [
            RawJob(title="Eng", company="Acme"),
            RawJob(title="Hidden", company=""),
        ]
    )
    assert len(kept) == 1


def test_filter_experience_location_preferred_and_fingerprints():
    job = NormalizedJob(
        title="Senior Backend Engineer",
        company="Acme",
        location="Remote",
        description="Senior Python backend role",
        skills_required=["Python"],
        seniority="senior",
    )
    filtered, removed = filter_jobs(
        [job],
        keywords=["Python"],
        location="Remote",
        experience_level="senior",
        remote=True,
        strict_location=False,
        preferred_companies=["Acme"],
    )
    assert len(filtered) == 1

    wrong_company, removed2 = filter_jobs(
        [job],
        keywords=["Python"],
        location="Remote",
        experience_level="",
        remote=True,
        strict_location=False,
        preferred_companies=["OtherCo"],
    )
    assert removed2 == 1
    assert wrong_company == []

    known_fp = job.fingerprint()
    dup_filtered, removed3 = filter_jobs(
        [job],
        keywords=["Python"],
        location="",
        experience_level="",
        remote=False,
        strict_location=False,
        preferred_companies=[],
        known_fingerprints={known_fp},
    )
    assert removed3 == 1
    assert dup_filtered == []

    strict_filtered, _ = filter_jobs(
        [NormalizedJob(title="Engineer", company="Acme", location="NYC", description="Python")],
        keywords=["Python"],
        location="SF",
        experience_level="",
        remote=False,
        strict_location=True,
        preferred_companies=[],
    )
    assert strict_filtered == []


def test_deduplicator_embedding_and_title_paths():
    left = NormalizedJob(title="Backend Engineer", company="Acme", apply_url="https://example.com/j/1")
    right = NormalizedJob(title="Backend Engineer II", company="Acme", apply_url="https://example.com/j/2")
    assert title_similarity("Backend Engineer", "Backend Engineer II") < 1.0

    vec = [1.0, 0.0, 0.0]
    assert embedding_similarity(vec, vec) == 1.0
    assert embedding_similarity([], vec) == 0.0
    assert embedding_similarity([1.0], [1.0, 0.0]) == 0.0

    emb_left = NormalizedJob(
        title="Platform Engineer",
        company="Acme",
        embedding_vector=[1.0, 0.0],
    )
    emb_right = NormalizedJob(
        title="Different Title",
        company="Acme",
        embedding_vector=[0.99, 0.01],
    )
    assert is_duplicate(emb_left, emb_right) is True

    other_co = NormalizedJob(title="Engineer", company="Other", apply_url="https://example.com/j/1")
    assert is_duplicate(left, other_co) is False

    unique, removed = deduplicate_jobs([left, left.model_copy()])
    assert removed == 1
    assert len(unique) == 1


def test_enricher_categories_and_batch():
    categories = {
        "backend": "Backend API microservice FastAPI role",
        "frontend": "Frontend React UI role",
        "fullstack": "Full stack engineer",
        "data": "Data engineer analytics ETL spark",
        "ml": "Machine learning LLM AI engineer",
        "devops": "DevOps SRE Kubernetes platform",
        "mobile": "Android mobile Flutter developer",
        "general": "Generalist role",
    }
    for expected, description in categories.items():
        assert infer_category("Engineer", description) == expected

    job = NormalizedJob(title="Engineer", company="Acme", description="Python FastAPI backend")
    enriched_list = enrich_jobs([job])
    assert enriched_list[0].embedding_ready is True


@pytest.mark.asyncio
async def test_job_store_store_jobs_success():
    repo = AsyncMock()
    repo.insert = AsyncMock(return_value="mongo-id-1")
    vector_repo = MagicMock()
    vector_repo.upsert = MagicMock()

    store = JobStore(job_repository=repo, vector_repository=vector_repo)
    job = NormalizedJob(
        title="Engineer",
        company="Acme",
        apply_url="https://example.com/j/1",
        source="mock",
        posted_at=datetime.now(timezone.utc).isoformat(),
        embedding_ready=True,
        embedding_vector=[0.1] * 32,
        category="backend",
    )
    ids = await store.store_jobs([job])
    assert ids == ["mongo-id-1"]
    vector_repo.upsert.assert_called_once()


@pytest.mark.asyncio
async def test_job_store_graceful_failures():
    repo = AsyncMock()
    repo.insert = AsyncMock(side_effect=RuntimeError("mongo down"))
    vector_repo = MagicMock()
    vector_repo.upsert = MagicMock(side_effect=RuntimeError("qdrant down"))

    store = JobStore(job_repository=repo, vector_repository=vector_repo)
    job = NormalizedJob(
        title="Engineer",
        company="Acme",
        embedding_ready=True,
        embedding_vector=[0.2] * 32,
    )
    assert await store.store_jobs([job]) == []

    broken_store = JobStore(job_repository=object())
    assert await broken_store.store_jobs([job]) == []


@pytest.mark.asyncio
async def test_job_store_load_known_fingerprints():
    repo = AsyncMock()
    repo.list_recent = AsyncMock(
        return_value=[
            SimpleNamespace(source="naukri", company="Acme", title="Engineer"),
        ]
    )
    store = JobStore(job_repository=repo)
    fps = await store.load_known_fingerprints(limit=10)
    assert "naukri|acme|engineer" in fps

    assert await JobStore(job_repository=object()).load_known_fingerprints() == set()


def test_job_store_parse_posted_at_invalid():
    assert JobStore._parse_posted_at("") is None
    assert JobStore._parse_posted_at("not-a-date") is None
    parsed = JobStore._parse_posted_at("2026-01-01T00:00:00+00:00")
    assert parsed is not None
