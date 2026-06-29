from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class MongoMemoryStore:
    """
    Structured memory in MongoDB Atlas (or local MongoDB).
    Stores metadata + summaries only — full blobs live on disk.
    Falls back to in-memory dict when URI is unset (tests).
    """

    COLLECTIONS = ("memories", "resume_versions", "reflections", "cover_letters")

    def __init__(self) -> None:
        settings = get_settings()
        self._uri = settings.mongodb_uri
        self._db_name = settings.mongodb_database
        self._client: Any = None
        self._db: Any = None
        self._fallback: dict[str, list] = {c: [] for c in self.COLLECTIONS}

    async def connect(self) -> None:
        if self._db is not None:
            return
        if not self._uri:
            logger.info("mongodb_fallback_mode", reason="MONGODB_URI not set — using disk-only index")
            return
        try:
            from motor.motor_asyncio import AsyncIOMotorClient

            self._client = AsyncIOMotorClient(self._uri)
            self._db = self._client[self._db_name]
            for name in self.COLLECTIONS:
                await self._db[name].create_index([("user_id", 1), ("created_at", -1)])
            logger.info("mongodb_connected", database=self._db_name)
        except Exception as exc:
            logger.warning("mongodb_connect_failed", error=str(exc))

    async def close(self) -> None:
        if self._client:
            self._client.close()
            self._client = None
            self._db = None

    def _col(self, name: str):
        if self._db is not None:
            return self._db[name]
        return None

    async def insert_memory(self, doc: dict[str, Any]) -> str:
        doc["_id"] = doc.get("_id") or str(uuid4())
        doc["created_at"] = doc.get("created_at") or datetime.now(timezone.utc).isoformat()
        col = self._col("memories")
        if col is not None:
            await col.insert_one(doc)
        else:
            self._fallback["memories"].append(doc)
        return doc["_id"]

    async def query_memories(
        self,
        user_id: str,
        memory_types: list[str] | None = None,
        company: str | None = None,
        job_id: str | None = None,
        limit: int = 20,
        projection: dict | None = None,
    ) -> list[dict]:
        filt: dict[str, Any] = {"user_id": user_id}
        if memory_types:
            filt["memory_type"] = {"$in": memory_types}
        if company:
            filt["company"] = {"$regex": company, "$options": "i"}
        if job_id:
            filt["job_id"] = job_id

        proj = projection or {
            "_id": 1, "memory_type": 1, "summary": 1, "company": 1,
            "job_id": 1, "disk_path": 1, "vector_id": 1, "created_at": 1,
        }
        col = self._col("memories")
        if col is not None:
            cursor = col.find(filt, proj).sort("created_at", -1).limit(limit)
            return await cursor.to_list(length=limit)
        results = [m for m in self._fallback["memories"] if m.get("user_id") == user_id]
        if memory_types:
            results = [m for m in results if m.get("memory_type") in memory_types]
        return results[:limit]

    async def insert_resume_version(self, doc: dict[str, Any]) -> str:
        doc["_id"] = doc.get("_id") or str(uuid4())
        doc["created_at"] = doc.get("created_at") or datetime.now(timezone.utc).isoformat()
        col = self._col("resume_versions")
        if col is not None:
            await col.insert_one(doc)
        else:
            self._fallback["resume_versions"].append(doc)
        return doc["_id"]

    async def get_resume_versions_meta(
        self, user_id: str, job_id: str, limit: int = 50
    ) -> list[dict]:
        filt = {"user_id": user_id, "job_id": job_id}
        proj = {
            "_id": 1, "version_number": 1, "ats_score": 1, "disk_path": 1,
            "changelog": 1, "is_final": 1, "archived": 1,
        }
        col = self._col("resume_versions")
        if col is not None:
            cursor = col.find(filt, proj).sort("version_number", -1).limit(limit)
            return await cursor.to_list(length=limit)
        return [
            v for v in self._fallback["resume_versions"]
            if v.get("user_id") == user_id and v.get("job_id") == job_id
        ][:limit]

    async def get_best_resume_meta(self, user_id: str, job_id: str) -> dict | None:
        versions = await self.get_resume_versions_meta(user_id, job_id, limit=100)
        if not versions:
            return None
        return max(versions, key=lambda v: v.get("ats_score") or 0)

    async def insert_reflection(self, doc: dict[str, Any]) -> str:
        doc["_id"] = doc.get("_id") or str(uuid4())
        doc["created_at"] = doc.get("created_at") or datetime.now(timezone.utc).isoformat()
        col = self._col("reflections")
        if col is not None:
            await col.insert_one(doc)
        else:
            self._fallback["reflections"].append(doc)
        return doc["_id"]

    async def count_reflections(self, user_id: str) -> int:
        col = self._col("reflections")
        if col is not None:
            return await col.count_documents({"user_id": user_id})
        return len([r for r in self._fallback["reflections"] if r.get("user_id") == user_id])

    async def get_old_reflections(self, user_id: str, keep: int) -> list[dict]:
        col = self._col("reflections")
        if col is not None:
            cursor = col.find({"user_id": user_id, "compressed": {"$ne": True}}).sort("created_at", 1)
            all_docs = await cursor.to_list(length=1000)
        else:
            all_docs = [r for r in self._fallback["reflections"] if r.get("user_id") == user_id]
        if len(all_docs) <= keep:
            return []
        return all_docs[: len(all_docs) - keep]

    async def update_resume_version(self, version_id: str, updates: dict) -> None:
        col = self._col("resume_versions")
        if col is not None:
            await col.update_one({"_id": version_id}, {"$set": updates})
        else:
            for v in self._fallback["resume_versions"]:
                if v.get("_id") == version_id:
                    v.update(updates)

    async def update_reflection(self, reflection_id: str, updates: dict) -> None:
        col = self._col("reflections")
        if col is not None:
            await col.update_one({"_id": reflection_id}, {"$set": updates})
        else:
            for r in self._fallback["reflections"]:
                if r.get("_id") == reflection_id:
                    r.update(updates)

    async def evict_old_memories(self, user_id: str, keep: int = 100) -> int:
        col = self._col("memories")
        if col is None:
            excess = max(0, len(self._fallback["memories"]) - keep)
            self._fallback["memories"] = self._fallback["memories"][-keep:]
            return excess
        cursor = col.find({"user_id": user_id}, {"_id": 1}).sort("created_at", -1).skip(keep)
        old = await cursor.to_list(length=10000)
        if not old:
            return 0
        ids = [d["_id"] for d in old]
        result = await col.update_many(
            {"_id": {"$in": ids}},
            {"$set": {"evicted": True, "content_in_ram": False}},
        )
        return result.modified_count
