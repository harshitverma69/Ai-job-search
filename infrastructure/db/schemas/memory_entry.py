from pydantic import Field

from infrastructure.db.schemas.base import MemoryMetadata, MongoDocument
from infrastructure.db.schemas.enums import MemoryEntryType


class MemoryEntryDocument(MongoDocument):
    type: MemoryEntryType
    text: str = ""

    embedding_id: str = ""
    metadata: MemoryMetadata = Field(default_factory=MemoryMetadata)
