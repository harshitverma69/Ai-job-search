"""
Memory + Reflection + Self-Improvement Agent — the brain layer.

Observes interactions, stores structured long-term memory, reflects on outcomes,
and emits improvement plans for downstream agents. Does NOT execute user tasks.
"""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from core.base_agent import AgentContext, BaseAgent
from core.events import EventType
from core.schemas import (
    ImprovementPlanOutput,
    MemoryUpdateOutput,
    ReflectionResultOutput,
    SelfImprovementInput,
    SelfImprovementOutput,
)
from agents.self_improvement_agent.engine.improvement_planner import ImprovementPlanner
from agents.self_improvement_agent.engine.memory_manager import MemoryManager
from agents.self_improvement_agent.engine.reflection_engine import ReflectionEngine


class SelfImprovementAgent(BaseAgent[SelfImprovementInput, SelfImprovementOutput]):
    name = "self_improvement_agent"
    version = "1.0.0"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._memory_manager = MemoryManager()
        self._reflection_engine = ReflectionEngine()
        self._improvement_planner = ImprovementPlanner()

    async def execute(
        self,
        input_data: SelfImprovementInput,
        context: AgentContext,
        memories: list[dict[str, Any]],
    ) -> SelfImprovementOutput:
        self.log(
            "observe",
            has_interaction=input_data.interaction_log is not None,
            has_workflow=input_data.workflow_result is not None,
            has_feedback=input_data.user_feedback is not None,
            has_failure=input_data.failure_report is not None,
        )

        interaction = (
            input_data.interaction_log.model_dump() if input_data.interaction_log else None
        )
        workflow = (
            input_data.workflow_result.model_dump() if input_data.workflow_result else None
        )
        feedback = input_data.user_feedback.model_dump() if input_data.user_feedback else None
        failure = input_data.failure_report.model_dump() if input_data.failure_report else None

        new_memories, updated_memories = self._memory_manager.process_observation(
            input_data.user_id,
            interaction_log=interaction,
            workflow_result=workflow,
            user_feedback=feedback,
            failure_report=failure,
        )

        reflection_raw = self._reflection_engine.analyze(
            input_data.user_id,
            interaction_log=interaction,
            workflow_result=workflow,
            user_feedback=feedback,
            failure_report=failure,
        )

        improvement_raw = self._improvement_planner.generate(
            input_data.user_id,
            reflection_raw,
            workflow_result=workflow,
            failure_report=failure,
            user_feedback=feedback,
        )

        await self.emit_event(
            EventType.MEMORY_UPDATED,
            input_data.user_id,
            "self_improvement",
            {
                "new_count": len(new_memories),
                "updated_count": len(updated_memories),
            },
            context,
        )
        await self.emit_event(
            EventType.REFLECTION_COMPLETED,
            input_data.user_id,
            "self_improvement",
            {"summary": reflection_raw.get("summary", "")},
            context,
        )

        return SelfImprovementOutput(
            memory_update=MemoryUpdateOutput(
                status="memory_updated",
                new_memories=new_memories,
                updated_memories=updated_memories,
            ),
            reflection=ReflectionResultOutput(
                status="reflected",
                summary=reflection_raw.get("summary", ""),
                insights=reflection_raw.get("insights", []),
            ),
            improvement_plan=ImprovementPlanOutput(
                status="improvement_plan",
                agents=improvement_raw.get("agents", {}),
            ),
        )

    async def reflect(
        self,
        context: AgentContext,
        input_data: SelfImprovementInput,
        output: SelfImprovementOutput,
    ) -> dict[str, Any]:
        return {
            "agent": self.name,
            "task_type": "self_improvement_cycle",
            "memory_new": len(output.memory_update.new_memories),
            "memory_updated": len(output.memory_update.updated_memories),
            "summary": output.reflection.summary,
            "report_id": str(uuid4()),
        }
