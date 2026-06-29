"""Database migration runner — versioned, idempotent schema setup."""

from datetime import datetime
from typing import Callable, Awaitable

from infrastructure.db.connection.mongodb import connect_mongodb, get_database
from infrastructure.db.indexes import ensure_indexes
from infrastructure.db.qdrant_collections import setup_qdrant_collections

MIGRATIONS_COLLECTION = "_migrations"


MigrationFn = Callable[[], Awaitable[None]]


async def _migration_v001_initial() -> None:
    await ensure_indexes()
    setup_qdrant_collections()


MIGRATIONS: dict[str, MigrationFn] = {
    "v001_initial": _migration_v001_initial,
}


async def run_migrations() -> list[str]:
    """Apply pending migrations. Returns names of migrations applied this run."""
    await connect_mongodb()
    db = get_database()
    applied_now: list[str] = []

    for name, migration in MIGRATIONS.items():
        existing = await db[MIGRATIONS_COLLECTION].find_one({"name": name})
        if existing:
            continue

        await migration()
        await db[MIGRATIONS_COLLECTION].insert_one(
            {"name": name, "applied_at": datetime.utcnow()}
        )
        applied_now.append(name)

    return applied_now


async def list_applied_migrations() -> list[str]:
    await connect_mongodb()
    db = get_database()
    cursor = db[MIGRATIONS_COLLECTION].find({}).sort("applied_at", 1)
    return [doc["name"] async for doc in cursor]
