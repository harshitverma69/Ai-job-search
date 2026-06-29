from datetime import datetime

from pydantic import Field

from infrastructure.db.schemas.base import MongoDocument


class JobDocument(MongoDocument):
    title: str
    company: str
    location: str = ""
    description: str = ""

    skills_required: list[str] = Field(default_factory=list)
    nice_to_have: list[str] = Field(default_factory=list)

    salary_range: str = ""
    job_type: str = ""
    source: str = ""
    apply_url: str = ""

    embedding_id: str = ""

    posted_at: datetime | None = None
