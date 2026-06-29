"""Pydantic schemas for resume_service."""

from pydantic import BaseModel, Field


class ResumeGenerateRequest(BaseModel):
    job_id: str


class ResumeGenerateResponse(BaseModel):
    resume_id: str
    status: str = "pending"


class ResumeListResponse(BaseModel):
    resumes: list[dict] = Field(default_factory=list)
    count: int = 0


class ResumeDetailResponse(BaseModel):
    resume_id: str
    content: dict = Field(default_factory=dict)


class ResumeOptimizeRequest(BaseModel):
    resume_id: str
    job_id: str


class ResumeOptimizeResponse(BaseModel):
    resume_id: str
    optimized: bool = False


class ResumeExportRequest(BaseModel):
    resume_id: str
    format: str = "pdf"


class ResumeExportResponse(BaseModel):
    download_url: str = ""
    format: str = "pdf"
