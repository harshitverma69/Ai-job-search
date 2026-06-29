from bson import ObjectId
from pydantic import field_serializer

from infrastructure.db.schemas.base import MongoDocument, PyObjectId, serialize_object_id
from infrastructure.db.schemas.enums import CoverLetterTone


class CoverLetterDocument(MongoDocument):
    user_id: PyObjectId
    job_id: PyObjectId

    version: int = 1
    content: str = ""

    tone: CoverLetterTone = CoverLetterTone.FORMAL
    embedding_id: str = ""

    @field_serializer("user_id", "job_id", when_used="json")
    def serialize_refs(self, value: ObjectId) -> str:
        return serialize_object_id(value) or ""
