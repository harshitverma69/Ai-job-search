# Apply Service

## Purpose
Submit applications with approval and captcha gates.

## Inputs
- HTTP `/apply/submit` body: `ApplySubmitInputContract`

## Outputs
- `ApplySubmitOutputContract`

## Dependencies
- `contracts/agents/schemas.py`
- `infrastructure/db`
- `core/exceptions`

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
