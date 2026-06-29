"""Lightweight deterministic embeddings for keyword similarity (no external API)."""

import hashlib
import math
import re


def text_embedding(text: str, *, dimensions: int = 32) -> list[float]:
    normalized = re.sub(r"\s+", " ", (text or "").lower()).strip()
    digest = hashlib.sha256(normalized.encode()).digest()
    return [((digest[i % len(digest)] / 255.0) * 2.0) - 1.0 for i in range(dimensions)]


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right:
        return 0.0
    size = min(len(left), len(right))
    dot = sum(left[i] * right[i] for i in range(size))
    left_norm = math.sqrt(sum(value * value for value in left[:size]))
    right_norm = math.sqrt(sum(value * value for value in right[:size]))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)
