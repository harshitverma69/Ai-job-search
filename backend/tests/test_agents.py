"""Tests for agent orchestration."""

import pytest

from app.agents.base import AgentMessage, AgentRole
from app.agents.registry import build_orchestrator, get_agent_roles


def test_orchestrator_registers_all_agents():
    orchestrator = build_orchestrator()
    roles = get_agent_roles()
    assert len(roles) >= 10
    assert "memory_agent" in roles
    assert "resume_agent" in roles


@pytest.mark.asyncio
async def test_code_review_agent():
    orchestrator = build_orchestrator()
    response = await orchestrator.route(AgentMessage(
        sender=AgentRole.ORCHESTRATOR,
        recipient=AgentRole.CODE_REVIEW,
        task_type="review",
        payload={"path": "app/agents/"},
    ))
    assert response.success or "review" in response.data


@pytest.mark.asyncio
async def test_testing_agent_suggest():
    orchestrator = build_orchestrator()
    response = await orchestrator.route(AgentMessage(
        sender=AgentRole.ORCHESTRATOR,
        recipient=AgentRole.TESTING,
        task_type="suggest_tests",
        payload={"module": "app/services/"},
    ))
    assert response.success
    assert "suggestions" in response.data


@pytest.mark.asyncio
async def test_testing_agent_self_heal():
    orchestrator = build_orchestrator()
    response = await orchestrator.route(AgentMessage(
        sender=AgentRole.ORCHESTRATOR,
        recipient=AgentRole.TESTING,
        task_type="self_heal",
        payload={"failure": "AssertionError: expected 95 got 80"},
    ))
    assert response.success
    assert response.data["diagnosis"]["root_cause"] == "Test assertion failed"


@pytest.mark.asyncio
async def test_security_agent_scan():
    orchestrator = build_orchestrator()
    response = await orchestrator.route(AgentMessage(
        sender=AgentRole.ORCHESTRATOR,
        recipient=AgentRole.SECURITY,
        task_type="scan",
        payload={},
    ))
    assert "issues" in response.data
