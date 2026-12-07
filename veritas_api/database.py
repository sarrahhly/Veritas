"""
veritas_api.database
====================
SQLAlchemy engine factory with PostgreSQL (production) and SQLite (dev/test)
support, session factory, and FastAPI ``get_db`` dependency.

Configuration
-------------
Set ``DATABASE_URL`` as an environment variable:
  - Production:  ``postgresql+psycopg2://user:pass@host/veritas``
  - Development:  falls back to ``sqlite:///./veritas.db``
"""

from __future__ import annotations

import os
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL: str = os.environ.get(
    "DATABASE_URL",
    "sqlite:///./veritas.db",
)

# ---------------------------------------------------------------------------
# Engine & Session
# ---------------------------------------------------------------------------

_connect_args: dict = {}
if DATABASE_URL.startswith("sqlite"):
    _connect_args["check_same_thread"] = False

engine = create_engine(
    DATABASE_URL,
    connect_args=_connect_args,
    pool_pre_ping=True,
)

# Enable WAL mode and foreign keys for SQLite
if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_conn, _connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


# ---------------------------------------------------------------------------
# Declarative Base
# ---------------------------------------------------------------------------

class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


# ---------------------------------------------------------------------------
# FastAPI Dependency
# ---------------------------------------------------------------------------

def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session and ensure it is closed after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_all_tables() -> None:
    """Create all tables that do not yet exist (safe to call repeatedly)."""
    Base.metadata.create_all(bind=engine)
