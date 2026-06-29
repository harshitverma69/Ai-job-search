from bson import ObjectId
from pymongo import DESCENDING

from infrastructure.db.repositories.base import MongoRepository
from infrastructure.db.schemas import COLLECTION_REFLECTION_LOGS, ReflectionLogDocument


class ReflectionLogRepository(MongoRepository[ReflectionLogDocument]):
    document_class = ReflectionLogDocument
    collection_name = COLLECTION_REFLECTION_LOGS

    async def list_by_entity(self, entity_id: ObjectId | str, limit: int = 50) -> list[ReflectionLogDocument]:
        return await self.find_many(
            {"entity_id": self._to_object_id(entity_id)},
            limit=limit,
            sort=[("created_at", DESCENDING)],
        )
