# Base Agent

## Purpose
Canonical BaseAgent all agents must extend.

## Inputs
AgentContext + input schema

## Outputs
Output schema + events + logs

## Dependencies
- `core/events`, `core/logger`, `contracts/events`

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
