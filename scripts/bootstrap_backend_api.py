#!/usr/bin/env python3
"""Generate service layer scaffolds for AI Career OS backend APIs."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SERVICE_DEFS: dict[str, dict] = {
    "auth-service": {
        "module": "auth_service",
        "prefix": "/auth",
        "tags": ["auth"],
        "repo_class": "UserRepository",
        "repo_import": "infrastructure.db.repositories.UserRepository",
        "event_type": None,
        "endpoints": [
            ("POST", "/register", "register", "RegisterRequest", "AuthTokenResponse", False),
            ("POST", "/login", "login", "LoginRequest", "AuthTokenResponse", False),
            ("POST", "/logout", "logout", "LogoutRequest", "MessageResponse", True),
            ("GET", "/me", "get_me", None, "UserMeResponse", True),
        ],
    },
    "user-service": {
        "module": "user_service",
        "prefix": "/users",
        "tags": ["users"],
        "repo_class": "UserRepository",
        "repo_import": "infrastructure.db.repositories.UserRepository",
        "event_type": None,
        "endpoints": [
            ("GET", "/profile", "get_profile", None, "UserProfileResponse", True),
            ("PUT", "/profile", "update_profile", "UserProfileUpdateRequest", "UserProfileResponse", True),
            ("GET", "/preferences", "get_preferences", None, "UserPreferencesResponse", True),
            ("PUT", "/preferences", "update_preferences", "UserPreferencesUpdateRequest", "UserPreferencesResponse", True),
        ],
    },
    "job-search-service": {
        "module": "job_search_service",
        "prefix": "/jobs",
        "tags": ["jobs"],
        "repo_class": "JobRepository",
        "repo_import": "infrastructure.db.repositories.JobRepository",
        "event_type": "JOB_FOUND",
        "endpoints": [
            ("GET", "", "list_jobs", None, "JobListResponse", False),
            ("POST", "/search", "search_jobs", "JobSearchRequest", "JobSearchResponse", False),
            ("GET", "/{job_id}", "get_job", None, "JobDetailResponse", False),
            ("POST", "/sync", "sync_jobs", "JobSyncRequest", "JobSyncResponse", True),
        ],
    },
    "resume-service": {
        "module": "resume_service",
        "prefix": "/resume",
        "tags": ["resume"],
        "repo_class": "ResumeRepository",
        "repo_import": "infrastructure.db.repositories.ResumeRepository",
        "event_type": "RESUME_GENERATED",
        "endpoints": [
            ("POST", "/generate", "generate", "ResumeGenerateRequest", "ResumeGenerateResponse", True),
            ("GET", "", "list_resumes", None, "ResumeListResponse", True),
            ("GET", "/{resume_id}", "get_resume", None, "ResumeDetailResponse", True),
            ("POST", "/optimize", "optimize", "ResumeOptimizeRequest", "ResumeOptimizeResponse", True),
            ("POST", "/export", "export", "ResumeExportRequest", "ResumeExportResponse", True),
        ],
    },
    "ats-service": {
        "module": "ats_service",
        "prefix": "/ats",
        "tags": ["ats"],
        "repo_class": "AtsScoreRepository",
        "repo_import": "infrastructure.db.repositories.AtsScoreRepository",
        "event_type": "ATS_SCORED",
        "endpoints": [
            ("POST", "/score", "score", "AtsScoreRequest", "AtsScoreResponse", True),
            ("POST", "/improve", "improve", "AtsImproveRequest", "AtsImproveResponse", True),
            ("GET", "/history/{resume_id}", "get_history", None, "AtsHistoryResponse", True),
        ],
    },
    "cover-letter-service": {
        "module": "cover_letter_service",
        "prefix": "/cover-letter",
        "tags": ["cover-letter"],
        "repo_class": "CoverLetterRepository",
        "repo_import": "infrastructure.db.repositories.CoverLetterRepository",
        "event_type": "COVER_LETTER_CREATED",
        "endpoints": [
            ("POST", "/generate", "generate", "CoverLetterGenerateRequest", "CoverLetterGenerateResponse", True),
            ("GET", "/{cover_letter_id}", "get_cover_letter", None, "CoverLetterDetailResponse", True),
            ("POST", "/regenerate", "regenerate", "CoverLetterRegenerateRequest", "CoverLetterGenerateResponse", True),
        ],
    },
    "apply-service": {
        "module": "apply_service",
        "prefix": "/applications",
        "tags": ["applications"],
        "repo_class": "ApplicationRepository",
        "repo_import": "infrastructure.db.repositories.ApplicationRepository",
        "event_type": "APPLICATION_SUBMITTED",
        "endpoints": [
            ("POST", "/apply", "apply", "ApplicationApplyRequest", "ApplicationApplyResponse", True),
            ("GET", "", "list_applications", None, "ApplicationListResponse", True),
            ("GET", "/{application_id}", "get_application", None, "ApplicationDetailResponse", True),
            ("PUT", "/{application_id}/status", "update_status", "ApplicationStatusUpdateRequest", "ApplicationDetailResponse", True),
        ],
    },
    "memory-service": {
        "module": "memory_service",
        "prefix": "/memory",
        "tags": ["memory"],
        "repo_class": "MemoryEntryRepository",
        "repo_import": "infrastructure.db.repositories.MemoryEntryRepository",
        "event_type": "MEMORY_UPDATED",
        "endpoints": [
            ("POST", "/store", "store", "MemoryStoreRequest", "MemoryStoreResponse", True),
            ("GET", "/search", "search", None, "MemorySearchResponse", True),
            ("POST", "/reflect", "reflect", "MemoryReflectRequest", "MemoryReflectResponse", True),
        ],
    },
    "reflection-service": {
        "module": "reflection_service",
        "prefix": "/reflection",
        "tags": ["reflection"],
        "repo_class": "ReflectionLogRepository",
        "repo_import": "infrastructure.db.repositories.ReflectionLogRepository",
        "event_type": "REFLECTION_COMPLETED",
        "endpoints": [
            ("POST", "/run", "run", "ReflectionRunRequest", "ReflectionRunResponse", True),
            ("GET", "/history", "get_history", None, "ReflectionHistoryResponse", True),
        ],
    },
}


def _schema_py(module: str, event_type: str | None) -> str:
    event_note = f"# Emits: {event_type}" if event_type else "# No domain events"
    return f'''"""Pydantic schemas for {module} — input/output DTOs."""

from typing import Any

from pydantic import BaseModel, Field

{event_note}


class MessageResponse(BaseModel):
    message: str = "ok"


class PlaceholderData(BaseModel):
    """Scaffolding placeholder — replace with domain-specific fields."""

    id: str = ""
    status: str = "pending"
    metadata: dict[str, Any] = Field(default_factory=dict)
'''


def _validator_py(module: str) -> str:
    return f'''"""Input validation and sanitization for {module}."""

from pydantic import BaseModel


def validate_request(model: type[BaseModel], data: dict) -> BaseModel:
    """Schema-based validation entry point."""
    return model.model_validate(data)


def sanitize_string(value: str, max_length: int = 500) -> str:
    return value.strip()[:max_length]
'''


def _mapper_py(module: str, repo_class: str) -> str:
    return f'''"""Map between DB documents and API DTOs for {module}."""

from typing import Any


def document_to_dict(document: Any) -> dict:
    if document is None:
        return {{}}
    if hasattr(document, "model_dump"):
        return document.model_dump()
    if hasattr(document, "to_dict"):
        return document.to_dict()
    return dict(document) if isinstance(document, dict) else {{"id": str(document)}}


def to_list_response(items: list[Any], key: str = "items") -> dict:
    return {{key: [document_to_dict(i) for i in items], "count": len(items)}}
'''


def _repository_py(folder: str, module: str, repo_class: str, repo_import: str) -> str:
    return f'''"""Repository layer — DB access only, wraps infrastructure repositories."""

from {repo_import} as InfraRepo


class {repo_class}Adapter:
    """Adapter over infrastructure {repo_class} — no business logic."""

    def __init__(self, repo: InfraRepo | None = None) -> None:
        self._repo = repo

    async def _get_repo(self) -> InfraRepo:
        if self._repo is None:
            self._repo = InfraRepo()
        return self._repo

    async def find_by_id(self, document_id: str):
        repo = await self._get_repo()
        return await repo.find_by_id(document_id)

    async def insert(self, document):
        repo = await self._get_repo()
        return await repo.insert(document)
'''


def _service_py(folder: str, module: str, event_type: str | None) -> str:
    class_name = "".join(p.capitalize() for p in module.split("_")) + "Layer"
    emit_block = ""
    if event_type:
        emit_block = f'''
        await self.emit(
            EventType.{event_type},
            aggregate_id=result.get("id", "pending"),
            aggregate_type="{module.replace("_service", "")}",
            payload=result,
        )'''
    return f'''"""Business logic for {module} — no HTTP, no direct controller imports."""

from typing import Any
from uuid import uuid4

from core.base.service import BaseService
from core.events.types import EventType
from services.{module}.repository.repository import *
from services.{module}.schema import PlaceholderData
from services.{module}.validator import sanitize_string


class {class_name}(BaseService):
    def __init__(self, repository=None, event_bus=None) -> None:
        super().__init__(event_bus=event_bus)
        self._repository = repository

    async def _stub(self, operation: str, **kwargs: Any) -> dict[str, Any]:
        """Scaffolding stub — replace with real business logic."""
        result = {{
            "id": str(uuid4()),
            "status": "pending",
            "operation": operation,
            **{{k: v for k, v in kwargs.items() if v is not None}},
        }}{emit_block}
        return result
'''


def _controller_py(defn: dict) -> str:
    module = defn["module"]
    prefix = defn["prefix"]
    tags = defn["tags"]
    class_name = "".join(p.capitalize() for p in module.split("_")) + "Layer"

    lines = [
        '"""HTTP controller — no business logic."""',
        "",
        "from fastapi import APIRouter, Depends, Query, Request",
        "",
        "from apps.api.dependencies.auth import get_current_user_id, get_optional_user_id",
        "from core.schemas.api_response import success_response",
        f"from services.{module}.schema import *",
        f"from services.{module}.service.service import {class_name}",
        "",
        f'router = APIRouter(prefix="{prefix}", tags={tags})',
        "",
        "",
        "def _svc() -> " + class_name + ":",
        f"    return {class_name}()",
        "",
    ]

    for method, path, handler, req_schema, resp_hint, auth_required in defn["endpoints"]:
        deps = "user_id: str = Depends(get_current_user_id)" if auth_required else ""
        path_params = ""
        extra_params = ""
        if "{job_id}" in path:
            extra_params = ", job_id: str"
        elif "{resume_id}" in path:
            extra_params = ", resume_id: str"
        elif "{cover_letter_id}" in path:
            extra_params = ", cover_letter_id: str"
        elif "{application_id}" in path:
            extra_params = ", application_id: str"

        if handler == "search" and "memory" in prefix:
            extra_params = ", q: str = Query(default=''), limit: int = Query(default=10, ge=1, le=100)"

        sig_parts = ["request: Request"]
        if deps:
            sig_parts.append(deps)
        if extra_params:
            sig_parts.append(extra_params.lstrip(", "))
        if req_schema and method in ("POST", "PUT"):
            sig_parts.append(f"body: {req_schema}")

        sig = ", ".join(sig_parts)

        call_args = []
        if req_schema and method in ("POST", "PUT"):
            call_args.append("body.model_dump()")
        if auth_required:
            call_args.append("user_id=user_id")
        if "{job_id}" in path:
            call_args.append("job_id=job_id")
        elif "{resume_id}" in path:
            call_args.append("resume_id=resume_id")
        elif "{cover_letter_id}" in path:
            call_args.append("cover_letter_id=cover_letter_id")
        elif "{application_id}" in path:
            call_args.append("application_id=application_id")
        if handler == "search" and "memory" in prefix:
            call_args.extend(["query=q", "limit=limit", "user_id=user_id"])

        call = f"await _svc().{handler}({', '.join(call_args)})" if call_args else f"await _svc().{handler}()"

        decorator = f'@router.{method.lower()}("{path}")'
        lines.extend([
            decorator,
            f"async def {handler}({sig}):",
            f'    data = {call}',
            '    return success_response(data, request_id=getattr(request.state, "request_id", ""))',
            "",
        ])

    return "\n".join(lines)


def _extend_service_methods(defn: dict, service_content: str) -> str:
    """Append stub methods matching controller handlers."""
    module = defn["module"]
    class_name = "".join(p.capitalize() for p in module.split("_")) + "Layer"
    methods = []

    for method, path, handler, req_schema, _, auth_required in defn["endpoints"]:
        params = ["self"]
        if req_schema and method in ("POST", "PUT"):
            params.append("payload: dict")
        if auth_required:
            params.append("user_id: str")
        if "{job_id}" in path:
            params.append("job_id: str")
        elif "{resume_id}" in path:
            params.append("resume_id: str")
        elif "{cover_letter_id}" in path:
            params.append("cover_letter_id: str")
        elif "{application_id}" in path:
            params.append("application_id: str")
        if handler == "search" and "memory" in defn["prefix"]:
            params.extend(["query: str = ''", "limit: int = 10"])

        sig = ", ".join(params)
        kwargs = []
        if req_schema and method in ("POST", "PUT"):
            kwargs.append("payload=payload")
        if auth_required:
            kwargs.append("user_id=user_id")
        if "{job_id}" in path:
            kwargs.append("job_id=job_id")
        elif "{resume_id}" in path:
            kwargs.append("resume_id=resume_id")
        elif "{cover_letter_id}" in path:
            kwargs.append("cover_letter_id=cover_letter_id")
        elif "{application_id}" in path:
            kwargs.append("application_id=application_id")
        if handler == "search" and "memory" in defn["prefix"]:
            kwargs.extend(["query=query", "limit=limit"])

        kw = ", ".join(kwargs)
        methods.append(f'''
    async def {handler}({sig}) -> dict:
        return await self._stub("{handler}"{", " + kw if kw else ""})
''')

    # Replace the closing of class with methods
    insert_point = service_content.rfind("        return result")
    if insert_point == -1:
        return service_content + "\n".join(methods)

    return service_content[: insert_point + len("        return result")] + "\n" + "\n".join(methods)


def _auth_schemas() -> str:
    return '''"""Pydantic schemas for auth_service — input/output DTOs."""

from typing import Any

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=200)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class LogoutRequest(BaseModel):
    refresh_token: str | None = None


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str


class UserMeResponse(BaseModel):
    user_id: str
    email: str = ""
    full_name: str = ""


class MessageResponse(BaseModel):
    message: str = "ok"
'''


def _user_schemas() -> str:
    return '''"""Pydantic schemas for user_service — input/output DTOs."""

from typing import Any

from pydantic import BaseModel, Field


class UserProfileResponse(BaseModel):
    user_id: str
    full_name: str = ""
    headline: str = ""
    skills: list[str] = Field(default_factory=list)
    experience_years: int = 0


class UserProfileUpdateRequest(BaseModel):
    full_name: str | None = None
    headline: str | None = None
    skills: list[str] | None = None
    experience_years: int | None = None


class UserPreferencesResponse(BaseModel):
    user_id: str
    preferred_locations: list[str] = Field(default_factory=list)
    preferred_titles: list[str] = Field(default_factory=list)
    remote_only: bool = False
    min_salary: int | None = None


class UserPreferencesUpdateRequest(BaseModel):
    preferred_locations: list[str] | None = None
    preferred_titles: list[str] | None = None
    remote_only: bool | None = None
    min_salary: int | None = None
'''


def _job_schemas() -> str:
    return '''"""Pydantic schemas for job_search_service."""

from typing import Any

from pydantic import BaseModel, Field


class JobSearchRequest(BaseModel):
    titles: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    limit: int = Field(default=50, ge=1, le=200)


class JobSearchResponse(BaseModel):
    job_ids: list[str] = Field(default_factory=list)
    count: int = 0


class JobListResponse(BaseModel):
    jobs: list[dict[str, Any]] = Field(default_factory=list)
    count: int = 0


class JobDetailResponse(BaseModel):
    job_id: str
    title: str = ""
    company: str = ""
    location: str = ""


class JobSyncRequest(BaseModel):
    sources: list[str] = Field(default_factory=list)


class JobSyncResponse(BaseModel):
    synced_count: int = 0
    status: str = "pending"
'''


def _resume_schemas() -> str:
    return '''"""Pydantic schemas for resume_service."""

from pydantic import BaseModel, Field


class ResumeGenerateRequest(BaseModel):
    job_id: str


class ResumeGenerateResponse(BaseModel):
    resume_id: str
    status: str = "pending"


class ResumeListResponse(BaseModel):
    resumes: list[dict] = Field(default_factory=list)
    count: int = 0


class ResumeDetailResponse(BaseModel):
    resume_id: str
    content: dict = Field(default_factory=dict)


class ResumeOptimizeRequest(BaseModel):
    resume_id: str
    job_id: str


class ResumeOptimizeResponse(BaseModel):
    resume_id: str
    optimized: bool = False


class ResumeExportRequest(BaseModel):
    resume_id: str
    format: str = "pdf"


class ResumeExportResponse(BaseModel):
    download_url: str = ""
    format: str = "pdf"
'''


def _ats_schemas() -> str:
    return '''"""Pydantic schemas for ats_service."""

from pydantic import BaseModel, Field


class AtsScoreRequest(BaseModel):
    resume_id: str
    job_id: str


class AtsScoreResponse(BaseModel):
    score: float = 0.0
    missing_keywords: list[str] = Field(default_factory=list)


class AtsImproveRequest(BaseModel):
    resume_id: str
    job_id: str


class AtsImproveResponse(BaseModel):
    resume_id: str
    improved_score: float = 0.0
    suggestions: list[str] = Field(default_factory=list)


class AtsHistoryResponse(BaseModel):
    resume_id: str
    scores: list[dict] = Field(default_factory=list)
'''


def _cover_schemas() -> str:
    return '''"""Pydantic schemas for cover_letter_service."""

from pydantic import BaseModel, Field


class CoverLetterGenerateRequest(BaseModel):
    job_id: str
    tone: str = "professional"


class CoverLetterGenerateResponse(BaseModel):
    cover_letter_id: str
    status: str = "pending"


class CoverLetterDetailResponse(BaseModel):
    cover_letter_id: str
    content: str = ""


class CoverLetterRegenerateRequest(BaseModel):
    cover_letter_id: str
    tone: str | None = None
'''


def _apply_schemas() -> str:
    return '''"""Pydantic schemas for apply_service."""

from pydantic import BaseModel, Field


class ApplicationApplyRequest(BaseModel):
    job_id: str
    resume_id: str
    cover_letter_id: str | None = None


class ApplicationApplyResponse(BaseModel):
    application_id: str
    status: str = "SAVED"


class ApplicationListResponse(BaseModel):
    applications: list[dict] = Field(default_factory=list)
    count: int = 0


class ApplicationDetailResponse(BaseModel):
    application_id: str
    job_id: str = ""
    status: str = "SAVED"


class ApplicationStatusUpdateRequest(BaseModel):
    status: str
'''


def _memory_schemas() -> str:
    return '''"""Pydantic schemas for memory_service."""

from pydantic import BaseModel, Field


class MemoryStoreRequest(BaseModel):
    memory_type: str
    content: str
    metadata: dict = Field(default_factory=dict)


class MemoryStoreResponse(BaseModel):
    memory_id: str
    stored: bool = True


class MemorySearchResponse(BaseModel):
    entries: list[dict] = Field(default_factory=list)
    count: int = 0


class MemoryReflectRequest(BaseModel):
    context: str


class MemoryReflectResponse(BaseModel):
    insights: list[str] = Field(default_factory=list)
'''


def _reflection_schemas() -> str:
    return '''"""Pydantic schemas for reflection_service."""

from pydantic import BaseModel, Field


class ReflectionRunRequest(BaseModel):
    entity_type: str
    entity_id: str


class ReflectionRunResponse(BaseModel):
    reflection_id: str
    status: str = "pending"


class ReflectionHistoryResponse(BaseModel):
    reflections: list[dict] = Field(default_factory=list)
    count: int = 0
'''


SCHEMA_OVERRIDES = {
    "auth-service": _auth_schemas,
    "user-service": _user_schemas,
    "job-search-service": _job_schemas,
    "resume-service": _resume_schemas,
    "ats-service": _ats_schemas,
    "cover-letter-service": _cover_schemas,
    "apply-service": _apply_schemas,
    "memory-service": _memory_schemas,
    "reflection-service": _reflection_schemas,
}


def scaffold_service(folder_name: str, defn: dict) -> None:
    base = ROOT / "services" / folder_name
    module = defn["module"]

    for sub in ("controller", "service", "repository"):
        (base / sub).mkdir(parents=True, exist_ok=True)
        init = base / sub / "__init__.py"
        if not init.exists():
            init.write_text('"""Service layer package."""\n', encoding="utf-8")

    schema_fn = SCHEMA_OVERRIDES.get(folder_name)
    schema_content = schema_fn() if schema_fn else _schema_py(module, defn.get("event_type"))
    (base / "schema.py").write_text(schema_content, encoding="utf-8")
    (base / "validator.py").write_text(_validator_py(module), encoding="utf-8")
    (base / "mapper.py").write_text(_mapper_py(module, defn["repo_class"]), encoding="utf-8")

    repo_path = base / "repository" / "repository.py"
    repo_path.write_text(
        _repository_py(folder_name, module, defn["repo_class"], defn["repo_import"]),
        encoding="utf-8",
    )

    service_content = _service_py(folder_name, module, defn.get("event_type"))
    service_content = _extend_service_methods(defn, service_content)
    (base / "service" / "service.py").write_text(service_content, encoding="utf-8")

    (base / "controller" / "http.py").write_text(_controller_py(defn), encoding="utf-8")

    init = base / "__init__.py"
    if not init.exists():
        init.write_text(f'"""{folder_name} — service module."""\n', encoding="utf-8")


def main() -> None:
    for folder, defn in SERVICE_DEFS.items():
        scaffold_service(folder, defn)
        print(f"Scaffolded {folder}")


if __name__ == "__main__":
    main()
