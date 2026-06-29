"""100% coverage for core orchestration, execution, and agent logging."""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from core.base_agent import AgentContext, BaseAgent
from core.config import get_settings
from core.events import DomainEvent, EventType, get_event_bus, reset_event_bus
from core.execution.async_executor import AsyncExecutor, get_async_executor
from core.logger.agent_logger import AgentLogEntry, AgentLogger
from core.orchestration.agent_input import build_agent_input
from core.orchestration.master_orchestrator import MasterOrchestrator
from core.orchestration.workflow import WorkflowDefinition, WorkflowEngine, WorkflowStep
from core.schemas import (
    ApplyInput,
    ATSOptimizerInput,
    CoverLetterInput,
    InterviewPrepInput,
    JobSearchInput,
    MatchingInput,
    MemoryInput,
    ReflectionInput,
    ResumeBuilderInput,
    SelfImprovementInput,
)
from core.schemas.orchestrator import AgentName, IntentType, MasterOrchestratorInput


@pytest.fixture(autouse=True)
def clean():
    import core.events.bus as bus_module

    bus_module._bus = None
    reset_event_bus()
    get_settings.cache_clear()
    import core.execution.async_executor as ae

    ae._executor = None
    yield
    bus_module._bus = None
    reset_event_bus()
    get_settings.cache_clear()
    ae._executor = None


# ---------------------------------------------------------------------------
# agent_input.py
# ---------------------------------------------------------------------------


def test_build_agent_input_unknown_agent():
    with pytest.raises(ValueError, match="No input builder"):
        build_agent_input("unknown_agent", {}, user_id="u1")


def test_build_job_search_input_aliases_and_nested():
    result = build_agent_input(
        "job_search",
        {"titles": ["Engineer"], "locations": ["Remote", "NYC"], "input": {"limit": 5}},
        user_id="u1",
    )
    assert isinstance(result, JobSearchInput)
    assert result.keywords == ["Engineer"]
    assert result.location == "Remote"
    assert result.limit == 5


def test_build_matching_input():
    result = build_agent_input(
        "matching",
        {
            "job_ids": ["j1"],
            "user_profile": {"full_name": "Jane", "email": "j@example.com", "skills": ["Python"]},
            "jobs": [{"title": "Dev", "company": "Acme", "description": "Build APIs"}],
        },
        user_id="u1",
    )
    assert isinstance(result, MatchingInput)
    assert result.user_id == "u1"
    assert result.user_profile is not None
    assert len(result.jobs) == 1


def test_build_resume_input():
    result = build_agent_input(
        "resume",
        {
            "job_id": "j1",
            "user_profile": {"full_name": "Jane", "email": "j@example.com"},
            "job_description": {"title": "Dev", "company": "Acme", "description": "APIs"},
            "mode": "ITERATE",
            "target_ats_score": 90.0,
        },
        user_id="u1",
    )
    assert isinstance(result, ResumeBuilderInput)
    assert result.job_id == "j1"


def test_build_ats_input():
    result = build_agent_input(
        "ats",
        {
            "resume_version_id": "r1",
            "job_id": "j1",
            "resume_markdown": "# Resume",
            "job_description": {"title": "Dev", "company": "Acme", "description": "APIs"},
        },
        user_id="u1",
    )
    assert isinstance(result, ATSOptimizerInput)
    assert result.resume_version_id == "r1"


def test_build_cover_letter_input():
    result = build_agent_input(
        "cover_letter",
        {
            "job_id": "j1",
            "tone": "confident",
            "num_versions": 2,
            "user_profile": {"full_name": "Jane", "email": "j@example.com"},
            "job_description": {"title": "Dev", "company": "Acme", "description": "APIs"},
        },
        user_id="u1",
    )
    assert isinstance(result, CoverLetterInput)
    assert result.tone == "confident"


def test_build_apply_input():
    result = build_agent_input(
        "apply",
        {"application_id": "a1", "approve": True, "apply_url": "https://apply.example.com", "job_id": "j1"},
        user_id="u1",
    )
    assert isinstance(result, ApplyInput)
    assert result.approve is True


def test_build_memory_input():
    result = build_agent_input("memory", {"query": "python jobs"}, user_id="u1")
    assert isinstance(result, MemoryInput)
    assert result.query == "python jobs"


def test_build_reflection_input():
    result = build_agent_input(
        "reflection",
        {"task_type": "resume", "resource_id": "r1"},
        user_id="u1",
    )
    assert isinstance(result, ReflectionInput)
    assert result.resource_id == "r1"


def test_build_self_improvement_input():
    result = build_agent_input("self_improvement", {"focus": "ats"}, user_id="u1")
    assert isinstance(result, SelfImprovementInput)
    assert result.user_id == "u1"


