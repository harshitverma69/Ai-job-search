"""HTTP controller — no business logic."""

from fastapi import APIRouter, Depends, Query, Request

from apps.api.dependencies.auth import get_current_user_id, get_optional_user_id
from core.schemas.api_response import success_response
from services.ats_service.schema import *
from services.ats_service.service.service import AtsServiceLayer

router = APIRouter(prefix="/ats", tags=['ats'])


def _svc() -> AtsServiceLayer:
    return AtsServiceLayer()

@router.post("/score")
async def score(request: Request, body: AtsScoreRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().score(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.post("/improve")
async def improve(request: Request, body: AtsImproveRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().improve(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.get("/history/{resume_id}")
async def get_history(request: Request, resume_id: str, user_id: str = Depends(get_current_user_id)):
    data = await _svc().get_history(user_id=user_id, resume_id=resume_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
