"""MongoDB-backed memory store — replaces in-process store when MONGODB_URI is set."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from core.config import get_settings
from core.logger import get_logger
from core.memory.store import MemoryStore

logger = get_logger(__name__)


class MongoMemoryStore(MemoryStore):
    """Structured memory in MongoDB with top-k lazy recall."""

    def __init__(self) -> None:
        self._settings = get_settings()
        self._client = None
        self._collection = None

    async def _get_collection(self):
        if self._collection is not None:
            return self._collection
        from motor.motor_asyncio import AsyncIOMotorClient

        self._client = AsyncIOMotorClient(self._settings.mongodb_uri)
        db = self._client[self._settings.mongodb_database]
        self._collection = db["memory_entries"]
        await self._client.admin.command("ping")
        return self._collection

    async def save(
        self,
        user_id: str,
        agent: str,
        content: dict[str, Any],
        correlation_id: str | None = None,
    ) -> str:
        memory_id = str(uuid4())
        summary = json.dumps(content, default=str)[: self._settings.max_active_context_chars]
        doc = {
            "_id": memory_id,
            "user_id": user_id,
            "agent": agent,
            "summary": summary,
            "content": content,
            "correlation_id": correlation_id,
            "archived": False,
            "created_at": datetime.now(timezone.utc),
        }
        collection = await self._get_collection()
        await collection.insert_one(doc)
        return memory_id

    async def recall_top_k(
        self,
        user_id: str,
        query: str,
        agent: str,
        k: int | None = None,
    ) -> list[dict[str, Any]]:
        limit = k or self._settings.memory_top_k
        collection = await self._get_collection()
        cursor = collection.find(
            {"user_id": user_id, "agent": agent, "archived": False},
        ).sort("created_at", -1).limit(limit)

        entries: list[dict[str, Any]] = []
        async for doc in cursor:
            entries.append({
                "id": doc.get("_id"),
                "user_id": doc.get("user_id"),
                "agent": doc.get("agent"),
                "summary": doc.get("summary", ""),
                "content": doc.get("content", {}),
                "correlation_id": doc.get("correlation_id"),
                "archived": doc.get("archived", False),
            })
        return entries

    async def archive(self, memory_id: str) -> str:
        collection = await self._get_collection()
        await collection.update_one(
            {"_id": memory_id},
            {"$set": {"archived": True, "archived_at": datetime.now(timezone.utc)}},
        )
        return f"archived://{memory_id}"

    async def compress_old_entries(self, user_id: str) -> int:
        collection = await self._get_collection()
        count = await collection.count_documents({"user_id": user_id, "archived": False})
        threshold = 10
        if count <= threshold:
            return 0
        to_archive = count - threshold
        cursor = collection.find(
            {"user_id": user_id, "archived": False},
        ).sort("created_at", 1).limit(to_archive)
        archived = 0
        async for doc in cursor:
            await collection.update_one(
                {"_id": doc["_id"]},
                {"$set": {"archived": True, "archived_at": datetime.now(timezone.utc)}},
            )
            archived += 1
        return archived

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
            self._collection = None
