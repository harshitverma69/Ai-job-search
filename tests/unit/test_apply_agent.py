import pytest

from core.base_agent import AgentContext
from core.events import EventType, reset_event_bus
from core.schemas import ApplyInput

from agents.apply_agent.agent import ApplyAgent
from agents.apply_agent.engine.browser import BrowserAutomationEngine


@pytest.fixture(autouse=True)
def clean():
    reset_event_bus()
    yield
    reset_event_bus()


@pytest.mark.asyncio
async def test_apply_agent_pending_without_approval():
    agent = ApplyAgent()
    output = await agent.run(ApplyInput(application_id="a1", approve=False), AgentContext(user_id="u1"))
    assert output.requires_approval is True
    events = {e.event_type for e in __import__("core.events", fromlist=["get_event_bus"]).get_event_bus().get_event_log()}
    assert EventType.APPLICATION_SUBMITTED not in events


@pytest.mark.asyncio
async def test_browser_engine_dry_run_without_playwright():
    engine = BrowserAutomationEngine()
    result = await engine.apply(
        application_id="a1",
        apply_url="https://example.com/apply",
        profile={"full_name": "Jane"},
        approve=False,
    )
    assert result["status"] == "pending_approval"
    assert result["requires_approval"] is True
