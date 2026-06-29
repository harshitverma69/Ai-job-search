"""Centralized error handling — never expose raw exceptions to clients."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from core.exceptions import CareerOSError, ValidationError
from core.schemas.api_response import error_response


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(CareerOSError)
    async def career_os_handler(request: Request, exc: CareerOSError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        body = error_response(
            code=exc.code,
            message=exc.message,
            details=exc.details,
            request_id=request_id,
        )
        return JSONResponse(status_code=400, content=body)

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        body = error_response(
            code=ValidationError.code,
            message="Request validation failed",
            details={"errors": exc.errors()},
            request_id=request_id,
        )
        return JSONResponse(status_code=422, content=body)

    @app.exception_handler(StarletteHTTPException)
    async def http_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        body = error_response(
            code="HTTP_ERROR",
            message=str(exc.detail),
            request_id=request_id,
        )
        return JSONResponse(status_code=exc.status_code, content=body)

    @app.exception_handler(Exception)
    async def unhandled_handler(request: Request, exc: Exception) -> JSONResponse:
        request_id = getattr(request.state, "request_id", "")
        body = error_response(
            code="INTERNAL_ERROR",
            message="An unexpected error occurred",
            request_id=request_id,
        )
        return JSONResponse(status_code=500, content=body)
