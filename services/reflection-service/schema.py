"""Pydantic schemas for reflection_service."""

from pydantic import BaseModel, Field


class ReflectionRunRequest(BaseModel):
    entity_type: str
    entity_id: str


class ReflectionRunResponse(BaseModel):
    reflection_id: str
    status: str = "pending"


class ReflectionHistoryResponse(BaseModel):
    reflections: list[dict] = Field(default_factory=list)
    count: int = 0
