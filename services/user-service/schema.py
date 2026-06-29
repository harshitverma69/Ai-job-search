"""Pydantic schemas for user_service — input/output DTOs."""

from typing import Any

from pydantic import BaseModel, Field


class UserProfileResponse(BaseModel):
    user_id: str = ""
    full_name: str = ""
    headline: str = ""
    skills: list[str] = Field(default_factory=list)
    experience_years: int = 0
    desired_titles: list[str] = Field(default_factory=list)
    years_experience: int = 0
    preferred_locations: list[str] = Field(default_factory=list)
    work_mode: str = "remote"
    salary_min: int | None = None
    salary_max: int | None = None
    master_resume: dict[str, Any] = Field(default_factory=dict)


class UserProfileUpdateRequest(BaseModel):
    full_name: str | None = None
    headline: str | None = None
    skills: list[str] | None = None
    experience_years: int | None = None
    desired_titles: list[str] | None = None
    years_experience: int | None = None
    preferred_locations: list[str] | None = None
    work_mode: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    master_resume: dict[str, Any] | None = None

    model_config = {"extra": "allow"}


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

    model_config = {"extra": "allow"}
