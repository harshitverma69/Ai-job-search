# ATS Service

## Purpose
Score resumes, extract keywords, suggest improvements.

## Inputs
- HTTP `/ats/score` body: `ATSScoreInputContract`

## Outputs
- `ATSScoreOutputContract`

## Dependencies
- `contracts/agents/schemas.py`
- `infrastructure/db`
- `core/exceptions`

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
