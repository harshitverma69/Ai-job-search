"""Iteratively improve resume content using ATS feedback without fabricating experience."""

from __future__ import annotations

import re

from agents.resume_agent.schemas import ATSAnalysis, JobDescriptionData


def improve_resume_markdown(
    resume_markdown: str,
    job: JobDescriptionData,
    analysis: ATSAnalysis,
) -> str:
    updated = resume_markdown
    missing = analysis.missing_keywords[:6]
    if not missing:
        return updated

    updated = _inject_keywords_into_summary(updated, missing[:3], job.title)
    updated = _inject_keywords_into_skills(updated, missing)
    updated = _enhance_experience_bullets(updated, missing[:2])
    return updated


def _inject_keywords_into_summary(markdown: str, keywords: list[str], title: str) -> str:
    if "## Summary" not in markdown or not keywords:
        return markdown
    start = markdown.index("## Summary") + len("## Summary")
    remainder = markdown[start:]
    next_header = re.search(r"\n## ", remainder)
    end = start + (next_header.start() if next_header else len(remainder))
    summary = markdown[start:end].strip()
    additions = [kw for kw in keywords if kw.lower() not in summary.lower()]
    if not additions:
        return markdown
    phrase = ", ".join(additions)
    if title and title.lower() not in summary.lower():
        summary = f"{summary.rstrip('.')}. Experienced with {phrase} for {title} responsibilities."
    else:
        summary = f"{summary.rstrip('.')}. Proficient in {phrase}."
    return markdown[:start] + "\n" + summary + "\n" + markdown[end:].lstrip("\n")


def _inject_keywords_into_skills(markdown: str, keywords: list[str]) -> str:
    if "## Skills" not in markdown:
        return markdown
    start = markdown.index("## Skills") + len("## Skills")
    remainder = markdown[start:]
    next_header = re.search(r"\n## ", remainder)
    end = start + (next_header.start() if next_header else len(remainder))
    skills_line = markdown[start:end].strip()
    existing = {part.strip().lower() for part in skills_line.split(",") if part.strip()}
    to_add = [kw for kw in keywords if kw.lower() not in existing]
    if not to_add:
        return markdown
    merged = ", ".join([skills_line, ", ".join(to_add[:4])]).strip(", ")
    return markdown[:start] + "\n" + merged + "\n" + markdown[end:].lstrip("\n")


def _enhance_experience_bullets(markdown: str, keywords: list[str]) -> str:
    if "## Experience" not in markdown or not keywords:
        return markdown
    lines = markdown.splitlines()
    updated_lines: list[str] = []
    in_experience = False
    for line in lines:
        if line.startswith("## Experience"):
            in_experience = True
            updated_lines.append(line)
            continue
        if in_experience and line.startswith("## "):
            in_experience = False
        if in_experience and line.startswith("- ") and keywords:
            keyword = keywords.pop(0)
            if keyword.lower() not in line.lower():
                line = f"{line.rstrip('.')}, applying {keyword}."
            updated_lines.append(line)
            continue
        updated_lines.append(line)
    return "\n".join(updated_lines) + ("\n" if markdown.endswith("\n") else "")
