# Infrastructure — mongodb

## Purpose
MongoDB Atlas / local Mongo for structured memory metadata.

## Inputs
- Environment variables from `.env`

## Outputs
- Connection handles / clients

## Dependencies
- `core/config`
- `docker-compose.yml`

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
