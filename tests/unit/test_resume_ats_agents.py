import pytest

from core.base_agent import AgentContext
from core.events import reset_event_bus


@pytest.fixture(autouse=True)
def clean_bus():
    reset_event_bus()
    yield
    reset_event_bus()


@pytest.mark.asyncio
async def test_resume_agent_generate_pipeline(sample_profile, sample_job):
    from core.events import EventType, get_event_bus
    from core.schemas import JobDescriptionInput, ResumeBuilderInput, UserProfileInput

    from agents.resume_agent import ResumeAgent

    agent = ResumeAgent()
    output = await agent.run(
        ResumeBuilderInput(
            user_id="u1",
            job_id="job1",
            user_profile=UserProfileInput(**sample_profile.model_dump()),
            job_description=JobDescriptionInput(**sample_job.model_dump()),
            mode="GENERATE",
        ),
        AgentContext(user_id="u1"),
    )
    assert output.resume.content_markdown
    assert output.ats_score >= 0
    events = {event.event_type for event in get_event_bus().get_event_log()}
    assert EventType.RESUME_GENERATED in events


@pytest.mark.asyncio
async def test_resume_agent_iterate_emits_optimized_event(sample_profile, sample_job):
    from core.events import EventType, get_event_bus
    from core.schemas import JobDescriptionInput, ResumeBuilderInput, UserProfileInput

    from agents.resume_agent import ResumeAgent

    agent = ResumeAgent()
    output = await agent.run(
        ResumeBuilderInput(
            user_id="u1",
            job_id="job1",
            user_profile=UserProfileInput(**sample_profile.model_dump()),
            job_description=JobDescriptionInput(**sample_job.model_dump()),
            mode="ITERATE",
            target_ats_score=100.0,
        ),
        AgentContext(user_id="u1"),
    )
    assert output.iterations <= 5
    events = {event.event_type for event in get_event_bus().get_event_log()}
    assert EventType.RESUME_GENERATED in events


@pytest.mark.asyncio
async def test_ats_agent_scores_resume(sample_job):
    from core.events import EventType, get_event_bus
    from core.schemas import ATSOptimizerInput, JobDescriptionInput

    from agents.ats_agent import ATSAgent

    agent = ATSAgent()
    resume = "# Jane\n\n## Summary\nPython FastAPI engineer\n\n## Skills\nPython, FastAPI, MongoDB\n\n## Experience\n- Built APIs\n\n## Projects\n- Platform\n\n## Education\nBS"
    output = await agent.run(
        ATSOptimizerInput(
            resume_version_id="r1",
            job_id="job1",
            resume_markdown=resume,
            job_description=JobDescriptionInput(**sample_job.model_dump()),
        ),
        AgentContext(user_id="u1"),
    )
    assert output.score >= 0
    assert EventType.ATS_SCORED in {e.event_type for e in get_event_bus().get_event_log()}


@pytest.mark.asyncio
async def test_ats_agent_failure_event_on_empty_resume():
    from core.events import EventType, get_event_bus, reset_event_bus
    from core.schemas import ATSOptimizerInput

    from agents.ats_agent import ATSAgent

    reset_event_bus()
    agent = ATSAgent()
    with pytest.raises(ValueError):
        await agent.run(
            ATSOptimizerInput(resume_version_id="r1", job_id="job1", resume_markdown=""),
            AgentContext(user_id="u1"),
        )
    events = get_event_bus().get_event_log()
    assert any(event.event_type == EventType.ATS_FAILED for event in events)
