"""Integration-style tests for JobSearchAgent orchestration."""

import pytest

from agents.job_search_agent.agent import JobSearchAgent
from agents.job_search_agent.storage import JobStore
from core.base_agent import AgentContext
from core.events import EventType, get_event_bus, reset_event_bus
from core.schemas import JobSearchInput


class StubJobStore(JobStore):
    async def store_jobs(self, jobs):
        return [f"stored-{index}" for index, _ in enumerate(jobs)]

    async def load_known_fingerprints(self, limit: int = 200):
        return set()


@pytest.fixture(autouse=True)
def clean_bus():
    reset_event_bus()
    yield
    reset_event_bus()


@pytest.mark.asyncio
async def test_job_search_agent_run_with_mock_connectors():
    agent = JobSearchAgent(job_store=StubJobStore())
    context = AgentContext(user_id="user-1")
    output = await agent.run(
        JobSearchInput(
            keywords=["Engineer"],
            location="Remote",
            use_mock_connectors=True,
            limit=10,
        ),
        context,
    )
    assert output.count >= 1
    assert output.metadata.total_found >= 1
    assert output.jobs[0].embedding_ready is True
    assert agent.last_execution_log is not None
    assert agent.last_execution_log.success is True


@pytest.mark.asyncio
async def test_agent_emits_pipeline_events():
    agent = JobSearchAgent(job_store=StubJobStore())
    context = AgentContext(user_id="user-1")
    await agent.run(
        JobSearchInput(keywords=["Engineer"], use_mock_connectors=True),
        context,
    )
    events = get_event_bus().get_event_log()
    types = {event.event_type for event in events}
    assert EventType.AGENT_STARTED in types
    assert EventType.JOB_FOUND in types
    assert EventType.JOB_NORMALIZED in types
    assert EventType.JOB_DEDUPLICATED in types
    assert EventType.JOB_FILTERED in types
    assert EventType.JOB_ENRICHED in types
    assert EventType.JOB_STORED in types
    assert EventType.AGENT_COMPLETED in types


@pytest.mark.asyncio
async def test_legacy_input_fields_supported():
    agent = JobSearchAgent(job_store=StubJobStore())
    context = AgentContext(user_id="user-1")
    output = await agent.run(
        JobSearchInput.model_validate({"titles": ["Engineer"], "locations": ["Remote"], "use_mock_connectors": True}),
        context,
    )
    assert output.count >= 1


@pytest.mark.asyncio
async def test_partial_failure_emits_source_failed_event(monkeypatch):
    from agents.job_search_agent import executor

    async def _boom(connectors, query, *, rate_limiter=None, on_failure=None):
        if on_failure:
            await on_failure("linkedin", "timeout")
        return [], [{"source": "linkedin", "reason": "timeout"}]

    monkeypatch.setattr(executor, "collect_from_connectors", _boom)
    agent = JobSearchAgent(job_store=StubJobStore())
    context = AgentContext(user_id="user-1")
    output = await agent.run(JobSearchInput(keywords=["Engineer"], sources=["linkedin"]), context)
    assert output.count == 0
    events = get_event_bus().get_event_log()
    assert any(event.event_type == EventType.JOB_SOURCE_FAILED for event in events)
