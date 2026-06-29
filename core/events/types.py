"""Event types — re-exported from contracts (single source of truth)."""

from contracts.events.domain import DomainEventContract as DomainEvent
from contracts.events.domain import EventType

__all__ = ["EventType", "DomainEvent"]
