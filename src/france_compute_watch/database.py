"""Database engine and session helpers."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from france_compute_watch.config import get_database_path, get_database_url
from france_compute_watch.models import Base


def create_database_engine(path: Path | None = None) -> Engine:
    """Create a SQLite engine with foreign keys enabled."""
    database_path = path or get_database_path()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(get_database_url(database_path), future=True)

    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection: object, _record: object) -> None:
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


def initialize_database(engine: Engine) -> None:
    """Create all missing database tables without changing existing data."""
    Base.metadata.create_all(engine)


@contextmanager
def session_scope(engine: Engine | None = None) -> Iterator[Session]:
    """Provide a transactional session."""
    active_engine = engine or create_database_engine()
    factory = sessionmaker(bind=active_engine, expire_on_commit=False)
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
