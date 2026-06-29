import pytest

from core.base_agent import AgentContext, BaseAgent
from core.events import EventType, get_event_bus, reset_event_bus
from core.orchestration import ReflectionLoop, WorkflowEngine
from core.schemas import (
    ATSOptimizerInput,
    ATSOptimizerOutput,
    JobSearchInput,
    ReflectionInput,
    ReflectionOutput,
    ResumeBuilderInput,
    ResumeBuilderOutput,
)
from agents.job_search_agent import JobSearchAgent


class StubJobStore:
    async def store_jobs(self, jobs):
        return [f"id-{i}" for i, _ in enumerate(jobs)]

    async def load_known_fingerprints(self, limit: int = 200):
        return set()


class StubResumeAgent(BaseAgent[ResumeBuilderInput, ResumeBuilderOutput]):
    name = "resume_builder_agent"

    async def execute(self, input_data, context, memories):
        version_id = f"resume-{input_data.job_id}"
        await self.emit_event(
            EventType.RESUME_GENERATED,
            input_data.job_id,
            "resume",
            {"resume_version_id": version_id, "job_id": input_data.job_id},
            context,
        )
        return ResumeBuilderOutput(resume_version_id=version_id, disk_path="/tmp/resume.md", ats_score=0.0)


class StubATSAgent(BaseAgent[ATSOptimizerInput, ATSOptimizerOutput]):
    name = "ats_optimizer_agent"

    async def execute(self, input_data, context, memories):
        await self.emit_event(
            EventType.ATS_SCORED,
            input_data.resume_version_id,
            "ats",
            {"score": 0.0},
            context,
        )
        return ATSOptimizerOutput(score=0.0, passed=False)


class StubReflectionAgent(BaseAgent[ReflectionInput, ReflectionOutput]):
    name = "reflection_agent"

    async def execute(self, input_data, context, memories):
        await self.emit_event(
            EventType.REFLECTION_COMPLETED,
            input_data.resource_id,
            "reflection",
            {},
            context,
        )
        return ReflectionOutput(report_id="report-1", findings=[])


@pytest.fixture(autouse=True)
def clean():
    reset_event_bus()
    yield
    reset_event_bus()


def _workflow_registry():
    from agents import get_agent_registry

    registry = get_agent_registry().copy()
    registry["job_search"] = lambda: JobSearchAgent(job_store=StubJobStore())
    registry["resume"] = StubResumeAgent
    registry["ats"] = StubATSAgent
    registry["reflection"] = StubReflectionAgent
    return registry


@pytest.mark.asyncio
async def test_workflow_engine_wires_and_runs_pipeline():
    engine = WorkflowEngine(agent_registry=_workflow_registry())
    engine.wire_default_workflow()
    ctx = await engine.start_pipeline(
        user_id="user-1",
        job_search_input=JobSearchInput(
            keywords=["Engineer", "workflow-pipeline-test"],
            use_mock_connectors=True,
        ),
    )
    events = get_event_bus().get_event_log(limit=500)
    types = {e.event_type for e in events}
    assert EventType.JOB_RANKED in types
    assert EventType.RESUME_GENERATED in types
    assert EventType.MEMORY_UPDATED in types
    assert ctx.user_id == "user-1"
    engine.shutdown()


@pytest.mark.asyncio
async def test_reflection_loop_respects_max_iterations():
    loop = ReflectionLoop(
        resume_agent=StubResumeAgent(),
        ats_agent=StubATSAgent(),
        reflection_agent=StubReflectionAgent(),
    )
    result = await loop.run(user_id="user-1", job_id="job-1")
    assert result.iterations == 5
    assert result.target_reached is False


@pytest.mark.asyncio
async def test_reflection_loop_stops_at_target():
    class HighScoreATSAgent(StubATSAgent):
        async def execute(self, input_data, context, memories):
            await self.emit_event(
                EventType.ATS_SCORED,
                input_data.resume_version_id,
                "ats",
                {"score": 98.0},
                context,
            )
            return ATSOptimizerOutput(score=98.0, passed=True)

    loop = ReflectionLoop(
        resume_agent=StubResumeAgent(),
        ats_agent=HighScoreATSAgent(),
        reflection_agent=StubReflectionAgent(),
    )
    result = await loop.run(user_id="user-1", job_id="job-1", context=AgentContext(user_id="user-1"))
    assert result.target_reached is True
    assert result.iterations == 1
