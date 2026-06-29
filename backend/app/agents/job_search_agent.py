from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base import AgentMessage, AgentResponse, AgentRole, BaseAgent
from app.services.job_pattern_learner import JobPatternLearner


class JobSearchAgent(BaseAgent):
    role = AgentRole.JOB_SEARCH

    async def handle(self, message: AgentMessage) -> AgentResponse:
        session: AsyncSession = message.payload["session"]
        learner = JobPatternLearner(session)

        if message.task_type == "learn_from_job":
            result = await learner.analyze_job(
                message.payload["job"],
                user_id=str(message.payload.get("user_id")),
            )
            return AgentResponse(success=True, data={"patterns": result}, agent=self.role)

        if message.task_type == "get_insights":
            result = await learner.get_insights()
            return AgentResponse(success=True, data={"insights": result}, agent=self.role)

        return AgentResponse(success=False, errors=[f"Unknown task: {message.task_type}"], agent=self.role)
