from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentMessage, AgentResponse, AgentRole, BaseAgent
from app.services.improvement_loop import ImprovementLoop


class ResumeAgent(BaseAgent):
    role = AgentRole.RESUME

    async def handle(self, message: AgentMessage) -> AgentResponse:
        session: AsyncSession = message.payload["session"]
        loop = ImprovementLoop(session)

        if message.task_type == "generate_improved":
            result = await loop.generate_improved_resume(
                user_id=UUID(str(message.payload["user_id"])),
                profile=message.payload["profile"],
                job=message.payload["job"],
            )
            self.log("resume_generated", iterations=result["iterations"], score=result["final_ats_score"])
            return AgentResponse(success=True, data=result, agent=self.role)

        return AgentResponse(success=False, errors=[f"Unknown task: {message.task_type}"], agent=self.role)
