"""Internal schemas for job search agent pipeline."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SearchQuery(BaseModel):
    keywords: list[str] = Field(default_factory=list)
    location: str = ""
    experience_level: str = ""
    remote: bool = False
    salary_min: float | None = None
    preferred_companies: list[str] = Field(default_factory=list)
    limit: int = 50


class RawJob(BaseModel):
    title: str = ""
    company: str = ""
    location: str = ""
    description: str = ""
    skills_required: list[str] = Field(default_factory=list)
    salary_range: str = ""
    job_type: str = ""
    apply_url: str = ""
    source: str = ""
    posted_at: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class NormalizedJob(BaseModel):
    title: str = ""
    company: str = ""
    location: str = ""
    description: str = ""
    skills_required: list[str] = Field(default_factory=list)
    salary_range: str = ""
    job_type: str = ""
    apply_url: str = ""
    source: str = ""
    posted_at: str = ""
    seniority: str = ""
    category: str = ""
    embedding_vector: list[float] = Field(default_factory=list)
    embedding_ready: bool = False

    def fingerprint(self) -> str:
        return f"{self.source}|{self.company.lower().strip()}|{self.title.lower().strip()}"

    def to_job_record(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "description": self.description,
            "skills": self.skills_required,
            "salary": self.salary_range,
            "job_type": self.job_type,
            "apply_url": self.apply_url,
            "source": self.source,
            "posted_at": self.posted_at,
            "embedding_ready": self.embedding_ready,
        }


class PipelineStats(BaseModel):
    total_found: int = 0
    deduplicated: int = 0
    filtered: int = 0
    stored: int = 0
    started_at: datetime | None = None
    completed_at: datetime | None = None

    @property
    def latency_ms(self) -> int:
        if not self.started_at or not self.completed_at:
            return 0
        return int((self.completed_at - self.started_at).total_seconds() * 1000)
