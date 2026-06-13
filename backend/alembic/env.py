"""
Alembic environment — async-compatible setup for SQLAlchemy 2.0 + asyncpg.

Run migrations with the DIRECT connection (port 5432), not PgBouncer (port 6543).
PgBouncer transaction mode does not support DDL advisory locks required by Alembic.
"""

import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

# Import all ORM models so Alembic autogenerate detects the full schema
from app.models.db import Base  # noqa: F401
import app.models.models  # noqa: F401 — side-effect: registers all Table objects

from app.core.config import settings

# ---------------------------------------------------------------------------
# Alembic config object — access to alembic.ini values
# ---------------------------------------------------------------------------

config = context.config

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Override sqlalchemy.url with the value from settings so .ini never has credentials
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# target_metadata enables autogenerate support
target_metadata = Base.metadata


# ---------------------------------------------------------------------------
# Run migrations offline (no live DB connection needed)
# ---------------------------------------------------------------------------


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


# ---------------------------------------------------------------------------
# Run migrations online (async engine, real DB connection)
# ---------------------------------------------------------------------------


def do_run_migrations(connection):
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        # render_as_batch required for SQLite — it doesn't support ALTER TABLE
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async with engine.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await engine.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
