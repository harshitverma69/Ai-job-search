"""Factory — MongoDB application store with in-process fallback."""

from __future__ import annotations

from core.config import get_settings

from services.apply_service.adapters.application_store import ApplicationStore
from services.apply_service.adapters.mongo_application_store import MongoApplicationStore


def get_application_store():
    settings = get_settings()
    if settings.mongodb_uri:
        try:
            return MongoApplicationStore()
        except Exception:
            pass
    return ApplicationStore()
