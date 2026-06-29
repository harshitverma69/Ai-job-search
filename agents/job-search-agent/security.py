"""Input sanitization and URL validation for job search agent."""

import re
from urllib.parse import urlparse

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_SCRIPT_TAG = re.compile(r"<\s*script\b", re.IGNORECASE)


def sanitize_text(value: str, max_length: int = 10_000) -> str:
    cleaned = _CONTROL_CHARS.sub("", value or "")
    cleaned = _SCRIPT_TAG.sub("", cleaned)
    return cleaned.strip()[:max_length]


def sanitize_keywords(keywords: list[str]) -> list[str]:
    return [sanitize_text(k, max_length=200) for k in keywords if k and k.strip()]


def sanitize_location(location: str) -> str:
    return sanitize_text(location, max_length=200)


def is_valid_url(url: str) -> bool:
    if not url:
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def sanitize_apply_url(url: str) -> str:
    cleaned = sanitize_text(url, max_length=2048)
    return cleaned if is_valid_url(cleaned) else ""
