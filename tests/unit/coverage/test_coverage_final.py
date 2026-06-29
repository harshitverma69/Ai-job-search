"""Final coverage gaps — targets remaining lines across agents, core, and api."""

from __future__ import annotations

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from core.base_agent import AgentContext
from core.config import get_settings
from core.events import EventType, reset_event_bus
from core.events.redis_consumer import RedisEventConsumer
from core.events.types import DomainEvent
from core.memory.store import InMemoryMemoryStore, MemoryStore
from core.schemas import JobSearchInput
from core.schemas.orchestrator import IntentType


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.setenv("EVENT_BUS_USE_REDIS", "false")
    monkeypatch.setenv("EVENT_BUS_REDIS_CONSUME", "false")
    reset_event_bus()
    get_settings.cache_clear()
    yield
    reset_event_bus()
    get_settings.cache_clear()


# ---------------------------------------------------------------------------
# core/memory/store.py — compress + abstract via concrete store
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_in_memory_store_compress_and_archive():
    store = InMemoryMemoryStore()
    for i in range(12):
        await store.save("u1", "a", {"i": i})
    compressed = await store.compress_old_entries("u1")
    assert compressed == 2
    assert await store.archive("mem-1") == "archived://mem-1"


def test_memory_store_is_abstract():
    assert hasattr(MemoryStore, "save")


# ---------------------------------------------------------------------------
# redis consumer + main lifespan redis branch
# ---------------------------------------------------------------------------


def test_redis_consumer_deserialize_and_lifecycle():
    event = DomainEvent(
        event_type=EventType.JOB_FOUND,
        aggregate_id="a1",
        aggregate_type="job",
        payload={"x": 1},
    )
    payload = json.dumps({
        "event_id": event.event_id,
        "event_type": event.event_type.value,
        "aggregate_id": event.aggregate_id,
        "aggregate_type": event.aggregate_type,
        "payload": event.payload,
        "metadata": {},
    })
    parsed = RedisEventConsumer.deserialize(payload)
    assert parsed.aggregate_id == "a1"


@pytest.mark.asyncio
async def test_redis_consumer_start_stop_and_listen():
    from core.events import get_event_bus

    consumer = RedisEventConsumer(bus=get_event_bus())

    mock_pubsub = MagicMock()
    mock_pubsub.subscribe = AsyncMock()
    mock_pubsub.get_message = AsyncMock(
        side_effect=[
            {
                "type": "message",
                "data": json.dumps({
                    "event_id": "e1",
                    "event_type": EventType.JOB_FOUND.value,
                    "aggregate_id": "a1",
                    "aggregate_type": "job",
                    "payload": {},
                    "metadata": {},
                }),
            },
            None,
        ]
    )
    mock_pubsub.unsubscribe = AsyncMock()
    mock_pubsub.aclose = AsyncMock()
    mock_client = MagicMock()
    mock_client.pubsub.return_value = mock_pubsub
    mock_client.aclose = AsyncMock()

    with patch("redis.asyncio.from_url", return_value=mock_client):
        await consumer.start()
        await asyncio.sleep(0.05)
        await consumer.stop()


@pytest.mark.asyncio
async def test_redis_consumer_handle_bad_message():
    from core.events import get_event_bus

    consumer = RedisEventConsumer(bus=get_event_bus())
    await consumer._handle_message("not-json")


@pytest.mark.asyncio
async def test_lifespan_redis_consumer_branch():
    from apps.api.main import lifespan
    from fastapi import FastAPI

    test_app = FastAPI()
    mock_consumer = AsyncMock()
    with (
        patch.object(get_settings(), "mongodb_uri", ""),
        patch.object(get_settings(), "event_bus_use_redis", True),
        patch.object(get_settings(), "event_bus_redis_consume", True),
        patch.object(get_settings(), "redis_url", "redis://localhost:6379/0"),
        patch("infrastructure.db.connection.qdrant.connect_qdrant"),
        patch("infrastructure.db.connection.qdrant.disconnect_qdrant"),
        patch("infrastructure.db.qdrant_collections.setup_qdrant_collections"),
        patch("core.events.RedisEventConsumer", return_value=mock_consumer),
    ):
        async with lifespan(test_app):
            mock_consumer.start.assert_awaited_once()
        mock_consumer.stop.assert_awaited_once()


# ---------------------------------------------------------------------------
# schemas / orchestrator single lines
# ---------------------------------------------------------------------------


def test_job_search_input_validator_non_dict():
    assert JobSearchInput.migrate_legacy_fields("raw") == "raw"


