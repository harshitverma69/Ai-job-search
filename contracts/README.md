# Contracts

## Purpose
Single shared communication layer between services, agents, and API.

## Inputs
Service/agent payloads

## Outputs
Typed contracts + events

## Dependencies
- `core/` may consume contracts
- Services MUST NOT import each other

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
