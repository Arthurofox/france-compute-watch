"""Shared offline test fixtures."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy.orm import Session, sessionmaker

from france_compute_watch.database import create_database_engine, initialize_database


@pytest.fixture
def db_session(tmp_path: Path) -> Iterator[Session]:
    """Provide an isolated temporary SQLite database session."""
    engine = create_database_engine(tmp_path / "test.db")
    initialize_database(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
        engine.dispose()


@pytest.fixture
def fictional_csv_path() -> Path:
    """Return the repository's explicitly fictional CSV fixture."""
    return Path(__file__).parent / "fixtures" / "projects.csv"
