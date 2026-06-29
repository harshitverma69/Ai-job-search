#!/usr/bin/env python3
"""Generate Prompt 2 scaffolding: READMEs, service layers, kebab agents."""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

README_TEMPLATE = """# {title}

## Purpose
{purpose}

## Inputs
{inputs}

## Outputs
{outputs}

## Dependencies
{dependencies}

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
"""

AGENT_MAP = {
    "job_search_agent": "job-search-agent",
    "resume_agent": "resume-agent",
    "ats_agent": "ats-agent",
    "cover_letter_agent": "cover-letter-agent",
    "apply_agent": "apply-agent",
    "memory_agent": "memory-agent",
    "reflection_agent": "reflection-agent",
}

SERVICE_SPECS = {
    "job-search-service": {
        "pkg": "job_search_service",
        "title": "Job Search Service",
        "purpose": "Search and rank jobs across platforms.",
        "prefix": "/jobs",
        "route": 'router = APIRouter(prefix="/jobs", tags=["jobs"])',
        "post": "/search",
        "input": "JobSearchInputContract",
        "output": "JobSearchOutputContract",
        "service_class": "JobSearchServiceLayer",
        "repo_class": "JobRepository",
        "table": "jobs",
    },
    "resume-service": {
        "pkg": "resume_service",
        "title": "Resume Service",
        "purpose": "Generate, optimize, and export resumes.",
        "prefix": "/resume",
        "route": 'router = APIRouter(prefix="/resume", tags=["resume"])',
        "post": "/generate",
        "input": "ResumeGenerateInputContract",
        "output": "ResumeGenerateOutputContract",
        "service_class": "ResumeServiceLayer",
        "repo_class": "ResumeRepository",
        "table": "resumes",
    },
    "ats-service": {
        "pkg": "ats_service",
        "title": "ATS Service",
        "purpose": "Score resumes, extract keywords, suggest improvements.",
        "prefix": "/ats",
        "route": 'router = APIRouter(prefix="/ats", tags=["ats"])',
        "post": "/score",
        "input": "ATSScoreInputContract",
        "output": "ATSScoreOutputContract",
        "service_class": "ATSServiceLayer",
        "repo_class": "ATSRepository",
        "table": "ats_scores",
    },
    "cover-letter-service": {
        "pkg": "cover_letter_service",
        "title": "Cover Letter Service",
        "purpose": "Generate and rank cover letter versions.",
        "prefix": "/cover-letter",
        "route": 'router = APIRouter(prefix="/cover-letter", tags=["cover-letter"])',
        "post": "/generate",
        "input": "CoverLetterInputContract",
        "output": "CoverLetterOutputContract",
        "service_class": "CoverLetterServiceLayer",
        "repo_class": "CoverLetterRepository",
        "table": "cover_letters",
    },
    "apply-service": {
        "pkg": "apply_service",
        "title": "Apply Service",
        "purpose": "Submit applications with approval and captcha gates.",
        "prefix": "/apply",
        "route": 'router = APIRouter(prefix="/apply", tags=["apply"])',
        "post": "/submit",
        "input": "ApplySubmitInputContract",
        "output": "ApplySubmitOutputContract",
        "service_class": "ApplyServiceLayer",
        "repo_class": "ApplyRepository",
        "table": "applications",
    },
}


def write_readme(path: Path, title: str, purpose: str, inputs: str, outputs: str, deps: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        README_TEMPLATE.format(
            title=title,
            purpose=purpose,
            inputs=inputs,
            outputs=outputs,
            dependencies=deps,
        ),
        encoding="utf-8",
    )


