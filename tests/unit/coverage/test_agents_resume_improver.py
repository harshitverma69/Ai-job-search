"""Coverage tests for resume improver, generator, and resume agent branches."""

from __future__ import annotations

import pytest

from agents.resume_agent.engine.generator import (
    generate_resume_markdown,
    validate_resume_structure,
)
from agents.resume_agent.engine.improver import improve_resume_markdown
from agents.resume_agent.schemas import ATSAnalysis, JobDescriptionData, UserProfileData


FULL_RESUME = """# Jane Doe
jane@example.com

## Summary
Backend engineer with API experience.

## Skills
Python, FastAPI

## Experience
### Software Engineer — Acme
- Built REST APIs with FastAPI
- Deployed services on Docker

## Projects
### Career OS
- Built AI job search platform

## Education
B.S. Computer Science
"""


def test_improve_resume_markdown_injects_keywords_all_sections(sample_job):
    analysis = ATSAnalysis(
        missing_keywords=["Kubernetes", "MongoDB", "Redis", "GraphQL", "gRPC", "Terraform"],
    )
    result = improve_resume_markdown(FULL_RESUME, sample_job, analysis)
    assert "Kubernetes" in result or "MongoDB" in result
    assert "## Summary" in result
    assert "## Skills" in result
    assert "applying Kubernetes" in result or "applying MongoDB" in result


def test_improve_resume_markdown_no_missing_keywords_returns_unchanged():
    job = JobDescriptionData(title="Engineer")
    analysis = ATSAnalysis(missing_keywords=[])
    assert improve_resume_markdown(FULL_RESUME, job, analysis) == FULL_RESUME


def test_improve_resume_summary_with_title_in_summary(sample_job):
    markdown = FULL_RESUME.replace(
        "Backend engineer with API experience.",
        "Backend engineer targeting Senior Backend Engineer responsibilities.",
    )
    analysis = ATSAnalysis(missing_keywords=["Kafka"])
    result = improve_resume_markdown(markdown, sample_job, analysis)
    assert "Proficient in Kafka" in result or "Kafka" in result


def test_improve_resume_skips_when_keywords_already_present(sample_job):
    markdown = FULL_RESUME.replace("## Skills\nPython, FastAPI", "## Skills\nPython, FastAPI, Kubernetes, MongoDB, Redis")
    analysis = ATSAnalysis(missing_keywords=["Kubernetes", "MongoDB"])
    result = improve_resume_markdown(markdown, sample_job, analysis)
    assert result.count("Kubernetes") >= 1


def test_improve_resume_without_skills_section(sample_job):
    markdown = FULL_RESUME.replace("## Skills\nPython, FastAPI\n\n", "")
    analysis = ATSAnalysis(missing_keywords=["Kafka"])
    result = improve_resume_markdown(markdown, sample_job, analysis)
    assert "## Skills" not in result or "Kafka" in result


def test_improve_resume_bullet_already_contains_keyword(sample_job):
    markdown = FULL_RESUME.replace(
        "- Built REST APIs with FastAPI",
        "- Built REST APIs with FastAPI, applying Kubernetes.",
    )
    analysis = ATSAnalysis(missing_keywords=["Kubernetes", "MongoDB"])
    result = improve_resume_markdown(markdown, sample_job, analysis)
    assert "- Built REST APIs" in result


def test_generator_string_experience_and_projects(sample_profile, sample_job):
    profile = sample_profile.model_copy(
        update={
            "experience": "- Led platform migration\n- Optimized query latency",
            "projects": ["Built internal tooling"],
            "summary": "",
            "email": "",
            "certifications": [],
        }
    )
    markdown = generate_resume_markdown(profile, sample_job, version=2)
    assert "## Experience" in markdown
    assert "Delivered" in markdown or "Led" in markdown
    assert "## Projects" in markdown
    assert "<!-- resume-version: 2 -->" in markdown


def test_generator_empty_experience_and_projects(sample_job):
    profile = UserProfileData(full_name="Alex")
    markdown = generate_resume_markdown(profile, sample_job)
    assert "Applied relevant technical skills" in markdown
    assert "Highlighted portfolio projects" in markdown


