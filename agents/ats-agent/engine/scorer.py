"""ATS scoring engine — weighted multi-factor resume-job alignment."""

from __future__ import annotations

import re

from agents.ats_agent.engine.embeddings import cosine_similarity, text_embedding
from agents.ats_agent.engine.keyword_extractor import extract_keywords
from agents.resume_agent.schemas import ATSAnalysis, ATSBreakdown, JobDescriptionData

WEIGHTS = {
    "keywords": 0.40,
    "skills": 0.25,
    "experience": 0.20,
    "formatting": 0.10,
    "readability": 0.05,
}

REQUIRED_SECTIONS = (
    "## Summary",
    "## Skills",
    "## Experience",
    "## Projects",
    "## Education",
)

ACTION_VERBS = (
    "led",
    "built",
    "designed",
    "implemented",
    "optimized",
    "delivered",
    "improved",
    "automated",
    "architected",
    "reduced",
    "increased",
)


def _contains_keyword(resume_lower: str, keyword: str) -> bool:
    key = keyword.lower().strip()
    if not key:
        return False
    if key in resume_lower:
        return True
    tokens = key.split()
    if len(tokens) > 1 and all(token in resume_lower for token in tokens):
        return True
    return bool(re.search(rf"\b{re.escape(key)}\b", resume_lower))


def score_keywords(resume_markdown: str, job: JobDescriptionData) -> tuple[float, list[str], list[str]]:
    extracted = extract_keywords(job)
    target_keywords = extracted.all_keywords
    if not target_keywords:
        return 100.0, [], []

    resume_lower = resume_markdown.lower()
    matched = [kw for kw in target_keywords if _contains_keyword(resume_lower, kw)]
    missing = [kw for kw in target_keywords if kw not in matched]
    ratio = len(matched) / len(target_keywords)
    return round(ratio * 100, 2), matched, missing


def score_skills(resume_markdown: str, job: JobDescriptionData) -> float:
    required = job.required_skills or extract_keywords(job).technologies[:10]
    if not required:
        return 80.0
    resume_lower = resume_markdown.lower()
    matched = sum(1 for skill in required if _contains_keyword(resume_lower, skill))
    return round((matched / len(required)) * 100, 2)


def score_experience(resume_markdown: str, job: JobDescriptionData) -> float:
    resume_lower = resume_markdown.lower()
    job_vector = text_embedding(f"{job.title} {job.description}")
    experience_section = _section_text(resume_markdown, "## Experience")
    if not experience_section:
        return 20.0
    similarity = cosine_similarity(text_embedding(experience_section), job_vector)
    action_bonus = min(20.0, sum(5.0 for verb in ACTION_VERBS if verb in resume_lower))
    return round(min(100.0, (similarity * 80.0) + action_bonus), 2)


def score_formatting(resume_markdown: str) -> float:
    score = 100.0
    if "|" in resume_markdown and "---|" in resume_markdown:
        score -= 30.0
    if re.search(r"!\[.*?\]\(.*?\)", resume_markdown):
        score -= 20.0
    for section in REQUIRED_SECTIONS:
        if section not in resume_markdown:
            score -= 12.0
    if resume_markdown.count("#") > 20:
        score -= 10.0
    return round(max(0.0, score), 2)


def score_readability(resume_markdown: str) -> float:
    lines = [line.strip() for line in resume_markdown.splitlines() if line.strip()]
    if not lines:
        return 0.0
    bullets = [line for line in lines if line.startswith("- ")]
    avg_len = sum(len(line) for line in bullets) / max(len(bullets), 1)
    penalty = 0.0
    if avg_len > 180:
        penalty += 25.0
    if avg_len < 25 and bullets:
        penalty += 10.0
    long_paragraphs = sum(1 for line in lines if len(line) > 260 and not line.startswith("#"))
    penalty += min(30.0, long_paragraphs * 10.0)
    return round(max(0.0, 100.0 - penalty), 2)


def _section_text(resume_markdown: str, header: str) -> str:
    if header not in resume_markdown:
        return ""
    start = resume_markdown.index(header) + len(header)
    remainder = resume_markdown[start:]
    next_header = re.search(r"\n## ", remainder)
    end = next_header.start() if next_header else len(remainder)
    return remainder[:end].strip()


def build_suggestions(
    *,
    missing_keywords: list[str],
    breakdown: ATSBreakdown,
    resume_markdown: str,
) -> list[str]:
    suggestions: list[str] = []
    if missing_keywords:
        top = ", ".join(missing_keywords[:5])
        suggestions.append(f"Incorporate missing keywords naturally: {top}.")
    if breakdown.skills < 70:
        suggestions.append("Reorder and expand the Skills section to mirror required job skills.")
    if breakdown.experience < 70:
        suggestions.append("Rewrite experience bullets with measurable impact and role-specific verbs.")
    if breakdown.formatting < 80:
        suggestions.append("Ensure ATS-friendly markdown sections with no tables or images.")
    if breakdown.readability < 75:
        suggestions.append("Shorten long bullets and remove redundant phrasing.")
    if not any(verb in resume_markdown.lower() for verb in ACTION_VERBS):
        suggestions.append("Start bullet points with strong action verbs (Led, Built, Optimized).")
    return suggestions


def score_resume(resume_markdown: str, job: JobDescriptionData) -> ATSAnalysis:
    keyword_score, matched, missing = score_keywords(resume_markdown, job)
    skills_score = score_skills(resume_markdown, job)
    experience_score = score_experience(resume_markdown, job)
    formatting_score = score_formatting(resume_markdown)
    readability_score = score_readability(resume_markdown)

    breakdown = ATSBreakdown(
        keywords=keyword_score,
        skills=skills_score,
        experience=experience_score,
        formatting=formatting_score,
        readability=readability_score,
    )
    total = round(
        keyword_score * WEIGHTS["keywords"]
        + skills_score * WEIGHTS["skills"]
        + experience_score * WEIGHTS["experience"]
        + formatting_score * WEIGHTS["formatting"]
        + readability_score * WEIGHTS["readability"],
        2,
    )
    suggestions = build_suggestions(
        missing_keywords=missing,
        breakdown=breakdown,
        resume_markdown=resume_markdown,
    )
    return ATSAnalysis(
        score=total,
        breakdown=breakdown,
        matched_keywords=matched,
        missing_keywords=missing,
        suggestions=suggestions,
    )
