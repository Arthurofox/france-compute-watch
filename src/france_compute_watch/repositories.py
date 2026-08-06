"""Database queries and evidence-preserving persistence operations."""

from __future__ import annotations

import hashlib
from collections.abc import Iterable
from datetime import date

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from france_compute_watch.lifecycle import communication_stage
from france_compute_watch.models import (
    CapacityRollupPolicy,
    Claim,
    Project,
    ProjectRelationship,
    ProjectRelationshipType,
    SourceDocument,
)
from france_compute_watch.normalization import (
    candidate_deduplication_key,
    normalize_url,
)
from france_compute_watch.resolution import resolve_claims


class ProjectNotFoundError(LookupError):
    """Raised when no project matches an identifier."""


class AmbiguousProjectIdError(LookupError):
    """Raised when an identifier prefix matches multiple projects."""


class SourceDocumentNotFoundError(LookupError):
    """Raised when no source document matches an identifier."""


class AmbiguousSourceDocumentIdError(LookupError):
    """Raised when a source identifier prefix matches multiple documents."""


class ProjectRelationshipError(ValueError):
    """Raised when a canonical relationship violates an evidence or graph invariant."""


class ProjectRelationshipCycleError(ProjectRelationshipError):
    """Raised when a proposed relationship would make the scope graph cyclic."""


def project_query_with_evidence() -> Select[tuple[Project]]:
    """Return a project query eager-loading the evidence graph."""
    return select(Project).options(
        selectinload(Project.aliases),
        selectinload(Project.claims).selectinload(Claim.source_document),
        selectinload(Project.observations),
        selectinload(Project.child_relationships).selectinload(ProjectRelationship.child),
        selectinload(Project.child_relationships).selectinload(ProjectRelationship.source_document),
        selectinload(Project.parent_relationships).selectinload(ProjectRelationship.parent),
        selectinload(Project.parent_relationships).selectinload(
            ProjectRelationship.source_document
        ),
    )


def _valid_uuid_prefix(identifier: str) -> bool:
    return (
        4 <= len(identifier) <= 36
        and not identifier.startswith("-")
        and not identifier.endswith("-")
        and "--" not in identifier
        and all(character in "0123456789abcdefABCDEF-" for character in identifier)
    )


def get_project_by_id(session: Session, identifier: str) -> Project:
    """Resolve a full UUID or unambiguous UUID prefix."""
    if not _valid_uuid_prefix(identifier):
        raise ProjectNotFoundError(identifier)
    matches = session.scalars(
        project_query_with_evidence().where(Project.id.like(f"{identifier}%"))
    ).all()
    if not matches:
        raise ProjectNotFoundError(identifier)
    if len(matches) > 1:
        raise AmbiguousProjectIdError(identifier)
    return matches[0]


def get_source_document_by_id(session: Session, identifier: str) -> SourceDocument:
    """Resolve a full source-document UUID or unambiguous UUID prefix."""
    if not _valid_uuid_prefix(identifier):
        raise SourceDocumentNotFoundError(identifier)
    matches = session.scalars(
        select(SourceDocument).where(SourceDocument.id.like(f"{identifier}%"))
    ).all()
    if not matches:
        raise SourceDocumentNotFoundError(identifier)
    if len(matches) > 1:
        raise AmbiguousSourceDocumentIdError(identifier)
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


def _relationship_would_cycle(
    session: Session,
    parent_id: str,
    child_id: str,
    valid_from: date | None,
    valid_until: date | None,
) -> bool:
    adjacency: dict[str, list[tuple[str, date, date]]] = {}
    for relationship in session.scalars(select(ProjectRelationship)).all():
        adjacency.setdefault(relationship.parent_project_id, []).append(
            (
                relationship.child_project_id,
                relationship.valid_from or date.min,
                relationship.valid_until or date.max,
            )
        )
    frontier = [(child_id, valid_from or date.min, valid_until or date.max)]
    visited: set[tuple[str, date, date]] = set()
    while frontier:
        current, path_start, path_end = frontier.pop()
        if current == parent_id:
            return True
        state = (current, path_start, path_end)
        if state in visited:
            continue
        visited.add(state)
        for next_id, edge_start, edge_end in adjacency.get(current, ()):
            overlap_start = max(path_start, edge_start)
            overlap_end = min(path_end, edge_end)
            if overlap_start <= overlap_end:
                frontier.append((next_id, overlap_start, overlap_end))
    return False


