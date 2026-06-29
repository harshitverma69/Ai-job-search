import hashlib
import json
from typing import Any


def content_hash(data: Any) -> str:
    serialized = json.dumps(data, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode()).hexdigest()[:16]


def idempotency_key(*parts: str) -> str:
    return hashlib.sha256(":".join(parts).encode()).hexdigest()
