"""Legacy route aliases for frontend and n8n compatibility."""

from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from apps.api.dependencies.auth import get_current_user_id
from core.schemas.api_response import success_response
from services.apply_service.service.service import ApplyServiceLayer
from services.user_service.schema import UserProfileUpdateRequest
from services.user_service.service.service import UserServiceLayer

router = APIRouter(tags=["compat"])


class AutoApplyRequest(BaseModel):
    application_id: str | None = None
    job_id: str = ""
    apply_url: str = ""
    approve: bool = False


class NotificationItem(BaseModel):
    id: str
    title: str
    message: str
    read: bool = False


def _users() -> UserServiceLayer:
    return UserServiceLayer()


def _apply() -> ApplyServiceLayer:
    return ApplyServiceLayer()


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


@router.post("/auto-apply")
async def auto_apply_compat(
    request: Request,
    body: AutoApplyRequest,
    user_id: str = Depends(get_current_user_id),
):
    payload = body.model_dump()
    if not payload.get("application_id"):
        payload["application_id"] = str(uuid4())
    data = await _apply().apply(payload, user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("/notifications")
async def list_notifications(
    request: Request,
    user_id: str = Depends(get_current_user_id),
):
    analytics = await _apply().analytics(user_id=user_id)
    notifications = [
        NotificationItem(
            id="daily-summary",
            title="Job search summary",
            message=f"You have {analytics.get('total', 0)} tracked applications.",
        ).model_dump(),
    ]
    if analytics.get("applications_this_week", 0) > 0:
        notifications.append(
            NotificationItem(
                id="weekly-activity",
                title="Weekly activity",
                message=f"{analytics['applications_this_week']} applications this week.",
            ).model_dump()
        )
    return success_response(notifications, request_id=getattr(request.state, "request_id", ""))
