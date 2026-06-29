#!/usr/bin/env python3
"""Force scaffold-only layers for the 5 mandatory Prompt 2 services."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PLACEHOLDER_RESPONSES = {
    "JobSearchOutputContract": '{"job_ids": [], "count": 0}',
    "ResumeGenerateOutputContract": '{"resume_version_id": "", "disk_path": "", "ats_score": 0.0}',
    "ATSScoreOutputContract": '{"score": 0.0, "missing_keywords": [], "passed": false}',
    "CoverLetterOutputContract": '{"cover_letter_id": "", "selected_version": 0, "total_score": 0.0}',
    "ApplySubmitOutputContract": '{"status": "pending", "requires_approval": true, "requires_captcha": false}',
}

SERVICES = {
    "job-search-service": ("JobSearchInputContract", "JobSearchOutputContract", "JobRepository", "JobSearchServiceLayer"),
    "resume-service": ("ResumeGenerateInputContract", "ResumeGenerateOutputContract", "ResumeRepository", "ResumeServiceLayer"),
    "ats-service": ("ATSScoreInputContract", "ATSScoreOutputContract", "ATSRepository", "ATSServiceLayer"),
    "cover-letter-service": ("CoverLetterInputContract", "CoverLetterOutputContract", "CoverLetterRepository", "CoverLetterServiceLayer"),
    "apply-service": ("ApplySubmitInputContract", "ApplySubmitOutputContract", "ApplyRepository", "ApplyServiceLayer"),
}

PREFIX = {
    "job-search-service": ("/jobs", "/search"),
    "resume-service": ("/resume", "/generate"),
    "ats-service": ("/ats", "/score"),
    "cover-letter-service": ("/cover-letter", "/generate"),
    "apply-service": ("/apply", "/submit"),
}

PKG = {
    "job-search-service": "job_search_service",
    "resume-service": "resume_service",
    "ats-service": "ats_service",
    "cover-letter-service": "cover_letter_service",
    "apply-service": "apply_service",
}


def write(name: str, inp: str, out: str, repo: str, svc: str) -> None:
    pkg = PKG[name]
    prefix, post = PREFIX[name]
    base = ROOT / "services" / name
    placeholder = PLACEHOLDER_RESPONSES[out]

    (base / "controller" / "http.py").write_text(
        f'''"""HTTP controller — no business logic."""

from fastapi import APIRouter

from contracts.agents.schemas import {inp}, {out}
from services.{pkg}.service.layer import {svc}

router = APIRouter(prefix="{prefix}", tags=["{name}"])


@router.post("{post}", response_model={out})
async def handle(body: {inp}) -> {out}:
    return await {svc}().handle(body)
''',
        encoding="utf-8",
    )

    (base / "service" / "layer.py").write_text(
        f'''"""Business logic layer — orchestrates repository only."""

from contracts.agents.schemas import {inp}, {out}
from services.{pkg}.repository.repository import {repo}


class {svc}:
    def __init__(self) -> None:
        self._repo = {repo}()

    async def handle(self, body: {inp}) -> {out}:
        record = await self._repo.fetch_placeholder(body)
        return {out}(**record)
''',
        encoding="utf-8",
    )

    (base / "repository" / "repository.py").write_text(
        f'''"""Repository — DB access only, no business logic."""

import json

from contracts.agents.schemas import {inp}, {out}


class {repo}:
    async def fetch_placeholder(self, body: {inp}) -> dict:
        return json.loads({placeholder!r})
''',
        encoding="utf-8",
    )


def main() -> None:
    for name, (inp, out, repo, svc) in SERVICES.items():
        write(name, inp, out, repo, svc)
    print("Scaffold restored for 5 mandatory services.")


if __name__ == "__main__":
    main()
