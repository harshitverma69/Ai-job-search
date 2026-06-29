# Core — schemas

## Purpose
Shared Pydantic schemas

## Inputs
- Request/response models

## Outputs
- Validated DTOs

## Dependencies
- Used globally by services and agents
- No cross-service imports

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
