from datetime import datetime

from bson import ObjectId
from pydantic import Field, field_serializer

from infrastructure.db.schemas.base import (
    MongoDocument,
    OptionalPyObjectId,
    PyObjectId,
    TimelineEvent,
    serialize_object_id,
)
from infrastructure.db.schemas.enums import ApplicationStatus


class ApplicationDocument(MongoDocument):
    user_id: PyObjectId
    job_id: PyObjectId

    resume_id: OptionalPyObjectId = None
    cover_letter_id: OptionalPyObjectId = None

    status: ApplicationStatus = ApplicationStatus.SAVED
    ats_score: float | None = None

    timeline: list[TimelineEvent] = Field(default_factory=list)

    applied_at: datetime | None = None
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    @field_serializer("user_id", "job_id", "resume_id", "cover_letter_id", when_used="json")
    def serialize_refs(self, value: ObjectId | None) -> str | None:
        return serialize_object_id(value)
