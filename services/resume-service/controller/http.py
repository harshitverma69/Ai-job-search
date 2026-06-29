"""HTTP controller — no business logic."""

from fastapi import APIRouter, Depends, Query, Request

from apps.api.dependencies.auth import get_current_user_id, get_optional_user_id
from core.schemas.api_response import success_response
from services.resume_service.schema import *
from services.resume_service.service.service import ResumeServiceLayer

router = APIRouter(prefix="/resume", tags=['resume'])


def _svc() -> ResumeServiceLayer:
    return ResumeServiceLayer()

@router.post("/generate")
async def generate(request: Request, body: ResumeGenerateRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().generate(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.get("")
async def list_resumes(request: Request, user_id: str = Depends(get_current_user_id)):
    data = await _svc().list_resumes(user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.get("/{resume_id}")
async def get_resume(request: Request, resume_id: str, user_id: str = Depends(get_current_user_id)):
    data = await _svc().get_resume(user_id=user_id, resume_id=resume_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.post("/optimize")
async def optimize(request: Request, body: ResumeOptimizeRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().optimize(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.post("/export")
async def export(request: Request, body: ResumeExportRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().export(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
