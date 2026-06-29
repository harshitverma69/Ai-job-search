from agents.ats_agent.engine.scorer import score_resume
from agents.resume_agent.engine.generator import generate_resume_markdown


def test_score_resume_returns_weighted_total(sample_profile, sample_job):
    resume = generate_resume_markdown(sample_profile, sample_job)
    analysis = score_resume(resume, sample_job)
    assert 0 <= analysis.score <= 100
    assert analysis.breakdown.keywords >= 0
    assert analysis.breakdown.skills >= 0
    assert analysis.breakdown.formatting >= 0


def test_score_resume_marks_missing_keywords(sample_profile, sample_job):
    resume = "# Dev\n\n## Summary\nDeveloper\n\n## Skills\nPython\n\n## Experience\n- Work\n\n## Projects\n- App\n\n## Education\nBS"
    analysis = score_resume(resume, sample_job)
    assert analysis.missing_keywords
    assert analysis.score < 90


def test_score_resume_matched_keywords_for_aligned_resume(sample_profile, sample_job):
    resume = generate_resume_markdown(sample_profile, sample_job)
    analysis = score_resume(resume, sample_job)
    assert "Python" in analysis.matched_keywords or "python" in {k.lower() for k in analysis.matched_keywords}
