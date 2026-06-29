"""Event-driven workflow orchestration engine."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4

from pydantic import BaseModel

from agents.base_agent.agent import AgentContext, BaseAgent
from core.events import EventSubscriber, EventType, get_event_bus
from core.events.types import DomainEvent
from core.execution.async_executor import get_async_executor
from core.logger import get_logger
from core.orchestration.reflection_loop import ReflectionLoop

logger = get_logger(__name__)

InputBuilder = Callable[[DomainEvent], BaseModel]
ContextBuilder = Callable[[DomainEvent], AgentContext]


@dataclass
class WorkflowStep:
    """Maps an incoming event to an agent execution."""

    name: str
    agent: BaseAgent[Any, Any]
    trigger_event: EventType
    output_event: EventType
    build_input: InputBuilder
    build_context: ContextBuilder | None = None


@dataclass
class WorkflowDefinition:
    name: str
    steps: list[WorkflowStep] = field(default_factory=list)
    parallel_memory: bool = True


class WorkflowEngine:
    """
    Wires agents via event subscriptions.
    JobSearch → Matching → Resume → ATS → Reflection → Application
    MemoryAgent runs in parallel when parallel_memory=True.
    """

    DEFAULT_PIPELINE = [
        EventType.JOB_FOUND,
        EventType.JOB_RANKED,
        EventType.RESUME_GENERATED,
        EventType.ATS_SCORED,
        EventType.REFLECTION_COMPLETED,
        EventType.APPLICATION_SUBMITTED,
    ]

    def __init__(
        self,
        agent_registry: dict[str, type] | None = None,
    ) -> None:
        from agents import get_agent_registry

        self._registry = agent_registry or get_agent_registry()
        self._bus = get_event_bus()
        self._subscriber = EventSubscriber(self._bus)
        self._executor = get_async_executor()
        self._workflows: dict[str, WorkflowDefinition] = {}
        self._reflection_loop = ReflectionLoop()
        self._running = False

    def register_workflow(self, workflow: WorkflowDefinition) -> None:
        self._workflows[workflow.name] = workflow
        for step in workflow.steps:
            self._subscriber.on(step.trigger_event, self._make_handler(step))

    def _make_handler(self, step: WorkflowStep) -> Callable[[DomainEvent], Awaitable[None]]:
        async def handler(event: DomainEvent) -> None:
            await self._execute_step(step, event)

        handler.__name__ = f"workflow_{step.name}"
        return handler

    async def _execute_step(self, step: WorkflowStep, event: DomainEvent) -> None:
        try:
            input_data = step.build_input(event)
            context = (
                step.build_context(event)
                if step.build_context
                else AgentContext(
                    user_id=event.aggregate_id,
                    correlation_id=event.correlation_id or str(uuid4()),
                    trace_id=event.metadata.get("trace_id") or str(uuid4()),
                )
            )
            logger.info(
                "workflow_step_start",
                workflow_step=step.name,
                trigger=step.trigger_event.value,
                trace_id=context.trace_id,
            )
            output = await step.agent.run(input_data, context)
            await step.agent.emit_event(
                step.output_event,
                event.aggregate_id,
                step.name,
                {"output": output.model_dump()},
                context,
            )
        except Exception as exc:
            logger.error(
                "workflow_step_failed",
                workflow_step=step.name,
                error=str(exc),
                event_id=event.event_id,
            )
            failure_context = AgentContext(
                user_id=event.aggregate_id,
                correlation_id=event.correlation_id or str(uuid4()),
            )
            await self._bus.publish(
                DomainEvent(
                    event_type=EventType.FAILURE,
                    aggregate_id=event.aggregate_id,
                    aggregate_type=step.name,
                    payload={"error": str(exc), "source_event": event.event_id},
                    correlation_id=failure_context.correlation_id,
                    metadata={"trace_id": failure_context.trace_id},
                ),
                skip_idempotency=True,
            )
            raise

    async def start_pipeline(
        self,
        *,
        user_id: str,
        job_search_input: BaseModel,
        context: AgentContext | None = None,
    ) -> AgentContext:
        """Kick off the standard job application pipeline."""
        ctx = context or AgentContext(user_id=user_id)
        job_search_agent = self._registry["job_search"]()
        memory_agent = self._registry["memory"]()

        tasks = [job_search_agent.run(job_search_input, ctx)]
        if self._workflows.get("default", WorkflowDefinition(name="")).parallel_memory:
            from core.schemas import MemoryInput

            tasks.append(
                memory_agent.run(MemoryInput(user_id=user_id, query=str(job_search_input)), ctx)
            )

        await self._executor.run_parallel(*tasks)
        return ctx

    async def run_reflection_loop(
        self,
        *,
        user_id: str,
        job_id: str,
        context: AgentContext | None = None,
    ):
        return await self._reflection_loop.run(
            user_id=user_id,
            job_id=job_id,
            context=context,
        )

    def wire_default_workflow(self) -> None:
        """Register event-driven handlers for the canonical agent flow."""
        from core.schemas import (
            ApplyInput,
            ATSOptimizerInput,
            MatchingInput,
            MemoryInput,
            ReflectionInput,
            ResumeBuilderInput,
        )

        matching_agent = self._registry["matching"]()
        resume_agent = self._registry["resume"]()
        ats_agent = self._registry["ats"]()
        reflection_agent = self._registry["reflection"]()
        apply_agent = self._registry["apply"]()
        memory_agent = self._registry["memory"]()

        workflow = WorkflowDefinition(
            name="default",
            parallel_memory=True,
            steps=[
                WorkflowStep(
                    name="matching",
                    agent=matching_agent,
                    trigger_event=EventType.JOB_STORED,
                    output_event=EventType.JOB_RANKED,
                    build_input=lambda e: MatchingInput(
                        user_id=e.aggregate_id,
                        job_ids=e.payload.get("job_ids", []),
                    ),
                ),
                WorkflowStep(
                    name="resume",
                    agent=resume_agent,
                    trigger_event=EventType.JOB_RANKED,
                    output_event=EventType.RESUME_GENERATED,
                    build_input=lambda e: ResumeBuilderInput(
                        user_id=e.aggregate_id,
                        job_id=(
                            e.payload.get("top_job_id")
                            or e.payload.get("output", {}).get("top_job_id", "")
                        ),
                    ),
                ),
                WorkflowStep(
                    name="ats",
                    agent=ats_agent,
                    trigger_event=EventType.RESUME_GENERATED,
                    output_event=EventType.ATS_SCORED,
                    build_input=lambda e: ATSOptimizerInput(
                        resume_version_id=(
                            e.payload.get("resume_version_id")
                            or e.payload.get("output", {}).get("resume_version_id", "")
                        ),
                        job_id=e.aggregate_id,
                    ),
                ),
                WorkflowStep(
                    name="reflection",
                    agent=reflection_agent,
                    trigger_event=EventType.ATS_SCORED,
                    output_event=EventType.REFLECTION_COMPLETED,
                    build_input=lambda e: ReflectionInput(
                        user_id=e.aggregate_id,
                        task_type="ats_review",
                        resource_id=e.payload.get("output", {}).get("resume_version_id", ""),
                    ),
                ),
                WorkflowStep(
                    name="apply",
                    agent=apply_agent,
                    trigger_event=EventType.REFLECTION_COMPLETED,
                    output_event=EventType.APPLICATION_SUBMITTED,
                    build_input=lambda e: ApplyInput(
                        application_id=e.payload.get("output", {}).get("report_id", e.aggregate_id),
                        approve=True,
                    ),
                ),
                WorkflowStep(
                    name="memory_parallel",
                    agent=memory_agent,
                    trigger_event=EventType.JOB_FOUND,
                    output_event=EventType.MEMORY_UPDATED,
                    build_input=lambda e: MemoryInput(
                        user_id=e.aggregate_id,
                        query=str(e.payload),
                    ),
                ),
            ],
        )
        self.register_workflow(workflow)
        self._running = True
        logger.info("workflow_engine_wired", workflow="default")

    def shutdown(self) -> None:
        self._subscriber.unsubscribe_all()
        self._running = False
