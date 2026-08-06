"""CSV importer for evidence-bearing project rows."""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from france_compute_watch.models import (
    Claim,
    Project,
    ProjectAlias,
    ProjectStatus,
    ScopeType,
    SourceDocument,
)
from france_compute_watch.normalization import (
    candidate_deduplication_key,
    normalize_url,
    potential_duplicate_score,
)
from france_compute_watch.repositories import (
    claim_exists,
    find_project_by_candidate_key,
    find_source,
    source_identity_hash,
)
from france_compute_watch.resolution import resolve_claims
from france_compute_watch.schemas import ProjectImportRow

REQUIRED_HEADERS = {"canonical_name", "source_publisher", "source_title"}


@dataclass(frozen=True)
class RowError:
    """A human-readable validation error tied to a CSV row."""

    row_number: int
    message: str


@dataclass(frozen=True)
class PotentialDuplicate:
    """A non-destructive possible project match."""

    imported_name: str
    existing_id: str
    existing_name: str
    score: float
    explanation: str


@dataclass(frozen=True)
class ProjectStatusUpdate:
    """An audited change to a project's materialized current status."""

    project_id: str
    project_name: str
    previous_status: str
    resolved_status: str


@dataclass(frozen=True)
class ProjectFieldUpdate:
    """An audited change to a project's materialized navigational field."""

    project_id: str
    project_name: str
    field_name: str
    previous_value: str | float | None
    resolved_value: str | float


@dataclass
class ImportSummary:
    """Counters and review items produced by an import."""

    rows_read: int = 0
    projects_created: int = 0
    projects_found: int = 0
    sources_created: int = 0
    aliases_created: int = 0
    claims_created: int = 0
    duplicates_ignored: int = 0
    invalid_rows: int = 0
    errors: list[RowError] = field(default_factory=list)
    potential_duplicates: list[PotentialDuplicate] = field(default_factory=list)
    status_updates: list[ProjectStatusUpdate] = field(default_factory=list)
    field_updates: list[ProjectFieldUpdate] = field(default_factory=list)
    dry_run: bool = False


class CsvImportError(ValueError):
    """Raised when the CSV structure or strict validation prevents import."""

    def __init__(self, message: str, summary: ImportSummary | None = None) -> None:
        super().__init__(message)
        self.summary = summary


def _validation_message(error: ValidationError) -> str:
    return "; ".join(
        f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}" for item in error.errors()
    )


def _read_rows(path: Path) -> tuple[list[tuple[int, ProjectImportRow]], ImportSummary]:
    summary = ImportSummary()
    valid_rows: list[tuple[int, ProjectImportRow]] = []
    try:
        handle = path.open(encoding="utf-8-sig", newline="")
    except OSError as error:
        raise CsvImportError(f"Could not read CSV file: {error}") from error
    with handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise CsvImportError("CSV file must contain a header row")
        missing_headers = REQUIRED_HEADERS.difference(reader.fieldnames)
        if missing_headers:
            missing = ", ".join(sorted(missing_headers))
            raise CsvImportError(f"CSV file is missing required headers: {missing}")
        for row_number, raw_row in enumerate(reader, start=2):
            summary.rows_read += 1
            try:
                valid_rows.append((row_number, ProjectImportRow.model_validate(raw_row)))
            except ValidationError as error:
                summary.invalid_rows += 1
                summary.errors.append(RowError(row_number, _validation_message(error)))
    return valid_rows, summary


def _create_project(row: ProjectImportRow) -> Project:
    now = datetime.now(UTC)
    return Project(
        canonical_name=row.canonical_name,
        operator_name=row.operator_name,
        owner_name=row.owner_name,
        developer_name=row.developer_name,
        country=row.country,
        region=row.region,
        department=row.department,
        municipality=row.municipality,
        address=row.address,
        latitude=row.latitude,
        longitude=row.longitude,
        scope_type=row.scope_type,
        current_status=row.status,
        status_confidence=row.claim_confidence,
        first_seen_at=now,
        last_verified_at=now,
        notes=row.notes,
    )


def _find_potential_duplicates(
    row: ProjectImportRow, projects: list[Project], *, exclude_id: str | None = None
) -> list[PotentialDuplicate]:
    results: list[PotentialDuplicate] = []
    for project in projects:
        if project.id == exclude_id:
            continue
        candidate = potential_duplicate_score(
            left_name=row.canonical_name,
            left_operator=row.operator_name,
            left_municipality=row.municipality,
            right_name=project.canonical_name,
            right_operator=project.operator_name,
            right_municipality=project.municipality,
        )
        if candidate.score >= 0.78:
            results.append(
                PotentialDuplicate(
                    imported_name=row.canonical_name,
                    existing_id=project.id,
                    existing_name=project.canonical_name,
                    score=candidate.score,
                    explanation=candidate.explanation,
                )
            )
    return results


