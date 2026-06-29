import pytest

from agents.cover_letter_agent.engine import CoverLetterScorer, generate_cover_letter
from agents.resume_agent.schemas import JobDescriptionData, UserProfileData


def test_generate_cover_letter_truth_preserving(sample_profile, sample_job):
    content = generate_cover_letter(sample_profile, sample_job, tone="professional")
    assert sample_job.company in content
    assert sample_job.title in content
    assert sample_profile.full_name in content
    assert "Python" in content


def test_cover_letter_scorer_rates_personalized_content(sample_profile, sample_job):
    content = generate_cover_letter(sample_profile, sample_job, tone="professional")
    scorer = CoverLetterScorer()
    result = scorer.evaluate(
        content,
        sample_job.company,
        sample_job.title,
        sample_job.required_skills,
    )
    assert result["overall_score"] >= 65
    assert result["scores"]["personalization"] >= 85


@pytest.mark.asyncio
async def test_cover_letter_agent_multi_version(sample_profile, sample_job):
    from core.base_agent import AgentContext
    from core.schemas import CoverLetterInput, JobDescriptionInput, UserProfileInput

    from agents.cover_letter_agent import CoverLetterAgent

    agent = CoverLetterAgent()
    output = await agent.run(
        CoverLetterInput(
            user_id="u1",
            job_id="job1",
            user_profile=UserProfileInput(**sample_profile.model_dump()),
            job_description=JobDescriptionInput(**sample_job.model_dump()),
            num_versions=2,
        ),
        AgentContext(user_id="u1"),
    )
    assert output.cover_letter_id
    assert output.content
    assert len(output.all_versions) == 2
    assert output.total_score > 0
