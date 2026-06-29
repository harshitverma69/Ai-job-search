"""
Canonical domain event contracts.
All services and agents MUST use these event types only.
"""

from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class EventType(str, Enum):
    JOB_FOUND = "JOB_FOUND"
    JOB_NORMALIZED = "JOB_NORMALIZED"
    JOB_DEDUPLICATED = "JOB_DEDUPLICATED"
    JOB_FILTERED = "JOB_FILTERED"
    JOB_ENRICHED = "JOB_ENRICHED"
    JOB_STORED = "JOB_STORED"
    JOB_SOURCE_FAILED = "JOB_SOURCE_FAILED"
    JOB_SCORED = "JOB_SCORED"
    JOB_RANKED = "JOB_RANKED"
    JOB_MATCHED = "JOB_MATCHED"
    RESUME_GENERATED = "RESUME_GENERATED"
    RESUME_OPTIMIZED = "RESUME_OPTIMIZED"
    RESUME_FINALIZED = "RESUME_FINALIZED"
    RESUME_FAILED = "RESUME_FAILED"
    ATS_SCORED = "ATS_SCORED"
    ATS_IMPROVED = "ATS_IMPROVED"
    ATS_FAILED = "ATS_FAILED"
    ATS_IMPROVEMENT_SUGGESTED = "ATS_IMPROVEMENT_SUGGESTED"
    COVER_LETTER_CREATED = "COVER_LETTER_CREATED"
    APPLICATION_SUBMITTED = "APPLICATION_SUBMITTED"
    REJECTION_RECEIVED = "REJECTION_RECEIVED"
    INTERVIEW_SCHEDULED = "INTERVIEW_SCHEDULED"
    MEMORY_UPDATED = "MEMORY_UPDATED"
    REFLECTION_COMPLETED = "REFLECTION_COMPLETED"
    AGENT_STARTED = "AGENT_STARTED"
    AGENT_COMPLETED = "AGENT_COMPLETED"
    AGENT_FAILED = "AGENT_FAILED"
    FAILURE = "FAILURE"


class DomainEventContract(BaseModel):
    """Immutable event envelope — published to event bus."""

    event_id: str = Field(default_factory=lambda: str(uuid4()))
    event_type: EventType
    aggregate_id: str
    aggregate_type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str | None = None
    causation_id: str | None = None
    version: int = 1

    model_config = {"frozen": True}
