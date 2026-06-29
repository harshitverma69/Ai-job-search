"""MongoDB connection lifecycle."""

from typing import Any

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from infrastructure.db.settings import get_db_settings

_client: AsyncIOMotorClient | None = None
_database: AsyncIOMotorDatabase | None = None


async def connect_mongodb() -> AsyncIOMotorDatabase:
    global _client, _database
    if _database is not None:
        return _database

    settings = get_db_settings()
    _client = AsyncIOMotorClient(settings.mongodb_uri)
    _database = _client[settings.mongodb_database]
    await _client.admin.command("ping")
    return _database


async def disconnect_mongodb() -> None:
    global _client, _database
    if _client is not None:
        _client.close()
    _client = None
    _database = None


def get_mongodb_client() -> AsyncIOMotorClient | None:
    return _client


def get_database() -> AsyncIOMotorDatabase:
    if _database is None:
        raise RuntimeError("MongoDB is not connected. Call connect_mongodb() first.")
    return _database


def get_collection(name: str) -> Any:
    return get_database()[name]
