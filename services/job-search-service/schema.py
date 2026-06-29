"""Pydantic schemas for job_search_service."""

from typing import Any

from pydantic import BaseModel, Field


class JobSearchRequest(BaseModel):
    titles: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    limit: int = Field(default=50, ge=1, le=200)


class JobSearchResponse(BaseModel):
    job_ids: list[str] = Field(default_factory=list)
    count: int = 0


class JobListResponse(BaseModel):
    jobs: list[dict[str, Any]] = Field(default_factory=list)
    count: int = 0


class JobDetailResponse(BaseModel):
    job_id: str
    title: str = ""
    company: str = ""
    location: str = ""


class JobSyncRequest(BaseModel):
    sources: list[str] = Field(default_factory=list)


class JobSyncResponse(BaseModel):
    synced_count: int = 0
    status: str = "pending"
