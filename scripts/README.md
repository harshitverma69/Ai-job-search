# Scripts

## Purpose
Development and bootstrap utilities.

## Inputs
CLI args

## Outputs
Generated artifacts

## Dependencies
- Python 3.12+

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
