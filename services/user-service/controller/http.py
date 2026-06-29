"""HTTP controller — no business logic."""

from fastapi import APIRouter, Depends, Query, Request

from apps.api.dependencies.auth import get_current_user_id, get_optional_user_id
from core.schemas.api_response import success_response
from services.user_service.schema import *
from services.user_service.service.service import UserServiceLayer

router = APIRouter(prefix="/users", tags=['users'])


def _svc() -> UserServiceLayer:
    return UserServiceLayer()

@router.get("/profile")
async def get_profile(request: Request, user_id: str = Depends(get_current_user_id)):
    data = await _svc().get_profile(user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.put("/profile")
async def update_profile(request: Request, body: UserProfileUpdateRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().update_profile(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.get("/preferences")
async def get_preferences(request: Request, user_id: str = Depends(get_current_user_id)):
    data = await _svc().get_preferences(user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.put("/preferences")
async def update_preferences(request: Request, body: UserPreferencesUpdateRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().update_preferences(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
