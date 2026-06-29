from datetime import datetime

from bson import ObjectId
from pymongo import DESCENDING

from infrastructure.db.repositories.base import MongoRepository
from infrastructure.db.schemas import COLLECTION_USERS, UserDocument


class UserRepository(MongoRepository[UserDocument]):
    document_class = UserDocument
    collection_name = COLLECTION_USERS

    async def find_by_email(self, email: str) -> UserDocument | None:
        document = await self._collection.find_one(self._active_filter({"email": email.lower()}))
        return self.document_class.from_mongo(document)

    async def update(self, document_id: ObjectId | str, updates: dict) -> bool:
        updates = {**updates, "updated_at": datetime.utcnow()}
        return await self.update_fields(document_id, updates)
