"""Structured memory storage, merge, and deduplication."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from uuid import uuid4

from core.schemas.memory_types import (
    BehaviorMemory,
    FailureMemory,
    MemoryType,
    OutcomeStatus,
    SkillMemory,
    StructuredMemory,
    UserProfileMemory,
    WorkflowMemory,
)


class StructuredMemoryStore:
    """In-process typed memory index — swap for MongoDB in production."""

    def __init__(self) -> None:
        self._by_user: dict[str, dict[str, StructuredMemory]] = {}

    def _user_index(self, user_id: str) -> dict[str, StructuredMemory]:
        return self._by_user.setdefault(user_id, {})

    def list_by_type(self, user_id: str, memory_type: MemoryType) -> list[StructuredMemory]:
        return [
            memory
            for memory in self._user_index(user_id).values()
            if memory.memory_type == memory_type
        ]

    def get_all(self, user_id: str) -> list[StructuredMemory]:
        return list(self._user_index(user_id).values())

    def upsert(self, memory: StructuredMemory) -> tuple[StructuredMemory, bool]:
        """Return (memory, is_new)."""
        index = self._user_index(memory.user_id)
        existing = index.get(memory.id)
        if existing:
            memory.version = existing.version + 1
            memory.created_at = existing.created_at
        memory.updated_at = datetime.now(timezone.utc)
        is_new = existing is None
        index[memory.id] = memory
        return memory, is_new

    def find_failure(self, user_id: str, component: str, reason: str) -> StructuredMemory | None:
        for memory in self.list_by_type(user_id, MemoryType.FAILURE):
            content = memory.content
            if content.get("component") == component and content.get("reason") == reason:
                return memory
        return None


_store: StructuredMemoryStore | None = None


def get_structured_memory_store() -> StructuredMemoryStore:
    global _store
    if _store is None:
        _store = StructuredMemoryStore()
    return _store


def reset_structured_memory_store() -> None:
    global _store
    _store = None


class MemoryManager:
    """Extracts long-term memories from observations and merges duplicates."""

    PREFERENCE_SIGNALS: dict[str, tuple[str, str]] = {
        "remote": ("location_preference", "Remote"),
        "only remote": ("location_preference", "Remote"),
        "backend": ("job_roles", "Backend Engineer"),
        "confident": ("tone", "confident"),
        "concise": ("output_style", "concise"),
        "too generic": ("avoid", "generic cover letters"),
        "startup intern": ("avoid", "startup intern roles"),
    }

    def __init__(self, store: StructuredMemoryStore | None = None) -> None:
        self._store = store or get_structured_memory_store()

    def process_observation(
        self,
        user_id: str,
        *,
        interaction_log: dict[str, Any] | None = None,
        workflow_result: dict[str, Any] | None = None,
        user_feedback: dict[str, Any] | None = None,
        failure_report: dict[str, Any] | None = None,
    ) -> tuple[list[dict], list[dict]]:
        new_memories: list[dict] = []
        updated_memories: list[dict] = []

        if user_feedback:
            created, updated = self._from_feedback(user_id, user_feedback)
            new_memories.extend(created)
            updated_memories.extend(updated)

        if interaction_log:
            created, updated = self._from_interaction(user_id, interaction_log)
            new_memories.extend(created)
            updated_memories.extend(updated)

        if workflow_result:
            created, updated = self._from_workflow(user_id, workflow_result)
            new_memories.extend(created)
            updated_memories.extend(updated)

        if failure_report:
            created, updated = self._from_failure(user_id, failure_report)
            new_memories.extend(created)
            updated_memories.extend(updated)

        return new_memories, updated_memories

    def _persist(
        self,
        user_id: str,
        memory_type: MemoryType,
        content: dict[str, Any],
        *,
        memory_id: str | None = None,
    ) -> tuple[dict, bool]:
        stable_id = memory_id or content.get("id") or str(uuid4())
        record = StructuredMemory(
            id=stable_id,
            user_id=user_id,
            memory_type=memory_type,
            content={k: v for k, v in content.items() if k != "id"},
        )
        saved, is_new = self._store.upsert(record)
        payload = {"id": saved.id, "type": saved.memory_type, **saved.content}
        return payload, is_new

    def _from_feedback(
        self, user_id: str, feedback: dict[str, Any]
    ) -> tuple[list[dict], list[dict]]:
        message = (feedback.get("message") or "").lower()
        new_items: list[dict] = []
        updated_items: list[dict] = []

        profile = self._merge_user_profile(user_id, message)
        if profile:
            payload, is_new = self._persist(user_id, MemoryType.USER_PROFILE, profile, memory_id="user_profile")
            (new_items if is_new else updated_items).append(payload)

        if any(word in message for word in ("concise", "short", "brief", "long explanation")):
            behavior = BehaviorMemory(
                pattern="prefers concise outputs",
                observation=feedback.get("message", "user prefers shorter responses"),
            ).model_dump()
            payload, is_new = self._persist(
                user_id,
                MemoryType.BEHAVIOR,
                behavior,
                memory_id=f"behavior:{behavior['pattern']}",
            )
            (new_items if is_new else updated_items).append(payload)

        if feedback.get("sentiment") == "positive" and "style" in message:
            behavior = BehaviorMemory(
                pattern="approved output style",
                observation=feedback.get("message", ""),
            ).model_dump()
            payload, is_new = self._persist(
                user_id,
                MemoryType.BEHAVIOR,
                behavior,
                memory_id="behavior:approved_style",
            )
            (new_items if is_new else updated_items).append(payload)

        return new_items, updated_items

    def _merge_user_profile(self, user_id: str, message: str) -> dict[str, Any] | None:
        existing_records = self._store.list_by_type(user_id, MemoryType.USER_PROFILE)
        preferences: dict[str, Any] = {}
        if existing_records:
            preferences = dict(existing_records[0].content.get("preferences", {}))

        changed = False
        for signal, (key, value) in self.PREFERENCE_SIGNALS.items():
            if signal in message:
                changed = True
                if key == "avoid":
                    avoid = preferences.setdefault("avoid", [])
                    if value not in avoid:
                        avoid.append(value)
                elif key == "job_roles":
                    roles = preferences.setdefault("job_roles", [])
                    if value not in roles:
                        roles.append(value)
                else:
                    preferences[key] = value

        if not changed:
            return None

        return UserProfileMemory(preferences=preferences).model_dump()

    def _from_interaction(
        self, user_id: str, interaction: dict[str, Any]
    ) -> tuple[list[dict], list[dict]]:
        new_items: list[dict] = []
        updated_items: list[dict] = []

        request = (interaction.get("user_request") or "").lower()
        profile = self._merge_user_profile(user_id, request)
        if profile:
            payload, is_new = self._persist(user_id, MemoryType.USER_PROFILE, profile, memory_id="user_profile")
            (new_items if is_new else updated_items).append(payload)

        skills = self._infer_skills(interaction)
        if skills:
            skill_memory = SkillMemory(skills=skills, confidence=0.75).model_dump()
            payload, is_new = self._persist(user_id, MemoryType.SKILL, skill_memory, memory_id="skills:primary")
            (new_items if is_new else updated_items).append(payload)

        return new_items, updated_items

    def _infer_skills(self, interaction: dict[str, Any]) -> list[str]:
        corpus = " ".join(
            [
                interaction.get("user_request", ""),
                interaction.get("agent_response", ""),
                str(interaction.get("metadata", {})),
            ]
        ).lower()
        catalog = [
            "Java",
            "Spring Boot",
            "Python",
            "FastAPI",
            "System Design",
            "Kubernetes",
            "PostgreSQL",
            "MongoDB",
            "React",
            "AWS",
        ]
        return [skill for skill in catalog if skill.lower() in corpus]

    def _from_workflow(
        self, user_id: str, workflow: dict[str, Any]
    ) -> tuple[list[dict], list[dict]]:
        result_raw = (workflow.get("result") or "partial_success").lower().replace(" ", "_")
        try:
            result = OutcomeStatus(result_raw)
        except ValueError:
            result = OutcomeStatus.PARTIAL_SUCCESS

        workflow_memory = WorkflowMemory(
            workflow=workflow.get("workflow", "unknown"),
            result=result,
            issues=workflow.get("issues", []),
        ).model_dump()
        memory_id = f"workflow:{workflow_memory['workflow']}:{result.value}"
        payload, is_new = self._persist(user_id, MemoryType.WORKFLOW, workflow_memory, memory_id=memory_id)
        return ([payload] if is_new else [], [] if is_new else [payload])

    def _from_failure(
        self, user_id: str, failure: dict[str, Any]
    ) -> tuple[list[dict], list[dict]]:
        component = failure.get("component", "unknown")
        reason = failure.get("reason", "unknown")
        existing = self._store.find_failure(user_id, component, reason)

        if existing:
            content = dict(existing.content)
            content["occurrence_count"] = content.get("occurrence_count", 1) + 1
            if failure.get("fix_suggestion"):
                content["fix_suggestion"] = failure["fix_suggestion"]
            payload, is_new = self._persist(
                user_id,
                MemoryType.FAILURE,
                content,
                memory_id=existing.id,
            )
            return [], [payload]

        failure_memory = FailureMemory(
            component=component,
            reason=reason,
            impact=failure.get("impact", ""),
            fix_suggestion=failure.get("fix_suggestion", ""),
        ).model_dump()
        payload, is_new = self._persist(user_id, MemoryType.FAILURE, failure_memory)
        return [payload], []
