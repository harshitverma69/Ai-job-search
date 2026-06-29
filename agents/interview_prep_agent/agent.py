from uuid import uuid4

from core.base_agent import AgentContext, BaseAgent
from core.events import EventType
from core.schemas import InterviewPrepInput, InterviewPrepOutput


class InterviewPrepAgent(BaseAgent[InterviewPrepInput, InterviewPrepOutput]):
    name = "interview_prep_agent"
    version = "1.0.0"

    async def execute(
        self, input_data: InterviewPrepInput, context: AgentContext, memories: list,
    ) -> InterviewPrepOutput:
        self.log("execute", application_id=input_data.application_id)
        checklist = [
            "Research company mission, products, and recent news",
            "Review job description and map your experience to requirements",
            "Prepare 3 STAR-format achievement stories",
            "Prepare 5 thoughtful questions for the interviewer",
            "Review technical topics relevant to the role",
            "Test video/audio setup if remote interview",
        ]
        prep_id = str(uuid4())
        await self.emit_event(
            EventType.INTERVIEW_SCHEDULED,
            prep_id,
            "interview_prep",
            {"application_id": input_data.application_id, "items": len(checklist)},
            context,
        )
        return InterviewPrepOutput(prep_id=prep_id, checklist=checklist)