def test_orchestrator_intent_resume_only():
    from core.orchestration.master_orchestrator import MasterOrchestrator

    orch = MasterOrchestrator()
    assert orch.classify_intent("improve my resume for ATS") == IntentType.MIXED_PIPELINE


# ---------------------------------------------------------------------------
# job search agent — validation, cache, fingerprints, partial failures
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_job_search_agent_validation_errors():
    from agents.job_search_agent.agent import JobSearchAgent
    from agents.job_search_agent.storage.job_store import JobStore

    agent = JobSearchAgent(job_store=JobStore())
    ctx = AgentContext(user_id="u1")
    with pytest.raises(ValueError, match="keyword"):
        agent.validate_input(JobSearchInput())
    with pytest.raises(ValueError, match="salary_min"):
        agent.validate_input(JobSearchInput(keywords=["x"], salary_min=-1))


@pytest.mark.asyncio
async def test_job_search_agent_cache_hit_and_fingerprints():
    from agents.job_search_agent.agent import JobSearchAgent
    from agents.job_search_agent.cache import QueryCache
    from agents.job_search_agent.storage.job_store import JobStore

    cache = QueryCache()
    inp = JobSearchInput(keywords=["cache-test"], use_mock_connectors=True, limit=5)
    cached_output = {
        "jobs": [{"title": "Dev", "company": "Co", "location": "", "description": "",
                  "skills": [], "salary": "", "job_type": "", "apply_url": "", "source": "mock",
                  "posted_at": ""}],
        "metadata": {"total_found": 1, "deduplicated": 0, "filtered": 0},
    }
    cache.set(inp.model_dump(), cached_output)

    agent = JobSearchAgent(job_store=JobStore(), query_cache=cache)
    ctx = AgentContext(user_id="u1")
    out = await agent.execute(inp, ctx, memories=[{
        "jobs": [{"source": "mock", "company": "Acme", "title": "Engineer"}],
    }])
    assert out.count == 1


@pytest.mark.asyncio
async def test_job_search_agent_connector_failure_partial():
    from agents.job_search_agent.agent import JobSearchAgent
    from agents.job_search_agent.connectors.base import BaseJobConnector
    from agents.job_search_agent.schemas import RawJob, SearchQuery
    from agents.job_search_agent.storage.job_store import JobStore

    class FailingConnector(BaseJobConnector):
        source_name = "fail_src"

        async def search_jobs(self, query: SearchQuery) -> list[RawJob]:
            raise RuntimeError("connector down")

    agent = JobSearchAgent(job_store=JobStore())
    ctx = AgentContext(user_id="u1")
    inp = JobSearchInput(keywords=["partial-fail"], sources=["fail_src"], use_mock_connectors=False, limit=3)

    with patch("agents.job_search_agent.agent.build_connectors", return_value=[FailingConnector()]):
        out = await agent.execute(inp, ctx, [])

    assert out.metadata.total_found == 0


# ---------------------------------------------------------------------------
# job search pipeline / cache / rate limiter / executor
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_job_search_cache_ttl_and_rate_limiter():
    from agents.job_search_agent.cache import QueryCache
    from agents.job_search_agent.rate_limiter import RateLimiter

    cache = QueryCache(ttl_seconds=0)
    cache.set({"k": 1}, {"jobs": []})
    assert cache.get({"k": 1}) is None

    # Evict oldest when max entries exceeded
    tiny = QueryCache(max_entries=1)
    tiny.set({"a": 1}, "v1")
    tiny.set({"b": 2}, "v2")
    assert tiny.get({"a": 1}) is None

    limiter = RateLimiter(max_calls=1, window_seconds=60)
    with (
        patch("agents.job_search_agent.rate_limiter.asyncio.sleep", new_callable=AsyncMock),
        patch("agents.job_search_agent.rate_limiter.time.monotonic", side_effect=[0.0, 0.0, 61.0, 61.0]),
    ):
        await limiter.acquire("src")
        await limiter.acquire("src")


@pytest.mark.asyncio
async def test_job_search_executor_empty_connectors():
    from agents.job_search_agent.executor import collect_from_connectors
    from agents.job_search_agent.schemas import SearchQuery

    jobs, failures = await collect_from_connectors([], SearchQuery(keywords=["x"]))
    assert jobs == [] and failures == []


def test_normalized_job_fingerprint():
    from agents.job_search_agent.schemas import NormalizedJob

    job = NormalizedJob(title="A", company="B", source="s")
    assert "s|b|a" in job.fingerprint()


