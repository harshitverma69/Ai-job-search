# Cover Letter Service

## Purpose
Generate and rank cover letter versions.

## Inputs
- HTTP `/cover-letter/generate` body: `CoverLetterInputContract`

## Outputs
- `CoverLetterOutputContract`

## Dependencies
- `contracts/agents/schemas.py`
- `infrastructure/db`
- `core/exceptions`

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
