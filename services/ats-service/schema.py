"""Pydantic schemas for ats_service."""

from pydantic import BaseModel, Field


class AtsScoreRequest(BaseModel):
    resume_id: str
    job_id: str


class AtsScoreResponse(BaseModel):
    score: float = 0.0
    missing_keywords: list[str] = Field(default_factory=list)


class AtsImproveRequest(BaseModel):
    resume_id: str
    job_id: str


class AtsImproveResponse(BaseModel):
    resume_id: str
    improved_score: float = 0.0
    suggestions: list[str] = Field(default_factory=list)


class AtsHistoryResponse(BaseModel):
    resume_id: str
    scores: list[dict] = Field(default_factory=list)
