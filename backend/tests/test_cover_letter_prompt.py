"""Tests for cover letter prompt builder."""

from app.ai.prompts.cover_letter import COVER_LETTER_SYSTEM_PROMPT, build_cover_letter_prompt
from app.domain.models import Job, JobSource, UserProfile


def _profile(**kwargs) -> UserProfile:
    defaults = {
        "user_id": "00000000-0000-0000-0000-000000000001",
        "skills": ["Python", "FastAPI", "PostgreSQL"],
        "years_experience": 4,
        "master_resume": {
            "summary": "Backend engineer with 4 years building APIs.",
            "experience": [{"title": "Software Engineer", "company": "Acme", "highlights": ["Reduced latency 30%"]}],
        },
        "projects": [{"name": "API Platform", "description": "Built REST services"}],
    }
    defaults.update(kwargs)
    return UserProfile(**defaults)


def _job(**kwargs) -> Job:
    defaults = {
        "external_id": "ext-1",
        "source": JobSource.LINKEDIN,
        "title": "Senior Backend Engineer",
        "company": "TechCorp",
        "description": "We need Python, FastAPI, and PostgreSQL experience to scale our platform.",
        "required_skills": ["Python", "FastAPI", "PostgreSQL"],
        "nice_to_have_skills": ["Docker"],
        "seniority": "senior",
        "apply_url": "https://example.com/apply",
    }
    defaults.update(kwargs)
    return Job(**defaults)


def test_system_prompt_contains_core_rules():
    assert "Cover Letter Agent" in COVER_LETTER_SYSTEM_PROMPT
    assert "450–650 words" in COVER_LETTER_SYSTEM_PROMPT
    assert "Return ONLY the cover letter" in COVER_LETTER_SYSTEM_PROMPT


def test_build_prompt_includes_job_and_resume():
    prompt = build_cover_letter_prompt(_profile(), _job(), tone="confident", match_score=72.5)
    assert "Senior Backend Engineer" in prompt
    assert "TechCorp" in prompt
    assert "Backend engineer with 4 years" in prompt
    assert "Tone: confident" in prompt
    assert "confident, direct tone" in prompt


def test_build_prompt_uses_transferable_skill_guidance_for_low_match():
    prompt = build_cover_letter_prompt(_profile(), _job(), match_score=35.0)
    assert "transferable skills" in prompt


def test_build_prompt_includes_company_context():
    prompt = build_cover_letter_prompt(
        _profile(),
        _job(),
        company_context="Preferred skills: Python. Common keywords: microservices",
    )
    assert "microservices" in prompt
