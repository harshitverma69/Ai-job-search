# Memory Optimization Architecture

## Design Principle

**No historical data in RAM.** All blobs persist to disk; structured metadata in MongoDB Atlas; embeddings in local Qdrant.

## Storage Layers

| Layer | Purpose | Location |
|-------|---------|----------|
| **MongoDB Atlas** | Structured metadata, summaries, indexes | Cloud (free tier) or local Docker |
| **Local Qdrant** | Embeddings only (semantic search) | `localhost:6333` |
| **Disk Archive** | Full resume versions, reflections, large blobs | `storage/archives/` |

## Lazy Loading & Top-K

During generation, only **top-k** relevant memories load into active context (default: `MEMORY_TOP_K=5`).

```
Query → Qdrant semantic search + MongoDB structured query
      → Rank by relevance score
      → Load top-k summaries only (not full content)
      → Enforce MAX_ACTIVE_CONTEXT_CHARS (default: 8000)
      → Evict after generation completes
```

## Resume Version Lifecycle

```
Generate v1 → ATS score → Write to disk immediately
            → Metadata to MongoDB
            → Embedding to Qdrant
            → Clear from RAM

Improve v2  → Same flow (only current version in RAM during loop)
...
Final       → Mark is_final in MongoDB
Old versions → Remain on disk; metadata evicted from hot index
```

## Reflection Compression

When reflection count exceeds `REFLECTION_COMPRESS_AFTER_COUNT` (default: 10):

1. Full report archived to `storage/archives/reflections/`
2. MongoDB record compressed to single summary
3. Detailed findings/improvements cleared from index

## Configuration

```env
MONGODB_URI=mongodb+srv://user:pass@cluster.mongodb.net
MONGODB_DATABASE=jobagent_memory
MEMORY_TOP_K=5
MAX_ACTIVE_CONTEXT_CHARS=8000
MEMORY_ARCHIVE_DIR=storage/archives
REFLECTION_COMPRESS_AFTER_COUNT=10
RESUME_ARCHIVE_KEEP_IN_MONGO=2
QDRANT_EMBEDDINGS_COLLECTION=memory_embeddings
ATS_TARGET_SCORE=95
```

## MongoDB Atlas Setup (Free Tier)

1. Create cluster at [mongodb.com/atlas](https://www.mongodb.com/atlas)
2. Create database user and whitelist IP (`0.0.0.0/0` for dev)
3. Copy connection string to `MONGODB_URI`
4. Collections auto-created: `memories`, `resume_versions`, `reflections`, `cover_letters`

## Testing & Coverage

```bash
cd backend
pytest tests/ -v --cov=app --cov-fail-under=100
python scripts/coverage_guard.py  # Auto-generates test stubs if coverage drops
```

Target: **100% line coverage**. CI runs coverage guard on every push.
