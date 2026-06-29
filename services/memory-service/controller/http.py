"""HTTP controller — no business logic."""

from fastapi import APIRouter, Depends, Query, Request

from apps.api.dependencies.auth import get_current_user_id, get_optional_user_id
from core.schemas.api_response import success_response
from services.memory_service.schema import *
from services.memory_service.service.service import MemoryServiceLayer

router = APIRouter(prefix="/memory", tags=['memory'])


def _svc() -> MemoryServiceLayer:
    return MemoryServiceLayer()

@router.post("/store")
async def store(request: Request, body: MemoryStoreRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().store(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.get("/search")
async def search(request: Request, user_id: str = Depends(get_current_user_id), q: str = Query(default=''), limit: int = Query(default=10, ge=1, le=100)):
    data = await _svc().search(query=q, limit=limit, user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.post("/reflect")
async def reflect(request: Request, body: MemoryReflectRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().reflect(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
