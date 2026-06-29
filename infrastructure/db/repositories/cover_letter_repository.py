from bson import ObjectId
from pymongo import DESCENDING

from infrastructure.db.repositories.base import MongoRepository
from infrastructure.db.schemas import COLLECTION_COVER_LETTERS, CoverLetterDocument


class CoverLetterRepository(MongoRepository[CoverLetterDocument]):
    document_class = CoverLetterDocument
    collection_name = COLLECTION_COVER_LETTERS

    async def list_by_job(self, user_id: ObjectId | str, job_id: ObjectId | str) -> list[CoverLetterDocument]:
        return await self.find_many(
            {
                "user_id": self._to_object_id(user_id),
                "job_id": self._to_object_id(job_id),
            },
            limit=100,
            sort=[("version", DESCENDING)],
        )
