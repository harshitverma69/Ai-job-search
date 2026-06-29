import pytest

from agents.matching_agent.engine import JobForMatch, JobMatchingScorer, ProfileForMatch


def test_matching_scorer_strong_skill_overlap():
    scorer = JobMatchingScorer()
    profile = ProfileForMatch(skills=["Python", "FastAPI", "MongoDB"], years_experience=5)
    job = JobForMatch(
        title="Backend Engineer",
        company="Acme",
        required_skills=["Python", "FastAPI"],
        nice_to_have_skills=["MongoDB"],
        seniority="senior",
    )
    score, breakdown, explanation = scorer.compute(profile, job)
    assert score >= 70.0
    assert breakdown.skill_overlap >= 0.7
    assert "skill" in explanation.lower()


def test_matching_scorer_weak_overlap():
    scorer = JobMatchingScorer()
    profile = ProfileForMatch(skills=["Java"], years_experience=1)
    job = JobForMatch(
        title="ML Engineer",
        required_skills=["Python", "TensorFlow", "PyTorch"],
        seniority="senior",
    )
    score, _, explanation = scorer.compute(profile, job)
    assert score < 60.0
    assert explanation


@pytest.mark.asyncio
async def test_matching_agent_ranks_by_score():
    from core.base_agent import AgentContext
    from core.schemas import JobDescriptionInput, MatchingInput, UserProfileInput

    from agents.matching_agent import MatchingAgent

    agent = MatchingAgent()
    output = await agent.run(
        MatchingInput(
            user_id="u1",
            job_ids=["j1", "j2"],
            user_profile=UserProfileInput(skills=["Python", "FastAPI", "Docker"]),
            jobs=[
                JobDescriptionInput(
                    title="Backend",
                    required_skills=["Python", "FastAPI"],
                ),
                JobDescriptionInput(
                    title="Frontend",
                    required_skills=["React", "TypeScript"],
                ),
            ],
        ),
        AgentContext(user_id="u1"),
    )
    assert output.top_job_id == "j1"
    assert output.scores["j1"] > output.scores["j2"]