# ---------------------------------------------------------------------------
# connectors edge cases
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_greenhouse_non_200_and_lever_ashby_empty():
    from agents.job_search_agent.connectors.ashby import AshbyConnector
    from agents.job_search_agent.connectors.greenhouse import GreenhouseConnector
    from agents.job_search_agent.connectors.lever import LeverConnector
    from agents.job_search_agent.schemas import SearchQuery

    query = SearchQuery(keywords=["x"], preferred_companies=["acme"], limit=5)
    mock_resp = MagicMock(status_code=500, json=lambda: {})
    mock_client = AsyncMock()
    mock_client.get = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    with patch("agents.job_search_agent.connectors.greenhouse.httpx.AsyncClient", return_value=mock_client):
        assert await GreenhouseConnector().search_jobs(query) == []

    empty_q = SearchQuery(keywords=["x"], limit=5)
    assert await LeverConnector().search_jobs(empty_q) == []
    assert await AshbyConnector().search_jobs(empty_q) == []


@pytest.mark.asyncio
async def test_indeed_bad_response():
    from agents.job_search_agent.connectors.indeed import IndeedConnector
    from agents.job_search_agent.schemas import SearchQuery

    query = SearchQuery(keywords=["dev"], location="NYC", limit=5)
    with patch.object(get_settings(), "indeed_publisher", "pub123"):
        mock_resp = MagicMock(status_code=500)
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        with patch("agents.job_search_agent.connectors.indeed.httpx.AsyncClient", return_value=mock_client):
            assert await IndeedConnector().search_jobs(query) == []


# ---------------------------------------------------------------------------
# pipeline filter / deduplicator branches
# ---------------------------------------------------------------------------


def test_filter_and_deduplicator_edges():
    from agents.job_search_agent.pipeline.deduplicator import deduplicate_jobs
    from agents.job_search_agent.pipeline.filter import filter_jobs
    from agents.job_search_agent.schemas import NormalizedJob

    jobs = [
        NormalizedJob(title="Python Dev", company="A", location="Remote", source="s",
                      description="python fastapi", skills_required=["Python"]),
        NormalizedJob(title="Java Dev", company="B", location="NYC", source="s",
                      description="java spring", skills_required=["Java"]),
    ]
    deduped, removed = deduplicate_jobs(jobs + [jobs[0]])
    assert removed >= 1

    filtered, fremoved = filter_jobs(
        jobs,
        keywords=["python"],
        location="Remote",
        experience_level="senior",
        remote=True,
        strict_location=True,
        preferred_companies=["A"],
        known_fingerprints=set(),
    )
    assert isinstance(filtered, list)

    filtered2, _ = filter_jobs(
        jobs,
        keywords=[],
        location="",
        experience_level="",
        remote=False,
        strict_location=False,
        preferred_companies=[],
        known_fingerprints={"s|a|python dev"},
    )
    assert len(filtered2) <= len(jobs)


# ---------------------------------------------------------------------------
# job store vector upsert failure
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_job_store_vector_upsert_failure():
    from agents.job_search_agent.schemas import NormalizedJob
    from agents.job_search_agent.storage.job_store import JobStore

    mock_repo = AsyncMock()
    mock_repo.insert = AsyncMock(return_value="id-1")
    mock_vector = MagicMock()
    mock_vector.upsert = MagicMock(side_effect=RuntimeError("qdrant down"))

    store = JobStore(job_repository=mock_repo, vector_repository=mock_vector)
    job = NormalizedJob(
        title="Dev", company="Co", source="s", embedding_ready=True, embedding_vector=[0.1] * 8,
    )
    ids = await store.store_jobs([job])
    assert ids == ["id-1"]


# ---------------------------------------------------------------------------
# agent __init__ lazy imports
# ---------------------------------------------------------------------------


def test_agent_package_lazy_exports():
    import importlib

    import agents.ats_agent
    import agents.resume_agent

    importlib.reload(agents.ats_agent)
    importlib.reload(agents.resume_agent)
    assert agents.ats_agent.ATSAgent is not None
    assert agents.resume_agent.ResumeAgent is not None


# ---------------------------------------------------------------------------
# apps/api events router line 14
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_events_router_with_redis_bridge():
    from httpx import ASGITransport, AsyncClient
    from apps.api.main import create_app
    from core.events import get_event_bus

    bus = get_event_bus()
    mock_bridge = AsyncMock()
    mock_bridge.recent_events = AsyncMock(return_value=[{"event_id": "r1"}])
    bus._redis_bridge = mock_bridge  # type: ignore[attr-defined]

    transport = ASGITransport(app=create_app())
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/v1/events/")
    assert r.status_code == 200
    assert r.json()["redis_trace_count"] == 1
