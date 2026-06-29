"""JWT authentication dependencies."""

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from core.config import get_settings
from core.utils.jwt import decode_access_token

_bearer = HTTPBearer(auto_error=False)


async def get_current_user_id(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> str:
    settings = get_settings()
    if settings.app_env == "development":
        dev_user = request.headers.get("X-User-Id")
        if dev_user and (credentials is None or not credentials.credentials):
            request.state.user_id = dev_user
            return dev_user

    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=401, detail="Authentication required")

    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user_id: str = payload["sub"]
    request.state.user_id = user_id
    return user_id


async def get_optional_user_id(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> str | None:
    if credentials is None or not credentials.credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    if payload and "sub" in payload:
        user_id = payload["sub"]
        request.state.user_id = user_id
        return user_id
    return None
