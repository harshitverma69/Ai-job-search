"""Convert raw connector payloads into unified job schema."""

from datetime import datetime, timezone

from agents.job_search_agent.schemas import NormalizedJob, RawJob
from agents.job_search_agent.security import sanitize_apply_url, sanitize_text


def _normalize_posted_at(value: str | None) -> str:
    if not value:
        return datetime.now(timezone.utc).isoformat()
    return sanitize_text(value, max_length=64)


def normalize_job(raw: RawJob) -> NormalizedJob:
    return NormalizedJob(
        title=sanitize_text(raw.title, max_length=300),
        company=sanitize_text(raw.company, max_length=200),
        location=sanitize_text(raw.location, max_length=200),
        description=sanitize_text(raw.description),
        skills_required=[sanitize_text(s, max_length=80) for s in raw.skills_required if s],
        salary_range=sanitize_text(raw.salary_range, max_length=120),
        job_type=sanitize_text(raw.job_type, max_length=80) or "unknown",
        apply_url=sanitize_apply_url(raw.apply_url),
        source=sanitize_text(raw.source, max_length=50),
        posted_at=_normalize_posted_at(raw.posted_at),
    )


def normalize_jobs(raw_jobs: list[RawJob]) -> list[NormalizedJob]:
    return [normalize_job(job) for job in raw_jobs if job.title and job.company]