def test_build_interview_prep_input():
    result = build_agent_input("interview_prep", {"application_id": "app-1"}, user_id="u1")
    assert isinstance(result, InterviewPrepInput)
    assert result.application_id == "app-1"


# ---------------------------------------------------------------------------
# master_orchestrator.py
# ---------------------------------------------------------------------------


@pytest.fixture
def orchestrator():
    from agents import get_agent_registry

    return MasterOrchestrator(agent_registry=get_agent_registry())


def test_classify_resume_ats_only(orchestrator):
    assert orchestrator.classify_intent("optimize resume for ats scoring") == IntentType.MIXED_PIPELINE


def test_classify_default_web_scraping(orchestrator):
    assert orchestrator.classify_intent("hello world") == IntentType.WEB_SCRAPING


def test_classify_workflow_trigger(orchestrator):
    assert orchestrator.classify_intent("trigger n8n workflow") == IntentType.WORKFLOW_TRIGGER


def test_classify_single_job_search(orchestrator):
    assert orchestrator.classify_intent("search jobs in remote") == IntentType.WEB_SCRAPING


@pytest.mark.asyncio
async def test_check_n8n_health_no_webhook(orchestrator, monkeypatch):
    monkeypatch.setenv("N8N_WEBHOOK_URL", "")
    get_settings.cache_clear()
    assert await orchestrator._check_n8n_health() is False


@pytest.mark.asyncio
async def test_check_n8n_health_success(orchestrator):
    mock_response = MagicMock()
    mock_response.status_code = 200

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client
        assert await orchestrator._check_n8n_health() is True


@pytest.mark.asyncio
async def test_check_n8n_health_http_error(orchestrator):
    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.get = AsyncMock(side_effect=httpx.ConnectError("refused"))
        mock_client_cls.return_value = mock_client
        assert await orchestrator._check_n8n_health() is False


@pytest.mark.asyncio
async def test_trigger_n8n_success(orchestrator):
    mock_response = MagicMock()
    mock_response.status_code = 200
    payload = MasterOrchestratorInput(user_id="u1", request="workflow", n8n_workflow="test-flow")

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client
        result = await orchestrator._trigger_n8n(payload, {"job_id": "j1"})
        assert result["triggered"] is True
        assert result["status_code"] == 200


@pytest.mark.asyncio
async def test_trigger_n8n_degraded_on_bad_status(orchestrator):
    mock_response = MagicMock()
    mock_response.status_code = 500
    payload = MasterOrchestratorInput(user_id="u1", request="workflow")

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client
        result = await orchestrator._trigger_n8n(payload, {})
        assert result["triggered"] is False
        assert orchestrator._health.n8n.value == "degraded"


