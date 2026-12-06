"""App-owned storage configuration and explicit session schema migration."""

import asyncio
from os import environ
from pathlib import Path

from app_kit.secrets import read_secret
from app_kit.sqlite import SQLiteSessionStore, migrate as migrate_sqlite


def required(name: str) -> str:
    value = environ.get(name, "")
    if not value or value != value.strip():
        raise ValueError(f"{name} fehlt oder ist ungültig")
    return value


def postgres_engine():
    try:
        from sqlalchemy.engine import make_url
        from sqlalchemy.ext.asyncio import create_async_engine
    except ImportError:
        raise ValueError("PostgreSQL benötigt uv sync --locked --extra postgres") from None

    try:
        url = make_url(read_secret(Path(required("SESSION_DATABASE_URL_FILE"))))
        if url.drivername != "postgresql+psycopg":
            raise ValueError
        return create_async_engine(url, hide_parameters=True, pool_pre_ping=True)
    except Exception:
        # Driver URI diagnostics can include credentials. Never expose them.
        raise ValueError("PostgreSQL-Konfiguration ungültig") from None


def store_config():
    backend = required("SESSION_STORE")
    if backend == "sqlite":
        return backend, Path(required("SESSION_SQLITE_PATH"))
    if backend == "postgres":
        return backend, postgres_engine()
    raise ValueError("SESSION_STORE muss sqlite oder postgres sein")


def open_store():
    backend, target = store_config()
    if backend == "sqlite":
        return SQLiteSessionStore(target), None
    from app_kit.postgres import PostgresSessionStore

    return PostgresSessionStore(target), target


async def migrate():
    backend, target = store_config()
    if backend == "sqlite":
        migrate_sqlite(target)
        return
    from app_kit.postgres import migrate as migrate_postgres

    try:
        await migrate_postgres(target)
    finally:
        await target.dispose()


if __name__ == "__main__":
    asyncio.run(migrate())
