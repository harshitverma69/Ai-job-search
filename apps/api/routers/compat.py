"""Legacy route aliases for frontend compatibility."""

from fastapi import APIRouter, Depends, Request

from apps.api.dependencies.auth import get_current_user_id
from core.schemas.api_response import success_response
from services.user_service.schema import UserProfileUpdateRequest
from services.user_service.service.service import UserServiceLayer

router = APIRouter(tags=["compat"])


def _users() -> UserServiceLayer:
    return UserServiceLayer()


@router.get("/profile")
async def get_profile_compat(request: Request, user_id: str = Depends(get_current_user_id)):
    data = await _users().get_profile(user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.put("/profile")
async def update_profile_compat(
    request: Request,
    body: UserProfileUpdateRequest,
    user_id: str = Depends(get_current_user_id),
):
    data = await _users().update_profile(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
