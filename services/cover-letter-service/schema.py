"""Pydantic schemas for cover_letter_service."""

from pydantic import BaseModel, Field


class CoverLetterGenerateRequest(BaseModel):
    job_id: str
    tone: str = "professional"


class CoverLetterGenerateResponse(BaseModel):
    cover_letter_id: str
    status: str = "pending"


class CoverLetterDetailResponse(BaseModel):
    cover_letter_id: str
    content: str = ""


class CoverLetterRegenerateRequest(BaseModel):
    cover_letter_id: str
    tone: str | None = None
