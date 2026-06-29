import pytest

from core.orchestration.master_orchestrator import MasterOrchestrator
from core.orchestration.qa_validator import SystemValidationAgent
from core.schemas.orchestrator import (
    AgentName,
    IntentType,
    MasterOrchestratorInput,
)


@pytest.fixture
def orchestrator():
    from agents import get_agent_registry

    return MasterOrchestrator(agent_registry=get_agent_registry())


def test_classify_cover_letter_intent(orchestrator):
    assert orchestrator.classify_intent("Write a cover letter for this role") == IntentType.COVER_LETTER_TASK


def test_classify_mixed_pipeline(orchestrator):
    intent = orchestrator.classify_intent("Search jobs and write a cover letter then apply")
    assert intent == IntentType.MIXED_PIPELINE


def test_decompose_mixed_pipeline_includes_all_agents(orchestrator):
    payload = MasterOrchestratorInput(user_id="u1", request="full pipeline", trigger_n8n=True)
    plan = orchestrator.decompose_tasks(IntentType.MIXED_PIPELINE, payload)
    agents = {task.agent for task in plan.tasks}
    assert AgentName.BROWSER_AUTOMATION in agents
    assert AgentName.COVER_LETTER in agents
    assert AgentName.N8N in agents
    assert AgentName.MEMORY in agents


def test_qa_validator_passes_with_full_registry(orchestrator):
    qa = orchestrator.validate_system(require_n8n=False)
    assert qa.test_status == "PASS"
    assert qa.coverage.unit_tests == "100%"
    assert len(qa.scenarios) >= 4


def test_qa_validator_fails_when_n8n_required_but_unavailable():
    qa = SystemValidationAgent().validate(agent_registry={}, require_n8n=True, n8n_available=False)
    assert qa.test_status == "FAIL"
    assert qa.risk_level == "high"


@pytest.mark.asyncio
async def test_execute_full_pipeline_mock_mode(orchestrator):
    payload = MasterOrchestratorInput(
        user_id="user-master-1",
        request="Search remote software engineer jobs and generate cover letter",
        keywords=["software engineer", "master-orchestrator-test"],
        location="Remote",
        use_mock_connectors=True,
        trigger_n8n=False,
    )
    result = await orchestrator.execute(payload)
    assert result.status == "completed"
    assert result.intent == IntentType.MIXED_PIPELINE
    assert "browser" in result.results
    assert "cover_letter" in result.results
    assert "memory" in result.results
    assert result.system_health in {"green", "yellow"}
    assert result.task_plan is not None
    assert len(result.cross_agent_messages) >= 2


@pytest.mark.asyncio
async def test_execute_cover_letter_only_skips_browser(orchestrator):
    payload = MasterOrchestratorInput(
        user_id="user-cl-1",
        request="Generate cover letter only",
        job_id="job-123",
        trigger_n8n=False,
    )
    plan = orchestrator.decompose_tasks(IntentType.COVER_LETTER_TASK, payload)
    assert all(task.agent != AgentName.BROWSER_AUTOMATION for task in plan.tasks)
    result = await orchestrator.execute(payload)
    assert result.status == "completed"
    assert "cover_letter" in result.results
