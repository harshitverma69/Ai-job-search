"""Structured memory types for the self-improvement brain layer."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class MemoryType(StrEnum):
    USER_PROFILE = "user_profile"
    SKILL = "skill_memory"
    BEHAVIOR = "behavior_memory"
    WORKFLOW = "workflow_memory"
    FAILURE = "failure_memory"


class OutcomeStatus(StrEnum):
    SUCCESS = "success"
    FAILURE = "failure"
    PARTIAL_SUCCESS = "partial_success"


class UserProfileMemory(BaseModel):
    type: MemoryType = MemoryType.USER_PROFILE
    preferences: dict[str, Any] = Field(default_factory=dict)


class SkillMemory(BaseModel):
    type: MemoryType = MemoryType.SKILL
    skills: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class BehaviorMemory(BaseModel):
    type: MemoryType = MemoryType.BEHAVIOR
    pattern: str = ""
    observation: str = ""


class WorkflowMemory(BaseModel):
    type: MemoryType = MemoryType.WORKFLOW
    workflow: str = ""
    result: OutcomeStatus = OutcomeStatus.PARTIAL_SUCCESS
    issues: list[str] = Field(default_factory=list)


class FailureMemory(BaseModel):
    type: MemoryType = MemoryType.FAILURE
    component: str = ""
    reason: str = ""
    impact: str = ""
    fix_suggestion: str = ""
    occurrence_count: int = 1


class StructuredMemory(BaseModel):
    """Persisted memory record with identity and timestamps."""

    id: str = Field(default_factory=lambda: str(uuid4()))
    user_id: str = ""
    memory_type: MemoryType
    content: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    version: int = 1
