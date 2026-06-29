"""Tests for improvement loop rewrite (disk-backed, no RAM accumulation)."""

import pytest

from app.domain.models import EmploymentType, UserProfile, WorkMode
from app.services.improvement_loop import ImprovementLoop, _answer_question


@pytest.fixture
def profile():
    return UserProfile(
        skills=["Python", "FastAPI", "Kubernetes", "PostgreSQL"],
        years_experience=5,
        work_mode=WorkMode.REMOTE,
        employment_type=EmploymentType.FULL_TIME,
        master_resume={"summary": "Engineer who was responsible for building APIs."},
    )


@pytest.fixture
def loop():
    return ImprovementLoop(session=None)  # type: ignore


def test_rewrite_promotes_existing_skills_only(loop, profile):
    resume = {"skills": ["Python"], "summary": "Engineer"}
    improved, changes = loop._rewrite_without_fabrication(
        resume, profile, ["kubernetes", "fastapi"], []
    )
    skill_names = [s.lower() for s in improved["skills"]]
    assert "kubernetes" in skill_names
    assert "rust" not in skill_names


def test_rewrite_does_not_invent_skills(loop, profile):
    resume = {"skills": ["Python"], "summary": "Engineer"}
    improved, _ = loop._rewrite_without_fabrication(
        resume, profile, ["rust", "haskell"], []
    )
    assert "rust" not in [s.lower() for s in improved["skills"]]


def test_answer_question_keywords():
    from app.domain.models import Job, JobSource

    job = Job(
        external_id="1", source=JobSource.LINKEDIN, title="SE", company="Co",
        description="", required_skills=["Python", "Rust"], apply_url="http://x",
    )
    answer = _answer_question("Which ATS keywords were missing?", {}, {"skills": ["Python"]}, job)
    assert "Rust" in answer
