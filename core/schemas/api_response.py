"""Standard API request/response envelope — all controllers MUST use these types."""

from datetime import UTC, datetime
from typing import Any, Generic, TypeVar
from uuid import uuid4

from pydantic import BaseModel, Field

T = TypeVar("T")


class ResponseMeta(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    request_id: str = ""


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ApiSuccessResponse(BaseModel, Generic[T]):
    success: bool = True
    data: T
    meta: ResponseMeta = Field(default_factory=ResponseMeta)


class ApiErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail
    meta: ResponseMeta = Field(default_factory=ResponseMeta)


def success_response(data: Any, request_id: str = "") -> dict[str, Any]:
    return ApiSuccessResponse(
        data=data,
        meta=ResponseMeta(request_id=request_id or str(uuid4())),
    ).model_dump()


def error_response(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    request_id: str = "",
) -> dict[str, Any]:
    return ApiErrorResponse(
        error=ErrorDetail(code=code, message=message, details=details or {}),
        meta=ResponseMeta(request_id=request_id or str(uuid4())),
    ).model_dump()
