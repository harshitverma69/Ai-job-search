from app.agents.base import AgentMessage, AgentResponse, AgentRole, BaseAgent
from app.services import ATSService


class ATSAgent(BaseAgent):
    role = AgentRole.ATS

    async def handle(self, message: AgentMessage) -> AgentResponse:
        if message.task_type == "analyze":
            service = ATSService()
            result = await service.analyze(message.payload["resume"], message.payload["job"])
            return AgentResponse(success=True, data={"ats": result}, agent=self.role)

        return AgentResponse(success=False, errors=[f"Unknown task: {message.task_type}"], agent=self.role)
