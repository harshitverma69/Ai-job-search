from bson import ObjectId
from pydantic import Field, field_serializer

from infrastructure.db.schemas.base import MongoDocument, PyObjectId, serialize_object_id


class AtsScoreDocument(MongoDocument):
    resume_id: PyObjectId
    job_id: PyObjectId

    score: float = Field(ge=0.0, le=100.0)

    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)

    @field_serializer("resume_id", "job_id", when_used="json")
    def serialize_refs(self, value: ObjectId) -> str:
        return serialize_object_id(value) or ""
