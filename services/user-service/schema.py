"""Pydantic schemas for user_service — input/output DTOs."""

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
