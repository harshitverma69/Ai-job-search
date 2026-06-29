import pytest

from app.domain.models import EmploymentType, Job, JobSource, WorkMode
from app.domain.models import UserProfile
from app.services import JobMatchingService


@pytest.fixture
def sample_profile():
    return UserProfile(
        desired_titles=["Software Engineer"],
        skills=["Python", "FastAPI", "PostgreSQL", "React"],
        years_experience=6,
        preferred_locations=["Remote"],
        work_mode=WorkMode.REMOTE,
        salary_min=120000,
        salary_max=180000,
        employment_type=EmploymentType.FULL_TIME,
    )


@pytest.fixture
def sample_job():
    return Job(
        external_id="test-1",
        source=JobSource.LINKEDIN,
        title="Senior Software Engineer",
        company="TechCorp",
        location="Remote",
        work_mode=WorkMode.REMOTE,
        employment_type=EmploymentType.FULL_TIME,
        salary_min=130000,
        salary_max=190000,
        description="Python FastAPI PostgreSQL React required",
        required_skills=["Python", "FastAPI", "PostgreSQL"],
        nice_to_have_skills=["React", "Docker"],
        seniority="senior",
        apply_url="https://example.com/apply",
    )


def test_job_match_high_score(sample_profile, sample_job):
    matcher = JobMatchingService()
    score, breakdown, explanation = matcher.compute(sample_profile, sample_job)
    assert score >= 70
    assert breakdown.skill_overlap >= 0.7
    assert len(explanation) > 0


def test_job_match_low_skills(sample_profile, sample_job):
    sample_profile.skills = ["Java"]
    matcher = JobMatchingService()
    score, breakdown, _ = matcher.compute(sample_profile, sample_job)
    assert score < 70
    assert breakdown.skill_overlap < 0.5
