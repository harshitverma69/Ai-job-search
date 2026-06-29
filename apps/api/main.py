from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.middleware import (
    LoggingMiddleware,
    RateLimitMiddleware,
    RequestIdMiddleware,
    register_exception_handlers,
)
from apps.api.routers import agents, compat, events, health
from core.config import get_settings
from core.events import get_event_bus, reset_event_bus
from core.logger import configure_logging
from services.apply_service.controller.http import router as applications_router
from services.ats_service.controller.http import router as ats_router
from services.auth_service.controller.http import router as auth_router
from services.cover_letter_service.controller.http import router as cover_letter_router
from services.job_search_service.controller.http import router as jobs_router
from services.memory_service.controller.http import router as memory_router
from services.reflection_service.controller.http import router as reflection_router
from services.resume_service.controller.http import router as resume_router
from services.user_service.controller.http import router as user_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.app_env)
    get_event_bus()
    redis_consumer = None
    if settings.mongodb_uri:
        try:
            from infrastructure.db.connection.mongodb import connect_mongodb

            await connect_mongodb()
        except Exception:
            pass
    try:
        from infrastructure.db.connection.qdrant import connect_qdrant
        from infrastructure.db.qdrant_collections import setup_qdrant_collections

        connect_qdrant()
        setup_qdrant_collections()
    except Exception:
        pass
    if settings.event_bus_use_redis and settings.event_bus_redis_consume and settings.redis_url:
        try:
            from core.events import RedisEventConsumer

            redis_consumer = RedisEventConsumer(bus=get_event_bus())
            await redis_consumer.start()
            app.state.redis_event_consumer = redis_consumer
        except Exception:
            redis_consumer = None
    yield
    if redis_consumer is not None:
        try:
            await redis_consumer.stop()
        except Exception:
            pass
    try:
        from infrastructure.db.connection.qdrant import disconnect_qdrant

        disconnect_qdrant()
    except Exception:
        pass
    if settings.mongodb_uri:
        try:
            from infrastructure.db.connection.mongodb import disconnect_mongodb

            await disconnect_mongodb()
        except Exception:
            pass
    reset_event_bus()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description="AI Career OS — Backend APIs & Service Layer",
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )

    app.add_middleware(RateLimitMiddleware)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_exception_handlers(app)

    prefix = "/api/v1"
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth_router, prefix=prefix)
    app.include_router(user_router, prefix=prefix)
    app.include_router(jobs_router, prefix=prefix)
    app.include_router(resume_router, prefix=prefix)
    app.include_router(ats_router, prefix=prefix)
    app.include_router(cover_letter_router, prefix=prefix)
    app.include_router(applications_router, prefix=prefix)
    app.include_router(memory_router, prefix=prefix)
    app.include_router(reflection_router, prefix=prefix)
    app.include_router(compat.router, prefix=prefix)
    app.include_router(events.router, prefix=prefix)
    app.include_router(agents.router, prefix=prefix)
    return app


app = create_app()
