"""Filter irrelevant or low-quality job listings."""

import re

from agents.job_search_agent.schemas import NormalizedJob

SPAM_PATTERNS = (
    re.compile(r"click here!!!", re.IGNORECASE),
    re.compile(r"work from home!!!", re.IGNORECASE),
    re.compile(r"earn \$\d+k/week", re.IGNORECASE),
)

SENIORITY_KEYWORDS = {
    "intern": ("intern", "internship"),
    "junior": ("junior", "entry", "associate"),
    "mid": ("mid", "engineer ii", "software engineer"),
    "senior": ("senior", "sr.", "staff", "lead"),
    "executive": ("director", "vp", "head of", "chief"),
}


def _detect_seniority(title: str, description: str) -> str:
    text = f"{title} {description}".lower()
    for level, keywords in SENIORITY_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return level
    return "unknown"


def _matches_experience(job: NormalizedJob, experience_level: str) -> bool:
    if not experience_level:
        return True
    expected = experience_level.lower().strip()
    actual = job.seniority or _detect_seniority(job.title, job.description)
    if expected == actual:
        return True
    if expected in job.title.lower():
        return True
    return expected == "unknown" or actual == "unknown"


def _matches_location(job: NormalizedJob, location: str, *, strict: bool, remote: bool) -> bool:
    job_location = job.location.lower()
    if remote and "remote" in job_location:
        return True
    if not location:
        return True
    target = location.lower().strip()
    if target in job_location:
        return True
    return not strict


def _matches_keywords(job: NormalizedJob, keywords: list[str]) -> bool:
    if not keywords:
        return True
    haystack = f"{job.title} {job.description} {' '.join(job.skills_required)}".lower()
    return any(keyword.lower() in haystack for keyword in keywords)


def _is_spam(job: NormalizedJob) -> bool:
    text = f"{job.title} {job.description}"
    return any(pattern.search(text) for pattern in SPAM_PATTERNS)


def filter_jobs(
    jobs: list[NormalizedJob],
    *,
    keywords: list[str],
    location: str,
    experience_level: str,
    remote: bool,
    strict_location: bool,
    preferred_companies: list[str],
    known_fingerprints: set[str] | None = None,
) -> tuple[list[NormalizedJob], int]:
    kept: list[NormalizedJob] = []
    removed = 0
    known = known_fingerprints or set()
    preferred = {company.lower() for company in preferred_companies}

    for job in jobs:
        if job.fingerprint() in known:
            removed += 1
            continue
        if _is_spam(job):
            removed += 1
            continue
        if not _matches_keywords(job, keywords):
            removed += 1
            continue
        if not _matches_experience(job, experience_level):
            removed += 1
            continue
        if not _matches_location(job, location, strict=strict_location, remote=remote):
            removed += 1
            continue
        if preferred and job.company.lower() not in preferred:
            removed += 1
            continue
        kept.append(job)
    return kept, removed
