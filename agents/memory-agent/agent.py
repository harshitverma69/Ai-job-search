from core.base_agent import AgentContext, BaseAgent
from core.events import EventType
from core.schemas import MemoryInput, MemoryOutput


class MemoryAgent(BaseAgent[MemoryInput, MemoryOutput]):
    name = "memory_agent"
    version = "1.0.0"

    async def execute(
        self, input_data: MemoryInput, context: AgentContext, memories: list,
    ) -> MemoryOutput:
        loaded = await self.load_memory(context, input_data.query)
        await self.emit_event(
            EventType.MEMORY_UPDATED,
            context.user_id,
            "memory",
            {"entries_loaded": len(loaded)},
            context,
        )
        return MemoryOutput(entries=loaded, top_k=len(loaded))
