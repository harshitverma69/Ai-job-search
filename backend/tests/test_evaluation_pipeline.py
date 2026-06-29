"""Tests for evaluation pipeline quality gates."""

import pytest

from app.services.evaluation_pipeline import EvaluationPipeline


@pytest.fixture
def evaluator():
    return EvaluationPipeline()


@pytest.fixture
def sample_resume():
    return {
        "name": "Jane Doe",
        "summary": "Senior engineer who led microservices migration and built scalable FastAPI services.",
        "skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
        "experience": [{"title": "Senior Engineer", "description": "Built and optimized backend systems."}],
        "projects": [{"name": "Job Agent", "tech": ["Python"]}],
    }


def test_resume_evaluation_passes_good_resume(evaluator, sample_resume):
    result = evaluator.evaluate_resume(sample_resume, ["Python", "FastAPI", "PostgreSQL"])
    assert result["overall_score"] > 45
    assert "checks" in result
    assert "action_verbs" in result["checks"]


def test_resume_evaluation_detects_missing_sections(evaluator):
    result = evaluator.evaluate_resume({"summary": "Only summary"}, [])
    assert not result["checks"]["section_completeness"]
    assert len(result["issues"]) > 0


def test_resume_evaluation_keyword_coverage(evaluator, sample_resume):
    result = evaluator.evaluate_resume(sample_resume, ["Python", "Rust", "Go"])
    assert result["checks"]["keyword_coverage"] < 100


def test_cover_letter_scoring(evaluator):
    content = (
        "Dear Hiring Manager, I am writing to express my interest in the Software Engineer "
        "position at TechCorp. With extensive experience in Python and FastAPI, I believe "
        "I would be a strong fit for your team. I am particularly drawn to TechCorp's "
        "innovative approach to building scalable systems. Thank you for your consideration."
    )
    scores = evaluator.score_cover_letter(content, "TechCorp", "Software Engineer", ["Python", "FastAPI"])
    assert "relevance" in scores
    assert "personalization" in scores
    assert all(0 <= v <= 100 for v in scores.values())


def test_cover_letter_detects_unprofessional_tone(evaluator):
    result = evaluator.evaluate_cover_letter(
        "Hey!!! Super excited lol",
        "TechCorp",
        "Engineer",
        [],
    )
    assert result["overall_score"] < 80
