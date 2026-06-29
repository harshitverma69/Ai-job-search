from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TimestampedModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    created_at: datetime | None = None
    updated_at: datetime | None = None
    deleted_at: datetime | None = None


class User(TimestampedModel):
    id: UUID | None = None
    email: str
    full_name: str | None = None
    clerk_id: str | None = None


class Job(TimestampedModel):
    id: UUID | None = None
    external_id: str
    source: str
    title: str
    company: str
    description: str
    required_skills: list[str] = Field(default_factory=list)
    apply_url: str


class Resume(TimestampedModel):
    id: UUID | None = None
    user_id: UUID
    master_content: dict[str, Any] = Field(default_factory=dict)


class ResumeVersion(TimestampedModel):
    id: UUID | None = None
    resume_id: UUID
    job_id: UUID
    version_number: int
    content_ref: str
    ats_score: float | None = None
    changelog: list[str] = Field(default_factory=list)
    reasoning_metadata: dict[str, Any] = Field(default_factory=dict)


class CoverLetter(TimestampedModel):
    id: UUID | None = None
    user_id: UUID
    job_id: UUID
    content: str
    version_number: int = 1
    quality_scores: dict[str, float] = Field(default_factory=dict)


class Application(TimestampedModel):
    id: UUID | None = None
    user_id: UUID
    job_id: UUID
    status: str = "saved"
    resume_version_id: UUID | None = None
    cover_letter_id: UUID | None = None


class ATSScore(TimestampedModel):
    id: UUID | None = None
    resume_version_id: UUID
    score: float
    missing_keywords: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)


class ReflectionLog(TimestampedModel):
    id: UUID | None = None
    user_id: UUID
    task_type: str
    findings: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    score_before: float | None = None
    score_after: float | None = None
    compressed_summary: str | None = None


class Interview(TimestampedModel):
    id: UUID | None = None
    application_id: UUID
    scheduled_at: datetime | None = None
    prep_content_ref: str | None = None


class SkillProfile(TimestampedModel):
    id: UUID | None = None
    user_id: UUID
    skills: list[str] = Field(default_factory=list)
    years_experience: int = 0
    certifications: list[dict[str, Any]] = Field(default_factory=list)


class MemoryEntry(TimestampedModel):
    id: UUID | None = None
    user_id: UUID
    memory_type: str
    summary: str
    disk_path: str | None = None
    vector_id: str | None = None
    agent_source: str | None = None
