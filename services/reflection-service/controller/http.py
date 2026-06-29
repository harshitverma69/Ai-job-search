"""HTTP controller — no business logic."""

from fastapi import APIRouter, Depends, Query, Request

from apps.api.dependencies.auth import get_current_user_id, get_optional_user_id
from core.schemas.api_response import success_response
from services.reflection_service.schema import *
from services.reflection_service.service.service import ReflectionServiceLayer

router = APIRouter(prefix="/reflection", tags=['reflection'])


def _svc() -> ReflectionServiceLayer:
    return ReflectionServiceLayer()

@router.post("/run")
async def run(request: Request, body: ReflectionRunRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().run(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.get("/history")
async def get_history(request: Request, user_id: str = Depends(get_current_user_id)):
    data = await _svc().get_history(user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
