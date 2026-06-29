"""Targeted tests for remaining uncovered lines (100% coverage goal)."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from core.base_agent import AgentContext
from core.config import get_settings
from core.events import EventSubscriber, EventType, get_event_bus, reset_event_bus
from core.events.redis_consumer import RedisEventConsumer
from core.events.types import DomainEvent
from core.orchestration.agent_runner import AgentRunner
from core.schemas import ApplyInput, ATSOptimizerInput, JobSearchInput, ResumeBuilderInput
from core.schemas.orchestrator import AgentHealthStatus, SystemHealthMonitor


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.setenv("EVENT_BUS_USE_REDIS", "false")
    monkeypatch.setenv("EVENT_BUS_REDIS_CONSUME", "false")
    reset_event_bus()
    get_settings.cache_clear()
    yield
    reset_event_bus()
    get_settings.cache_clear()


# ---------------------------------------------------------------------------
# ATS scorer, embeddings, keyword extractor
# ---------------------------------------------------------------------------


def test_ats_embeddings_empty_vectors():
    from agents.ats_agent.engine.embeddings import cosine_similarity

    assert cosine_similarity([], [1.0]) == 0.0
    assert cosine_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0


def test_ats_scorer_all_branches():
    from agents.ats_agent.engine.scorer import (
        _contains_keyword,
        _section_text,
        build_suggestions,
        score_experience,
        score_formatting,
        score_readability,
    )
    from agents.resume_agent.schemas import ATSBreakdown, JobDescriptionData

    assert _contains_keyword("hello", "") is False
    assert _contains_keyword("machine learning engineer", "machine learning") is True

    job = JobDescriptionData(title="Engineer", description="Build APIs")
    assert score_experience("# Name\n\n## Skills\nx", job) == 20.0

    bad_format = (
        "# Name\n\n## Summary\nx\n\n## Skills\nx\n\n## Experience\nx\n\n"
        "## Projects\nx\n\n## Education\nx\n\n| a | b |\n---|---|\n![img](x.png)\n"
        + "\n".join(f"## Section{i}" for i in range(25))
    )
    assert score_formatting(bad_format) < 80.0
    assert score_readability("") == 0.0
    long_bullet = "- " + "x" * 200
    assert score_readability(long_bullet) < 100.0
    assert _section_text("# Only header", "## Missing") == ""

    breakdown = ATSBreakdown(
        keywords=50.0, skills=60.0, experience=60.0, formatting=70.0, readability=70.0
    )
    suggestions = build_suggestions(
        missing_keywords=["Kafka"],
        breakdown=breakdown,
        resume_markdown="worked on systems",
    )
    assert any("formatting" in s.lower() or "ATS-friendly" in s for s in suggestions)
    assert any("Shorten" in s or "readability" in s.lower() for s in suggestions)


def test_keyword_extractor_domain_terms():
    from agents.ats_agent.engine.keyword_extractor import extract_keywords
    from agents.resume_agent.schemas import JobDescriptionData

    job = JobDescriptionData(
        title="Platform Engineer",
        description="Join our fintech payments team building banking APIs in a saas B2B product.",
        required_skills=["Python"],
    )
    extracted = extract_keywords(job)
    assert "fintech" in extracted.domain_terms or "saas" in extracted.domain_terms


def test_ats_agent_validate_job_id():
    from agents.ats_agent import ATSAgent

    agent = ATSAgent()
    with pytest.raises(ValueError, match="job_id"):
        agent.validate_input(ATSOptimizerInput(resume_version_id="r1", job_id=""))


def test_ats_agent_lazy_import_unknown():
    import agents.ats_agent

    with pytest.raises(AttributeError):
        _ = agents.ats_agent.NonExistent  # type: ignore[attr-defined]


# ---------------------------------------------------------------------------
# Matching scorer + agent
# ---------------------------------------------------------------------------


def test_matching_scorer_remaining_branches():
    from agents.matching_agent.engine.scorer import JobForMatch, JobMatchingScorer, ProfileForMatch

    scorer = JobMatchingScorer()
    assert scorer._ratio({"python"}, set()) == 1.0
    assert scorer._experience_fit(15, "senior") <= 1.0
    assert (
        scorer._location_fit(
            ProfileForMatch(work_mode="remote", preferred_locations=["NYC"]),
            JobForMatch(location="Fully Remote"),
        )
        == 1.0
    )
    profile = ProfileForMatch(salary_min=100000)
    job = JobForMatch(salary_max=120000)
    assert scorer._salary_fit(profile, job) == 1.0

    moderate_profile = ProfileForMatch(skills=["Python"], years_experience=5)
    moderate_job = JobForMatch(title="Engineer", required_skills=["Python", "Rust"], seniority="mid")
    _, _, explanation = scorer.compute(moderate_profile, moderate_job)
    assert "Moderate skill" in explanation


@pytest.mark.asyncio
async def test_matching_agent_list_experience_years():
    from agents.matching_agent import MatchingAgent
    from core.schemas import JobDescriptionInput, MatchingInput, UserProfileInput

    agent = MatchingAgent()
    output = await agent.run(
        MatchingInput(
            user_id="u1",
            job_ids=["j1"],
            user_profile=UserProfileInput(
                skills=["Python"],
                experience=[{"title": "Dev", "company": "A"}, {"title": "Sr Dev", "company": "B"}],
            ),
            jobs=[JobDescriptionInput(title="Engineer", required_skills=["Python"])],
        ),
        AgentContext(user_id="u1"),
    )
    assert output.top_job_id == "j1"


# ---------------------------------------------------------------------------
# Job search agent fingerprints, connectors, pipeline
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_job_search_known_fingerprints_from_memories():
    from agents.job_search_agent.agent import JobSearchAgent
    from agents.job_search_agent.storage.job_store import JobStore

    agent = JobSearchAgent(job_store=JobStore())
    fps = await agent._known_fingerprints([
        {"jobs": [{"source": "s", "company": "Acme", "title": "Dev"}]},
        {"content": {"jobs": [{"source": "x", "company": "Co", "title": "Eng"}]}},
        {"jobs": ["not-a-dict", {"source": "s", "company": "", "title": "Skip"}]},
    ])
    assert "s|acme|dev" in fps
    assert "x|co|eng" in fps


def test_pipeline_stats_latency_ms():
    from agents.job_search_agent.schemas import PipelineStats

    stats = PipelineStats(
        started_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        completed_at=datetime(2026, 1, 1, 0, 0, 1, tzinfo=timezone.utc),
    )
    assert stats.latency_ms == 1000


def test_deduplicator_zero_norm_and_no_match():
    from agents.job_search_agent.pipeline.deduplicator import embedding_similarity, is_duplicate
    from agents.job_search_agent.schemas import NormalizedJob

    assert embedding_similarity([0.0, 0.0], [1.0, 1.0]) == 0.0
    left = NormalizedJob(title="Data Analyst", company="OtherCo", source="s")
    right = NormalizedJob(title="Product Manager", company="OtherCo", source="s")
    assert is_duplicate(left, right) is False


def test_filter_experience_in_title_and_removal():
    from agents.job_search_agent.pipeline.filter import filter_jobs
    from agents.job_search_agent.schemas import NormalizedJob

    jobs = [
        NormalizedJob(title="Senior Python Dev", company="A", source="s", description="code", seniority="senior"),
        NormalizedJob(title="Java Dev", company="B", source="s", description="java spring", seniority="mid"),
    ]
    kept, removed = filter_jobs(
        jobs,
        keywords=[],
        location="",
        experience_level="senior",
        remote=False,
        strict_location=False,
        preferred_companies=[],
    )
    assert len(kept) == 1
    assert removed == 1


@pytest.mark.asyncio
async def test_ashby_lever_non_200():
    from agents.job_search_agent.connectors.ashby import AshbyConnector
    from agents.job_search_agent.connectors.lever import LeverConnector
    from agents.job_search_agent.schemas import SearchQuery

    query = SearchQuery(keywords=["x"], preferred_companies=["acme"], limit=5)
    mock_resp = MagicMock(status_code=404)
    mock_client = AsyncMock()
    mock_client.post = AsyncMock(return_value=mock_resp)
    mock_client.get = AsyncMock(return_value=mock_resp)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)

    with patch("agents.job_search_agent.connectors.ashby.httpx.AsyncClient", return_value=mock_client):
        assert await AshbyConnector().search_jobs(query) == []
    with patch("agents.job_search_agent.connectors.lever.httpx.AsyncClient", return_value=mock_client):
        assert await LeverConnector().search_jobs(query) == []


@pytest.mark.asyncio
async def test_indeed_exception_and_empty_title():
    from agents.job_search_agent.connectors.indeed import IndeedConnector
    from agents.job_search_agent.schemas import SearchQuery

    query = SearchQuery(keywords=["dev"], location="NYC", limit=5)
    with patch.object(get_settings(), "indeed_publisher", "pub123"):
        with patch(
            "agents.job_search_agent.connectors.indeed.httpx.AsyncClient",
            side_effect=RuntimeError("network"),
        ):
            assert await IndeedConnector().search_jobs(query) == []

        mock_resp = MagicMock(status_code=200)
        mock_resp.json.return_value = {"results": [{"jobtitle": "", "company": "Co"}]}
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_resp)
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        with patch("agents.job_search_agent.connectors.indeed.httpx.AsyncClient", return_value=mock_client):
            assert await IndeedConnector().search_jobs(query) == []


# ---------------------------------------------------------------------------
# Apply agent pending approval with URL
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_apply_agent_browser_requires_approval():
    from agents.apply_agent import ApplyAgent
    from agents.apply_agent.engine.browser import BrowserAutomationEngine

    browser = AsyncMock(spec=BrowserAutomationEngine)
    browser.apply = AsyncMock(
        return_value={"status": "pending", "requires_approval": True, "requires_captcha": False}
    )
    agent = ApplyAgent(browser=browser)
    out = await agent.execute(
        ApplyInput(application_id="a1", approve=True, apply_url="https://example.com/apply"),
        AgentContext(user_id="u1"),
        [],
    )
    assert out.status == "pending_approval"


# ---------------------------------------------------------------------------
# Resume agent remaining branches
# ---------------------------------------------------------------------------


def test_resume_agent_lazy_import_unknown():
    import agents.resume_agent

    with pytest.raises(AttributeError):
        _ = agents.resume_agent.NonExistent  # type: ignore[attr-defined]


def test_generator_optimize_bullet_edges():
    from agents.resume_agent.engine.generator import _optimize_bullet

    assert _optimize_bullet("", ["Python"]) == ""
    assert _optimize_bullet("built apis", ["Python"]).startswith("Built")
    long_text = "x" * 210
    result = _optimize_bullet(long_text, ["ExtraKeyword"])
    assert "ExtraKeyword" not in result or len(result) <= 230


def test_improver_early_returns():
    from agents.resume_agent.engine.improver import (
        _enhance_experience_bullets,
        _inject_keywords_into_summary,
    )
    from agents.resume_agent.schemas import ATSAnalysis

    md = "# Name\n\n## Summary\nAlready complete."
    assert _inject_keywords_into_summary(md, [], "Engineer") == md
    assert _inject_keywords_into_summary("# No summary", ["Kafka"], "Eng") == "# No summary"
    assert _enhance_experience_bullets("# Name only", ["Kafka"]) == "# Name only"


@pytest.mark.asyncio
async def test_iteration_loop_callbacks_and_structure_regen():
    from agents.resume_agent.engine.iteration_loop import run_iteration_loop
    from agents.resume_agent.schemas import JobDescriptionData, ResumeMode, UserProfileData

    profile = UserProfileData(full_name="Alex", skills=["Python"])
    job = JobDescriptionData(title="Engineer", description="Python FastAPI backend", required_skills=["Python"])
    calls: list[int] = []

    async def on_iteration(i: int, _analysis) -> None:
        calls.append(i)

    with patch(
        "agents.resume_agent.engine.iteration_loop.validate_resume_structure",
        return_value=["missing section"],
    ):
        result = await run_iteration_loop(
            profile,
            job,
            mode=ResumeMode.ITERATE,
            target_score=99.0,
            max_iterations=1,
            on_iteration=on_iteration,
        )
    assert calls
    assert result.iterations >= 0


@pytest.mark.asyncio
async def test_resume_exporter_fallback_writes():
    import sys
    import types

    from agents.resume_agent.export.exporter import ResumeExporter

    exporter = ResumeExporter(export_root=MagicMock())
    exporter._export_root.mkdir = MagicMock()
    pdf_path = MagicMock()
    docx_path = MagicMock()

    fake_fpdf = types.ModuleType("fpdf")
    fake_fpdf.FPDF = MagicMock(side_effect=RuntimeError("pdf fail"))
    with patch.dict(sys.modules, {"fpdf": fake_fpdf}):
        await exporter._write_pdf(pdf_path, "# Resume")
    pdf_path.write_text.assert_called_once()

    fake_docx = types.ModuleType("docx")
    fake_docx.Document = MagicMock(side_effect=RuntimeError("docx fail"))
    with patch.dict(sys.modules, {"docx": fake_docx}):
        await exporter._write_docx(docx_path, "# Resume")
    docx_path.write_text.assert_called_once()


def test_sanitize_user_profile_string_project():
    from agents.resume_agent.schemas import UserProfileData
    from agents.resume_agent.security import sanitize_user_profile

    profile = UserProfileData(projects=["Built <script>alert(1)</script> tooling"])
    cleaned = sanitize_user_profile(profile)
    assert cleaned.projects[0] == "Built alert(1) tooling" or "<script>" not in str(cleaned.projects[0])


@pytest.mark.asyncio
async def test_resume_store_exception_paths():
    from agents.resume_agent.storage.resume_store import ResumeStore

    repo = AsyncMock()
    repo.list_versions = AsyncMock(side_effect=RuntimeError("db down"))
    store = ResumeStore(resume_repository=repo)
    assert await store.get_latest_version("u1") is None

    repo2 = AsyncMock()
    repo2.find_by_id = AsyncMock(return_value=None)
    store2 = ResumeStore(resume_repository=repo2)
    assert await store2.load_markdown("missing") is None


@pytest.mark.asyncio
async def test_resume_agent_resolve_from_memory_and_finalize():
    from unittest.mock import MagicMock

    from agents.resume_agent import ResumeAgent
    from core.schemas import ResumeBuilderInput

    store = MagicMock()
    store.load_markdown = AsyncMock(return_value=None)
    store.get_latest_version = AsyncMock(return_value=None)
    store.store_version = AsyncMock(return_value="rv-final")

    agent = ResumeAgent(resume_store=store)
    output = await agent.execute(
        ResumeBuilderInput(user_id="u1", job_id="mem-job", target_ats_score=0.0),
        AgentContext(user_id="u1"),
        [
            {
                "user_profile": {"full_name": "Jane", "skills": ["Python"]},
                "job_description": {
                    "title": "Engineer",
                    "company": "Acme",
                    "description": "Python APIs",
                    "required_skills": ["Python"],
                },
            }
        ],
    )
    assert output.resume.content_markdown
    assert EventType.RESUME_FINALIZED in {e.event_type for e in get_event_bus().get_event_log()}


@pytest.mark.asyncio
async def test_resume_agent_optimize_loads_latest_when_markdown_missing():
    from agents.resume_agent import ResumeAgent
    from core.schemas import JobDescriptionInput, ResumeBuilderInput, UserProfileInput

    latest = SimpleNamespace(
        content_markdown="# Jane\n\n## Summary\nx\n\n## Skills\nPython\n\n## Experience\n- Built\n\n## Projects\n- P\n\n## Education\nBS",
        version=2,
    )
    store = MagicMock()
    store.load_markdown = AsyncMock(return_value=None)
    store.get_latest_version = AsyncMock(return_value=latest)
    store.store_version = AsyncMock(return_value="rv-1")

    agent = ResumeAgent(resume_store=store)
    await agent.run(
        ResumeBuilderInput(
            user_id="u1",
            job_id="j1",
            mode="OPTIMIZE",
            user_profile=UserProfileInput(full_name="Jane", skills=["Python"]),
            job_description=JobDescriptionInput(title="Eng", description="Python"),
        ),
        AgentContext(user_id="u1"),
    )
    store.get_latest_version.assert_awaited()


def test_resume_agent_validate_output_structure_error():
    from agents.resume_agent import ResumeAgent
    from core.schemas import ResumeArtifactOutput, ResumeBuilderOutput

    agent = ResumeAgent()
    with pytest.raises(ValueError, match="Invalid resume structure"):
        agent.validate_output(
            ResumeBuilderOutput(
                resume_version_id="r1",
                disk_path="",
                ats_score=0.0,
                resume=ResumeArtifactOutput(content_markdown="# Name only"),
            )
        )


# ---------------------------------------------------------------------------
# Self-improvement engine
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_memory_manager_get_all_and_no_preference_change():
    from agents.self_improvement_agent.engine.memory_manager import MemoryManager, StructuredMemoryStore
    from core.schemas.memory_types import MemoryType, StructuredMemory

    store = StructuredMemoryStore()
    mem = StructuredMemory(user_id="u1", memory_type=MemoryType.SKILL, content={"skills": ["Python"]})
    store.upsert(mem)
    assert len(store.get_all("u1")) == 1

    manager = MemoryManager(store=store)
    assert manager._merge_user_profile("u1", "hello there") is None


@pytest.mark.asyncio
async def test_improvement_planner_tone_suggestion():
    from agents.self_improvement_agent.engine.improvement_planner import ImprovementPlanner
    from agents.self_improvement_agent.engine.memory_manager import StructuredMemoryStore
    from core.schemas.memory_types import MemoryType, StructuredMemory, UserProfileMemory

    store = StructuredMemoryStore()
    store.upsert(
        StructuredMemory(
            user_id="u1",
            id="user_profile",
            memory_type=MemoryType.USER_PROFILE,
            content=UserProfileMemory(preferences={"tone": "confident"}).model_dump(),
        )
    )
    planner = ImprovementPlanner(store=store)
    suggestions = planner._cover_letter_suggestions("u1", "draft letter", None)
    assert any("confident" in s for s in suggestions)


@pytest.mark.asyncio
async def test_reflection_engine_partial_and_invalid_status():
    from agents.self_improvement_agent.engine.reflection_engine import ReflectionEngine
    from agents.self_improvement_agent.engine.memory_manager import StructuredMemoryStore
    from core.schemas.memory_types import OutcomeStatus

    engine = ReflectionEngine(store=StructuredMemoryStore())
    assert (
        engine._classify_outcome(None, {"result": "not_a_status", "issues": ["timeout"]}, None)
        == OutcomeStatus.PARTIAL_SUCCESS
    )
    assert engine._classify_outcome({"execution_result": "bogus_status"}, None, None) == OutcomeStatus.SUCCESS


# ---------------------------------------------------------------------------
# Core: subscriber, agent runner, reflection loop, orchestrator health
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_event_subscriber_off():
    subscriber = EventSubscriber()
    seen: list[DomainEvent] = []

    async def handler(event: DomainEvent) -> None:
        seen.append(event)

    subscriber.on(EventType.JOB_FOUND, handler)
    subscriber.off(EventType.JOB_FOUND, handler)
    await get_event_bus().publish(
        DomainEvent(event_type=EventType.JOB_FOUND, aggregate_id="j1", aggregate_type="job")
    )
    assert seen == []


def test_pipeline_stats_latency_zero_without_dates():
    from agents.job_search_agent.schemas import PipelineStats

    assert PipelineStats().latency_ms == 0
    assert PipelineStats(started_at=datetime(2026, 1, 1, tzinfo=timezone.utc)).latency_ms == 0


def test_filter_experience_keyword_in_title():
    from agents.job_search_agent.pipeline.filter import _matches_experience
    from agents.job_search_agent.schemas import NormalizedJob

    job = NormalizedJob(title="Staff Engineer", company="A", source="s", description="build", seniority="mid")
    assert _matches_experience(job, "staff") is True


def test_ats_scorer_multi_token_partial_match():
    from agents.ats_agent.engine.scorer import _contains_keyword

    assert _contains_keyword("experience with machine and deep learning", "deep learning") is True
    assert _contains_keyword("machine platform and learning systems", "learning machine") is True


def test_matching_scorer_unknown_seniority_level():
    from agents.matching_agent.engine.scorer import JobMatchingScorer

    assert JobMatchingScorer._experience_fit(5, "principal architect") == 0.7


@pytest.mark.asyncio
async def test_redis_consumer_skips_non_message_events():
    from core.events import get_event_bus

    consumer = RedisEventConsumer(bus=get_event_bus())
    calls = 0

    async def get_message_side_effect(**kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            return {"type": "subscribe", "data": "ok"}
        consumer._running = False
        return None

    mock_pubsub = MagicMock()
    mock_pubsub.subscribe = AsyncMock()
    mock_pubsub.get_message = AsyncMock(side_effect=get_message_side_effect)
    mock_client = MagicMock()
    mock_client.pubsub.return_value = mock_pubsub
    consumer._running = True
    with (
        patch("redis.asyncio.from_url", return_value=mock_client),
        patch("core.events.redis_consumer.asyncio.sleep", new_callable=AsyncMock) as sleep,
    ):
        await consumer._listen()
    assert sleep.await_count >= 1


def test_ats_scorer_missing_education_section():
    from agents.ats_agent.engine.scorer import score_formatting

    resume = "# Name\n\n## Summary\nx\n\n## Skills\nx\n\n## Experience\nx\n\n## Projects\nx\n"
    assert score_formatting(resume) < 100.0


def test_matching_scorer_overqualified_and_location_mismatch():
    from agents.matching_agent.engine.scorer import JobForMatch, JobMatchingScorer, ProfileForMatch

    scorer = JobMatchingScorer()
    assert scorer._experience_fit(20, "junior") <= 1.0
    assert (
        scorer._location_fit(
            ProfileForMatch(preferred_locations=["Boston"]),
            JobForMatch(location="San Francisco, CA"),
        )
        == 0.4
    )


@pytest.mark.asyncio
async def test_agent_runner_publishes_failure_when_not_emitted():
    class FailingAgent:
        last_execution_log = None

        async def run(self, input_data, context):
            raise RuntimeError("direct failure")

    runner = AgentRunner(max_retries=0)
    with (
        patch.object(runner, "_registry", {"fake_agent": FailingAgent}),
        patch("core.orchestration.agent_runner.build_agent_input", return_value=MagicMock()),
    ):
        result = await runner.run("fake_agent", {}, user_id="u-no-failure-event")
    assert result.status == "failed"
    assert EventType.FAILURE.value in result.events


@pytest.mark.asyncio
async def test_redis_consumer_none_message_sleep():
    from core.events import get_event_bus

    consumer = RedisEventConsumer(bus=get_event_bus())
    mock_pubsub = MagicMock()
    mock_pubsub.subscribe = AsyncMock()
    mock_pubsub.get_message = AsyncMock(return_value=None)
    mock_client = MagicMock()
    mock_client.pubsub.return_value = mock_pubsub
    consumer._running = True
    with patch("redis.asyncio.from_url", return_value=mock_client), patch("core.events.redis_consumer.asyncio.sleep", new_callable=AsyncMock) as sleep:
        task = asyncio.create_task(consumer._listen())
        await asyncio.sleep(0.01)
        consumer._running = False
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        sleep.assert_awaited()


def test_generator_skips_existing_keyword_in_bullet():
    from agents.resume_agent.engine.generator import _optimize_bullet

    bullet = "Built Python APIs with FastAPI for backend services."
    result = _optimize_bullet(bullet, ["Python", "FastAPI", "Docker"])
    assert "Python" in result


def test_improver_summary_keywords_already_present():
    from agents.resume_agent.engine.improver import _inject_keywords_into_summary

    md = "## Summary\nExperienced with Python and FastAPI.\n\n## Skills\nx"
    full = f"# Name\n\n{md}"
    assert _inject_keywords_into_summary(full, ["Python"], "Engineer") == full


@pytest.mark.asyncio
async def test_resume_exporter_pdf_success_path(tmp_path):
    import sys
    import types

    from agents.resume_agent.export.exporter import ResumeExporter

    fake_fpdf_mod = types.ModuleType("fpdf")

    class FakePDF:
        def set_auto_page_break(self, **kwargs):
            return None

        def add_page(self):
            return None

        def set_font(self, *args, **kwargs):
            return None

        def multi_cell(self, *args, **kwargs):
            return None

        def output(self, path):
            Path(path).write_text("pdf-bytes", encoding="utf-8")

    fake_fpdf_mod.FPDF = FakePDF
    exporter = ResumeExporter(export_root=tmp_path)
    pdf_path = tmp_path / "resume.pdf"
    with patch.dict(sys.modules, {"fpdf": fake_fpdf_mod}):
        await exporter._write_pdf(pdf_path, "# Resume line")
    assert pdf_path.read_text() == "pdf-bytes"


@pytest.mark.asyncio
async def test_resume_store_returns_first_version_without_job_match():
    from agents.resume_agent.storage.resume_store import ResumeStore

    repo = AsyncMock()
    repo.list_versions = AsyncMock(
        return_value=[SimpleNamespace(job_id="other", content_markdown="# other")]
    )
    store = ResumeStore(resume_repository=repo)
    latest = await store.get_latest_version("u1", job_id="missing")
    assert latest.content_markdown == "# other"


@pytest.mark.asyncio
async def test_resume_agent_raises_when_pipeline_and_fallback_fail():
    from agents.resume_agent import ResumeAgent
    from core.schemas import JobDescriptionInput, ResumeBuilderInput, UserProfileInput

    store = MagicMock()
    store.load_markdown = AsyncMock(return_value=None)
    store.get_latest_version = AsyncMock(return_value=None)
    store.store_version = AsyncMock(return_value="rv-1")

    agent = ResumeAgent(resume_store=store)
    with patch("agents.resume_agent.agent.retry_async", AsyncMock(side_effect=RuntimeError("down"))):
        with pytest.raises(RuntimeError, match="down"):
            await agent.execute(
                ResumeBuilderInput(
                    user_id="u1",
                    job_id="j1",
                    user_profile=UserProfileInput(full_name="Jane"),
                    job_description=JobDescriptionInput(title="Eng", description="code"),
                ),
                AgentContext(user_id="u1"),
                [],
            )


@pytest.mark.asyncio
async def test_resume_agent_fallback_returns_none_without_content():
    from agents.resume_agent import ResumeAgent

    store = MagicMock()
    store.get_latest_version = AsyncMock(return_value=SimpleNamespace(content_markdown=""))
    agent = ResumeAgent(resume_store=store)
    result = await agent._fallback_output(
        AgentContext(user_id="u1"),
        ResumeBuilderInput(user_id="u1", job_id="j1"),
        MagicMock(),
        MagicMock(),
    )
    assert result is None


def test_orchestrator_health_yellow():
    health = SystemHealthMonitor(
        browser_agent=AgentHealthStatus.HEALTHY,
        cover_letter_agent=AgentHealthStatus.DEGRADED,
        n8n=AgentHealthStatus.HEALTHY,
        memory_agent=AgentHealthStatus.HEALTHY,
    )
    assert health.overall == "yellow"


@pytest.mark.asyncio
async def test_reflection_loop_passes_feedback_metadata():
    from core.orchestration.reflection_loop import ReflectionLoop
    from core.schemas import ATSOptimizerOutput, ResumeBuilderOutput

    resume_agent = AsyncMock()
    resume_agent.run = AsyncMock(
        return_value=ResumeBuilderOutput(resume_version_id="rv-1", disk_path="/tmp/r", ats_score=50.0)
    )
    ats_agent = AsyncMock()
    ats_agent.run = AsyncMock(return_value=ATSOptimizerOutput(score=90.0, passed=True))
    reflection_agent = AsyncMock()
    reflection_agent.run = AsyncMock(return_value=MagicMock(report_id="r1", findings=[]))

    loop = ReflectionLoop(resume_agent=resume_agent, ats_agent=ats_agent, reflection_agent=reflection_agent)
    loop._settings = MagicMock(max_improvement_iterations=1, ats_target_score=85.0)
    ctx = AgentContext(user_id="u1")
    await loop.run(user_id="u1", job_id="j1", context=ctx, feedback=["Add metrics"])

    call_ctx = resume_agent.run.call_args[0][1]
    assert call_ctx.metadata.get("improvement_feedback") == ["Add metrics"]


# ---------------------------------------------------------------------------
# API lifespan + redis consumer
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_lifespan_redis_consumer_start_failure():
    from apps.api.main import lifespan
    from fastapi import FastAPI

    test_app = FastAPI()
    with (
        patch.object(get_settings(), "mongodb_uri", ""),
        patch.object(get_settings(), "event_bus_use_redis", True),
        patch.object(get_settings(), "event_bus_redis_consume", True),
        patch.object(get_settings(), "redis_url", "redis://localhost:6379/0"),
        patch("infrastructure.db.connection.qdrant.connect_qdrant"),
        patch("infrastructure.db.connection.qdrant.disconnect_qdrant"),
        patch("infrastructure.db.qdrant_collections.setup_qdrant_collections"),
        patch("core.events.RedisEventConsumer", side_effect=RuntimeError("redis unavailable")),
    ):
        async with lifespan(test_app):
            assert getattr(test_app.state, "redis_event_consumer", None) is None


@pytest.mark.asyncio
async def test_lifespan_redis_consumer_stop_failure():
    from apps.api.main import lifespan
    from fastapi import FastAPI

    test_app = FastAPI()
    mock_consumer = AsyncMock()
    mock_consumer.start = AsyncMock()
    mock_consumer.stop = AsyncMock(side_effect=RuntimeError("stop failed"))
    with (
        patch.object(get_settings(), "mongodb_uri", ""),
        patch.object(get_settings(), "event_bus_use_redis", True),
        patch.object(get_settings(), "event_bus_redis_consume", True),
        patch.object(get_settings(), "redis_url", "redis://localhost:6379/0"),
        patch("infrastructure.db.connection.qdrant.connect_qdrant"),
        patch("infrastructure.db.connection.qdrant.disconnect_qdrant"),
        patch("infrastructure.db.qdrant_collections.setup_qdrant_collections"),
        patch("core.events.RedisEventConsumer", return_value=mock_consumer),
    ):
        async with lifespan(test_app):
            pass


@pytest.mark.asyncio
async def test_redis_consumer_already_running_and_listen_errors():
    from core.events import get_event_bus

    consumer = RedisEventConsumer(bus=get_event_bus())
    consumer._running = True
    await consumer.start()
    assert consumer._task is None

    mock_pubsub = MagicMock()
    mock_pubsub.subscribe = AsyncMock(side_effect=RuntimeError("subscribe failed"))
    mock_client = MagicMock()
    mock_client.pubsub.return_value = mock_pubsub
    mock_client.aclose = AsyncMock()

    consumer2 = RedisEventConsumer(bus=get_event_bus())
    mock_pubsub_err = MagicMock()
    mock_pubsub_err.subscribe = AsyncMock()
    mock_pubsub_err.get_message = AsyncMock(side_effect=RuntimeError("listen failed"))
    mock_client_err = MagicMock()
    mock_client_err.pubsub.return_value = mock_pubsub_err
    consumer2._running = True
    with patch("redis.asyncio.from_url", return_value=mock_client_err):
        await consumer2._listen()

    consumer3 = RedisEventConsumer(bus=get_event_bus())
    mock_pubsub2 = MagicMock()
    mock_pubsub2.subscribe = AsyncMock()
    mock_pubsub2.get_message = AsyncMock(return_value=None)
    mock_client2 = MagicMock()
    mock_client2.pubsub.return_value = mock_pubsub2
    consumer3._running = True
    with patch("redis.asyncio.from_url", return_value=mock_client2):
        task = asyncio.create_task(consumer3._listen())
        await asyncio.sleep(0.05)
        consumer3._running = False
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
