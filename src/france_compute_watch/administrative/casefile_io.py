"""Bounded regular-file reads for casefile provenance inputs."""

from __future__ import annotations

import stat
from pathlib import Path


class UnsafeCasefileInput(ValueError):
    """Raised when an input is not a bounded regular file."""


def read_regular_bytes(path: Path, label: str, maximum_bytes: int) -> tuple[Path, bytes]:
    """Read a non-symlink regular file after enforcing a byte limit."""
    if path.is_symlink():
        raise UnsafeCasefileInput(f"{label} must not be a symbolic link: {path}")
    try:
        resolved = path.resolve(strict=True)
        metadata = resolved.stat()
    except OSError as error:
        raise UnsafeCasefileInput(f"Could not inspect {label} {path}: {error}") from error
    if not stat.S_ISREG(metadata.st_mode):
        raise UnsafeCasefileInput(f"{label} is not a regular file: {path}")
    if metadata.st_size > maximum_bytes:
        raise UnsafeCasefileInput(f"{label} exceeds the {maximum_bytes} byte limit")
    try:
        return resolved, resolved.read_bytes()
    except OSError as error:
        raise UnsafeCasefileInput(f"Could not read {label} {path}: {error}") from error
