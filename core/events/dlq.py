"""Dead letter queue for failed event handler invocations."""

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from core.events.types import DomainEvent


class DeadLetterEntry(BaseModel):
    """Record of an event that exhausted all handler retries."""

    event: DomainEvent
    handler_name: str
    error: str
    attempts: int
    failed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DeadLetterQueue:
    """In-process DLQ — swap for persistent store in production."""

    def __init__(self) -> None:
        self._entries: list[DeadLetterEntry] = []

    def push(self, entry: DeadLetterEntry) -> None:
        self._entries.append(entry)

    def get_entries(self, limit: int = 100) -> list[DeadLetterEntry]:
        return self._entries[-limit:]

    def count(self) -> int:
        return len(self._entries)

    def clear(self) -> None:
        self._entries.clear()
