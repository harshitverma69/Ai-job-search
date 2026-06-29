import pytest

from core.base_agent import AgentContext, BaseAgent
from core.events import EventType, get_event_bus, reset_event_bus
from core.schemas import JobSearchInput, JobSearchOutput
from agents.job_search_agent import JobSearchAgent


class StubJobStore:
    async def store_jobs(self, jobs):
        return [f"id-{i}" for i, _ in enumerate(jobs)]

    async def load_known_fingerprints(self, limit: int = 200):
        return set()


@pytest.fixture(autouse=True)
def clean_bus():
    reset_event_bus()
    yield
    reset_event_bus()


@pytest.mark.asyncio
async def test_job_search_agent_run():
    agent = JobSearchAgent(job_store=StubJobStore())
    context = AgentContext(user_id="user-1")
    output = await agent.run(
        JobSearchInput(keywords=["Engineer"], location="Remote", use_mock_connectors=True),
        context,
    )
    assert isinstance(output, JobSearchOutput)
    assert output.count >= 1
    assert agent.last_execution_log is not None
    assert agent.last_execution_log.success is True


@pytest.mark.asyncio
async def test_job_search_agent_run_legacy():
    agent = JobSearchAgent(job_store=StubJobStore())
    context = AgentContext(user_id="user-1")
    output = await agent.run(
        JobSearchInput(titles=["Engineer"], locations=["Remote"], use_mock_connectors=True),
        context,
    )
    assert isinstance(output, JobSearchOutput)
    assert agent.last_execution_log.success is True


@pytest.mark.asyncio
async def test_agent_emits_events():
    agent = JobSearchAgent(job_store=StubJobStore())
    context = AgentContext(user_id="user-1")
    await agent.run(
        JobSearchInput(keywords=["Engineer"], use_mock_connectors=True),
        context,
    )
    bus = get_event_bus()
    events = bus.get_event_log()
    types = [e.event_type for e in events]
    assert EventType.AGENT_STARTED in types
    assert EventType.JOB_FOUND in types
    assert EventType.JOB_FILTERED in types
    assert EventType.AGENT_COMPLETED in types
    assert EventType.MEMORY_UPDATED in types


class FailingAgent(BaseAgent[JobSearchInput, JobSearchOutput]):
    name = "failing_agent"

    async def execute(self, input_data, context, memories):
        raise ValueError("intentional failure")


@pytest.mark.asyncio
async def test_agent_failure_emits_event():
    agent = FailingAgent()
    with pytest.raises(ValueError):
        await agent.run(JobSearchInput(keywords=["Engineer"]), AgentContext(user_id="u"))
    events = get_event_bus().get_event_log()
    assert any(e.event_type == EventType.AGENT_FAILED for e in events)
    assert any(e.event_type == EventType.FAILURE for e in events)
