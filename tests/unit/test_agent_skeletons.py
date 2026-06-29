import pytest

from core.base_agent import AgentContext
from core.events import EventType, get_event_bus, reset_event_bus
from core.schemas import (
    ApplyInput,
    ATSOptimizerInput,
    CoverLetterInput,
    JobDescriptionInput,
    JobSearchInput,
    MatchingInput,
    MemoryInput,
    ReflectionInput,
    ResumeBuilderInput,
    UserProfileInput,
)
from agents.apply_agent import ApplyAgent
from agents.ats_agent import ATSAgent
from agents.cover_letter_agent import CoverLetterAgent
from agents.job_search_agent import JobSearchAgent
from agents.matching_agent import MatchingAgent
from agents.memory_agent import MemoryAgent
from agents.reflection_agent import ReflectionAgent
from agents.resume_agent import ResumeAgent


class StubJobStore:
    async def store_jobs(self, jobs):
        return [f"id-{i}" for i, _ in enumerate(jobs)]

    async def load_known_fingerprints(self, limit: int = 200):
        return set()


@pytest.fixture(autouse=True)
def clean():
    reset_event_bus()
    yield
    reset_event_bus()


def _agent_cases():
    return [
        (
            JobSearchAgent(job_store=StubJobStore()),
            JobSearchInput(keywords=["Engineer"], use_mock_connectors=True),
            {EventType.JOB_FOUND, EventType.JOB_FILTERED},
        ),
        (MatchingAgent(), MatchingInput(user_id="u1", job_ids=["j1"]), {EventType.JOB_RANKED}),
        (
            ResumeAgent(),
            ResumeBuilderInput(
                user_id="u1",
                job_id="j1",
                user_profile=UserProfileInput(
                    full_name="Jane Doe",
                    skills=["Python", "FastAPI"],
                    experience="Built APIs",
                    education="B.S. Computer Science",
                ),
                job_description=JobDescriptionInput(
                    title="Backend Engineer",
                    company="Acme",
                    description="Python FastAPI MongoDB backend services",
                    required_skills=["Python", "FastAPI"],
                ),
                mode="GENERATE",
            ),
            {EventType.RESUME_GENERATED},
        ),
        (
            ATSAgent(),
            ATSOptimizerInput(
                resume_version_id="r1",
                job_id="j1",
                resume_markdown=(
                    "# Jane\n\n## Summary\nPython engineer\n\n## Skills\nPython\n\n"
                    "## Experience\n- Built APIs\n\n## Projects\n- Platform\n\n## Education\nBS"
                ),
                job_description=JobDescriptionInput(
                    title="Backend Engineer",
                    description="Python FastAPI",
                    required_skills=["Python"],
                ),
            ),
            {EventType.ATS_SCORED},
        ),
        (CoverLetterAgent(), CoverLetterInput(user_id="u1", job_id="j1"), {EventType.COVER_LETTER_CREATED}),
        (ApplyAgent(), ApplyInput(application_id="a1", approve=True), {EventType.APPLICATION_SUBMITTED}),
        (MemoryAgent(), MemoryInput(user_id="u1", query="test"), {EventType.MEMORY_UPDATED}),
        (
            ReflectionAgent(),
            ReflectionInput(user_id="u1", task_type="test", resource_id="r1"),
            {EventType.REFLECTION_COMPLETED},
        ),
    ]


AGENT_CASES = _agent_cases()


@pytest.mark.asyncio
@pytest.mark.parametrize("agent,input_data,expected_events", AGENT_CASES, ids=[c[0].name for c in AGENT_CASES])
async def test_agent_skeleton_emits_events(agent, input_data, expected_events):
    ctx = AgentContext(user_id="u1")
    output = await agent.run(input_data, ctx)
    assert output is not None
    assert agent.last_execution_log is not None
    assert agent.last_execution_log.success is True
    emitted = {e.event_type for e in get_event_bus().get_event_log()}
    assert expected_events.issubset(emitted)


@pytest.mark.asyncio
async def test_apply_agent_pending_without_approval():
    agent = ApplyAgent()
    output = await agent.run(ApplyInput(application_id="a1", approve=False), AgentContext(user_id="u1"))
    assert output.requires_approval is True
    events = {e.event_type for e in get_event_bus().get_event_log()}
    assert EventType.APPLICATION_SUBMITTED not in events
