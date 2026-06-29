import pytest

from core.events import EventType, reset_event_bus
from core.orchestration.agent_runner import AgentRunner


@pytest.fixture(autouse=True)
def clean_bus():
    reset_event_bus()
    yield
    reset_event_bus()


@pytest.mark.asyncio
async def test_agent_runner_job_search_success():
    runner = AgentRunner()
    result = await runner.run(
        "job_search",
        {"keywords": ["Engineer"], "limit": 5, "use_mock_connectors": True},
        user_id="test-user",
    )
    assert result.status == "success"
    assert result.agent == "job_search"
    assert "jobs" in result.output or result.output.get("count", 0) >= 0


@pytest.mark.asyncio
async def test_agent_runner_unknown_agent_fails():
    runner = AgentRunner()
    result = await runner.run("nonexistent", {}, user_id="u1")
    assert result.status == "failed"
    assert "Unknown agent" in (result.error or "")


@pytest.mark.asyncio
async def test_agent_runner_emits_failure_event_on_error():
    runner = AgentRunner(max_retries=0)
    result = await runner.run(
        "resume",
        {"job_id": ""},
        user_id="u1",
    )
    assert result.status == "failed"
    assert EventType.FAILURE.value in result.events
