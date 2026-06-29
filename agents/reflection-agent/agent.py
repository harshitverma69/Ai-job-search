from uuid import uuid4

from core.base_agent import AgentContext, BaseAgent
from core.events import EventType
from core.schemas import ReflectionInput, ReflectionOutput


class ReflectionAgent(BaseAgent[ReflectionInput, ReflectionOutput]):
    name = "reflection_agent"
    version = "1.0.0"

    async def execute(
        self, input_data: ReflectionInput, context: AgentContext, memories: list,
    ) -> ReflectionOutput:
        self.log("reflect", task_type=input_data.task_type)
        findings = [
            f"Completed {input_data.task_type} for resource {input_data.resource_id}",
            f"Memory context entries loaded: {len(memories)}",
        ]
        report_id = str(uuid4())
        await self.emit_event(
            EventType.REFLECTION_COMPLETED,
            report_id,
            "reflection",
            {"findings": findings, "task_type": input_data.task_type},
            context,
        )
        return ReflectionOutput(report_id=report_id, findings=findings)

    async def reflect(self, context, input_data, output) -> dict:
        return {
            "task_type": getattr(input_data, "task_type", "unknown"),
            "status": "recorded",
            "findings_count": len(getattr(output, "findings", [])),
        }
