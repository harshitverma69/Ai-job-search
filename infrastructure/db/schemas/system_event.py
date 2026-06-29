from typing import Any

from bson import ObjectId
from pydantic import Field, field_serializer

from infrastructure.db.schemas.base import MongoDocument, OptionalPyObjectId, serialize_object_id
from infrastructure.db.schemas.enums import SystemEventType


class SystemEventDocument(MongoDocument):
    """Append-only audit trail for event-driven consistency."""

    event_type: SystemEventType
    entity_type: str = ""
    entity_id: OptionalPyObjectId = None
    payload: dict[str, Any] = Field(default_factory=dict)
    correlation_id: str = ""

    @field_serializer("entity_id", when_used="json")
    def serialize_entity_id(self, value: ObjectId | None) -> str | None:
        return serialize_object_id(value)
