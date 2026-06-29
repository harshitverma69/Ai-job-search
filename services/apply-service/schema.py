"""Pydantic schemas for apply_service."""

from pydantic import BaseModel, Field


class ApplicationApplyRequest(BaseModel):
    job_id: str
    resume_id: str
    cover_letter_id: str | None = None


class ApplicationApplyResponse(BaseModel):
    application_id: str
    status: str = "SAVED"


class ApplicationListResponse(BaseModel):
    applications: list[dict] = Field(default_factory=list)
    count: int = 0


class ApplicationDetailResponse(BaseModel):
    application_id: str
    job_id: str = ""
    status: str = "SAVED"


class ApplicationStatusUpdateRequest(BaseModel):
    status: str
