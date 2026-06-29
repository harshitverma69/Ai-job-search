"""Structured agent logging per engineering standard."""

from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, Field

from core.logger import get_logger

AgentStatus = Literal["SUCCESS", "FAILED"]


class AgentLogEntry(BaseModel):
    agent: str
    event: str
    input: dict[str, Any] = Field(default_factory=dict)
    output: dict[str, Any] = Field(default_factory=dict)
    latency_ms: float = 0.0
    trace_id: str = ""
    status: AgentStatus = "SUCCESS"
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AgentLogger:
    """Emits structured JSON logs for every agent action."""

    def __init__(self, agent_name: str) -> None:
        self._agent_name = agent_name
        self._logger = get_logger(agent_name)
        self._entries: list[AgentLogEntry] = []

    def log_action(
        self,
        event: str,
        *,
        input_data: dict[str, Any] | None = None,
        output_data: dict[str, Any] | None = None,
        latency_ms: float = 0.0,
        trace_id: str = "",
        status: AgentStatus = "SUCCESS",
        **extra: Any,
    ) -> AgentLogEntry:
        merged_output = {**(output_data or {}), **extra}
        entry = AgentLogEntry(
            agent=self._agent_name,
            event=event,
            input=input_data or {},
            output=merged_output,
            latency_ms=latency_ms,
            trace_id=trace_id,
            status=status,
        )
        self._entries.append(entry)
        payload = entry.model_dump(mode="json")
        self._logger.info(
            "agent_action",
            action=payload.pop("event"),
            **payload,
        )
        return entry

    def get_entries(self, limit: int = 100) -> list[AgentLogEntry]:
        return self._entries[-limit:]
