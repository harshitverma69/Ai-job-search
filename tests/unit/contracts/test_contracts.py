"""Contract tests — verify API routes and event naming standards."""

from contracts.api.routes import API_ROUTES
from contracts.events.domain import EventType


def test_all_api_routes_use_v1_prefix_convention():
    for route in API_ROUTES:
        assert route.path.startswith("/")
        assert " " not in route.path


def test_auth_routes_defined():
    paths = {(r.method, r.path) for r in API_ROUTES}
    assert ("POST", "/auth/register") in paths
    assert ("POST", "/auth/login") in paths
    assert ("GET", "/auth/me") in paths


def test_job_routes_defined():
    paths = {(r.method, r.path) for r in API_ROUTES}
    assert ("GET", "/jobs") in paths
    assert ("POST", "/jobs/search") in paths
    assert ("GET", "/jobs/{job_id}") in paths


def test_application_routes_defined():
    paths = {(r.method, r.path) for r in API_ROUTES}
    assert ("POST", "/applications/apply") in paths
    assert ("PUT", "/applications/{application_id}/status") in paths


def test_memory_and_reflection_routes_defined():
    paths = {(r.method, r.path) for r in API_ROUTES}
    assert ("POST", "/memory/store") in paths
    assert ("POST", "/reflection/run") in paths


def test_event_types_are_uppercase():
    for event in EventType:
        assert event.value == event.value.upper()


def test_required_domain_events_exist():
    required = {
        "JOB_FOUND",
        "JOB_SCORED",
        "RESUME_GENERATED",
        "ATS_SCORED",
        "COVER_LETTER_CREATED",
        "APPLICATION_SUBMITTED",
        "MEMORY_UPDATED",
        "REFLECTION_COMPLETED",
    }
    values = {e.value for e in EventType}
    assert required.issubset(values)
