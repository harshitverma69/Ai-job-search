"""Unit tests for job search pipeline components."""

import pytest

from agents.job_search_agent.connectors.base import BaseJobConnector
from agents.job_search_agent.connectors.mock import MockJobConnector
from agents.job_search_agent.pipeline.deduplicator import deduplicate_jobs, is_duplicate
from agents.job_search_agent.pipeline.enricher import enrich_job, extract_skills
from agents.job_search_agent.pipeline.filter import filter_jobs
from agents.job_search_agent.pipeline.normalizer import normalize_job
from agents.job_search_agent.schemas import NormalizedJob, RawJob, SearchQuery
from agents.job_search_agent.security import is_valid_url, sanitize_apply_url, sanitize_text


def test_normalize_job_maps_fields():
    raw = RawJob(
        title=" Backend Engineer ",
        company="Acme",
        location="Remote",
        description="Build APIs",
        skills_required=["Python"],
        salary_range="$100k",
        job_type="full-time",
        apply_url="https://example.com/apply",
        source="mock",
        posted_at="2026-01-01T00:00:00+00:00",
    )
    normalized = normalize_job(raw)
    assert normalized.title == "Backend Engineer"
    assert normalized.company == "Acme"
    assert normalized.apply_url == "https://example.com/apply"


def test_deduplicate_by_url():
    left = NormalizedJob(title="Engineer", company="Acme", apply_url="https://example.com/j/1")
    right = NormalizedJob(title="Software Engineer", company="Acme", apply_url="https://example.com/j/1")
    assert is_duplicate(left, right) is True
    unique, removed = deduplicate_jobs([left, right])
    assert removed == 1
    assert len(unique) == 1


def test_filter_removes_spam_and_irrelevant():
    good = NormalizedJob(
        title="Python Engineer",
        company="Acme",
        location="Remote",
        description="Python FastAPI backend role",
        skills_required=["Python"],
    )
    spam = NormalizedJob(
        title="Click here!!!",
        company="Spam Inc",
        location="Remote",
        description="Work from home!!! earn $10k/week",
    )
    filtered, removed = filter_jobs(
        [good, spam],
        keywords=["Python"],
        location="Remote",
        experience_level="",
        remote=True,
        strict_location=False,
        preferred_companies=[],
    )
    assert removed == 1
    assert len(filtered) == 1
    assert filtered[0].company == "Acme"


def test_enricher_extracts_skills_and_embedding():
    job = NormalizedJob(
        title="Backend Engineer",
        company="Acme",
        description="Need Python, FastAPI, MongoDB experience.",
    )
    enriched = enrich_job(job)
    assert "Python" in enriched.skills_required
    assert enriched.embedding_ready is True
    assert enriched.salary_range


def test_extract_skills_from_description():
    skills = extract_skills("Experience with Python and Docker required.", [])
    assert "Python" in skills
    assert "Docker" in skills


def test_security_sanitizes_and_validates_urls():
    assert sanitize_text("  hello\x00world  ") == "helloworld"
    assert is_valid_url("https://example.com/jobs/1") is True
    assert sanitize_apply_url("javascript:alert(1)") == ""


@pytest.mark.asyncio
async def test_mock_connector_returns_jobs():
    connector = MockJobConnector()
    jobs = await connector.search_jobs(SearchQuery(keywords=["Engineer"], location="Remote"))
    assert len(jobs) >= 1
    assert jobs[0].title


class FailingConnector(BaseJobConnector):
    source_name = "failing"

    async def search_jobs(self, query: SearchQuery):
        raise RuntimeError("network down")


@pytest.mark.asyncio
async def test_connector_retry_then_fail():
    connector = FailingConnector()
    with pytest.raises(RuntimeError, match="network down"):
        await connector.search_jobs_with_retry(SearchQuery(keywords=["Engineer"]))
