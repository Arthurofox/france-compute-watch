"""Reproducible CSV import for source-backed canonical project relationships."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from france_compute_watch.models import (
    CapacityRollupPolicy,
    Project,
    ProjectRelationshipType,
    SourceDocument,
)
from france_compute_watch.normalization import normalize_url
from france_compute_watch.repositories import ProjectRelationshipError, add_project_relationship

REQUIRED_HEADERS = {
    "parent_project_name",
    "child_project_name",
    "relationship_type",
    "capacity_rollup_policy",
    "source_content_hash",
}


class RelationshipImportError(ValueError):
    """Raised when a relationship manifest cannot be applied safely."""

    def __init__(self, message: str, summary: RelationshipImportSummary | None = None) -> None:
        super().__init__(message)
        self.summary = summary


@dataclass(frozen=True)
class RelationshipImportRow:
    """One validated relationship assertion resolved through stable identities."""

    row_number: int
    parent_project_name: str
    child_project_name: str
    relationship_type: ProjectRelationshipType
    capacity_rollup_policy: CapacityRollupPolicy
    source_url: str | None
    source_content_hash: str
    quoted_evidence: str | None
    confidence: float
    valid_from: date | None
    valid_until: date | None
    analyst_notes: str | None


@dataclass
class RelationshipImportSummary:
    """Auditable counts from one relationship CSV import."""

    rows_read: int = 0
    relationships_created: int = 0
    duplicates_ignored: int = 0
    invalid_rows: int = 0
    errors: list[str] = field(default_factory=list)
    dry_run: bool = False


def _optional(value: str | None) -> str | None:
    stripped = (value or "").strip()
    if stripped.startswith("'") and stripped.lstrip("'").startswith(("=", "+", "-", "@")):
        stripped = stripped[1:]
    return stripped or None


def _parse_date(value: str | None, field_name: str) -> date | None:
    normalized = _optional(value)
    if normalized is None:
        return None
    try:
        return date.fromisoformat(normalized)
    except ValueError as error:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format") from error


def _parse_row(row_number: int, raw: dict[str, str | None]) -> RelationshipImportRow:
    parent_name = _optional(raw.get("parent_project_name"))
    child_name = _optional(raw.get("child_project_name"))
    source_url = normalize_url(_optional(raw.get("source_url")))
    source_content_hash = _optional(raw.get("source_content_hash"))
    if not parent_name or not child_name or not source_content_hash:
        raise ValueError("parent, child, and source content hash are required")
    if len(source_content_hash) != 64 or any(
        character not in "0123456789abcdefABCDEF" for character in source_content_hash
    ):
        raise ValueError("source_content_hash must be a 64-character hexadecimal digest")
    try:
        relationship_type = ProjectRelationshipType(raw.get("relationship_type", ""))
        policy = CapacityRollupPolicy(raw.get("capacity_rollup_policy", ""))
        confidence = float(_optional(raw.get("confidence")) or "0.5")
    except (TypeError, ValueError) as error:
        raise ValueError(f"invalid relationship enum or confidence: {error}") from error
    if not 0 <= confidence <= 1:
        raise ValueError("confidence must be between 0 and 1")
    valid_from = _parse_date(raw.get("valid_from"), "valid_from")
    valid_until = _parse_date(raw.get("valid_until"), "valid_until")
    if valid_from is not None and valid_until is not None and valid_until < valid_from:
        raise ValueError("valid_until cannot precede valid_from")
    return RelationshipImportRow(
        row_number=row_number,
        parent_project_name=parent_name,
        child_project_name=child_name,
        relationship_type=relationship_type,
        capacity_rollup_policy=policy,
        source_url=source_url,
        source_content_hash=source_content_hash.casefold(),
        quoted_evidence=_optional(raw.get("quoted_evidence")),
        confidence=confidence,
        valid_from=valid_from,
        valid_until=valid_until,
        analyst_notes=_optional(raw.get("analyst_notes")),
    )


def _read_rows(path: Path) -> tuple[list[RelationshipImportRow], RelationshipImportSummary]:
    summary = RelationshipImportSummary()
    valid_rows: list[RelationshipImportRow] = []
    try:
        handle = path.open(encoding="utf-8-sig", newline="")
    except OSError as error:
        raise RelationshipImportError(f"Could not read relationship CSV: {error}") from error
    with handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise RelationshipImportError("Relationship CSV must contain a header row")
        if len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise RelationshipImportError("Relationship CSV contains duplicate header names")
        missing = REQUIRED_HEADERS.difference(reader.fieldnames)
        if missing:
            raise RelationshipImportError(
                "Relationship CSV is missing required headers: " + ", ".join(sorted(missing))
            )
        for row_number, raw in enumerate(reader, start=2):
            summary.rows_read += 1
            if None in raw:
                summary.invalid_rows += 1
                summary.errors.append(f"Row {row_number}: too many CSV columns")
                continue
            try:
                valid_rows.append(_parse_row(row_number, raw))
            except ValueError as error:
                summary.invalid_rows += 1
                summary.errors.append(f"Row {row_number}: {error}")
    return valid_rows, summary


def _unique_project(session: Session, name: str) -> Project:
    matches = session.scalars(select(Project).where(Project.canonical_name == name)).all()
    if len(matches) != 1:
        raise RelationshipImportError(
            f"Project name must resolve exactly once: {name!r} ({len(matches)} matches)"
        )
    return matches[0]


def _unique_source(session: Session, url: str | None, content_hash: str) -> SourceDocument:
    query = select(SourceDocument).where(SourceDocument.content_hash == content_hash)
    if url is not None:
        query = query.where(SourceDocument.url == url)
    matches = session.scalars(query).all()
    if len(matches) != 1:
        raise RelationshipImportError(
            "Source identity must resolve exactly once: "
            f"url={url!r}, hash={content_hash!r} ({len(matches)} matches)"
        )
    return matches[0]


def import_relationships_csv(
    session: Session, path: Path, *, dry_run: bool = False, strict: bool = False
) -> RelationshipImportSummary:
    """Import stable-name/source relationship assertions without inferring any links."""
    rows, summary = _read_rows(path)
    summary.dry_run = dry_run
    if strict and summary.invalid_rows:
        raise RelationshipImportError("Strict relationship import rejected invalid rows", summary)
    for row in rows:
        try:
            relationship, created = add_project_relationship(
                session,
                parent=_unique_project(session, row.parent_project_name),
                child=_unique_project(session, row.child_project_name),
                relationship_type=row.relationship_type,
                capacity_rollup_policy=row.capacity_rollup_policy,
                source_document=_unique_source(session, row.source_url, row.source_content_hash),
                quoted_evidence=row.quoted_evidence,
                confidence=row.confidence,
                valid_from=row.valid_from,
                valid_until=row.valid_until,
                analyst_notes=row.analyst_notes,
            )
        except (RelationshipImportError, ProjectRelationshipError) as error:
            summary.invalid_rows += 1
            summary.errors.append(f"Row {row.row_number}: {error}")
            if strict:
                raise RelationshipImportError(
                    "Strict relationship import could not resolve a row", summary
                ) from error
            continue
        summary.relationships_created += int(created)
        summary.duplicates_ignored += int(not created)
        del relationship
    if dry_run:
        session.rollback()
    return summary
