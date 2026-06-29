from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentMessage, AgentResponse, AgentRole, BaseAgent
from app.services.cover_letter_optimizer import CoverLetterOptimizer


class CoverLetterAgent(BaseAgent):
    role = AgentRole.COVER_LETTER

    async def handle(self, message: AgentMessage) -> AgentResponse:
        session: AsyncSession = message.payload["session"]
        optimizer = CoverLetterOptimizer(session)

        if message.task_type == "generate_optimized":
            result = await optimizer.generate_optimized(
                user_id=UUID(str(message.payload["user_id"])),
                profile=message.payload["profile"],
                job=message.payload["job"],
            )
            return AgentResponse(success=True, data=result, agent=self.role)

        return AgentResponse(success=False, errors=[f"Unknown task: {message.task_type}"], agent=self.role)
