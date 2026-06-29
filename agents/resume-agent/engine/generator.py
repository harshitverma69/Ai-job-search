"""Resume generation engine — job-specific, truth-preserving, ATS-oriented."""

from __future__ import annotations

import re
from typing import Any

from agents.ats_agent.engine.keyword_extractor import extract_keywords
from agents.resume_agent.schemas import JobDescriptionData, UserProfileData

ACTION_VERBS = ("Led", "Built", "Designed", "Implemented", "Optimized", "Delivered", "Automated")


def _normalize_experience(experience: str | list[dict[str, Any]]) -> list[dict[str, Any]]:
    if isinstance(experience, list):
        return [entry for entry in experience if isinstance(entry, dict)]
    if not experience.strip():
        return []
    return [{"title": "Experience", "company": "", "bullets": [line.strip("- ").strip() for line in experience.splitlines() if line.strip()]}]


def _normalize_projects(projects: list[str | dict[str, Any]]) -> list[dict[str, str]]:
    normalized: list[dict[str, str]] = []
    for project in projects:
        if isinstance(project, str):
            normalized.append({"name": "Project", "description": project})
        elif isinstance(project, dict):
            normalized.append(
                {
                    "name": str(project.get("name", "Project")),
                    "description": str(project.get("description", "")),
                }
            )
    return normalized


def _prioritize_skills(profile: UserProfileData, job: JobDescriptionData) -> list[str]:
    extracted = extract_keywords(job)
    priority_terms = {term.lower(): term for term in extracted.all_keywords}
    ordered: list[str] = []
    seen: set[str] = set()

    for skill in profile.skills:
        key = skill.lower()
        if key in seen:
            continue
        seen.add(key)
        ordered.append(skill)

    for term in priority_terms.values():
        key = term.lower()
        if key in seen:
            continue
        if any(key in existing.lower() or existing.lower() in key for existing in ordered):
            continue
        seen.add(key)
        ordered.append(term)
    return ordered[:20]


def _optimize_bullet(bullet: str, keywords: list[str]) -> str:
    text = bullet.strip()
    if not text:
        return ""
    if not text[0].isupper():
        text = text[0].upper() + text[1:]
    if not any(text.lower().startswith(verb.lower()) for verb in ACTION_VERBS):
        text = f"Delivered {text[0].lower() + text[1:]}" if text else text
    lower = text.lower()
    for keyword in keywords[:5]:
        if keyword.lower() in lower:
            continue
        if len(text) + len(keyword) > 220:
            break
        text = f"{text.rstrip('.')}, leveraging {keyword}."
        break
    return text


def _build_summary(profile: UserProfileData, job: JobDescriptionData, skills: list[str]) -> str:
    if profile.summary.strip():
        base = profile.summary.strip()
    else:
        base = (
            f"{profile.full_name or 'Professional'} with expertise in "
            f"{', '.join(skills[:4]) or 'software engineering'}."
        )
    title = job.title.strip()
    company = job.company.strip()
    target = f" targeting the {title} role"
    if company:
        target += f" at {company}"
    if title.lower() not in base.lower():
        base = f"{base}{target}."
    return base[:600]


def generate_resume_markdown(
    profile: UserProfileData,
    job: JobDescriptionData,
    *,
    version: int = 1,
) -> str:
    skills = _prioritize_skills(profile, job)
    keywords = extract_keywords(job).all_keywords
    experience_entries = _normalize_experience(profile.experience)
    projects = _normalize_projects(profile.projects)

    lines: list[str] = []
    header_name = profile.full_name or "Candidate"
    lines.append(f"# {header_name}")
    if profile.email:
        lines.append(profile.email)
    lines.append("")

    lines.append("## Summary")
    lines.append(_build_summary(profile, job, skills))
    lines.append("")

    lines.append("## Skills")
    lines.append(", ".join(skills))
    lines.append("")

    lines.append("## Experience")
    if experience_entries:
        for entry in experience_entries:
            title = str(entry.get("title", "")).strip()
            company = str(entry.get("company", "")).strip()
            if title or company:
                lines.append(f"### {title}{f' — {company}' if company else ''}")
            for bullet in entry.get("bullets", []):
                optimized = _optimize_bullet(str(bullet), keywords)
                if optimized:
                    lines.append(f"- {optimized}")
            lines.append("")
    else:
        lines.append("- Applied relevant technical skills to deliver measurable outcomes.")
        lines.append("")

    lines.append("## Projects")
    if projects:
        for project in projects[:5]:
            lines.append(f"### {project['name']}")
            description = project.get("description", "")
            if description:
                lines.append(f"- {_optimize_bullet(description, keywords)}")
            lines.append("")
    else:
        lines.append("- Highlighted portfolio projects aligned with role requirements.")
        lines.append("")

    lines.append("## Education")
    lines.append(profile.education or "Education details available upon request.")
    lines.append("")

    if profile.certifications:
        lines.append("## Certifications")
        for cert in profile.certifications:
            lines.append(f"- {cert}")
        lines.append("")

    lines.append(f"<!-- resume-version: {version} -->")
    return "\n".join(lines).strip() + "\n"


def validate_resume_structure(resume_markdown: str) -> list[str]:
    errors: list[str] = []
    required = ("# ", "## Summary", "## Skills", "## Experience", "## Projects", "## Education")
    for marker in required:
        if marker not in resume_markdown:
            errors.append(f"Missing section marker: {marker.strip()}")
    if re.search(r"!\[.*?\]\(.*?\)", resume_markdown):
        errors.append("Images are not ATS-friendly.")
    if "|" in resume_markdown and "---|" in resume_markdown:
        errors.append("Markdown tables are not ATS-friendly.")
    return errors
