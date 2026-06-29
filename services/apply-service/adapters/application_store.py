"""In-process application tracking for enterprise API."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

_applications: dict[str, list[dict[str, Any]]] = {}


class ApplicationStore:
    async def list_for_user(self, user_id: str) -> list[dict[str, Any]]:
        return list(_applications.get(user_id, []))

    async def create(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        app_id = str(uuid4())
        record = {
            "id": app_id,
            "application_id": app_id,
            "user_id": user_id,
            "job_id": payload.get("job_id", ""),
            "status": payload.get("status", "saved"),
            "notes": payload.get("notes", ""),
            "ats_score": payload.get("ats_score"),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "job": payload.get("job") or {
                "id": payload.get("job_id", ""),
                "title": payload.get("job_title", "Role"),
                "company": payload.get("company", ""),
            },
        }
        _applications.setdefault(user_id, []).append(record)
        return record

    async def get(self, user_id: str, application_id: str) -> dict[str, Any] | None:
        for app in _applications.get(user_id, []):
            if app.get("id") == application_id or app.get("application_id") == application_id:
                return app
        return None

    async def update_status(self, user_id: str, application_id: str, status: str) -> dict[str, Any] | None:
        for app in _applications.get(user_id, []):
            if app.get("id") == application_id or app.get("application_id") == application_id:
                app["status"] = status
                return app
        return None

    async def analytics(self, user_id: str) -> dict[str, Any]:
        apps = await self.list_for_user(user_id)
        by_status: dict[str, int] = {}
        for app in apps:
            status = app.get("status", "saved")
            by_status[status] = by_status.get(status, 0) + 1
        week_ago = datetime.now(timezone.utc).timestamp() - 7 * 86400
        this_week = sum(
            1 for app in apps
            if datetime.fromisoformat(app["created_at"].replace("Z", "+00:00")).timestamp() >= week_ago
        )
        scores = [app["ats_score"] for app in apps if app.get("ats_score")]
        avg_match = round(sum(scores) / len(scores), 1) if scores else 0.0
        return {
            "total": len(apps),
            "by_status": by_status,
            "applications_this_week": this_week,
            "avg_match_score": avg_match,
        }