@pytest.mark.asyncio
async def test_trigger_n8n_http_error(orchestrator):
    payload = MasterOrchestratorInput(user_id="u1", request="workflow")

    with patch("httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.post = AsyncMock(side_effect=httpx.ConnectError("down"))
        mock_client_cls.return_value = mock_client
        result = await orchestrator._trigger_n8n(payload, {})
        assert result["triggered"] is False
        assert result.get("skipped") is True


@pytest.mark.asyncio
async def test_execute_qa_fail_when_n8n_unavailable(orchestrator):
    payload = MasterOrchestratorInput(
        user_id="u1",
        request="trigger n8n workflow automation",
        trigger_n8n=True,
    )
    with patch.object(orchestrator, "_check_n8n_health", AsyncMock(return_value=False)):
        result = await orchestrator.execute(payload)
    assert result.status == "failed"
    assert result.system_health == "red"
    assert "qa" in result.results


@pytest.mark.asyncio
async def test_execute_task_exception_marks_agent_failed(orchestrator):
    class BoomCoverLetter:
        async def run(self, *_args, **_kwargs):
            raise RuntimeError("cover letter exploded")

    registry = orchestrator._registry.copy()
    registry["cover_letter"] = lambda: BoomCoverLetter()
    orchestrator._registry = registry

    payload = MasterOrchestratorInput(
        user_id="u1",
        request="Generate cover letter only",
        job_id="job-err",
        trigger_n8n=False,
    )
    result = await orchestrator.execute(payload)
    assert result.status == "failed"
    assert orchestrator._health.cover_letter_agent.value == "failed"


@pytest.mark.asyncio
async def test_execute_with_n8n_trigger(orchestrator):
    payload = MasterOrchestratorInput(
        user_id="u1",
        request="Search jobs and apply",
        keywords=["engineer"],
        use_mock_connectors=True,
        trigger_n8n=True,
        n8n_workflow="scheduled-job-search",
    )
    mock_response = MagicMock()
    mock_response.status_code = 200

    with (
        patch.object(orchestrator, "_check_n8n_health", AsyncMock(return_value=True)),
        patch("httpx.AsyncClient") as mock_client_cls,
    ):
        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_client.post = AsyncMock(return_value=mock_response)
        mock_client_cls.return_value = mock_client
        result = await orchestrator.execute(payload)

    assert result.status == "completed"
    assert "n8n" in result.results
    assert "scheduled-job-search" in result.workflows_triggered


def test_mark_agent_failed_all_agents(orchestrator):
    orchestrator._mark_agent_failed(AgentName.BROWSER_AUTOMATION)
    orchestrator._mark_agent_failed(AgentName.COVER_LETTER)
    orchestrator._mark_agent_failed(AgentName.N8N)
    orchestrator._mark_agent_failed(AgentName.MEMORY)
    assert orchestrator._health.overall == "red"


# ---------------------------------------------------------------------------
# workflow.py
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_workflow_handler_invokes_successful_step():
    from core.schemas import MemoryInput, MemoryOutput

    class MemoryOk(BaseAgent[MemoryInput, MemoryOutput]):
        name = "memory_ok"

        async def execute(self, input_data, context, memories):
            return MemoryOutput(entries=[], query=input_data.query)

    agent = MemoryOk()
    step = WorkflowStep(
        name="memory_ok_step",
        agent=agent,
        trigger_event=EventType.JOB_FOUND,
        output_event=EventType.MEMORY_UPDATED,
        build_input=lambda e: MemoryInput(user_id=e.aggregate_id, query="ok"),
    )
    engine = WorkflowEngine(agent_registry={"memory": MemoryOk})
    handler = engine._make_handler(step)
    event = DomainEvent(
        event_type=EventType.JOB_FOUND,
        aggregate_id="user-ok",
        aggregate_type="job",
        payload={"q": "ok"},
    )
    await handler(event)
    updated = [e for e in get_event_bus().get_event_log() if e.event_type == EventType.MEMORY_UPDATED]
    assert len(updated) >= 1


@pytest.mark.asyncio
async def test_workflow_step_failure_publishes_failure_event():
    from core.schemas import MemoryInput, MemoryOutput

    class FailAgent(BaseAgent[MemoryInput, MemoryOutput]):
        name = "fail_agent"

        async def execute(self, input_data, context, memories):
            raise ValueError("step failed")

    agent = FailAgent()
    step = WorkflowStep(
        name="failing_step",
        agent=agent,
        trigger_event=EventType.JOB_FOUND,
        output_event=EventType.JOB_RANKED,
        build_input=lambda e: MemoryInput(user_id=e.aggregate_id, query="x"),
        build_context=lambda e: AgentContext(user_id=e.aggregate_id, correlation_id="ctx-1"),
    )
    engine = WorkflowEngine(agent_registry={"memory": FailAgent})
    engine.register_workflow(WorkflowDefinition(name="fail_wf", steps=[step]))

    event = DomainEvent(
        event_type=EventType.JOB_FOUND,
        aggregate_id="user-wf",
        aggregate_type="job",
        payload={},
    )
    with pytest.raises(ValueError, match="step failed"):
        await engine._execute_step(step, event)

    failure_events = [
        e
        for e in get_event_bus().get_event_log()
        if e.event_type == EventType.FAILURE and e.aggregate_type == "failing_step"
    ]
    assert len(failure_events) == 1
    assert failure_events[0].payload["error"] == "step failed"


@pytest.mark.asyncio
async def test_workflow_start_pipeline_without_parallel_memory():
    from agents import get_agent_registry

    registry = get_agent_registry()
    engine = WorkflowEngine(agent_registry=registry)
    engine.register_workflow(WorkflowDefinition(name="default", parallel_memory=False))

    executor = AsyncMock()
    executor.run_parallel = AsyncMock(return_value=[MagicMock(), MagicMock()])
    engine._executor = executor

    ctx = await engine.start_pipeline(
        user_id="u-parallel-off",
        job_search_input=JobSearchInput(keywords=["test"], use_mock_connectors=True),
    )
    assert ctx.user_id == "u-parallel-off"
    executor.run_parallel.assert_awaited_once()
    assert len(executor.run_parallel.call_args[0]) == 1


@pytest.mark.asyncio
async def test_workflow_start_pipeline_with_parallel_memory():
    from agents import get_agent_registry

    registry = get_agent_registry()
    engine = WorkflowEngine(agent_registry=registry)
    engine.register_workflow(WorkflowDefinition(name="default", parallel_memory=True))

    ctx = await engine.start_pipeline(
        user_id="u-parallel-on",
        job_search_input=JobSearchInput(keywords=["parallel-test"], use_mock_connectors=True),
        context=AgentContext(user_id="u-parallel-on"),
    )
    assert ctx.user_id == "u-parallel-on"


@pytest.mark.asyncio
async def test_workflow_run_reflection_loop_and_shutdown():
    from core.orchestration import ReflectionLoop
    from core.schemas import (
        ATSOptimizerInput,
        ATSOptimizerOutput,
        ReflectionInput,
        ReflectionOutput,
        ResumeBuilderInput,
        ResumeBuilderOutput,
    )

    class StubResumeAgent(BaseAgent[ResumeBuilderInput, ResumeBuilderOutput]):
        name = "resume_builder_agent"

        async def execute(self, input_data, context, memories):
            version_id = f"resume-{input_data.job_id}"
            return ResumeBuilderOutput(
                resume_version_id=version_id,
                disk_path="/tmp/resume.md",
                ats_score=0.0,
            )

    class StubATSAgent(BaseAgent[ATSOptimizerInput, ATSOptimizerOutput]):
        name = "ats_optimizer_agent"

        async def execute(self, input_data, context, memories):
            return ATSOptimizerOutput(score=0.0, passed=False)

    class StubReflectionAgent(BaseAgent[ReflectionInput, ReflectionOutput]):
        name = "reflection_agent"

        async def execute(self, input_data, context, memories):
            return ReflectionOutput(report_id="report-1", findings=[])

    registry = {
        "resume": StubResumeAgent,
        "ats": StubATSAgent,
        "reflection": StubReflectionAgent,
        "memory": StubReflectionAgent,
        "matching": StubReflectionAgent,
        "apply": StubReflectionAgent,
        "job_search": StubReflectionAgent,
    }
    engine = WorkflowEngine(agent_registry=registry)
    engine._reflection_loop = ReflectionLoop(
        resume_agent=StubResumeAgent(),
        ats_agent=StubATSAgent(),
        reflection_agent=StubReflectionAgent(),
    )
    engine.wire_default_workflow()
    assert engine._running is True

    result = await engine.run_reflection_loop(user_id="u1", job_id="j1")
    assert result.iterations == 5
    assert result.target_reached is False

    handler = engine._make_handler(
        WorkflowStep(
            name="noop",
            agent=StubResumeAgent(),
            trigger_event=EventType.JOB_FOUND,
            output_event=EventType.JOB_RANKED,
            build_input=lambda e: ResumeBuilderInput(user_id=e.aggregate_id, job_id="j1"),
        )
    )
    assert handler.__name__ == "workflow_noop"

    engine.shutdown()
    assert engine._running is False


# ---------------------------------------------------------------------------
# async_executor.py
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_async_executor_run_parallel_empty():
    executor = AsyncExecutor()
    assert await executor.run_parallel() == []


@pytest.mark.asyncio
async def test_async_executor_fire_and_forget_success():
    executor = AsyncExecutor()

    async def ok() -> str:
        return "done"

    task = executor.fire_and_forget(ok())
    result = await task
    assert result == "done"


@pytest.mark.asyncio
async def test_async_executor_fire_and_forget_failure():
    executor = AsyncExecutor()

    async def fail() -> None:
        raise RuntimeError("task boom")

    task = executor.fire_and_forget(fail())
    with pytest.raises(RuntimeError, match="task boom"):
        await task


@pytest.mark.asyncio
async def test_async_executor_fire_and_forget_cancelled():
    executor = AsyncExecutor()

    async def hang() -> None:
        await asyncio.sleep(10)

    task = executor.fire_and_forget(hang())
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


@pytest.mark.asyncio
async def test_async_executor_run_batch_partial_final_batch():
    executor = AsyncExecutor()

    async def double(n: int) -> int:
        return n * 2

    results = await executor.run_batch([1, 2, 3], double, batch_size=2)
    assert results == [2, 4, 6]


def test_get_async_executor_singleton():
    import core.execution.async_executor as ae

    ae._executor = None
    e1 = get_async_executor()
    e2 = get_async_executor()
    assert e1 is e2


# ---------------------------------------------------------------------------
# agent_logger.py line 63
# ---------------------------------------------------------------------------


def test_agent_logger_get_entries_limit():
    logger = AgentLogger("test_agent")
    for i in range(5):
        logger.log_action(f"event_{i}", output_data={"i": i})
    entries = logger.get_entries(limit=3)
    assert len(entries) == 3
    assert entries[0].event == "event_2"
    assert isinstance(entries[-1], AgentLogEntry)
