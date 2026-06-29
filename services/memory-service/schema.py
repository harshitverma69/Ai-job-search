"""Pydantic schemas for memory_service."""

from pydantic import BaseModel, Field


class MemoryStoreRequest(BaseModel):
    memory_type: str
    content: str
    metadata: dict = Field(default_factory=dict)


class MemoryStoreResponse(BaseModel):
    memory_id: str
    stored: bool = True


class MemorySearchResponse(BaseModel):
    entries: list[dict] = Field(default_factory=list)
    count: int = 0


class MemoryReflectRequest(BaseModel):
    context: str


class MemoryReflectResponse(BaseModel):
    insights: list[str] = Field(default_factory=list)
