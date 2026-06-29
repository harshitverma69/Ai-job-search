"""Map between DB documents and API DTOs for cover_letter_service."""

from typing import Any


def document_to_dict(document: Any) -> dict:
    if document is None:
        return {}
    if hasattr(document, "model_dump"):
        return document.model_dump()
    if hasattr(document, "to_dict"):
        return document.to_dict()
    return dict(document) if isinstance(document, dict) else {"id": str(document)}


def to_list_response(items: list[Any], key: str = "items") -> dict:
    return {key: [document_to_dict(i) for i in items], "count": len(items)}
