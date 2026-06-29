# Database migrations

Versioned, idempotent migrations live in `runner.py`.

## Strategy

1. **MongoDB** — index creation and collection setup via `ensure_indexes()`; no destructive transforms in v001.
2. **Qdrant** — collection creation via `setup_qdrant_collections()`; safe to re-run (skips existing).
3. **Tracking** — `_migrations` collection records applied migration names.

## Usage

```bash
python -m infrastructure.db.scripts.setup_db migrate
python -m infrastructure.db.scripts.setup_db seed
python -m infrastructure.db.scripts.setup_db all
```

## Adding a migration

1. Add async function in `migrations/runner.py`.
2. Register in `MIGRATIONS` dict with a new version key (e.g. `v002_add_field`).
3. Migration must be idempotent or guard with a feature flag document.

## Rollback

Migrations are forward-only. Roll back by restoring from backup or writing a compensating `v0xx_revert_*` migration.