def _find_project_by_evidence_key(row: ProjectImportRow, projects: list[Project]) -> Project | None:
    """Match an exact historical identity after a resolved navigation field changed."""
    target_keys = {
        candidate_deduplication_key(row.operator_name, municipality, row.canonical_name)
        for municipality in {row.municipality, row.claimed_municipality}
        if municipality is not None
    }
    if not target_keys:
        target_keys.add(candidate_deduplication_key(row.operator_name, None, row.canonical_name))
    matches: list[Project] = []
    for project in projects:
        historical_by_source: dict[str, dict[str, set[str]]] = {}
        for claim in project.claims:
            if claim.field_name not in {"operator_name", "municipality"} or not claim.value_text:
                continue
            values = historical_by_source.setdefault(
                claim.source_document_id,
                {"operator_name": set(), "municipality": set()},
            )
            values[claim.field_name].add(claim.value_text)
        identities = {(project.operator_name, project.municipality)}
        for values in historical_by_source.values():
            operators = values["operator_name"]
            municipalities = values["municipality"]
            if len(operators) <= 1 and len(municipalities) <= 1:
                identities.add(
                    (
                        next(iter(operators), None),
                        next(iter(municipalities), None),
                    )
                )
        if any(
            candidate_deduplication_key(operator, municipality, project.canonical_name)
            in target_keys
            for operator, municipality in identities
        ):
            matches.append(project)
    if len(matches) == 1:
        return matches[0]
    return None


def _get_or_create_source(session: Session, row: ProjectImportRow) -> tuple[SourceDocument, bool]:
    normalized_url = normalize_url(row.source_url)
    content_hash = source_identity_hash(
        publisher=row.source_publisher,
        title=row.source_title,
        url=normalized_url,
        published_at=row.source_published_at,
    )
    source = find_source(session, normalized_url=normalized_url, content_hash=content_hash)
    if source:
        return source, False
    source = SourceDocument(
        publisher=row.source_publisher,
        title=row.source_title,
        url=normalized_url,
        source_type=row.source_type,
        published_at=row.source_published_at,
        retrieved_at=datetime.now(UTC),
        language="fr",
        is_primary=row.is_primary,
        authority_score=row.authority_score,
        content_hash=content_hash,
    )
    session.add(source)
    session.flush()
    return source, True


def _claim_specs(
    row: ProjectImportRow,
) -> list[tuple[str, str | None, float | None, object, str | None]]:
    specs: list[tuple[str, str | None, float | None, object, str | None]] = []
    text_values = {
        "canonical_name": row.canonical_name,
        "country": row.country,
        "region": row.region,
        "department": row.department,
        "address": row.address,
        "operator_name": row.operator_name,
        "owner_name": row.owner_name,
        "developer_name": row.developer_name,
        "municipality": row.claimed_municipality or row.municipality,
    }
    for field_name, value in text_values.items():
        if value:
            specs.append((field_name, value, None, None, None))
    if row.status.value != "unknown":
        specs.append(("status", row.status.value, None, None, None))
    if row.scope_type.value != "unknown":
        specs.append(("scope_type", row.scope_type.value, None, None, None))
    numeric_values = {
        "announced_it_mw": (row.announced_it_mw, "MW"),
        "announced_total_mw": (row.announced_total_mw, "MW"),
        "estimated_it_mw": (row.estimated_it_mw, "MW"),
        "investment_eur": (row.investment_eur, "EUR"),
        "latitude": (row.latitude, "decimal_degrees"),
        "longitude": (row.longitude, "decimal_degrees"),
    }
    for field_name, (value, unit) in numeric_values.items():
        if value is not None:
            specs.append((field_name, None, value, None, unit))
    date_values = {
        "announcement_date": row.announcement_date,
        "construction_start_date": row.construction_start_date,
        "expected_ready_date": row.expected_ready_date,
    }
    for field_name, value in date_values.items():
        if value is not None:
            specs.append((field_name, None, None, value, None))
    return specs


def _create_claims(
    session: Session, project: Project, source: SourceDocument, row: ProjectImportRow
) -> tuple[int, int]:
    created = 0
    duplicates = 0
    for field_name, value_text, value_number, value_date, unit in _claim_specs(row):
        if claim_exists(
            session,
            project_id=project.id,
            source_document_id=source.id,
            field_name=field_name,
            value_text=value_text,
            value_number=value_number,
            value_date=value_date,
            unit=unit,
        ):
            duplicates += 1
            continue
        session.add(
            Claim(
                project_id=project.id,
                source_document_id=source.id,
                field_name=field_name,
                value_text=value_text,
                value_number=value_number,
                value_date=value_date,
                unit=unit,
                quoted_evidence=row.quoted_evidence,
                confidence=row.claim_confidence,
                valid_from=row.source_published_at if field_name == "status" else None,
                analyst_notes=row.notes,
            )
        )
        created += 1
    session.flush()
    return created, duplicates


