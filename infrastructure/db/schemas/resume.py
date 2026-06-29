from bson import ObjectId
from pydantic import Field, field_serializer

from infrastructure.db.schemas.base import MongoDocument, OptionalPyObjectId, PyObjectId, serialize_object_id
from infrastructure.db.schemas.enums import ResumeType


class ResumeDocument(MongoDocument):
    user_id: PyObjectId

    version: int = 1
    type: ResumeType = ResumeType.MASTER

    job_id: OptionalPyObjectId = None

    content_markdown: str = ""

    pdf_url: str = ""
    docx_url: str = ""

    embedding_id: str = ""
    ats_score: float | None = None

    @field_serializer("user_id", "job_id", when_used="json")
    def serialize_refs(self, value: ObjectId | None) -> str | None:
        return serialize_object_id(value)
