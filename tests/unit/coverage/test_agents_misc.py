"""Coverage tests for matching, cover letter, interview, ATS, apply, resume store, self-improvement."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from agents.ats_agent.cache import JobEmbeddingCache
from agents.ats_agent.storage.ats_store import ATSStore
from agents.matching_agent.engine import JobForMatch, JobMatchingScorer, ProfileForMatch
from agents.resume_agent.schemas import ATSAnalysis, JobDescriptionData, ResumeContent
from agents.resume_agent.storage.resume_store import ResumeStore
from core.base_agent import AgentContext
from core.events import EventType, get_event_bus, reset_event_bus
from core.schemas import (
    ApplyInput,
    ATSOptimizerInput,
    CoverLetterInput,
    FailureReportInput,
    InteractionLogInput,
    InterviewPrepInput,
    JobDescriptionInput,
    MatchingInput,
    SelfImprovementInput,
    UserFeedbackInput,
    UserProfileInput,
    WorkflowResultInput,
)


@pytest.fixture(autouse=True)
def clean_bus():
    reset_event_bus()
    yield
    reset_event_bus()


def test_matching_scorer_edge_cases():
    scorer = JobMatchingScorer()
    profile = ProfileForMatch(
        skills=["Python"],
        years_experience=10,
        preferred_locations=["Remote"],
        salary_min=150000,
        work_mode="remote",
        employment_type="full-time",
    )
    job = JobForMatch(
        title="Staff Engineer",
        location="Remote",
        seniority="staff",
        required_skills=[],
        nice_to_have_skills=[],
        salary_max=120000,
        work_mode="remote",
        employment_type="full-time",
    )
    score, breakdown, explanation = scorer.compute(profile, job)
    assert score >= 0
    assert "experience" in explanation.lower() or "skill" in explanation.lower()
    assert breakdown.salary_fit < 1.0

    weak_profile = ProfileForMatch(skills=[], years_experience=0)
    weak_job = JobForMatch(title="Engineer", required_skills=["Go", "Rust"], seniority="junior", location="NYC")
    weak_score, _, weak_expl = scorer.compute(weak_profile, weak_job)
    assert weak_score < 70
    assert "Limited skill" in weak_expl or "Moderate" in weak_expl


@pytest.mark.asyncio
async def test_matching_agent_resolves_from_memories():
    from agents.matching_agent import MatchingAgent

    agent = MatchingAgent()
    memories = [
        {
            "user_profile": {
                "skills": ["Python"],
                "years_experience": 4,
                "preferred_locations": ["Remote"],
                "work_mode": "remote",
            },
            "job_description": {
                "title": "mem-job",
                "company": "Acme",
                "required_skills": ["Python"],
                "nice_to_have": ["Docker"],
                "location": "Remote",
            },
        }
    ]
    output = await agent.execute(
        MatchingInput(user_id="u1", job_ids=["mem-job"], jobs=[]),
        AgentContext(user_id="u1"),
        memories,
    )
    assert output.count == 1
    assert output.scores["mem-job"] > 0


@pytest.mark.asyncio
async def test_matching_agent_string_experience_profile():
    from agents.matching_agent import MatchingAgent

    agent = MatchingAgent()
    output = await agent.run(
        MatchingInput(
            user_id="u1",
            job_ids=["j1"],
            user_profile=UserProfileInput(skills=["Java"], experience="5 years backend development"),
            jobs=[JobDescriptionInput(title="Backend", required_skills=["Java"])],
        ),
        AgentContext(user_id="u1"),
    )
    assert output.top_job_id == "j1"


@pytest.mark.asyncio
async def test_cover_letter_agent_memory_resolution():
    from agents.cover_letter_agent import CoverLetterAgent

    agent = CoverLetterAgent()
    output = await agent.execute(
        CoverLetterInput(user_id="u1", job_id="job-from-memory", num_versions=3, tone="bold"),
        AgentContext(user_id="u1"),
        [
            {
                "user_profile": {"full_name": "Jane", "skills": ["Python", "FastAPI"]},
                "job_description": {
                    "title": "Backend Engineer",
                    "company": "Acme",
                    "required_skills": ["Python"],
                    "nice_to_have": ["FastAPI"],
                },
            }
        ],
    )
    assert output.content
    assert len(output.all_versions) == 3


def test_cover_letter_generator_tones_and_high_match():
    from agents.cover_letter_agent.engine.generator import generate_cover_letter
    from agents.resume_agent.schemas import JobDescriptionData, UserProfileData

    profile = UserProfileData(full_name="Jane", skills=["Python"], experience="Backend engineer")
    job = JobDescriptionData(title="Engineer", company="Acme", required_skills=["Python"])
    for tone in ("confident", "friendly", "bold", "executive", "unknown"):
        text = generate_cover_letter(profile, job, tone=tone, match_score=80.0)
        assert "Acme" in text
    high_match = generate_cover_letter(profile, job, match_score=90.0)
    assert "maps strongly" in high_match


def test_cover_letter_scorer_failed_checks():
    from agents.cover_letter_agent.engine.scorer import CoverLetterScorer

    scorer = CoverLetterScorer()
    result = scorer.evaluate("hey!!! short", "Acme", "Engineer", [])
    assert result["passed"] is False
    assert result["issues"]


@pytest.mark.asyncio
async def test_interview_prep_agent_emits_event():
    from agents.interview_prep_agent import InterviewPrepAgent

    agent = InterviewPrepAgent()
    output = await agent.run(
        InterviewPrepInput(application_id="app-1"),
        AgentContext(user_id="u1"),
    )
    assert len(output.checklist) >= 5
    assert EventType.INTERVIEW_SCHEDULED in {e.event_type for e in get_event_bus().get_event_log()}


def test_ats_embedding_cache_hits_and_clear(sample_job):
    cache = JobEmbeddingCache()
    first = cache.get_keywords(sample_job)
    second = cache.get_keywords(sample_job)
    assert first is second

    emb1 = cache.get_embedding(sample_job)
    emb2 = cache.get_embedding(sample_job)
    assert emb1 == emb2
    cache.clear()
    assert cache.get_keywords(sample_job) is not first


@pytest.mark.asyncio
async def test_ats_store_and_agent_branches(sample_job):
    repo = AsyncMock()
    repo.insert = AsyncMock(return_value="ats-1")
    repo.list_by_resume = AsyncMock(return_value=[SimpleNamespace(score=88.0)])

    store = ATSStore(ats_repository=repo)
    analysis = ATSAnalysis(score=88.0, matched_keywords=["Python"], missing_keywords=["K8s"], suggestions=["Add K8s"])
    stored_id = await store.store_score(resume_id="r1", job_id="j1", analysis=analysis, job=sample_job)
    assert stored_id == "ats-1"
    history = await store.get_history("r1")
    assert len(history) == 1
    assert await ATSStore(ats_repository=object()).get_history("r1") == []

    from agents.ats_agent import ATSAgent

    resume_store = MagicMock()
    resume_store.load_markdown = AsyncMock(return_value=None)
    agent = ATSAgent(resume_store=resume_store, ats_store=store)
    resume = (
        "# Jane\n\n## Summary\nPython FastAPI engineer\n\n## Skills\nPython, FastAPI\n\n"
        "## Experience\n- Built APIs\n\n## Projects\n- Platform\n\n## Education\nBS"
    )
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
    assert EventType.ATS_IMPROVEMENT_SUGGESTED in {e.event_type for e in get_event_bus().get_event_log()}

    with pytest.raises(ValueError):
        ATSAgent().validate_input(ATSOptimizerInput(resume_version_id="", job_id="j1"))


@pytest.mark.asyncio
async def test_ats_agent_resolves_job_from_memory():
    from agents.ats_agent import ATSAgent

    agent = ATSAgent()
    resume = (
        "# Jane\n\n## Summary\nPython\n\n## Skills\nPython\n\n## Experience\n- Built\n\n"
        "## Projects\n- P\n\n## Education\nBS"
    )
    output = await agent.execute(
        ATSOptimizerInput(resume_version_id="r1", job_id="job1", resume_markdown=resume),
        AgentContext(user_id="u1"),
        [{"job_description": {"title": "Engineer", "description": "Python FastAPI", "required_skills": ["Python"]}}],
    )
    assert output.score >= 0


@pytest.mark.asyncio
async def test_apply_agent_branches():
    from agents.apply_agent import ApplyAgent
    from agents.apply_agent.engine.browser import BrowserAutomationEngine

    agent = ApplyAgent()
    pending = await agent.run(ApplyInput(application_id="a1", approve=False), AgentContext(user_id="u1"))
    assert pending.requires_approval is True

    submitted = await agent.run(
        ApplyInput(application_id="a2", approve=True),
        AgentContext(user_id="u1"),
    )
    assert submitted.status == "submitted"
    assert EventType.APPLICATION_SUBMITTED in {e.event_type for e in get_event_bus().get_event_log()}

    browser = AsyncMock(spec=BrowserAutomationEngine)
    browser.apply = AsyncMock(
        return_value={
            "status": "captcha_required",
            "requires_captcha": True,
            "requires_approval": True,
            "log": [{"action": "captcha_detected"}],
        }
    )
    captcha_agent = ApplyAgent(browser=browser)
    captcha = await captcha_agent.execute(
        ApplyInput(application_id="a3", approve=True, apply_url="https://example.com/apply"),
        AgentContext(user_id="u1"),
        [{"content": {"user_profile": {"full_name": "Jane"}, "resume_path": "/tmp/r.pdf"}}],
    )
    assert captcha.requires_captcha is True
    assert EventType.FAILURE in {e.event_type for e in get_event_bus().get_event_log()}

    browser.apply = AsyncMock(
        return_value={"status": "submitted", "requires_captcha": False, "requires_approval": False, "log": []}
    )
    ok = await ApplyAgent(browser=browser).run(
        ApplyInput(application_id="a4", approve=True, apply_url="https://example.com/apply"),
        AgentContext(user_id="u1"),
    )
    assert ok.status == "submitted"


@pytest.mark.asyncio
async def test_resume_store_repository_paths():
    repo = AsyncMock()
    repo.insert = AsyncMock(return_value="stored-1")
    repo.list_versions = AsyncMock(
        return_value=[
            SimpleNamespace(job_id="j2", content_markdown="# other"),
            SimpleNamespace(job_id="j1", content_markdown="# target", version=2, ats_score=80.0),
        ]
    )
    repo.find_by_id = AsyncMock(return_value=SimpleNamespace(content_markdown="# loaded"))

    vector_repo = MagicMock()
    vector_repo.upsert = MagicMock()

    store = ResumeStore(resume_repository=repo, vector_repository=vector_repo)
    resume_id = await store.store_version(
        user_id="u1",
        job_id="j1",
        resume=ResumeContent(content_markdown="# Jane\n\n## Summary\nx\n\n## Skills\na\n\n## Experience\n- b\n\n## Projects\n- c\n\n## Education\nd", version=1),
        analysis=ATSAnalysis(score=70.0),
    )
    assert resume_id == "stored-1"

    latest = await store.get_latest_version("u1", job_id="j1")
    assert latest.content_markdown == "# target"
    assert await store.load_markdown("rv-1") == "# loaded"
    assert await ResumeStore(resume_repository=object()).load_markdown("x") is None


@pytest.mark.asyncio
async def test_self_improvement_engine_branches():
    from agents.self_improvement_agent import SelfImprovementAgent
    from agents.self_improvement_agent.engine.memory_manager import reset_structured_memory_store

    reset_structured_memory_store()
    agent = SelfImprovementAgent()

    interaction_output = await agent.run(
        SelfImprovementInput(
            user_id="u1",
            interaction_log=InteractionLogInput(
                user_request="Need backend Java Spring Boot help",
                agent_response="Outlined Java architecture",
                agent_name="resume_agent",
                execution_result="partial_success",
            ),
        ),
        AgentContext(user_id="u1"),
    )
    assert interaction_output.memory_update.new_memories

    feedback_output = await agent.run(
        SelfImprovementInput(
            user_id="u1",
            user_feedback=UserFeedbackInput(
                message="Keep responses concise and professional style please",
                sentiment="positive",
                category="style",
            ),
        ),
        AgentContext(user_id="u1"),
    )
    memory_types = {m.get("type") for m in feedback_output.memory_update.new_memories + feedback_output.memory_update.updated_memories}
    assert "behavior" in memory_types or feedback_output.reflection.summary

    planner_output = await agent.run(
        SelfImprovementInput(
            user_id="u1",
            workflow_result=WorkflowResultInput(
                workflow="job_application_pipeline",
                result="unknown_status",
                issues=["rate limit on connector"],
            ),
            failure_report=FailureReportInput(
                component="n8n",
                reason="timeout on webhook",
                impact="workflow stalled",
                fix_suggestion="Add error trigger workflow for operational alerting",
            ),
            user_feedback=UserFeedbackInput(
                message="Resume needs better keyword alignment for backend roles",
                sentiment="negative",
            ),
        ),
        AgentContext(user_id="u1"),
    )
    agents = planner_output.improvement_plan.agents
    assert "n8n" in agents or "job_search_agent" in agents or "resume_agent" in agents

    reflect_payload = await agent.reflect(
        AgentContext(user_id="u1"),
        SelfImprovementInput(user_id="u1"),
        planner_output,
    )
    assert reflect_payload["agent"] == "self_improvement_agent"
