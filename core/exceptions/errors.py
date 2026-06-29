"""Structured error types for all services."""

from typing import Any


class CareerOSError(Exception):
    code: str = "CAREER_OS_ERROR"

    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_response(self) -> dict[str, Any]:
        return {
            "error": True,
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }


class ATSScoreError(CareerOSError):
    code = "ATS_SCORE_FAILED"


class ResumeGenerateError(CareerOSError):
    code = "RESUME_GENERATE_FAILED"


class JobSearchError(CareerOSError):
    code = "JOB_SEARCH_FAILED"


class ApplySubmitError(CareerOSError):
    code = "APPLY_SUBMIT_FAILED"


class MemoryError(CareerOSError):
    code = "MEMORY_ERROR"


class ValidationError(CareerOSError):
    code = "VALIDATION_ERROR"
