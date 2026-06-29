"""Map HTTP/service payloads to typed agent inputs."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from pydantic import BaseModel

from core.schemas import (
    ApplyInput,
    ATSOptimizerInput,
    CoverLetterInput,
    InterviewPrepInput,
    JobDescriptionInput,
    JobSearchInput,
    MatchingInput,
    MemoryInput,
    ReflectionInput,
    ResumeBuilderInput,
    SelfImprovementInput,
    UserProfileInput,
)


def build_agent_input(agent_name: str, payload: dict[str, Any], *, user_id: str) -> BaseModel:
    builders = {
        "job_search": _build_job_search_input,
        "matching": _build_matching_input,
        "resume": _build_resume_input,
        "ats": _build_ats_input,
        "cover_letter": _build_cover_letter_input,
        "apply": _build_apply_input,
        "memory": _build_memory_input,
        "reflection": _build_reflection_input,
        "self_improvement": _build_self_improvement_input,
        "interview_prep": _build_interview_prep_input,
    }
    builder = builders.get(agent_name)
    if builder is None:
        raise ValueError(f"No input builder for agent: {agent_name}")
    return builder(payload, user_id=user_id)


def _build_job_search_input(payload: dict[str, Any], *, user_id: str) -> JobSearchInput:
    data = dict(payload)
    if not data.get("keywords") and data.get("titles"):
        data["keywords"] = data.pop("titles")
    if not data.get("location") and data.get("locations"):
        locations = data.pop("locations")
        if isinstance(locations, list) and locations:
            data["location"] = locations[0]
    if "input" in data and isinstance(data["input"], dict):
        data = {**data["input"], **{k: v for k, v in data.items() if k != "input"}}
    return JobSearchInput(**data)


def _build_matching_input(payload: dict[str, Any], *, user_id: str) -> MatchingInput:
    profile = payload.get("user_profile")
    jobs = payload.get("jobs") or []
    job_descriptions = [
        JobDescriptionInput(**j) if isinstance(j, dict) else j for j in jobs
    ]
    return MatchingInput(
        user_id=user_id,
        job_ids=payload.get("job_ids") or [],
        user_profile=UserProfileInput(**profile) if isinstance(profile, dict) else None,
        jobs=job_descriptions,
    )


def _build_resume_input(payload: dict[str, Any], *, user_id: str) -> ResumeBuilderInput:
    profile = payload.get("user_profile")
    job = payload.get("job_description")
    return ResumeBuilderInput(
        user_id=user_id,
        job_id=payload.get("job_id") or payload.get("resume_id", ""),
        user_profile=UserProfileInput(**profile) if isinstance(profile, dict) else None,
        job_description=JobDescriptionInput(**job) if isinstance(job, dict) else None,
        mode=payload.get("mode", "ITERATE"),
        target_ats_score=float(payload.get("target_ats_score", 85.0)),
    )


def _build_ats_input(payload: dict[str, Any], *, user_id: str) -> ATSOptimizerInput:
    job = payload.get("job_description")
    return ATSOptimizerInput(
        resume_version_id=payload.get("resume_version_id")
        or payload.get("resume_id", ""),
        job_id=payload.get("job_id", ""),
        resume_markdown=payload.get("resume_markdown", ""),
        job_description=JobDescriptionInput(**job) if isinstance(job, dict) else None,
    )


def _build_cover_letter_input(payload: dict[str, Any], *, user_id: str) -> CoverLetterInput:
    profile = payload.get("user_profile")
    job = payload.get("job_description")
    return CoverLetterInput(
        user_id=user_id,
        job_id=payload.get("job_id", ""),
        tone=payload.get("tone", "professional"),
        user_profile=UserProfileInput(**profile) if isinstance(profile, dict) else None,
        job_description=JobDescriptionInput(**job) if isinstance(job, dict) else None,
        num_versions=int(payload.get("num_versions", 3)),
    )


def _build_apply_input(payload: dict[str, Any], *, user_id: str) -> ApplyInput:
    return ApplyInput(
        application_id=payload.get("application_id") or str(uuid4()),
        approve=bool(payload.get("approve", False)),
        apply_url=payload.get("apply_url", ""),
        job_id=payload.get("job_id", ""),
        resume_path=payload.get("resume_path"),
        cover_letter=payload.get("cover_letter"),
        profile=payload.get("profile") or {},
    )


def _build_memory_input(payload: dict[str, Any], *, user_id: str) -> MemoryInput:
    return MemoryInput(
        user_id=user_id,
        query=payload.get("query", ""),
    )


def _build_reflection_input(payload: dict[str, Any], *, user_id: str) -> ReflectionInput:
    return ReflectionInput(
        user_id=user_id,
        task_type=payload.get("task_type", "general"),
        resource_id=payload.get("resource_id") or payload.get("resume_id", ""),
    )


def _build_self_improvement_input(payload: dict[str, Any], *, user_id: str) -> SelfImprovementInput:
    data = dict(payload)
    data["user_id"] = user_id
    return SelfImprovementInput(**data)


def _build_interview_prep_input(payload: dict[str, Any], *, user_id: str) -> InterviewPrepInput:
    return InterviewPrepInput(
        application_id=payload.get("application_id") or payload.get("job_id", ""),
    )
