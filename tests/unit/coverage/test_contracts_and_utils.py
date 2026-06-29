"""100% coverage for contracts and core utils."""

import pytest

from contracts.agents import schemas as agent_contracts
from contracts.agents.schemas import (
    ApplySubmitInputContract,
    ApplySubmitOutputContract,
    ATSScoreInputContract,
    ATSScoreOutputContract,
    CoverLetterInputContract,
    CoverLetterOutputContract,
    JobSearchInputContract,
    JobSearchOutputContract,
    MemoryRecallInputContract,
    MemoryRecallOutputContract,
    ReflectionInputContract,
    ReflectionOutputContract,
    ResumeGenerateInputContract,
    ResumeGenerateOutputContract,
)
from core.base.service import BaseService
from core.events import EventType
from core.exceptions.errors import (
    ApplySubmitError,
    ATSScoreError,
    CareerOSError,
    JobSearchError,
    MemoryError,
    ResumeGenerateError,
    ValidationError,
)
from core.logger.structured import configure_logging
from core.utils.idempotency import content_hash, idempotency_key
from core.utils.jwt import create_access_token, decode_access_token


def test_contract_schemas_instantiate():
    JobSearchInputContract(keywords=["Python"], location="Remote")
    JobSearchOutputContract(jobs=[{"title": "Dev"}], count=1)
    ResumeGenerateInputContract(user_id="u1", job_id="j1")
    ResumeGenerateOutputContract(resume_version_id="r1", disk_path="/tmp/r.pdf", ats_score=90.0)
    ATSScoreInputContract(resume_version_id="r1", job_id="j1")
    ATSScoreOutputContract(score=88.0, passed=True)
    CoverLetterInputContract(user_id="u1", job_id="j1", tone="confident")
    CoverLetterOutputContract(cover_letter_id="c1", selected_version=2, total_score=91.0)
    ApplySubmitInputContract(application_id="a1", approve=True)
    ApplySubmitOutputContract(status="submitted", requires_captcha=False)
    MemoryRecallInputContract(user_id="u1", query="python")
    MemoryRecallOutputContract(entries=[{"id": "1"}], top_k=1)
    ReflectionInputContract(user_id="u1", task_type="resume", resource_id="r1")
    ReflectionOutputContract(report_id="rep1", findings=["ok"])
    assert agent_contracts.JobSearchInputContract is not None


def test_exceptions_and_response():
    err = ValidationError("bad input", {"field": "x"})
    assert err.code == "VALIDATION_ERROR"
    assert err.to_response()["message"] == "bad input"
    assert ATSScoreError("a").code == "ATS_SCORE_FAILED"
    assert ResumeGenerateError("a").code == "RESUME_GENERATE_FAILED"
    assert JobSearchError("a").code == "JOB_SEARCH_FAILED"
    assert ApplySubmitError("a").code == "APPLY_SUBMIT_FAILED"
    assert MemoryError("a").code == "MEMORY_ERROR"
    assert CareerOSError("base").code == "CAREER_OS_ERROR"


@pytest.mark.asyncio
async def test_base_service_emit():
    svc = BaseService()
    await svc.emit(EventType.MEMORY_UPDATED, "agg-1", "memory", {"k": "v"})


def test_idempotency_helpers():
    k1 = idempotency_key("a", "b")
    k2 = idempotency_key("a", "b")
    assert k1 == k2
    assert content_hash({"a": 1}) == content_hash({"a": 1})


def test_jwt_roundtrip_and_invalid():
    token = create_access_token("user-123")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-123"
    assert decode_access_token("not-a-token") is None


def test_configure_logging():
    configure_logging("development")
    configure_logging("production")
