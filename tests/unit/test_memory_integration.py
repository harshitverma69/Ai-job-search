import pytest

from core.base_agent import AgentContext
from core.events import reset_event_bus
from core.memory import InMemoryMemoryStore, set_memory_store
from core.memory.integration import MemoryIntegration
from core.schemas import JobRecord, JobSearchMetadata, JobSearchOutput


@pytest.fixture(autouse=True)
def clean():
    reset_event_bus()
    set_memory_store(InMemoryMemoryStore())
    yield
    reset_event_bus()
    set_memory_store(InMemoryMemoryStore())


@pytest.mark.asyncio
async def test_memory_query_and_persist():
    memory = MemoryIntegration()
    ctx = AgentContext(user_id="user-1")
    output = JobSearchOutput(
        jobs=[JobRecord(title="Engineer", company="Acme", source="mock")],
        metadata=JobSearchMetadata(total_found=1),
    )

    memories = await memory.query_before_execution(
        user_id=ctx.user_id,
        agent="job_search_agent",
        query="engineer",
    )
    assert memories == []

    memory_id = await memory.persist_model_output(
        context=ctx,
        agent="job_search_agent",
        output=output,
    )
    assert memory_id

    loaded = await memory.query_before_execution(
        user_id=ctx.user_id,
        agent="job_search_agent",
        query="engineer",
    )
    assert len(loaded) == 1


@pytest.mark.asyncio
async def test_store_reflection():
    memory = MemoryIntegration()
    ctx = AgentContext(user_id="user-1")
    reflection_id = await memory.store_reflection(
        context=ctx,
        agent="resume_agent",
        reflection={"score": 90, "findings": ["add keywords"]},
    )
    assert reflection_id