def add_project_relationship(
    session: Session,
    *,
    parent: Project,
    child: Project,
    relationship_type: ProjectRelationshipType,
    capacity_rollup_policy: CapacityRollupPolicy,
    source_document: SourceDocument,
    quoted_evidence: str | None = None,
    confidence: float = 0.5,
    valid_from: date | None = None,
    valid_until: date | None = None,
    analyst_notes: str | None = None,
) -> tuple[ProjectRelationship, bool]:
    """Create one immutable, idempotent, acyclic relationship assertion."""
    if parent.id == child.id:
        raise ProjectRelationshipError("A project cannot be related to itself")
    if not 0 <= confidence <= 1:
        raise ProjectRelationshipError("Relationship confidence must be between 0 and 1")
    if valid_from is not None and valid_until is not None and valid_until < valid_from:
        raise ProjectRelationshipError("Relationship validity end cannot precede its start")
    existing_assertions = session.scalars(
        select(ProjectRelationship).where(
            ProjectRelationship.parent_project_id == parent.id,
            ProjectRelationship.child_project_id == child.id,
            ProjectRelationship.relationship_type == relationship_type,
        )
    ).all()
    existing = next(
        (
            assertion
            for assertion in existing_assertions
            if assertion.source_document_id == source_document.id
        ),
        None,
    )
    if existing is not None:
        immutable_values = (
            existing.capacity_rollup_policy == capacity_rollup_policy,
            existing.source_document_id == source_document.id,
            existing.quoted_evidence == quoted_evidence,
            existing.confidence == confidence,
            existing.valid_from == valid_from,
            existing.valid_until == valid_until,
            existing.analyst_notes == analyst_notes,
        )
        if all(immutable_values):
            return existing, False
        raise ProjectRelationshipError(
            "An immutable relationship assertion already exists for this source"
        )
    if _relationship_would_cycle(session, parent.id, child.id, valid_from, valid_until):
        raise ProjectRelationshipCycleError(
            "The proposed project relationship would create a cycle"
        )
    relationship = ProjectRelationship(
        parent=parent,
        child=child,
        relationship_type=relationship_type,
        capacity_rollup_policy=capacity_rollup_policy,
        source_document=source_document,
        quoted_evidence=quoted_evidence,
        confidence=confidence,
        valid_from=valid_from,
        valid_until=valid_until,
        analyst_notes=analyst_notes,
    )
    session.add(relationship)
    session.flush()
    return relationship, True


def load_all_project_relationships(session: Session) -> list[ProjectRelationship]:
    """Load the complete relationship graph with endpoints and provenance."""
    query = (
        select(ProjectRelationship)
        .options(
            selectinload(ProjectRelationship.parent),
            selectinload(ProjectRelationship.child),
            selectinload(ProjectRelationship.source_document),
        )
        .order_by(
            ProjectRelationship.parent_project_id,
            ProjectRelationship.child_project_id,
            ProjectRelationship.relationship_type,
        )
    )
    return list(session.scalars(query).all())


def project_relationship_record(relationship: ProjectRelationship) -> dict[str, object]:
    """Build a stable, provenance-bearing relationship export record."""
    return {
        "id": relationship.id,
        "parent_project_id": relationship.parent_project_id,
        "parent_project_name": relationship.parent.canonical_name,
        "child_project_id": relationship.child_project_id,
        "child_project_name": relationship.child.canonical_name,
        "relationship_type": relationship.relationship_type.value,
        "capacity_rollup_policy": relationship.capacity_rollup_policy.value,
        "source_document_id": relationship.source_document_id,
        "source_title": relationship.source_document.title,
        "source_url": relationship.source_document.url,
        "source_content_hash": relationship.source_document.content_hash,
        "quoted_evidence": relationship.quoted_evidence,
        "confidence": relationship.confidence,
        "valid_from": relationship.valid_from.isoformat() if relationship.valid_from else None,
        "valid_until": relationship.valid_until.isoformat() if relationship.valid_until else None,
        "analyst_notes": relationship.analyst_notes,
    }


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
