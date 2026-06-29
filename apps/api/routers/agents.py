from fastapi import APIRouter, HTTPException

from agents import get_agent_registry
from core.orchestration.agent_runner import get_agent_runner

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("/")
async def list_agents():
    return {"agents": list(get_agent_registry().keys())}


@router.post("/{agent_name}/run")
async def run_agent(agent_name: str, payload: dict):
    registry = get_agent_registry()
    if agent_name not in registry:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    user_id = payload.get("user_id", "system")
    input_payload = payload.get("input", payload)
    if isinstance(input_payload, dict) and "user_id" not in input_payload:
        input_payload = {**input_payload}

    runner = get_agent_runner()
    result = await runner.run(agent_name, input_payload, user_id=user_id)

    if result.status == "failed":
        raise HTTPException(
            status_code=422,
            detail={"agent": agent_name, "error": result.error, "events": result.events},
        )

    return {
        "agent": result.agent,
        "status": result.status,
        "output": result.output,
        "events": result.events,
        "execution_log": result.execution_log,
    }
