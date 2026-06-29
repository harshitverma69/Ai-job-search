"""Structured request logging middleware."""

import time

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from core.logger import get_logger

logger = get_logger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        start = time.perf_counter()
        request_id = getattr(request.state, "request_id", "")
        user_id = getattr(request.state, "user_id", None)

        try:
            response = await call_next(request)
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.info(
                "request_completed",
                request_id=request_id,
                user_id=user_id,
                endpoint=f"{request.method} {request.url.path}",
                status_code=response.status_code,
                latency_ms=latency_ms,
            )
            return response
        except Exception:
            latency_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.error(
                "request_failed",
                request_id=request_id,
                user_id=user_id,
                endpoint=f"{request.method} {request.url.path}",
                latency_ms=latency_ms,
                exc_info=True,
            )
            raise
