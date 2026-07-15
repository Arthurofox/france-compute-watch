"""Application configuration."""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_DB_PATH = Path("data/processed/france_compute_watch.db")


def get_database_path() -> Path:
    """Return the configured SQLite database path."""
    return Path(os.environ.get("FCW_DB_PATH", DEFAULT_DB_PATH)).expanduser()


def get_database_url(path: Path | None = None) -> str:
    """Build a SQLAlchemy SQLite URL for a path."""
    database_path = (path or get_database_path()).resolve()
    return f"sqlite:///{database_path}"
