"""Base MongoDB repository with soft-delete and lazy pagination."""

from datetime import datetime
from typing import Any, Generic, TypeVar

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorCollection

from infrastructure.db.connection.mongodb import get_collection
from infrastructure.db.schemas.base import MongoDocument

T = TypeVar("T", bound=MongoDocument)


class MongoRepository(Generic[T]):
    document_class: type[T]
    collection_name: str

    def __init__(self, collection: AsyncIOMotorCollection | None = None) -> None:
        self._collection = collection or get_collection(self.collection_name)

    @staticmethod
    def _to_object_id(value: ObjectId | str) -> ObjectId:
        if isinstance(value, ObjectId):
            return value
        return ObjectId(value)

    @staticmethod
    def _active_filter(extra: dict[str, Any] | None = None) -> dict[str, Any]:
        query: dict[str, Any] = {"deleted_at": None}
        if extra:
            query.update(extra)
        return query

    async def find_by_id(self, document_id: ObjectId | str) -> T | None:
        oid = self._to_object_id(document_id)
        document = await self._collection.find_one(self._active_filter({"_id": oid}))
        return self.document_class.from_mongo(document)

    async def insert(self, document: T) -> ObjectId:
        payload = document.to_mongo(exclude_none=True)
        result = await self._collection.insert_one(payload)
        return result.inserted_id

    async def soft_delete(self, document_id: ObjectId | str) -> bool:
        oid = self._to_object_id(document_id)
        result = await self._collection.update_one(
            {"_id": oid, "deleted_at": None},
            {"$set": {"deleted_at": datetime.utcnow()}},
        )
        return result.modified_count > 0

    async def find_many(
        self,
        filter_query: dict[str, Any],
        limit: int = 50,
        skip: int = 0,
        sort: list[tuple[str, int]] | None = None,
    ) -> list[T]:
        query = self._active_filter(filter_query)
        cursor = self._collection.find(query)
        if sort:
            cursor = cursor.sort(sort)
        cursor = cursor.skip(skip).limit(limit)
        return [self.document_class.from_mongo(doc) async for doc in cursor]

    async def update_fields(self, document_id: ObjectId | str, updates: dict[str, Any]) -> bool:
        oid = self._to_object_id(document_id)
        result = await self._collection.update_one(
            self._active_filter({"_id": oid}),
            {"$set": updates},
        )
        return result.modified_count > 0
