"""Input validation and sanitization for cover_letter_service."""

from pydantic import BaseModel


def validate_request(model: type[BaseModel], data: dict) -> BaseModel:
    """Schema-based validation entry point."""
    return model.model_validate(data)


def sanitize_string(value: str, max_length: int = 500) -> str:
    return value.strip()[:max_length]