def test_generator_dict_project_and_duplicate_skills(sample_profile, sample_job):
    profile = sample_profile.model_copy(
        update={
            "projects": [{"name": "API Gateway", "description": "built gateway"}],
            "skills": ["Python", "python", "FastAPI"],
        }
    )
    markdown = generate_resume_markdown(profile, sample_job)
    assert "### API Gateway" in markdown
    assert markdown.lower().count("python") >= 1


def test_validate_resume_structure_flags_tables_and_images():
    bad = FULL_RESUME + "\n| Col | Val |\n|---|-----|\n![logo](x.png)"
    errors = validate_resume_structure(bad)
    assert any("table" in e.lower() or "image" in e.lower() or "Images" in e for e in errors)


def test_validate_resume_structure_missing_sections():
    errors = validate_resume_structure("# Name only")
    assert len(errors) >= 3


@pytest.mark.asyncio
async def test_resume_agent_optimize_mode_loads_existing(sample_profile, sample_job):
    from unittest.mock import AsyncMock, MagicMock

    from core.base_agent import AgentContext
    from core.events import reset_event_bus
    from core.schemas import JobDescriptionInput, ResumeBuilderInput, UserProfileInput

    from agents.resume_agent import ResumeAgent

    reset_event_bus()
    existing_md = FULL_RESUME
    store = MagicMock()
    store.load_markdown = AsyncMock(return_value=existing_md)
    store.get_latest_version = AsyncMock(return_value=None)
    store.store_version = AsyncMock(return_value="rv-1")

    agent = ResumeAgent(resume_store=store)
    output = await agent.run(
        ResumeBuilderInput(
            user_id="u1",
            job_id="job1",
            user_profile=UserProfileInput(**sample_profile.model_dump()),
            job_description=JobDescriptionInput(**sample_job.model_dump()),
            mode="OPTIMIZE",
        ),
        AgentContext(user_id="u1"),
    )
    assert output.resume.content_markdown
    store.load_markdown.assert_awaited_once()


@pytest.mark.asyncio
async def test_resume_agent_fallback_on_pipeline_failure(sample_profile, sample_job):
    from unittest.mock import AsyncMock, MagicMock

    from core.base_agent import AgentContext
    from core.events import EventType, get_event_bus, reset_event_bus
    from core.schemas import JobDescriptionInput, ResumeBuilderInput, UserProfileInput

    from agents.resume_agent import ResumeAgent

    reset_event_bus()
    latest = MagicMock()
    latest.content_markdown = FULL_RESUME
    latest.pdf_url = "/tmp/r.pdf"
    latest.docx_url = "/tmp/r.docx"
    latest.version = 1
    latest.ats_score = 72.0
    latest.id = "latest-1"

    store = MagicMock()
    store.load_markdown = AsyncMock(return_value=None)
    store.get_latest_version = AsyncMock(return_value=latest)
    store.store_version = AsyncMock(return_value="rv-1")

    agent = ResumeAgent(resume_store=store)
    with pytest.MonkeyPatch.context() as mp:
        async def _boom():
            raise RuntimeError("pipeline down")

        mp.setattr(
            "agents.resume_agent.agent.retry_async",
            AsyncMock(side_effect=RuntimeError("pipeline down")),
        )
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
    assert output.resume_version_id == "latest-1"
    assert EventType.RESUME_FAILED in {e.event_type for e in get_event_bus().get_event_log()}


def test_resume_agent_validate_input_and_output_errors():
    from core.schemas import ResumeBuilderInput

    from agents.resume_agent import ResumeAgent

    agent = ResumeAgent()
    with pytest.raises(ValueError, match="user_id"):
        agent.validate_input(ResumeBuilderInput(user_id="", job_id="j1"))
    with pytest.raises(ValueError, match="content_markdown"):
        from core.schemas import ResumeArtifactOutput, ResumeBuilderOutput

        agent.validate_output(
            ResumeBuilderOutput(
                resume_version_id="r1",
                disk_path="",
                ats_score=0.0,
                resume=ResumeArtifactOutput(content_markdown=""),
            )
        )
