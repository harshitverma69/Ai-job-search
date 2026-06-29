"""Register kebab-case service package paths for pytest without editable install."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Service packages only — agent packages loaded lazily by individual tests
PACKAGE_DIR: dict[str, str] = {
    "services.job_search_service": "services/job-search-service",
    "services.job_search_service.controller": "services/job-search-service/controller",
    "services.job_search_service.service": "services/job-search-service/service",
    "services.job_search_service.repository": "services/job-search-service/repository",
    "services.resume_service": "services/resume-service",
    "services.resume_service.controller": "services/resume-service/controller",
    "services.resume_service.service": "services/resume-service/service",
    "services.resume_service.repository": "services/resume-service/repository",
    "services.ats_service": "services/ats-service",
    "services.ats_service.controller": "services/ats-service/controller",
    "services.ats_service.service": "services/ats-service/service",
    "services.ats_service.repository": "services/ats-service/repository",
    "services.cover_letter_service": "services/cover-letter-service",
    "services.cover_letter_service.controller": "services/cover-letter-service/controller",
    "services.cover_letter_service.service": "services/cover-letter-service/service",
    "services.cover_letter_service.repository": "services/cover-letter-service/repository",
    "services.apply_service": "services/apply-service",
    "services.apply_service.controller": "services/apply-service/controller",
    "services.apply_service.service": "services/apply-service/service",
    "services.apply_service.repository": "services/apply-service/repository",
    "services.auth_service": "services/auth-service",
    "services.auth_service.controller": "services/auth-service/controller",
    "services.auth_service.service": "services/auth-service/service",
    "services.auth_service.repository": "services/auth-service/repository",
    "services.user_service": "services/user-service",
    "services.user_service.controller": "services/user-service/controller",
    "services.user_service.service": "services/user-service/service",
    "services.user_service.repository": "services/user-service/repository",
    "services.memory_service": "services/memory-service",
    "services.memory_service.controller": "services/memory-service/controller",
    "services.memory_service.service": "services/memory-service/service",
    "services.memory_service.repository": "services/memory-service/repository",
    "services.reflection_service": "services/reflection-service",
    "services.reflection_service.controller": "services/reflection-service/controller",
    "services.reflection_service.service": "services/reflection-service/service",
    "services.reflection_service.repository": "services/reflection-service/repository",
}


def _register_path(fullname: str, folder: str) -> None:
    if fullname in sys.modules:
        return
    path = ROOT / folder
    init = path / "__init__.py"
    if not init.exists():
        init.write_text('"""Service package."""\n', encoding="utf-8")
    spec = importlib.util.spec_from_file_location(
        fullname,
        init,
        submodule_search_locations=[str(path)],
    )
    if spec is None or spec.loader is None:
        return
    module = importlib.util.module_from_spec(spec)
    sys.modules[fullname] = module
    spec.loader.exec_module(module)


for _name in sorted(PACKAGE_DIR, key=lambda k: k.count(".")):
    _register_path(_name, PACKAGE_DIR[_name])

# Parent namespace packages (no exec — avoids eager agent imports)
for _parent in ("services",):
    if _parent not in sys.modules:
        import types

        pkg = types.ModuleType(_parent)
        pkg.__path__ = []  # type: ignore[attr-defined]
        sys.modules[_parent] = pkg


@pytest.fixture(autouse=True)
def _isolate_test_globals(monkeypatch):
    """Prevent .env MongoDB/Redis settings from polluting unit tests."""
    from core.config.settings import get_settings
    from core.events import reset_event_bus
    from core.memory.store import InMemoryMemoryStore, set_memory_store

    get_settings.cache_clear()
    monkeypatch.setenv("MONGODB_URI", "")
    monkeypatch.setenv("EVENT_BUS_USE_REDIS", "false")
    monkeypatch.setenv("EVENT_BUS_REDIS_CONSUME", "false")
    set_memory_store(InMemoryMemoryStore())
    reset_event_bus()
    yield
    reset_event_bus()
    set_memory_store(InMemoryMemoryStore())


@pytest.fixture
def sample_profile():
    from agents.resume_agent.schemas import UserProfileData

    return UserProfileData(
        full_name="Jane Doe",
        email="jane@example.com",
        skills=["Python", "FastAPI", "MongoDB", "Docker"],
        experience=[
            {
                "title": "Software Engineer",
                "company": "Acme",
                "bullets": [
                    "Built REST APIs with FastAPI",
                    "Deployed services on Docker",
                ],
            }
        ],
        projects=[{"name": "Career OS", "description": "Built AI job search platform with MongoDB"}],
        education="B.S. Computer Science",
        certifications=["AWS Certified Developer"],
        summary="Backend engineer focused on Python microservices.",
    )


@pytest.fixture
def sample_job():
    from agents.resume_agent.schemas import JobDescriptionData

    return JobDescriptionData(
        title="Senior Backend Engineer",
        company="TechCorp",
        description=(
            "We need a Senior Backend Engineer with Python, FastAPI, MongoDB, Docker, "
            "Kubernetes, and microservices experience. Strong communication and leadership."
        ),
        required_skills=["Python", "FastAPI", "MongoDB", "Docker"],
        nice_to_have=["Kubernetes", "AWS"],
    )
