"""HTTP controller — no business logic."""

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from apps.api.dependencies.auth import get_current_user_id
from core.schemas.api_response import success_response
from services.apply_service.schema import (
    ApplicationApplyRequest,
    ApplicationStatusUpdateRequest,
)
from services.apply_service.service.service import ApplyServiceLayer

router = APIRouter(prefix="/applications", tags=["applications"])


class LegacyApplicationCreate(BaseModel):
    job_id: str
    status: str = "saved"
    job_title: str = ""
    company: str = ""
    notes: str = ""


def _svc() -> ApplyServiceLayer:
    return ApplyServiceLayer()


@router.get("/analytics")
async def analytics(request: Request, user_id: str = Depends(get_current_user_id)):
    data = await _svc().analytics(user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.post("/apply")
async def apply(request: Request, body: ApplicationApplyRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().apply(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.post("")
async def create_application(
    request: Request,
    body: LegacyApplicationCreate,
    user_id: str = Depends(get_current_user_id),
):
    """Legacy-compatible: POST /applications { job_id, status }."""
    data = await _svc().create_application(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.get("")
async def list_applications(request: Request, user_id: str = Depends(get_current_user_id)):
    apps = await _svc().list_applications(user_id=user_id)
    return success_response(apps, request_id=getattr(request.state, "request_id", ""))


@router.get("/{application_id}")
async def get_application(
    request: Request,
    application_id: str,
    user_id: str = Depends(get_current_user_id),
):
    data = await _svc().get_application(user_id=user_id, application_id=application_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))


@router.put("/{application_id}/status")
async def update_status(
    request: Request,
    application_id: str,
    body: ApplicationStatusUpdateRequest,
    user_id: str = Depends(get_current_user_id),
):
    data = await _svc().update_status(body.model_dump(), user_id=user_id, application_id=application_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
