"""CLI for database setup: migrations, indexes, Qdrant collections, seed."""

import asyncio
import sys

from infrastructure.db.connection.mongodb import connect_mongodb, disconnect_mongodb
from infrastructure.db.migrations.runner import list_applied_migrations, run_migrations
from infrastructure.db.seed import seed_database


async def migrate() -> None:
    applied = await run_migrations()
    if applied:
        print(f"Applied migrations: {', '.join(applied)}")
    else:
        print("No pending migrations.")
    all_applied = await list_applied_migrations()
    print(f"All applied: {', '.join(all_applied) or 'none'}")


async def seed(force: bool = False) -> None:
    result = await seed_database(force=force)
    print(result)


async def all_setup(force_seed: bool = False) -> None:
    await migrate()
    await seed(force=force_seed)


def main() -> None:
    command = sys.argv[1] if len(sys.argv) > 1 else "migrate"
    force = "--force" in sys.argv

    async def run() -> None:
        await connect_mongodb()
        try:
            if command == "migrate":
                await migrate()
            elif command == "seed":
                await seed(force=force)
            elif command == "all":
                await all_setup(force_seed=force)
            else:
                print(f"Unknown command: {command}")
                print("Usage: python -m infrastructure.db.scripts.setup_db [migrate|seed|all] [--force]")
                sys.exit(1)
        finally:
            await disconnect_mongodb()

    asyncio.run(run())


if __name__ == "__main__":
    main()
