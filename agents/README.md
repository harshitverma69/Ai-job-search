# Agents

> Orchestration layer — call services, emit events, manage memory.  
> **Full catalog and brain layer spec:** [docs/AGENT_ARCHITECTURE.md](../docs/AGENT_ARCHITECTURE.md) · [docs/BRAIN_LAYER.md](../docs/BRAIN_LAYER.md)

## Agent registry

| Registry key | Agent | Folder | Doc |
|--------------|-------|--------|-----|
| `self_improvement` | Self-Improvement (Brain Layer) | `self-improvement-agent/` | [README](./self-improvement-agent/README.md) |
| `job_search` | Job Search | `job-search-agent/` | [README](./job-search-agent/README.md) |
| `matching` | Matching | `matching-agent/` | — |
| `resume` | Resume | `resume-agent/` | [README](./resume-agent/README.md) |
| `ats` | ATS | `ats-agent/` | [README](./ats-agent/README.md) |
| `cover_letter` | Cover Letter | `cover-letter-agent/` | [README](./cover-letter-agent/README.md) |
| `apply` | Apply | `apply-agent/` | [README](./apply-agent/README.md) |
| `memory` | Memory | `memory-agent/` | [README](./memory-agent/README.md) |
| `reflection` | Reflection | `reflection-agent/` | [README](./reflection-agent/README.md) |
| `interview_prep` | Interview Prep | `interview_prep_agent/` | — |

## Purpose

Orchestration layer — call services, emit events, manage memory.

## Inputs

Contract input schemas from `core/schemas/` and `contracts/agents/`

## Outputs

Contract outputs + domain events

## Dependencies

- `agents/base-agent`
- `contracts/`
- Domain services (never DB directly)

## Layer rules

- Controllers: HTTP only
- Services: business logic
- Repositories: DB access only
- Agents orchestrate services via contracts — no direct DB access
- **Brain layer** observes outcomes from all agents; does not execute user tasks
