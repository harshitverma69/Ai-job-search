from bson import ObjectId
from pymongo import DESCENDING

from infrastructure.db.repositories.base import MongoRepository
from infrastructure.db.schemas import COLLECTION_MEMORY_ENTRIES, MemoryEntryDocument


class MemoryEntryRepository(MongoRepository[MemoryEntryDocument]):
    document_class = MemoryEntryDocument
    collection_name = COLLECTION_MEMORY_ENTRIES

    async def list_by_type(self, memory_type: str, limit: int = 20, skip: int = 0) -> list[MemoryEntryDocument]:
        return await self.find_many(
            {"type": memory_type},
            limit=limit,
            skip=skip,
            sort=[("created_at", DESCENDING)],
        )
