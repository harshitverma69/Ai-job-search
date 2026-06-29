"""Memory integration layer — mandatory pre/post execution hooks."""

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

from core.config import get_settings
from core.events import EventType, get_event_bus
from core.events.types import DomainEvent
from core.logger import get_logger
from core.memory.store import MemoryStore, get_memory_store

if TYPE_CHECKING:
    from agents.base_agent.agent import AgentContext

logger = get_logger(__name__)


class MemoryIntegration:
    """
    Facade between agents and memory store.
    Agents MUST query memory before execution and persist outputs after.
    """

    def __init__(self, store: MemoryStore | None = None) -> None:
        self._store = store or get_memory_store()
        self._event_bus = get_event_bus()

    async def query_before_execution(
        self,
        *,
        user_id: str,
        agent: str,
        query: str,
        k: int | None = None,
    ) -> list[dict[str, Any]]:
        limit = k or get_settings().memory_top_k
        memories = await self._store.recall_top_k(
            user_id=user_id,
            query=query,
            agent=agent,
            k=limit,
        )

        try:
            from core.memory.semantic_store import SemanticMemoryStore

            semantic = SemanticMemoryStore()
            semantic_hits = await semantic.search(
                user_id=user_id,
                query=query,
                agent=agent,
                k=limit,
            )
            seen = {m.get("id") for m in memories}
            for hit in semantic_hits:
                if hit.get("id") not in seen:
                    memories.append(hit)
        except Exception:
            pass

        logger.info(
            "memory_query",
            agent=agent,
            user_id=user_id,
            count=len(memories),
        )
        return memories[:limit]

    async def persist_after_execution(
        self,
        *,
        user_id: str,
        agent: str,
        output: dict[str, Any],
        correlation_id: str | None = None,
        trace_id: str | None = None,
    ) -> str:
        memory_id = await self._store.save(
            user_id=user_id,
            agent=agent,
            content=output,
            correlation_id=correlation_id,
        )
        try:
            from core.memory.semantic_store import SemanticMemoryStore

            text = output.get("summary") or str(output)[:500]
            await SemanticMemoryStore().save(
                memory_id=memory_id,
                user_id=user_id,
                agent=agent,
                text=text,
                content=output,
            )
        except Exception:
            pass
        await self._event_bus.publish(
            DomainEvent(
                event_type=EventType.MEMORY_UPDATED,
                aggregate_id=memory_id,
                aggregate_type="memory",
                payload={"agent": agent, "user_id": user_id},
                correlation_id=correlation_id,
                metadata={"trace_id": trace_id or ""},
            ),
            skip_idempotency=True,
        )
        return memory_id

    async def store_reflection(
        self,
        *,
        context: "AgentContext",
        agent: str,
        reflection: dict[str, Any],
    ) -> str:
        return await self.persist_after_execution(
            user_id=context.user_id,
            agent=f"{agent}_reflection",
            output=reflection,
            correlation_id=context.correlation_id,
            trace_id=context.trace_id,
        )

    async def persist_model_output(
        self,
        *,
        context: "AgentContext",
        agent: str,
        output: BaseModel,
    ) -> str:
        return await self.persist_after_execution(
            user_id=context.user_id,
            agent=agent,
            output=output.model_dump(),
            correlation_id=context.correlation_id,
            trace_id=context.trace_id,
        )
