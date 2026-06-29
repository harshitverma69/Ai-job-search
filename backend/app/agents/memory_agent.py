from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentMessage, AgentResponse, AgentRole, BaseAgent
from app.domain.models import MemoryType
from app.services.memory_service import MemoryService


class MemoryAgent(BaseAgent):
    role = AgentRole.MEMORY

    async def handle(self, message: AgentMessage) -> AgentResponse:
        session: AsyncSession = message.payload["session"]
        user_id: UUID = message.payload["user_id"]
        memory = MemoryService(session)

        if message.task_type == "recall":
            result = await memory.recall(
                user_id=user_id,
                query=message.payload.get("query", ""),
                memory_types=message.payload.get("memory_types"),
                company=message.payload.get("company"),
                job_id=message.payload.get("job_id"),
            )
            return AgentResponse(success=True, data={"memories": result}, agent=self.role)

        if message.task_type == "remember":
            result = await memory.remember(
                user_id=user_id,
                memory_type=MemoryType(message.payload["memory_type"]),
                content=message.payload["content"],
                summary=message.payload.get("summary"),
                job_id=message.payload.get("job_id"),
                company=message.payload.get("company"),
            )
            return AgentResponse(success=True, data={"stored": result}, agent=self.role)

        return AgentResponse(success=False, errors=[f"Unknown task: {message.task_type}"], agent=self.role)
