"""Query result cache for repeated job searches."""

import hashlib
import json
import time
from typing import Any


class QueryCache:
    def __init__(self, ttl_seconds: float = 300.0, max_entries: int = 256) -> None:
        self._ttl = ttl_seconds
        self._max_entries = max_entries
        self._store: dict[str, tuple[float, Any]] = {}

    def _key(self, payload: dict[str, Any]) -> str:
        encoded = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.sha256(encoded.encode()).hexdigest()

    def get(self, payload: dict[str, Any]) -> Any | None:
        key = self._key(payload)
        entry = self._store.get(key)
        if not entry:
            return None
        expires_at, value = entry
        if time.monotonic() > expires_at:
            self._store.pop(key, None)
            return None
        return value

    def set(self, payload: dict[str, Any], value: Any) -> None:
        if len(self._store) >= self._max_entries:
            oldest = min(self._store.items(), key=lambda item: item[1][0])[0]
            self._store.pop(oldest, None)
        self._store[self._key(payload)] = (time.monotonic() + self._ttl, value)