def _create_aliases(
    session: Session,
    project: Project,
    source: SourceDocument,
    row: ProjectImportRow,
) -> int:
    if not row.project_aliases:
        return 0
    created = 0
    for raw_alias in row.project_aliases.split(";"):
        alias = raw_alias.strip()
        if not alias:
            continue
        existing = session.scalar(
            select(ProjectAlias).where(
                ProjectAlias.project_id == project.id,
                ProjectAlias.alias == alias,
            )
        )
        if existing:
            continue
        session.add(
            ProjectAlias(
                project_id=project.id,
                source_document_id=source.id,
                alias=alias,
                alias_type=row.alias_type or "press_name",
            )
        )
        created += 1
    session.flush()
    return created


def _refresh_materialized_statuses(projects: list[Project]) -> list[ProjectStatusUpdate]:
    updates: list[ProjectStatusUpdate] = []
    for project in projects:
        resolved = resolve_claims(project.claims, "status")
        if resolved.best is None:
            continue
        resolved_status = ProjectStatus(str(resolved.best.value))
        if resolved_status == project.current_status:
            continue
        updates.append(
            ProjectStatusUpdate(
                project_id=project.id,
                project_name=project.canonical_name,
                previous_status=project.current_status.value,
                resolved_status=resolved_status.value,
            )
        )
        project.current_status = resolved_status
    return updates


MATERIALIZED_FIELD_TYPES: dict[str, type[str] | type[float] | type[ScopeType]] = {
    "operator_name": str,
    "owner_name": str,
    "developer_name": str,
    "country": str,
    "region": str,
    "department": str,
    "municipality": str,
    "address": str,
    "latitude": float,
    "longitude": float,
    "scope_type": ScopeType,
}


def _audit_value(value: object) -> str | float | None:
    if isinstance(value, ScopeType):
        return value.value
    if isinstance(value, (str, float)) or value is None:
        return value
    raise TypeError(f"Unsupported materialized project value: {value!r}")


def _refresh_materialized_fields(projects: list[Project]) -> list[ProjectFieldUpdate]:
    updates: list[ProjectFieldUpdate] = []
    for project in projects:
        for field_name, field_type in MATERIALIZED_FIELD_TYPES.items():
            resolved = resolve_claims(project.claims, field_name)
            if resolved.best is None:
                continue
            resolved_value = field_type(resolved.best.value)
            previous_value = getattr(project, field_name)
            if resolved_value == previous_value:
                continue
            updates.append(
                ProjectFieldUpdate(
                    project_id=project.id,
                    project_name=project.canonical_name,
                    field_name=field_name,
                    previous_value=_audit_value(previous_value),
                    resolved_value=_audit_value(resolved_value),
                )
            )
            setattr(project, field_name, resolved_value)
    return updates


def import_projects_csv(
    session: Session, path: Path, *, dry_run: bool = False, strict: bool = False
) -> ImportSummary:
    """Import valid project evidence rows and preserve existing claims."""
    valid_rows, summary = _read_rows(path)
    summary.dry_run = dry_run
    if strict and summary.invalid_rows:
        raise CsvImportError("Strict import stopped because one or more rows are invalid", summary)

    known_projects = list(session.scalars(select(Project)).all())
    affected_projects: dict[str, Project] = {}
    for _row_number, row in valid_rows:
        project = find_project_by_candidate_key(
            session,
            canonical_name=row.canonical_name,
            operator_name=row.operator_name,
            municipality=row.municipality,
        )
        if project is None:
            project = _find_project_by_evidence_key(row, known_projects)
        if project:
            summary.projects_found += 1
        else:
            summary.potential_duplicates.extend(_find_potential_duplicates(row, known_projects))
            project = _create_project(row)
            session.add(project)
            session.flush()
            known_projects.append(project)
            summary.projects_created += 1
        affected_projects[project.id] = project

        source, source_created = _get_or_create_source(session, row)
        summary.sources_created += int(source_created)
        summary.aliases_created += _create_aliases(session, project, source, row)
        claims_created, duplicates = _create_claims(session, project, source, row)
        summary.claims_created += claims_created
        summary.duplicates_ignored += duplicates
        if claims_created:
            project.last_verified_at = datetime.now(UTC)
            session.expire(project, ["claims"])

    session.flush()
    affected = list(affected_projects.values())
    for project in affected:
        session.expire(project, ["claims"])
    summary.status_updates.extend(_refresh_materialized_statuses(affected))
    summary.field_updates.extend(_refresh_materialized_fields(affected))

    if dry_run:
        session.rollback()
    return summary
