"""
SQLAlchemy 2.0 async engine, session factory, declarative base,
and FastAPI dependency for obtaining DB sessions.

PgBouncer notes (production):
  - Use port 6543 in DATABASE_URL, not 5432
  - pool_size=5, max_overflow=2 keeps DB connections well under Supabase free-tier cap (20)
  - connect_args server_settings jit=off is required for PgBouncer transaction mode
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

# ---------------------------------------------------------------------------
# Engine — dialect-aware to support both SQLite (local dev) and PostgreSQL
# ---------------------------------------------------------------------------

_db_url = settings.DATABASE_URL
_is_sqlite = _db_url.startswith("sqlite")

if _is_sqlite:
    # SQLite via aiosqlite: no pool_size/max_overflow, needs check_same_thread=False
    engine = create_async_engine(
        _db_url,
        connect_args={"check_same_thread": False},
        pool_pre_ping=True,
        echo=False,
    )
else:
    # PostgreSQL via asyncpg + Supabase PgBouncer (production)
    engine = create_async_engine(
        _db_url,
        pool_size=5,
        max_overflow=2,
        pool_pre_ping=True,
        # Required for PgBouncer transaction mode (production via Supabase port 6543)
        connect_args={"server_settings": {"jit": "off"}},
        echo=False,
    )

# ---------------------------------------------------------------------------
# Session factory
# ---------------------------------------------------------------------------

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)

# ---------------------------------------------------------------------------
# Declarative base — all ORM models inherit from this
# ---------------------------------------------------------------------------


class Base(DeclarativeBase):
    pass


# ---------------------------------------------------------------------------
# FastAPI dependency — yields a session and ensures it is closed after use
# ---------------------------------------------------------------------------


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that provides a scoped async DB session.

    Usage in a router:
        @router.get("/example")
        async def example(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
