"""Database engine and session management."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from financing_intelligence.config import get_settings
from financing_intelligence.db.base import Base

_engine: Engine | None = None
_session_factory: sessionmaker[Session] | None = None


def _ensure_sqlite_directory(url: str) -> None:
    prefix = "sqlite:///"
    if url.startswith(prefix):
        db_path = url[len(prefix) :]
        # Strip query-ish suffixes used by SQLAlchemy for in-memory / paths.
        db_path = db_path.split("?")[0]
        if db_path and db_path != ":memory:":
            parent = Path(db_path).parent
            parent.mkdir(parents=True, exist_ok=True)


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        settings = get_settings()
        url = settings.database_url
        _ensure_sqlite_directory(url)
        connect_args: dict[str, object] = {}
        if url.startswith("sqlite"):
            connect_args = {"check_same_thread": False}
        _engine = create_engine(url, connect_args=connect_args, future=True)
    return _engine


def get_session_factory() -> sessionmaker[Session]:
    global _session_factory
    if _session_factory is None:
        _session_factory = sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)
    return _session_factory


def new_session() -> Session:
    return get_session_factory()()


def init_db() -> None:
    """Create all tables for local development and tests.

    Production uses Alembic migrations (see /migrations)."""
    # Import models so they register with the metadata.
    import financing_intelligence.db.models  # noqa: F401

    Base.metadata.create_all(bind=get_engine())


def drop_db() -> None:
    """Drop all tables (tests only)."""
    import financing_intelligence.db.models  # noqa: F401

    Base.metadata.drop_all(bind=get_engine())
