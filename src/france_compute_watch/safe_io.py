"""Small filesystem primitives for immutable evidence artifacts."""

from __future__ import annotations

import os
import stat
from pathlib import Path


class UnsafeFileError(ValueError):
    """Raised when an evidence path is not a safe regular file path."""


def read_regular_file(path: Path, *, max_bytes: int, label: str) -> bytes:
    """Read one bounded regular file descriptor without following a final symlink."""
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        raise UnsafeFileError(f"Could not open {label} {path}: {error}") from error
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise UnsafeFileError(f"{label.capitalize()} is not a regular file: {path}")
        if metadata.st_size > max_bytes:
            raise UnsafeFileError(f"{label.capitalize()} exceeds the {max_bytes} byte limit")
        chunks: list[bytes] = []
        total = 0
        while True:
            chunk = os.read(descriptor, min(64 * 1024, max_bytes + 1 - total))
            if not chunk:
                return b"".join(chunks)
            chunks.append(chunk)
            total += len(chunk)
            if total > max_bytes:
                raise UnsafeFileError(f"{label.capitalize()} exceeds the {max_bytes} byte limit")
    finally:
        os.close(descriptor)


def _reject_symlink_ancestors(path: Path) -> None:
    absolute = path.absolute()
    current = Path(absolute.anchor)
    for part in absolute.parts[1:-1]:
        current /= part
        if current.exists() and current.is_symlink():
            raise UnsafeFileError(f"Evidence output has a symbolic-link ancestor: {current}")


def write_new_regular_file(path: Path, content: bytes, *, label: str) -> None:
    """Create one immutable artifact exclusively and refuse symlinked ancestors."""
    _reject_symlink_ancestors(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise UnsafeFileError(f"Could not create directory for {label} {path}: {error}") from error
    _reject_symlink_ancestors(path)
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    try:
        descriptor = os.open(path, flags, 0o600)
    except OSError as error:
        raise UnsafeFileError(f"Could not create {label} {path}: {error}") from error
    try:
        view = memoryview(content)
        written = 0
        while written < len(view):
            written += os.write(descriptor, view[written:])
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
