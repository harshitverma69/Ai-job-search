import pytest

from core.base_agent import AgentContext
from core.events import EventType, get_event_bus, reset_event_bus
from core.schemas import (
    FailureReportInput,
    SelfImprovementInput,
    UserFeedbackInput,
    WorkflowResultInput,
)
from agents.self_improvement_agent import SelfImprovementAgent
from agents.self_improvement_agent.engine.memory_manager import reset_structured_memory_store


@pytest.fixture(autouse=True)
def clean_memory():
    reset_event_bus()
    reset_structured_memory_store()
    yield
    reset_structured_memory_store()
    reset_event_bus()


@pytest.mark.asyncio
async def test_brain_agent_stores_workflow_and_failure_memory():
    agent = SelfImprovementAgent()
    output = await agent.run(
        SelfImprovementInput(
            user_id="user-1",
            workflow_result=WorkflowResultInput(
                workflow="job_application_pipeline",
                result="partial_success",
                issues=["linkedin login failed", "captcha blocked automation"],
            ),
            failure_report=FailureReportInput(
                component="browser_automation",
                reason="selector mismatch on job portal",
                impact="failed job extraction",
                fix_suggestion="use adaptive DOM selector strategy",
            ),
        ),
        AgentContext(user_id="user-1"),
    )

    assert output.memory_update.status == "memory_updated"
    assert len(output.memory_update.new_memories) >= 2
    assert output.reflection.status == "reflected"
    assert "partial" in output.reflection.summary.lower() or "browser" in output.reflection.summary.lower()
    assert output.improvement_plan.status == "improvement_plan"
    assert "browser_automation" in output.improvement_plan.agents

    events = {e.event_type for e in get_event_bus().get_event_log()}
    assert EventType.MEMORY_UPDATED in events
    assert EventType.REFLECTION_COMPLETED in events


@pytest.mark.asyncio
async def test_brain_agent_learns_user_preferences_from_feedback():
    agent = SelfImprovementAgent()
    output = await agent.run(
        SelfImprovementInput(
            user_id="user-1",
            user_feedback=UserFeedbackInput(
                message="apply only remote backend jobs, too generic cover letter",
                sentiment="negative",
                category="preference",
            ),
        ),
        AgentContext(user_id="user-1"),
    )

    memory_types = {m.get("type") for m in output.memory_update.new_memories + output.memory_update.updated_memories}
    assert "user_profile" in memory_types or any(
        "Remote" in str(m) for m in output.memory_update.new_memories + output.memory_update.updated_memories
    )
    assert any("remote" in i.lower() or "generic" in i.lower() for i in output.reflection.insights + [output.reflection.summary])
    assert "cover_letter_agent" in output.improvement_plan.agents


@pytest.mark.asyncio
async def test_repeated_failures_increment_occurrence_and_surface_patterns():
    agent = SelfImprovementAgent()
    base = SelfImprovementInput(
        user_id="user-1",
        failure_report=FailureReportInput(
            component="browser_automation",
            reason="linkedin login failed",
            impact="blocked job apply",
            fix_suggestion="Introduce session persistence layer",
        ),
    )
    await agent.run(base, AgentContext(user_id="user-1"))
    second = await agent.run(base, AgentContext(user_id="user-1"))

    updated = second.memory_update.updated_memories
    assert updated
    assert updated[0].get("occurrence_count", 1) >= 2
    assert any("Repeated failure" in insight for insight in second.reflection.insights)


@pytest.mark.asyncio
async def test_improvement_plan_targets_n8n_and_browser_on_partial_workflow():
    agent = SelfImprovementAgent()
    output = await agent.run(
        SelfImprovementInput(
            user_id="user-1",
            workflow_result=WorkflowResultInput(
                workflow="job_application_pipeline",
                result="partial_success",
                issues=["captcha blocked automation"],
            ),
        ),
        AgentContext(user_id="user-1"),
    )

    agents = output.improvement_plan.agents
    assert "n8n" in agents
    assert "browser_automation" in agents
    browser_hints = " ".join(agents["browser_automation"]).lower()
    assert "captcha" in browser_hints
