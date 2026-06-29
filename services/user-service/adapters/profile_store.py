"""In-process profile persistence backed by memory integration."""

from __future__ import annotations

from typing import Any

from core.memory.integration import MemoryIntegration

_profiles: dict[str, dict[str, Any]] = {}


class ProfileStore:
    """Enterprise profile store — persists via memory integration."""

    def __init__(self) -> None:
        self._memory = MemoryIntegration()

    async def get(self, user_id: str) -> dict[str, Any]:
        if user_id in _profiles:
            return _profiles[user_id]
        memories = await self._memory.query_before_execution(
            user_id=user_id,
            agent="user_profile",
            query="profile",
            k=1,
        )
        if memories:
            content = memories[0].get("content") or memories[0]
            if isinstance(content, dict) and content.get("user_profile"):
                profile = content["user_profile"]
                _profiles[user_id] = profile
                return profile
        return {
            "desired_titles": [],
            "skills": [],
            "years_experience": 0,
            "preferred_locations": [],
            "work_mode": "remote",
            "master_resume": {},
        }

    async def save(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        profile = {**await self.get(user_id), **payload, "user_id": user_id}
        _profiles[user_id] = profile
        await self._memory.persist_after_execution(
            user_id=user_id,
            agent="user_profile",
            output={"user_profile": profile},
        )
        return profile
