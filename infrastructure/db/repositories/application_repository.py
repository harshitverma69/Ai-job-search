from datetime import datetime

from bson import ObjectId
from pymongo import DESCENDING

from infrastructure.db.repositories.base import MongoRepository
from infrastructure.db.schemas import COLLECTION_APPLICATIONS, ApplicationDocument
from infrastructure.db.schemas.base import TimelineEvent


class ApplicationRepository(MongoRepository[ApplicationDocument]):
    document_class = ApplicationDocument
    collection_name = COLLECTION_APPLICATIONS

    async def find_by_user_and_job(self, user_id: ObjectId | str, job_id: ObjectId | str) -> ApplicationDocument | None:
        document = await self._collection.find_one(
            self._active_filter(
                {
                    "user_id": self._to_object_id(user_id),
                    "job_id": self._to_object_id(job_id),
                }
            )
        )
        return self.document_class.from_mongo(document)

    async def update_status(self, document_id: ObjectId | str, status: str, event: str) -> bool:
        oid = self._to_object_id(document_id)
        timeline_event = TimelineEvent(event=event).model_dump()
        updates: dict = {
            "status": status,
            "updated_at": datetime.utcnow(),
        }
        if status == "APPLIED":
            updates["applied_at"] = datetime.utcnow()

        result = await self._collection.update_one(
            self._active_filter({"_id": oid}),
            {"$set": updates, "$push": {"timeline": timeline_event}},
        )
        return result.modified_count > 0

    async def list_by_user(self, user_id: ObjectId | str, limit: int = 50, skip: int = 0) -> list[ApplicationDocument]:
        return await self.find_many(
            {"user_id": self._to_object_id(user_id)},
            limit=limit,
            skip=skip,
            sort=[("updated_at", DESCENDING)],
        )
