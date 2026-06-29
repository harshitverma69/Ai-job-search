"""Unit tests for standard API response envelope."""

from core.schemas.api_response import error_response, success_response


def test_success_response_shape():
    body = success_response({"id": "1"}, request_id="req-123")
    assert body["success"] is True
    assert body["data"] == {"id": "1"}
    assert body["meta"]["request_id"] == "req-123"
    assert "timestamp" in body["meta"]


def test_error_response_shape():
    body = error_response("VALIDATION_ERROR", "Invalid input", {"field": "email"})
    assert body["success"] is False
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["message"] == "Invalid input"
    assert body["error"]["details"]["field"] == "email"
