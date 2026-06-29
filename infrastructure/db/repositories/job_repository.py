from pymongo import DESCENDING

from infrastructure.db.repositories.base import MongoRepository
from infrastructure.db.schemas import COLLECTION_JOBS, JobDocument


class JobRepository(MongoRepository[JobDocument]):
    document_class = JobDocument
    collection_name = COLLECTION_JOBS

    async def find_by_company_title(self, company: str, title: str) -> JobDocument | None:
        document = await self._collection.find_one(
            self._active_filter({"company": company, "title": title})
        )
        return self.document_class.from_mongo(document)

    async def list_recent(self, limit: int = 50, skip: int = 0) -> list[JobDocument]:
        return await self.find_many(
            {},
            limit=limit,
            skip=skip,
            sort=[("created_at", DESCENDING)],
        )
