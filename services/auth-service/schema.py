"""Pydantic schemas for auth_service — input/output DTOs."""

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
