"""HTTP controller — no business logic."""

from fastapi import APIRouter, Depends, Query, Request

from apps.api.dependencies.auth import get_current_user_id, get_optional_user_id
from core.schemas.api_response import success_response
from services.job_search_service.schema import *
from services.job_search_service.service.service import JobSearchServiceLayer

router = APIRouter(prefix="/jobs", tags=['jobs'])


def _svc() -> JobSearchServiceLayer:
    return JobSearchServiceLayer()

@router.get("")
async def list_jobs(request: Request):
    data = await _svc().list_jobs()
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.post("/search")
async def search_jobs(request: Request, body: JobSearchRequest):
    data = await _svc().search_jobs(body.model_dump())
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.get("/{job_id}")
async def get_job(request: Request, job_id: str):
    data = await _svc().get_job(job_id=job_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))

@router.post("/sync")
async def sync_jobs(request: Request, body: JobSyncRequest, user_id: str = Depends(get_current_user_id)):
    data = await _svc().sync_jobs(body.model_dump(), user_id=user_id)
    return success_response(data, request_id=getattr(request.state, "request_id", ""))
