# Core — Memory

> **Brain layer spec:** [docs/BRAIN_LAYER.md](../../docs/BRAIN_LAYER.md)  
> **Storage optimization:** [docs/MEMORY_OPTIMIZATION.md](../../docs/MEMORY_OPTIMIZATION.md)

## Purpose

Memory store abstraction and agent integration hooks.

## Components

| Module | Role |
|--------|------|
| `store.py` | `MemoryStore` abstraction + in-memory scaffold |
| `integration.py` | Pre/post execution hooks for all `BaseAgent` subclasses |
| `core/schemas/memory_types.py` | Structured memory types for brain layer |

## Brain layer vs generation memory

| Layer | Location | Stores |
|-------|----------|--------|
| **Brain layer** | `agents/self-improvement-agent/` | User profile, skills, behavior, workflow outcomes, failures |
| **Generation memory** | `MemoryIntegration` + MongoDB/Qdrant | Resume versions, ATS scores, cover letters, job context |

## Inputs

- Recall queries (top-k only — never full history)

## Outputs

- Memory entries
- Domain events (`MEMORY_UPDATED`)

## Dependencies

- Used globally by services and agents
- No cross-service imports

## Layer rules

- Never load full memory into RAM
- Top-K lazy loading (`MEMORY_TOP_K`)
- Compress and archive old reflections
