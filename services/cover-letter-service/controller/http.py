"""HTTP controller — no business logic."""

from fastapi import APIRouter, Depends, Query, Request

from apps.api.dependencies.auth import get_current_user_id, get_optional_user_id
from core.schemas.api_response import success_response
from services.cover_letter_service.schema import *
from services.cover_letter_service.service.service import CoverLetterServiceLayer

router = APIRouter(prefix="/cover-letter", tags=['cover-letter'])


def _svc() -> CoverLetterServiceLayer:
    return CoverLetterServiceLayer()

@router.post("/generate")
async def generate(request: Request, body: CoverLetterGenerateRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().generate(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.get("/{cover_letter_id}")
async def get_cover_letter(request: Request, cover_letter_id: str, user_id: str = Depends(get_current_user_id)):
    data = await _svc().get_cover_letter(user_id=user_id, cover_letter_id=cover_letter_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.post("/regenerate")
async def regenerate(request: Request, body: CoverLetterRegenerateRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().regenerate(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
