"""Business logic for auth_service — JWT scaffolding, no AI logic."""

from typing import Any
from uuid import uuid4

from core.base.service import BaseService
from core.utils.jwt import create_access_token
from services.auth_service.repository.repository import UserRepositoryAdapter
from services.auth_service.validator import sanitize_string


class AuthServiceLayer(BaseService):
    def __init__(self, repository: UserRepositoryAdapter | None = None, event_bus=None) -> None:
        super().__init__(event_bus=event_bus)
        self._repository = repository or UserRepositoryAdapter()

    async def register(self, payload: dict) -> dict[str, Any]:
        email = sanitize_string(payload.get("email", ""), max_length=320)
        user_id = str(uuid4())
        token = create_access_token(user_id, extra={"email": email})
        return {
            "access_token": token,
            "token_type": "bearer",
            "user_id": user_id,
        }

    async def login(self, payload: dict) -> dict[str, Any]:
        email = sanitize_string(payload.get("email", ""), max_length=320)
        user_id = str(uuid4())
        token = create_access_token(user_id, extra={"email": email})
        return {
            "access_token": token,
            "token_type": "bearer",
            "user_id": user_id,
        }

    async def logout(self, payload: dict, user_id: str) -> dict[str, Any]:
        return {"message": "logged_out", "user_id": user_id}

    async def get_me(self, user_id: str) -> dict[str, Any]:
        return {
            "user_id": user_id,
            "email": "",
            "full_name": "",
        }
