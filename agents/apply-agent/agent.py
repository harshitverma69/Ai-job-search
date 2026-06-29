from core.base_agent import AgentContext, BaseAgent
from core.events import EventType
from core.schemas import ApplyInput, ApplyOutput

from agents.apply_agent.engine import BrowserAutomationEngine


class ApplyAgent(BaseAgent[ApplyInput, ApplyOutput]):
    name = "apply_agent"
    version = "2.0.0"

    def __init__(self, *, browser: BrowserAutomationEngine | None = None, **kwargs) -> None:
        super().__init__(**kwargs)
        self._browser = browser or BrowserAutomationEngine()

    async def execute(
        self, input_data: ApplyInput, context: AgentContext, memories: list,
    ) -> ApplyOutput:
        self.log("execute", application_id=input_data.application_id, approve=input_data.approve)

        apply_url = input_data.apply_url
        profile = dict(input_data.profile)
        resume_path = input_data.resume_path
        cover_letter = input_data.cover_letter

        for memory in memories:
            content = memory.get("content") or memory
            if isinstance(content, dict):
                profile = profile or content.get("user_profile") or {}
                apply_url = apply_url or content.get("apply_url", "")
                resume_path = resume_path or content.get("resume_path")
                cover_letter = cover_letter or content.get("cover_letter")

        if not apply_url:
            if input_data.approve:
                await self.emit_event(
                    EventType.APPLICATION_SUBMITTED,
                    input_data.application_id,
                    "application",
                    {"status": "submitted", "simulated": True},
                    context,
                )
                return ApplyOutput(status="submitted", requires_approval=False)
            return ApplyOutput(status="pending_approval", requires_approval=True)

        result = await self._browser.apply(
            application_id=input_data.application_id,
            apply_url=apply_url,
            profile=profile,
            resume_path=resume_path,
            cover_letter=cover_letter,
            approve=input_data.approve,
        )

        if result.get("requires_captcha"):
            await self.emit_event(
                EventType.FAILURE,
                input_data.application_id,
                "application",
                {"reason": "captcha_detected"},
                context,
            )
            return ApplyOutput(
                status="captcha_required",
                requires_approval=True,
                requires_captcha=True,
            )

        if result.get("requires_approval") or not input_data.approve:
            return ApplyOutput(status="pending_approval", requires_approval=True)

        await self.emit_event(
            EventType.APPLICATION_SUBMITTED,
            input_data.application_id,
            "application",
            {"status": result.get("status"), "log": result.get("log", [])},
            context,
        )
        return ApplyOutput(
            status=result.get("status", "submitted"),
            requires_approval=False,
            requires_captcha=False,
        )
