from infrastructure.db.schemas.application import ApplicationDocument
from infrastructure.db.schemas.ats_score import AtsScoreDocument
from infrastructure.db.schemas.cover_letter import CoverLetterDocument
from infrastructure.db.schemas.enums import (
    ApplicationStatus,
    CoverLetterTone,
    JobType,
    MemoryEntryType,
    ReflectionEntityType,
    ResumeType,
    SystemEventType,
)
from infrastructure.db.schemas.job import JobDocument
from infrastructure.db.schemas.memory_entry import MemoryEntryDocument
from infrastructure.db.schemas.reflection_log import ReflectionLogDocument
from infrastructure.db.schemas.resume import ResumeDocument
from infrastructure.db.schemas.system_event import SystemEventDocument
from infrastructure.db.schemas.user import UserDocument

COLLECTION_USERS = "users"
COLLECTION_JOBS = "jobs"
COLLECTION_APPLICATIONS = "applications"
COLLECTION_RESUMES = "resumes"
COLLECTION_COVER_LETTERS = "cover_letters"
COLLECTION_ATS_SCORES = "ats_scores"
COLLECTION_REFLECTION_LOGS = "reflection_logs"
COLLECTION_MEMORY_ENTRIES = "memory_entries"
COLLECTION_SYSTEM_EVENTS = "system_events"

SCHEMA_REGISTRY: dict[str, type] = {
    COLLECTION_USERS: UserDocument,
    COLLECTION_JOBS: JobDocument,
    COLLECTION_APPLICATIONS: ApplicationDocument,
    COLLECTION_RESUMES: ResumeDocument,
    COLLECTION_COVER_LETTERS: CoverLetterDocument,
    COLLECTION_ATS_SCORES: AtsScoreDocument,
    COLLECTION_REFLECTION_LOGS: ReflectionLogDocument,
    COLLECTION_MEMORY_ENTRIES: MemoryEntryDocument,
    COLLECTION_SYSTEM_EVENTS: SystemEventDocument,
}

__all__ = [
    "ApplicationDocument",
    "ApplicationStatus",
    "AtsScoreDocument",
    "COLLECTION_APPLICATIONS",
    "COLLECTION_ATS_SCORES",
    "COLLECTION_COVER_LETTERS",
    "COLLECTION_JOBS",
    "COLLECTION_MEMORY_ENTRIES",
    "COLLECTION_REFLECTION_LOGS",
    "COLLECTION_RESUMES",
    "COLLECTION_SYSTEM_EVENTS",
    "COLLECTION_USERS",
    "CoverLetterDocument",
    "CoverLetterTone",
    "JobDocument",
    "JobType",
    "MemoryEntryDocument",
    "MemoryEntryType",
    "ReflectionEntityType",
    "ReflectionLogDocument",
    "ResumeDocument",
    "ResumeType",
    "SCHEMA_REGISTRY",
    "SystemEventDocument",
    "SystemEventType",
    "UserDocument",
]
