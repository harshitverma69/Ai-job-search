# Apps

## Purpose
User-facing application entrypoints.

## Inputs
HTTP requests, browser sessions

## Outputs
API responses, UI

## Dependencies
- `core/`, `contracts/`, `services/`, `agents/`

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
