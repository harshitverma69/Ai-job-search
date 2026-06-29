"""Base schema types for MongoDB documents."""

from datetime import datetime
from typing import Annotated, Any

from bson import ObjectId
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, field_serializer


def _validate_object_id(value: Any) -> ObjectId:
    if isinstance(value, ObjectId):
        return value
    if isinstance(value, str) and ObjectId.is_valid(value):
        return ObjectId(value)
    raise ValueError(f"Invalid ObjectId: {value!r}")


def _validate_optional_object_id(value: Any) -> ObjectId | None:
    if value is None or value == "":
        return None
    return _validate_object_id(value)


PyObjectId = Annotated[ObjectId, BeforeValidator(_validate_object_id)]
OptionalPyObjectId = Annotated[ObjectId | None, BeforeValidator(_validate_optional_object_id)]


def serialize_object_id(value: ObjectId | None) -> str | None:
    return str(value) if value is not None else None


class MongoDocument(BaseModel):
    """Immutable-friendly base for MongoDB documents."""

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True,
        json_encoders={ObjectId: str, datetime: lambda v: v.isoformat()},
    )

    id: OptionalPyObjectId = Field(default=None, alias="_id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    deleted_at: datetime | None = None

    @field_serializer("id", when_used="json")
    def serialize_id(self, value: ObjectId | None) -> str | None:
        return serialize_object_id(value)

    def to_mongo(self, exclude_none: bool = False) -> dict[str, Any]:
        data = self.model_dump(by_alias=True, exclude_none=exclude_none)
        if data.get("_id") is None:
            data.pop("_id", None)
        return data

    @classmethod
    def from_mongo(cls, document: dict[str, Any] | None) -> MongoDocument | None:
        if document is None:
            return None
        return cls.model_validate(document)


class TimelineEvent(BaseModel):
    event: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class MemoryMetadata(BaseModel):
    source: str = ""
    importance_score: float = Field(default=0.0, ge=0.0, le=1.0)


class UserProfile(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    headline: str = ""
    skills: list[str] = Field(default_factory=list)
    experience_years: float = 0.0
    current_role: str = ""
    preferred_roles: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)
    salary_expectation: str = ""
    resume_master_id: OptionalPyObjectId = None

    @field_serializer("resume_master_id", when_used="json")
    def serialize_resume_master_id(self, value: ObjectId | None) -> str | None:
        return serialize_object_id(value)


class UserPreferences(BaseModel):
    remote: bool = False
    job_types: list[str] = Field(default_factory=list)
    notice_period: str = ""
