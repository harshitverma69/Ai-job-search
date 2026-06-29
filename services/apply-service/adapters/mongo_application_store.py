"""MongoDB application persistence with string user/job IDs."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from core.config import get_settings
from core.logger import get_logger

logger = get_logger(__name__)

COLLECTION = "enterprise_applications"


class MongoApplicationStore:
    def __init__(self) -> None:
        self._settings = get_settings()
        self._client = None
        self._collection = None

    async def _col(self):
        if self._collection is not None:
            return self._collection
        from motor.motor_asyncio import AsyncIOMotorClient

        self._client = AsyncIOMotorClient(self._settings.mongodb_uri)
        db = self._client[self._settings.mongodb_database]
        self._collection = db[COLLECTION]
        return self._collection

    async def list_for_user(self, user_id: str) -> list[dict[str, Any]]:
        col = await self._col()
        cursor = col.find({"user_id": user_id, "deleted_at": None}).sort("created_at", -1)
        return [self._serialize(doc) async for doc in cursor]

    async def create(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        app_id = str(uuid4())
        record = {
            "_id": app_id,
            "id": app_id,
            "application_id": app_id,
            "user_id": user_id,
            "job_id": payload.get("job_id", ""),
            "status": payload.get("status", "saved"),
            "notes": payload.get("notes", ""),
            "ats_score": payload.get("ats_score"),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "deleted_at": None,
            "job": payload.get("job") or {
                "id": payload.get("job_id", ""),
                "title": payload.get("job_title", "Role"),
                "company": payload.get("company", ""),
            },
        }
        col = await self._col()
        await col.insert_one(record)
        return self._serialize(record)

    async def get(self, user_id: str, application_id: str) -> dict[str, Any] | None:
        col = await self._col()
        doc = await col.find_one({"_id": application_id, "user_id": user_id, "deleted_at": None})
        return self._serialize(doc) if doc else None

    async def update_status(self, user_id: str, application_id: str, status: str) -> dict[str, Any] | None:
        col = await self._col()
        result = await col.find_one_and_update(
            {"_id": application_id, "user_id": user_id, "deleted_at": None},
            {"$set": {"status": status, "updated_at": datetime.now(timezone.utc).isoformat()}},
            return_document=True,
        )
        return self._serialize(result) if result else None

    async def analytics(self, user_id: str) -> dict[str, Any]:
        apps = await self.list_for_user(user_id)
        by_status: dict[str, int] = {}
        for app in apps:
            status = app.get("status", "saved")
            by_status[status] = by_status.get(status, 0) + 1
        week_ago = datetime.now(timezone.utc).timestamp() - 7 * 86400
        this_week = 0
        for app in apps:
            created = app.get("created_at", "")
            try:
                ts = datetime.fromisoformat(created.replace("Z", "+00:00")).timestamp()
                if ts >= week_ago:
                    this_week += 1
            except ValueError:
                continue
        scores = [app["ats_score"] for app in apps if app.get("ats_score")]
        avg_match = round(sum(scores) / len(scores), 1) if scores else 0.0
        return {
            "total": len(apps),
            "by_status": by_status,
            "applications_this_week": this_week,
            "avg_match_score": avg_match,
        }

    @staticmethod
    def _serialize(doc: dict[str, Any] | None) -> dict[str, Any]:
        if not doc:
            return {}
        data = dict(doc)
        data.pop("_id", None)
        if "id" not in data and doc.get("_id"):
            data["id"] = str(doc["_id"])
        return data
