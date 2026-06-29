from bson import ObjectId
from pydantic import Field, field_serializer

from infrastructure.db.schemas.base import MongoDocument, PyObjectId, serialize_object_id
from infrastructure.db.schemas.enums import ReflectionEntityType


class ReflectionLogDocument(MongoDocument):
    entity_type: ReflectionEntityType
    entity_id: PyObjectId

    previous_score: float | None = None
    new_score: float | None = None

    improvements: list[str] = Field(default_factory=list)
    reasoning: str = ""

    @field_serializer("entity_id", when_used="json")
    def serialize_entity_id(self, value: ObjectId) -> str:
        return serialize_object_id(value) or ""
