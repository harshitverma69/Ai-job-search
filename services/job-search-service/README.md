# Job Search Service

## Purpose
Search and rank jobs across platforms.

## Inputs
- HTTP `/jobs/search` body: `JobSearchInputContract`

## Outputs
- `JobSearchOutputContract`

## Dependencies
- `contracts/agents/schemas.py`
- `infrastructure/db`
- `core/exceptions`

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