def scaffold_service(name: str, spec: dict) -> None:
    pkg = spec["pkg"]
    base = ROOT / "services" / name
    for layer in ("controller", "service", "repository", "db"):
        (base / layer).mkdir(parents=True, exist_ok=True)

    (base / "__init__.py").write_text(
        f'"""Package: {pkg} — mapped via pyproject.toml package-dir."""\n',
        encoding="utf-8",
    )

    (base / "controller" / "http.py").write_text(
        f'''"""HTTP controller — no business logic."""

from fastapi import APIRouter

from contracts.agents.schemas import {spec["input"]}, {spec["output"]}
from services.{pkg}.service.layer import {spec["service_class"]}

{spec["route"]}


@router.post("{spec["post"]}", response_model={spec["output"]})
async def handle(body: {spec["input"]}) -> {spec["output"]}:
    return await {spec["service_class"]}().handle(body)
''',
        encoding="utf-8",
    )

    (base / "service" / "layer.py").write_text(
        f'''"""Business logic layer — orchestrates repository only."""

from contracts.agents.schemas import {spec["input"]}, {spec["output"]}
from services.{pkg}.repository.repository import {spec["repo_class"]}


class {spec["service_class"]}:
    def __init__(self) -> None:
        self._repo = {spec["repo_class"]}()

    async def handle(self, body: {spec["input"]}) -> {spec["output"]}:
        record = await self._repo.fetch_placeholder(body)
        return {spec["output"]}(**record)
''',
        encoding="utf-8",
    )

    (base / "repository" / "repository.py").write_text(
        f'''"""Repository — DB access only, no business logic."""

from contracts.agents.schemas import {spec["input"]}


class {spec["repo_class"]}:
    async def fetch_placeholder(self, body: {spec["input"]}) -> dict:
        # Scaffolding: return empty typed payload
        return {{k: v for k, v in body.model_dump().items() if k in {spec["output"]}.model_fields}}
'''.replace("{spec[\"output\"]}", spec["output"]),
        encoding="utf-8",
    )

    # Fix repository - need output contract for model_fields
    repo_content = f'''"""Repository — DB access only, no business logic."""

from contracts.agents.schemas import {spec["input"]}, {spec["output"]}


class {spec["repo_class"]}:
    async def fetch_placeholder(self, body: {spec["input"]}) -> dict:
        defaults = {spec["output"]}.model_construct()
        return defaults.model_dump()
'''
    (base / "repository" / "repository.py").write_text(repo_content, encoding="utf-8")

    (base / "db" / "models.py").write_text(
        f'"""DB models for {name} — no business logic."""\n\nTABLE_NAME = "{spec["table"]}"\n',
        encoding="utf-8",
    )

    write_readme(
        base / "README.md",
        spec["title"],
        spec["purpose"],
        f"- HTTP `{spec['prefix']}{spec['post']}` body: `{spec['input']}`",
        f"- `{spec['output']}`",
        "- `contracts/agents/schemas.py`\n- `infrastructure/db`\n- `core/exceptions`",
    )


def migrate_agents() -> None:
    for src_name, dest_name in AGENT_MAP.items():
        src = ROOT / "agents" / src_name
        dest = ROOT / "agents" / dest_name
        if src.exists():
            dest.mkdir(parents=True, exist_ok=True)
            for f in src.iterdir():
                if f.is_file():
                    shutil.copy2(f, dest / f.name)
            write_readme(
                dest / "README.md",
                dest_name.replace("-", " ").title(),
                f"Orchestrates {dest_name.replace('-agent', '')} workflows via service layer.",
                "- Agent input contract from `contracts/agents/schemas.py`",
                "- Agent output contract + domain events",
                "- `agents/base-agent`\n- `contracts/`\n- Domain service (no direct DB)",
            )


def scaffold_infrastructure() -> None:
    for name, purpose in [
        ("mongodb", "MongoDB Atlas / local Mongo for structured memory metadata."),
        ("redis", "Redis cache and pub/sub for events."),
        ("db", "PostgreSQL SQLAlchemy models and session factory."),
        ("qdrant", "Vector store for embeddings and semantic recall."),
        ("docker", "Docker Compose and Dockerfiles for all services."),
        ("n8n", "Workflow automation integrations."),
    ]:
        d = ROOT / "infrastructure" / name
        d.mkdir(parents=True, exist_ok=True)
        if name in ("mongodb", "redis") and not (d / "__init__.py").exists():
            (d / "__init__.py").write_text(
                f'"""{name} infrastructure adapter — scaffolding only."""\n',
                encoding="utf-8",
            )
        write_readme(
            d / "README.md",
            f"Infrastructure — {name}",
            purpose,
            "- Environment variables from `.env`",
            "- Connection handles / clients",
            "- `core/config`\n- `docker-compose.yml`",
        )


