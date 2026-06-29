from bson import ObjectId
from pymongo import DESCENDING

from infrastructure.db.repositories.base import MongoRepository
from infrastructure.db.schemas import COLLECTION_RESUMES, ResumeDocument


class ResumeRepository(MongoRepository[ResumeDocument]):
    document_class = ResumeDocument
    collection_name = COLLECTION_RESUMES

    async def get_latest_version(self, user_id: ObjectId | str, resume_type: str) -> ResumeDocument | None:
        document = await self._collection.find_one(
            self._active_filter(
                {
                    "user_id": self._to_object_id(user_id),
                    "type": resume_type,
                }
            ),
            sort=[("version", DESCENDING)],
        )
        return self.document_class.from_mongo(document)

    async def list_versions(self, user_id: ObjectId | str, limit: int = 20) -> list[ResumeDocument]:
        return await self.find_many(
            {"user_id": self._to_object_id(user_id)},
            limit=limit,
            sort=[("version", DESCENDING)],
        )
