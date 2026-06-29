# Cover Letter Agent

## Purpose
Orchestrates cover-letter workflows via service layer.

## Inputs
- Agent input contract from `contracts/agents/schemas.py`

## Outputs
- Agent output contract + domain events (UPPERCASE)

## Dependencies
- `agents/base-agent`
- `contracts/`
- Domain service (no direct DB access)
