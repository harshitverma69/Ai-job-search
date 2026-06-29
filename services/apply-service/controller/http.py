"""HTTP controller — no business logic."""

from fastapi import APIRouter, Depends, Query, Request

from apps.api.dependencies.auth import get_current_user_id, get_optional_user_id
from core.schemas.api_response import success_response
from services.apply_service.schema import *
from services.apply_service.service.service import ApplyServiceLayer

router = APIRouter(prefix="/applications", tags=['applications'])


def _svc() -> ApplyServiceLayer:
    return ApplyServiceLayer()

@router.post("/apply")
async def apply(request: Request, body: ApplicationApplyRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().apply(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.get("")
async def list_applications(request: Request, user_id: str = Depends(get_current_user_id)):
    data = await _svc().list_applications(user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.get("/{application_id}")
async def get_application(request: Request, application_id: str, user_id: str = Depends(get_current_user_id)):
    data = await _svc().get_application(user_id=user_id, application_id=application_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.put("/{application_id}/status")
async def update_status(request: Request, application_id: str, body: ApplicationStatusUpdateRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().update_status(body.model_dump(), user_id=user_id, application_id=application_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
