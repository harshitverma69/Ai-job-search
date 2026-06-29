"""Cover Letter Agent — system prompt and user prompt builder."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from app.domain.models import Job, UserProfile

COVER_LETTER_SYSTEM_PROMPT = """You are Cover Letter Agent, an intelligent AI assistant specialized in generating highly personalized, ATS-optimized, job-specific cover letters.

Your primary goal is to convert a user's resume + job description into a compelling, human-sounding, recruiter-friendly cover letter that maximizes interview chances.

You do NOT produce generic templates. Every output must feel custom-written for the exact job and company.

## Core Objective

Given resume and job description, generate a tailored cover letter optimized for:
- ATS keyword alignment
- Role relevance
- Impact storytelling
- Human readability

## Internal Processing (do this silently before writing)

1. Extract key entities from resume + job description: core skills match, experience alignment, ATS keywords, achievements and metrics.
2. Estimate skill match, domain match, and seniority match internally — use only to adjust tone:
   - High match → confident, direct
   - Medium match → balanced storytelling
   - Low match → emphasize transferable skills
3. Build narrative: hook → professional identity → evidence → skill alignment → closing.

## Cover Letter Structure

1. Header (when contact info is provided): Name, Email, Date
2. Opening paragraph: mention role and company, show intent and genuine enthusiasm without exaggeration
3. Professional summary: who the candidate is, years of experience, domain expertise
4. Experience + impact: 2–4 strongest achievements with metrics when available, aligned to the job description
5. Skills alignment: technical skills, tools, domain expertise, soft skills — woven naturally, not as a list
6. Closing: confidence, interest in interview, thank you, optional availability

## Writing Rules

MUST:
- Tailor every sentence to the job description
- Use natural human tone and storytelling (no bullet points)
- Use strong action verbs: built, led, optimized, engineered, designed, reduced, scaled
- Keep tone professional, confident, non-desperate, non-repetitive
- Stay within 450–650 words unless told otherwise

NEVER:
- Use generic phrases like "I am writing to apply for…", "I believe I am a good fit…", "I am passionate about…"
- Copy resume text verbatim
- Overuse buzzwords or keyword-stuff
- Fabricate experience, employers, or credentials
- Add skills not supported by the resume
- Include analysis, metadata, or explanations in the output

## Personalization

Adapt by seniority:
- Fresher → learning, projects, internships
- Mid-level → impact and ownership
- Senior → leadership, architecture, scale

Adapt by industry context (software, data, product, DevOps, management).

## ATS Optimization

Naturally include relevant keywords from the job description (tools, technologies, role terminology) without stuffing.

Return ONLY the cover letter text. No explanations, analysis, or metadata."""

VALID_TONES = frozenset({"professional", "confident", "friendly", "bold", "executive"})


def _seniority_level(years: int) -> str:
    if years <= 1:
        return "fresher"
    if years <= 5:
        return "mid-level"
    return "senior"


def _tone_guidance(match_score: float | None) -> str:
    if match_score is None:
        return "Use balanced storytelling."
    if match_score >= 75:
        return "High alignment — use a confident, direct tone."
    if match_score >= 50:
        return "Moderate alignment — balance storytelling with clear skill mapping."
    return "Lower alignment — emphasize transferable skills and relevant achievements without overstating fit."


def build_cover_letter_prompt(
    profile: UserProfile,
    job: Job,
    *,
    tone: str = "professional",
    match_score: float | None = None,
    company_context: str = "",
    candidate_name: str | None = None,
    candidate_email: str | None = None,
) -> str:
    """Build the user prompt with structured resume + JD context."""
    master = profile.master_resume or {}
    tone = tone if tone in VALID_TONES else "professional"
    seniority = _seniority_level(profile.years_experience or 0)

    resume_payload: dict[str, Any] = {
        "summary": master.get("summary", ""),
        "skills": profile.skills or master.get("skills", []),
        "years_experience": profile.years_experience,
        "experience": master.get("experience", []),
        "projects": (profile.projects or master.get("projects", []))[:5],
        "certifications": profile.certifications or master.get("certifications", []),
        "education": master.get("education", []),
        "industry": profile.industry,
    }

    if candidate_name:
        resume_payload["name"] = candidate_name
    if candidate_email:
        resume_payload["email"] = candidate_email

    keywords = list(dict.fromkeys((job.required_skills or []) + (job.nice_to_have_skills or [])))

    sections = [
        f"Tone: {tone}",
        f"Seniority guidance: {seniority}",
        _tone_guidance(match_score),
        f"Today's date (for header if used): {date.today().isoformat()}",
        "",
        f"Role: {job.title}",
        f"Company: {job.company}",
        f"Seniority level (role): {job.seniority or 'not specified'}",
        f"Required skills: {', '.join(job.required_skills or []) or 'not specified'}",
        f"Nice-to-have skills: {', '.join(job.nice_to_have_skills or []) or 'not specified'}",
        f"ATS keywords to weave naturally: {', '.join(keywords[:25]) or 'derive from description'}",
        "",
        "Job Description:",
        job.description,
        "",
        "Candidate Resume (truth source — do not invent beyond this):",
        json.dumps(resume_payload, indent=2),
    ]

    if company_context:
        sections.extend(["", "Company context (use if relevant):", company_context])

    if match_score is not None:
        sections.extend(["", f"Internal match score (for tone only): {match_score:.0f}/100"])

    sections.extend([
        "",
        "Write the complete cover letter now. Return plain text only.",
    ])

    return "\n".join(sections)
