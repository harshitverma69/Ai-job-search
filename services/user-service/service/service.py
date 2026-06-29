"""Business logic for user_service — profile persistence via ProfileStore."""

from typing import Any

from core.base.service import BaseService
from services.user_service.adapters.profile_store import ProfileStore


class UserServiceLayer(BaseService):
    def __init__(self, repository=None, event_bus=None) -> None:
        super().__init__(event_bus=event_bus)
        self._repository = repository
        self._profiles = ProfileStore()

    async def get_profile(self, user_id: str) -> dict:
        return await self._profiles.get(user_id)

    async def update_profile(self, payload: dict, user_id: str) -> dict:
        return await self._profiles.save(user_id, payload)

    async def get_preferences(self, user_id: str) -> dict[str, Any]:
        profile = await self._profiles.get(user_id)
        return {
            "work_mode": profile.get("work_mode", "remote"),
            "preferred_locations": profile.get("preferred_locations", []),
            "desired_titles": profile.get("desired_titles", []),
        }

    async def update_preferences(self, payload: dict, user_id: str) -> dict:
        return await self._profiles.save(user_id, payload)
