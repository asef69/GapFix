"""Database engine and sessions (SQLAlchemy 2).

The engine is created lazily so tests can point it at a temporary database
with `init_engine(url)` before anything touches the database.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.now(UTC)


_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def init_engine(url: str | None = None) -> Engine:
    """Create (or re-create) the engine. Tests call this with a SQLite URL."""
    global _engine, _session_factory
    if _engine is not None:
        _engine.dispose()
    url = url or get_settings().database_url
    if url.startswith("sqlite"):
        # Background processing runs in worker threads; wait up to 30 s for a write lock.
        _engine = create_engine(
            url,
            connect_args={"check_same_thread": False, "timeout": 30},
            hide_parameters=True,  # keep student material (chunk text etc.) out of error logs
        )
        event.listen(_engine, "connect", _sqlite_pragmas)
    else:
        _engine = create_engine(url, pool_pre_ping=True, hide_parameters=True)
    _session_factory = sessionmaker(bind=_engine, expire_on_commit=False)
    return _engine


def _sqlite_pragmas(dbapi_connection, _record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")  # SQLite ignores FOREIGN KEY / ON DELETE CASCADE otherwise
    cursor.execute("PRAGMA journal_mode=WAL")  # readers don't block the background writer
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.close()


def get_engine() -> Engine:
    return _engine if _engine is not None else init_engine()


def new_session() -> Session:
    if _session_factory is None:
        init_engine()
    assert _session_factory is not None
    return _session_factory()


def get_db() -> Iterator[Session]:
    """FastAPI dependency: one session per request."""
    session = new_session()
    try:
        yield session
    finally:
        session.close()


@contextmanager
def session_scope() -> Iterator[Session]:
    """Session for background work outside a request."""
    session = new_session()
    try:
        yield session
    finally:
        session.close()
