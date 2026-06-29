from bson import ObjectId
from pymongo import DESCENDING

from infrastructure.db.repositories.base import MongoRepository
from infrastructure.db.schemas import COLLECTION_ATS_SCORES, AtsScoreDocument


class AtsScoreRepository(MongoRepository[AtsScoreDocument]):
    document_class = AtsScoreDocument
    collection_name = COLLECTION_ATS_SCORES

    async def list_by_resume(self, resume_id: ObjectId | str) -> list[AtsScoreDocument]:
        return await self.find_many(
            {"resume_id": self._to_object_id(resume_id)},
            limit=200,
            sort=[("created_at", DESCENDING)],
        )

    async def find_latest(self, resume_id: ObjectId | str, job_id: ObjectId | str) -> AtsScoreDocument | None:
        document = await self._collection.find_one(
            {
                "resume_id": self._to_object_id(resume_id),
                "job_id": self._to_object_id(job_id),
            },
            sort=[("created_at", DESCENDING)],
        )
        return self.document_class.from_mongo(document)
