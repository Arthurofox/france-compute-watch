"""Database queries and evidence-preserving persistence operations."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from datetime import date

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from france_compute_watch.lifecycle import communication_stage
from france_compute_watch.models import Claim, Project, SourceDocument
from france_compute_watch.normalization import (
    candidate_deduplication_key,
    normalize_url,
)
from france_compute_watch.resolution import resolve_claims


class ProjectNotFoundError(LookupError):
    """Raised when no project matches an identifier."""


class AmbiguousProjectIdError(LookupError):
    """Raised when an identifier prefix matches multiple projects."""


def project_query_with_evidence() -> Select[tuple[Project]]:
    """Return a project query eager-loading the evidence graph."""
    return select(Project).options(
        selectinload(Project.aliases),
        selectinload(Project.claims).selectinload(Claim.source_document),
        selectinload(Project.observations),
    )


def get_project_by_id(session: Session, identifier: str) -> Project:
    """Resolve a full UUID or unambiguous UUID prefix."""
    matches = session.scalars(
        project_query_with_evidence().where(Project.id.like(f"{identifier}%"))
    ).all()
    if not matches:
        raise ProjectNotFoundError(identifier)
    if len(matches) > 1:
        raise AmbiguousProjectIdError(identifier)
    return matches[0]


def list_projects(
    session: Session,
    *,
    status: str | None = None,
    operator: str | None = None,
    municipality: str | None = None,
    limit: int = 100,
) -> list[Project]:
    """List projects using optional exact status and partial text filters."""
    query = project_query_with_evidence().order_by(Project.canonical_name).limit(limit)
    if status:
        query = query.where(Project.current_status == status)
    if operator:
        query = query.where(Project.operator_name.ilike(f"%{operator}%"))
    if municipality:
        query = query.where(Project.municipality.ilike(f"%{municipality}%"))
    return list(session.scalars(query).all())


def find_project_by_candidate_key(
    session: Session, *, canonical_name: str, operator_name: str | None, municipality: str | None
) -> Project | None:
    """Find an exact normalized project candidate without merging approximate matches."""
    target = candidate_deduplication_key(operator_name, municipality, canonical_name)
    for project in session.scalars(select(Project)).all():
        key = candidate_deduplication_key(
            project.operator_name, project.municipality, project.canonical_name
        )
        if key == target:
            return project
    return None


def source_identity_hash(
    *, publisher: str, title: str, url: str | None, published_at: date | None
) -> str:
    """Hash the stable source identity available to the CSV importer."""
    identity = "|".join(
        (
            publisher.strip().casefold(),
            title.strip().casefold(),
            normalize_url(url) or "",
            published_at.isoformat() if published_at else "",
        )
    )
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def find_source(
    session: Session, *, normalized_url: str | None, content_hash: str
) -> SourceDocument | None:
    """Find a source by canonical URL first, then by identity hash."""
    if normalized_url:
        source = session.scalar(select(SourceDocument).where(SourceDocument.url == normalized_url))
        if source:
            return source
    return session.scalar(select(SourceDocument).where(SourceDocument.content_hash == content_hash))


def claim_exists(
    session: Session,
    *,
    project_id: str,
    source_document_id: str,
    field_name: str,
    value_text: str | None,
    value_number: float | None,
    value_date: date | None,
    unit: str | None,
) -> bool:
    """Check exact semantic equality for idempotent imports."""
    existing = session.scalars(
        select(Claim).where(
            Claim.project_id == project_id,
            Claim.source_document_id == source_document_id,
            Claim.field_name == field_name,
        )
    ).all()
    return any(
        claim.value_text == value_text
        and claim.value_number == value_number
        and claim.value_date == value_date
        and claim.unit == unit
        for claim in existing
    )


def resolved_project_record(project: Project) -> dict[str, object]:
    """Build an export-safe record with resolved power values and conflict flags."""
    fields = ("announced_it_mw", "announced_total_mw", "estimated_it_mw")
    resolved = {field: resolve_claims(project.claims, field) for field in fields}
    all_fields = {claim.field_name for claim in project.claims}
    has_any_conflict = any(
        resolve_claims(project.claims, field_name).has_conflict for field_name in all_fields
    )

    def value(field: str) -> object:
        candidate = resolved[field].best
        return candidate.value if candidate else None

    return {
        "id": project.id,
        "canonical_name": project.canonical_name,
        "country": project.country,
        "region": project.region,
        "department": project.department,
        "municipality": project.municipality,
        "address": project.address,
        "latitude": project.latitude,
        "longitude": project.longitude,
        "operator_name": project.operator_name,
        "owner_name": project.owner_name,
        "developer_name": project.developer_name,
        "scope_type": project.scope_type.value,
        "communication_stage": communication_stage(project.current_status).value,
        "current_status": project.current_status.value,
        "last_verified_at": project.last_verified_at.isoformat()
        if project.last_verified_at
        else None,
        "announced_it_mw": value("announced_it_mw"),
        "announced_total_mw": value("announced_total_mw"),
        "estimated_it_mw": value("estimated_it_mw"),
        "announced_it_mw_conflict": resolved["announced_it_mw"].has_conflict,
        "announced_total_mw_conflict": resolved["announced_total_mw"].has_conflict,
        "estimated_it_mw_conflict": resolved["estimated_it_mw"].has_conflict,
        "has_conflict": has_any_conflict,
    }


def load_all_projects_with_evidence(session: Session) -> Iterable[Project]:
    """Load all projects for exports and aggregate reports."""
    return session.scalars(project_query_with_evidence().order_by(Project.canonical_name)).all()
