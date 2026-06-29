"""HTTP controller — no business logic."""

from fastapi import APIRouter, Depends, Query, Request

from apps.api.dependencies.auth import get_current_user_id, get_optional_user_id
from core.schemas.api_response import success_response
from services.auth_service.schema import *
from services.auth_service.service.service import AuthServiceLayer

router = APIRouter(prefix="/auth", tags=['auth'])


def _svc() -> AuthServiceLayer:
    return AuthServiceLayer()

@router.post("/register")
async def register(request: Request, body: RegisterRequest):
    data = await _svc().register(body.model_dump())
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.post("/login")
async def login(request: Request, body: LoginRequest):
    data = await _svc().login(body.model_dump())
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.post("/logout")
async def logout(request: Request, body: LogoutRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().logout(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.get("/me")
async def get_me(request: Request, user_id: str = Depends(get_current_user_id)):
    data = await _svc().get_me(user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
