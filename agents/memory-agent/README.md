# Memory Agent

## Purpose

Recall and store agent outputs for generation context (PostgreSQL + Qdrant).

> For the **learning brain layer** (user preferences, failure patterns, cross-agent improvement), see [Self-Improvement Agent](../self-improvement-agent/README.md) and [docs/BRAIN_LAYER.md](../../docs/BRAIN_LAYER.md).

## Inputs

- Agent input contract from `contracts/agents/schemas.py`

## Outputs

- Agent output contract + domain events (`MEMORY_UPDATED`)

## Dependencies

- `agents/base-agent`
- `contracts/`
- Domain service (no direct DB access)
