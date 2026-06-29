# Infrastructure — qdrant

## Purpose
Vector store for embeddings and semantic recall.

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
