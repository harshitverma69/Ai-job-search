from core.base_agent import AgentContext, BaseAgent
from core.events import EventType
from core.schemas import ApplyInput, ApplyOutput


class ApplyAgent(BaseAgent[ApplyInput, ApplyOutput]):
    name = "apply_agent"
    version = "2.0.0"

    async def execute(
        self, input_data: ApplyInput, context: AgentContext, memories: list,
    ) -> ApplyOutput:
        self.log("execute", application_id=input_data.application_id, approve=input_data.approve)

        requires_captcha = any(
            memory.get("content", {}).get("captcha_required")
            for memory in memories
        )

        if requires_captcha:
            await self.emit_event(
                EventType.FAILURE,
                input_data.application_id,
                "application",
                {"reason": "captcha_detected", "requires_captcha": True},
                context,
            )
            return ApplyOutput(
                status="captcha_required",
                requires_approval=True,
                requires_captcha=True,
            )

        if not input_data.approve:
            return ApplyOutput(status="pending_approval", requires_approval=True)

        await self.emit_event(
            EventType.APPLICATION_SUBMITTED,
            input_data.application_id,
            "application",
            {"status": "submitted", "approved": True},
            context,
        )
        return ApplyOutput(status="submitted", requires_approval=False, requires_captcha=False)
