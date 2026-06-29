from pymongo import DESCENDING

from bson import ObjectId

from infrastructure.db.repositories.base import MongoRepository
from infrastructure.db.schemas import COLLECTION_SYSTEM_EVENTS, SystemEventDocument


class SystemEventRepository(MongoRepository[SystemEventDocument]):
    document_class = SystemEventDocument
    collection_name = COLLECTION_SYSTEM_EVENTS

    async def append(self, document: SystemEventDocument) -> ObjectId:
        return await self.insert(document)

    async def list_recent(self, limit: int = 100) -> list[SystemEventDocument]:
        cursor = self._collection.find({}).sort("created_at", DESCENDING).limit(limit)
        return [self.document_class.from_mongo(doc) async for doc in cursor]
