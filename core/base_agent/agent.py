from abc import ABC, abstractmethod
from datetime import datetime, timezone
from time import perf_counter
from typing import Any, Generic, TypeVar
from uuid import uuid4

from pydantic import BaseModel, Field

from core.config import Settings, get_settings
from core.events import DomainEvent, EventBus, EventType, get_event_bus
from core.logger.agent_logger import AgentLogger
from core.memory.integration import MemoryIntegration

InputT = TypeVar("InputT", bound=BaseModel)
OutputT = TypeVar("OutputT", bound=BaseModel)


class AgentContext(BaseModel):
    user_id: str
    correlation_id: str = Field(default_factory=lambda: str(uuid4()))
    trace_id: str = Field(default_factory=lambda: str(uuid4()))
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentExecutionLog(BaseModel):
    agent_name: str
    version: str
    started_at: datetime
    completed_at: datetime | None = None
    success: bool = False
    input_hash: str | None = None
    output_hash: str | None = None
    events_emitted: list[str] = Field(default_factory=list)
    error: str | None = None
    latency_ms: float = 0.0


class BaseAgent(ABC, Generic[InputT, OutputT]):
    """
    Foundation for all AI Career OS agents.
    Stateless execution — state persisted via memory layer only.
    """

    name: str = "base_agent"
    version: str = "1.0.0"

    def __init__(
        self,
        config: Settings | None = None,
        memory: MemoryIntegration | None = None,
        event_bus: EventBus | None = None,
        logger: AgentLogger | None = None,
    ) -> None:
        self._config = config or get_settings()
        self._memory = memory or MemoryIntegration()
        self._event_bus = event_bus or get_event_bus()
        self._logger = logger or AgentLogger(self.name)
        self._execution_log: AgentExecutionLog | None = None

    async def run(self, input_data: InputT, context: AgentContext) -> OutputT:
        """Orchestrated execution with validation, memory, events, reflection."""
        started = perf_counter()
        self._execution_log = AgentExecutionLog(
            agent_name=self.name,
            version=self.version,
            started_at=datetime.now(timezone.utc),
        )
        await self.emit_event(
            EventType.AGENT_STARTED,
            context.user_id,
            "agent",
            {"agent": self.name, "version": self.version},
            context,
        )
        try:
            self.validate_input(input_data)
            memories = await self.load_memory(context, query=str(input_data.model_dump()))
            self._logger.log_action(
                "agent_run_start",
                input_data=input_data.model_dump(),
                trace_id=context.trace_id,
            )
            output = await self.execute(input_data, context, memories)
            self.validate_output(output)
            await self.save_memory(context, output)
            reflection = await self.reflect(context, input_data, output)
            await self._memory.store_reflection(
                context=context,
                agent=self.name,
                reflection=reflection,
            )
            latency_ms = (perf_counter() - started) * 1000
            self._execution_log.success = True
            self._execution_log.completed_at = datetime.now(timezone.utc)
            self._execution_log.latency_ms = latency_ms
            self._logger.log_action(
                "agent_run_complete",
                input_data=input_data.model_dump(),
                output_data=output.model_dump(),
                latency_ms=latency_ms,
                trace_id=context.trace_id,
                status="SUCCESS",
            )
            await self.emit_event(
                EventType.AGENT_COMPLETED,
                context.user_id,
                "agent",
                {"agent": self.name, "latency_ms": latency_ms},
                context,
            )
            return output
        except Exception as exc:
            latency_ms = (perf_counter() - started) * 1000
            self._execution_log.error = str(exc)
            self._execution_log.completed_at = datetime.now(timezone.utc)
            self._execution_log.latency_ms = latency_ms
            self._logger.log_action(
                "agent_run_failed",
                input_data=input_data.model_dump(),
                latency_ms=latency_ms,
                trace_id=context.trace_id,
                status="FAILED",
            )
            await self.emit_event(
                EventType.AGENT_FAILED,
                context.user_id,
                "agent",
                {"agent": self.name, "error": str(exc)},
                context,
            )
            await self.emit_event(
                EventType.FAILURE,
                context.user_id,
                self.name,
                {"error": str(exc), "agent": self.name},
                context,
            )
            raise

    @abstractmethod
    async def execute(
        self,
        input_data: InputT,
        context: AgentContext,
        memories: list[dict[str, Any]],
    ) -> OutputT:
        """Agent-specific logic — implemented by subclasses."""

    def validate_input(self, input_data: InputT) -> None:
        """Override for custom validation. Raises ValueError on failure."""

    def validate_output(self, output: OutputT) -> None:
        """Override for custom validation. Raises ValueError on failure."""

    def log(self, action: str, **kwargs: Any) -> None:
        self._logger.log_action(action, **kwargs)

    async def emit_event(
        self,
        event_type: EventType,
        aggregate_id: str,
        aggregate_type: str,
        payload: dict[str, Any],
        context: AgentContext,
    ) -> None:
        event = DomainEvent(
            event_type=event_type,
            aggregate_id=aggregate_id,
            aggregate_type=aggregate_type,
            payload=payload,
            correlation_id=context.correlation_id,
            metadata={"trace_id": context.trace_id, "agent": self.name, "source": self.name},
        )
        await get_event_bus().publish(event)
        if self._execution_log:
            self._execution_log.events_emitted.append(event.event_id)

    async def load_memory(self, context: AgentContext, query: str) -> list[dict[str, Any]]:
        """Load top-K relevant memories — never full history."""
        return await self._memory.query_before_execution(
            user_id=context.user_id,
            agent=self.name,
            query=query,
        )

    async def save_memory(self, context: AgentContext, output: OutputT) -> str:
        return await self._memory.persist_model_output(
            context=context,
            agent=self.name,
            output=output,
        )

    async def reflect(
        self,
        context: AgentContext,
        input_data: InputT,
        output: OutputT,
    ) -> dict[str, Any]:
        """Post-execution reflection hook — overridden by ReflectionAgent consumers."""
        return {"status": "skipped", "agent": self.name}

    @property
    def last_execution_log(self) -> AgentExecutionLog | None:
        return self._execution_log
