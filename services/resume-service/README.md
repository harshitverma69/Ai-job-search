# Resume Service

## Purpose
Generate, optimize, and export resumes.

## Inputs
- HTTP `/resume/generate` body: `ResumeGenerateInputContract`

## Outputs
- `ResumeGenerateOutputContract`

## Dependencies
- `contracts/agents/schemas.py`
- `infrastructure/db`
- `core/exceptions`

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
