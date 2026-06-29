from agents.ats_agent.engine.keyword_extractor import extract_keywords


def test_extract_keywords_includes_required_and_catalog_terms(sample_job):
    extracted = extract_keywords(sample_job)
    keywords = {item.lower() for item in extracted.all_keywords}
    assert "python" in keywords
    assert "fastapi" in keywords
    assert "mongodb" in keywords
    assert extracted.hard_skills


def test_extract_keywords_detects_soft_skills(sample_job):
    extracted = extract_keywords(sample_job)
    soft = {item.lower() for item in extracted.soft_skills}
    assert "communication" in soft or "leadership" in soft


def test_extract_keywords_deduplicates(sample_job):
    job = sample_job.model_copy(update={"required_skills": ["Python", "python", "FastAPI"]})
    extracted = extract_keywords(job)
    lowered = [item.lower() for item in extracted.hard_skills]
    assert lowered.count("python") == 1
