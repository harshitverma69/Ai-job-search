# Tests — integration

## Purpose
Cross-module integration tests

## Inputs
Test fixtures

## Outputs
Pass/fail assertions

## Dependencies
- pytest
- `pip install -e ".[dev]"`

## Layer Rules
- Controllers: HTTP only
- Services: business logic (not implemented in scaffolding phase)
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
