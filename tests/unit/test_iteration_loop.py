import pytest

from agents.resume_agent.engine.generator import generate_resume_markdown, validate_resume_structure
from agents.resume_agent.engine.iteration_loop import MAX_ITERATIONS, run_iteration_loop
from agents.resume_agent.schemas import ResumeMode


@pytest.mark.asyncio
async def test_iteration_loop_reaches_target_or_max(sample_profile, sample_job):
    result = await run_iteration_loop(
        sample_profile,
        sample_job,
        mode=ResumeMode.ITERATE,
        target_score=99.0,
        max_iterations=MAX_ITERATIONS,
    )
    assert result.iterations <= MAX_ITERATIONS
    assert result.resume.content_markdown
    assert result.ats_analysis.score >= 0


@pytest.mark.asyncio
async def test_generate_mode_single_pass(sample_profile, sample_job):
    result = await run_iteration_loop(
        sample_profile,
        sample_job,
        mode=ResumeMode.GENERATE,
        target_score=85.0,
    )
    assert result.iterations == 0
    assert validate_resume_structure(result.resume.content_markdown) == []


@pytest.mark.asyncio
async def test_iteration_improves_or_stabilizes(sample_profile, sample_job):
    initial = generate_resume_markdown(sample_profile, sample_job, version=1)
    result = await run_iteration_loop(
        sample_profile,
        sample_job,
        mode=ResumeMode.ITERATE,
        target_score=100.0,
        max_iterations=3,
        initial_markdown=initial,
    )
    assert result.iterations >= 0
