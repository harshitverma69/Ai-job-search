# Services

## Purpose
Independent microservice-style modules.

## Inputs
HTTP/contract payloads

## Outputs
Typed responses + events

## Dependencies
- `contracts/` only for cross-boundary communication

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