def scaffold_core_readmes() -> None:
    modules = {
        "config": ("Configuration loader", "Environment variables", "Settings object"),
        "logger": ("Structured logging", "Log events", "JSON log lines"),
        "events": ("Event bus", "DomainEvent", "Event subscriptions"),
        "schemas": ("Shared Pydantic schemas", "Request/response models", "Validated DTOs"),
        "utils": ("Shared utilities", "Various", "Various"),
        "exceptions": ("Structured errors", "Error codes", "JSON error responses"),
        "base": ("Base entity classes", "Entity IDs", "Timestamps"),
        "base_agent": ("Re-export of BaseAgent", "AgentContext", "Execution logs"),
        "memory": ("Memory store abstraction", "Recall queries", "Memory entries"),
    }
    for mod, (purpose, inp, out) in modules.items():
        p = ROOT / "core" / mod
        if p.exists():
            write_readme(
                p / "README.md",
                f"Core — {mod}",
                purpose,
                f"- {inp}",
                f"- {out}",
                "- Used globally by services and agents\n- No cross-service imports",
            )


def scaffold_contracts_readmes() -> None:
    write_readme(
        ROOT / "contracts" / "README.md",
        "Contracts",
        "Single shared communication layer between services, agents, and API.",
        "Service/agent payloads",
        "Typed contracts + events",
        "- `core/` may consume contracts\n- Services MUST NOT import each other",
    )
    for sub, purpose in [
        ("api", "REST route definitions"),
        ("events", "Domain event types and envelopes"),
        ("agents", "Agent input/output JSON schemas"),
    ]:
        write_readme(
            ROOT / "contracts" / sub / "README.md",
            f"Contracts — {sub}",
            purpose,
            "Schema definitions",
            "Validated contract models",
            "- Contract-first: define here before implementation",
        )


def scaffold_tests_readmes() -> None:
    for sub, purpose in [
        ("unit", "Unit tests per module"),
        ("integration", "Cross-module integration tests"),
        ("e2e", "End-to-end API and workflow tests"),
    ]:
        write_readme(
            ROOT / "tests" / sub / "README.md",
            f"Tests — {sub}",
            purpose,
            "Test fixtures",
            "Pass/fail assertions",
            "- pytest\n- `pip install -e \".[dev]\"`",
        )


def scaffold_apps_readmes() -> None:
    write_readme(
        ROOT / "apps" / "README.md",
        "Apps",
        "User-facing application entrypoints.",
        "HTTP requests, browser sessions",
        "API responses, UI",
        "- `core/`, `contracts/`, `services/`, `agents/`",
    )
    write_readme(
        ROOT / "apps" / "api" / "README.md",
        "API Gateway",
        "FastAPI orchestration layer — mounts service controllers and agent routes.",
        "REST requests per `contracts/api/routes.py`",
        "JSON responses, domain events",
        "- All services via contracts\n- `core/events`",
    )
    write_readme(
        ROOT / "apps" / "web" / "README.md",
        "Web Dashboard",
        "Next.js frontend scaffold.",
        "User interactions",
        "Rendered pages",
        "- `apps/api`",
    )


def main() -> None:
    for name, spec in SERVICE_SPECS.items():
        scaffold_service(name, spec)

    migrate_agents()

    write_readme(
        ROOT / "agents" / "base-agent" / "README.md",
        "Base Agent",
        "Canonical BaseAgent all agents must extend.",
        "AgentContext + input schema",
        "Output schema + events + logs",
        "- `core/events`, `core/logger`, `contracts/events`",
    )
    write_readme(
        ROOT / "agents" / "README.md",
        "Agents",
        "Orchestration layer — call services, emit events, manage memory.",
        "Contract input schemas",
        "Contract outputs + domain events",
        "- `agents/base-agent`\n- `contracts/`\n- Domain services (never DB directly)",
    )
    write_readme(
        ROOT / "services" / "README.md",
        "Services",
        "Independent microservice-style modules.",
        "HTTP/contract payloads",
        "Typed responses + events",
        "- `contracts/` only for cross-boundary communication",
    )

    scaffold_infrastructure()
    scaffold_core_readmes()
    scaffold_contracts_readmes()
    scaffold_tests_readmes()
    scaffold_apps_readmes()

    write_readme(
        ROOT / "scripts" / "README.md",
        "Scripts",
        "Development and bootstrap utilities.",
        "CLI args",
        "Generated artifacts",
        "- Python 3.12+",
    )
    write_readme(
        ROOT / "docs" / "README.md",
        "Documentation",
        "Architecture, ADRs, API docs, onboarding.",
        "N/A",
        "Markdown docs",
        "- Entire monorepo",
    )

    print("Bootstrap complete.")


if __name__ == "__main__":
    main()
