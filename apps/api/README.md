# API Gateway

## Purpose
FastAPI orchestration layer — mounts service controllers and agent routes.

## Inputs
REST requests per `contracts/api/routes.py`

## Outputs
JSON responses, domain events

## Dependencies
- All services via contracts
- `core/events`

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
