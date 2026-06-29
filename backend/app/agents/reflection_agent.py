from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentMessage, AgentResponse, AgentRole, BaseAgent
from app.services.improvement_loop import ReflectionEngine


class ReflectionAgent(BaseAgent):
    role = AgentRole.REFLECTION

    async def handle(self, message: AgentMessage) -> AgentResponse:
        session: AsyncSession = message.payload["session"]
        engine = ReflectionEngine(session)

        if message.task_type == "reflect":
            report = await engine.reflect(
                user_id=UUID(str(message.payload["user_id"])),
                task_type=message.payload.get("task_type", "general"),
                before=message.payload.get("before", {}),
                after=message.payload.get("after", {}),
                job=message.payload.get("job"),
                score_before=message.payload.get("score_before"),
                score_after=message.payload.get("score_after"),
            )
            return AgentResponse(success=True, data={"reflection": report}, agent=self.role)

        return AgentResponse(success=False, errors=[f"Unknown task: {message.task_type}"], agent=self.role)
