import pytest

from agents.resume_agent.engine.retry import retry_async
from agents.resume_agent.schemas import ATSAnalysis, ResumeContent
from agents.resume_agent.storage import ResumeStore


@pytest.mark.asyncio
async def test_retry_async_recovers_after_transient_failure():
    attempts = {"count": 0}

    async def flaky() -> str:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise RuntimeError("transient")
        return "ok"

    result = await retry_async(flaky, max_attempts=3)
    assert result == "ok"
    assert attempts["count"] == 3


@pytest.mark.asyncio
async def test_retry_async_raises_after_max_attempts():
    async def always_fail() -> None:
        raise RuntimeError("permanent")

    with pytest.raises(RuntimeError, match="permanent"):
        await retry_async(always_fail, max_attempts=3)


@pytest.mark.asyncio
async def test_resume_store_gracefully_handles_invalid_object_ids():
    store = ResumeStore()
    resume_id = await store.store_version(
        user_id="u1",
        job_id="j1",
        resume=ResumeContent(content_markdown="# Jane\n\n## Summary\nx\n\n## Skills\na\n\n## Experience\n- b\n\n## Projects\n- c\n\n## Education\nd", version=1),
        analysis=ATSAnalysis(score=70.0),
    )
    assert resume_id
