# Reflection Agent

## Purpose

Post-task self-reflection for resume/ATS improvement loops.

> For the **system-wide brain layer** (workflow outcomes, user feedback, cross-agent improvement plans), see [Self-Improvement Agent](../self-improvement-agent/README.md) and [docs/BRAIN_LAYER.md](../../docs/BRAIN_LAYER.md).

## Inputs

- Agent input contract from `contracts/agents/schemas.py`

## Outputs

- Agent output contract + domain events (`REFLECTION_COMPLETED`)

## Dependencies

- `agents/base-agent`
- `contracts/`
- Domain service (no direct DB access)
