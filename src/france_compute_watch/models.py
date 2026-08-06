"""SQLAlchemy persistence models."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    """Return the current UTC time."""
    return datetime.now(UTC)


def new_uuid() -> str:
    """Return a UUID suitable for string primary keys."""
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    """Declarative model base."""


class ScopeType(StrEnum):
    NEW_CAMPUS = "new_campus"
    NEW_BUILDING = "new_building"
    EXPANSION = "expansion"
    RETROFIT = "retrofit"
    UNKNOWN = "unknown"


class ProjectStatus(StrEnum):
    RUMOR = "rumor"
    ANNOUNCED = "announced"
    PLANNING = "planning"
    PERMITTED = "permitted"
    SITE_PREPARATION = "site_preparation"
    UNDER_CONSTRUCTION = "under_construction"
    COMMISSIONING = "commissioning"
    OPERATIONAL = "operational"
    PAUSED = "paused"
    CANCELLED = "cancelled"
    UNKNOWN = "unknown"


class SourceType(StrEnum):
    GOVERNMENT_OPEN_DATA = "government_open_data"
    PLANNING_DOCUMENT = "planning_document"
    REGULATOR_OR_GRID = "regulator_or_grid"
    OPERATOR_PRESS_RELEASE = "operator_press_release"
    COMPANY_DOCUMENT = "company_document"
    TRADE_PRESS = "trade_press"
    LOCAL_PRESS = "local_press"
    GENERAL_PRESS = "general_press"
    SOCIAL_MEDIA = "social_media"
    SATELLITE_OBSERVATION = "satellite_observation"
    OTHER = "other"


class ObservationType(StrEnum):
    MANUAL_RESEARCH = "manual_research"
    OFFICIAL_UPDATE = "official_update"
    SITE_PHOTO = "site_photo"
    SATELLITE = "satellite"
    PLANNING_UPDATE = "planning_update"
    GRID_UPDATE = "grid_update"
    OTHER = "other"


class CandidateReviewStatus(StrEnum):
    """Human-review state for quarantined discovery records."""

    NEW = "new"
    PROBABLE_DUPLICATE = "probable_duplicate"
    NEEDS_RESEARCH = "needs_research"
    VALIDATED = "validated"
    REJECTED = "rejected"


class ProjectRelationshipType(StrEnum):
    """Directed scope relationship between two canonical project records."""

    PROGRAMME_CONTAINS = "programme_contains"
    CAMPUS_CONTAINS = "campus_contains"
    PHASE_CONTAINS = "phase_contains"
    HOSTS_TENANT_DEPLOYMENT = "hosts_tenant_deployment"


class CapacityRollupPolicy(StrEnum):
    """Explicit portfolio treatment for capacities joined by a relationship."""

    INDEPENDENT_CAPACITY = "independent_capacity"
    COUNT_PARENT_EXCLUDE_CHILD = "count_parent_exclude_child"
    COUNT_CHILDREN_EXCLUDE_PARENT = "count_children_exclude_parent"
    EXCLUDE_FROM_PORTFOLIO_UNTIL_REVIEW = "exclude_from_portfolio_until_review"


enum_options = {"native_enum": False, "validate_strings": True}


class Project(Base):
    """A tracked campus, building, expansion, or development phase."""

    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    canonical_name: Mapped[str] = mapped_column(String(300), index=True)
    country: Mapped[str] = mapped_column(String(100), default="France")
    region: Mapped[str | None] = mapped_column(String(150))
    department: Mapped[str | None] = mapped_column(String(150))
    municipality: Mapped[str | None] = mapped_column(String(150), index=True)
    address: Mapped[str | None] = mapped_column(Text)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    operator_name: Mapped[str | None] = mapped_column(String(250), index=True)
    owner_name: Mapped[str | None] = mapped_column(String(250))
    developer_name: Mapped[str | None] = mapped_column(String(250))
    scope_type: Mapped[ScopeType] = mapped_column(
        Enum(ScopeType, **enum_options), default=ScopeType.UNKNOWN
    )
    current_status: Mapped[ProjectStatus] = mapped_column(
        Enum(ProjectStatus, **enum_options), default=ProjectStatus.UNKNOWN, index=True
    )
    status_confidence: Mapped[float | None] = mapped_column(Float)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )
    notes: Mapped[str | None] = mapped_column(Text)

    aliases: Mapped[list[ProjectAlias]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    claims: Mapped[list[Claim]] = relationship(
        back_populates="project", cascade="all, delete-orphan", foreign_keys="Claim.project_id"
    )
    observations: Mapped[list[Observation]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )
    child_relationships: Mapped[list[ProjectRelationship]] = relationship(
        back_populates="parent",
        foreign_keys="ProjectRelationship.parent_project_id",
    )
    parent_relationships: Mapped[list[ProjectRelationship]] = relationship(
        back_populates="child",
        foreign_keys="ProjectRelationship.child_project_id",
    )


class ProjectAlias(Base):
    """An alternate name for a project."""

    __tablename__ = "project_aliases"
    __table_args__ = (UniqueConstraint("project_id", "alias", name="uq_project_alias"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    source_document_id: Mapped[str | None] = mapped_column(ForeignKey("source_documents.id"))
    alias: Mapped[str] = mapped_column(String(300))
    alias_type: Mapped[str] = mapped_column(String(100), default="other")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    project: Mapped[Project] = relationship(back_populates="aliases")
    source_document: Mapped[SourceDocument | None] = relationship()


class SourceDocument(Base):
    """A document supporting one or more claims."""

    __tablename__ = "source_documents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    publisher: Mapped[str] = mapped_column(String(250))
    title: Mapped[str] = mapped_column(String(500))
    url: Mapped[str | None] = mapped_column(Text, unique=True)
    source_type: Mapped[SourceType] = mapped_column(Enum(SourceType, **enum_options))
    published_at: Mapped[date | None] = mapped_column(Date)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    language: Mapped[str] = mapped_column(String(20), default="fr")
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    authority_score: Mapped[float] = mapped_column(Float, default=50.0)
    content_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    raw_file_path: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)

    claims: Mapped[list[Claim]] = relationship(back_populates="source_document")
    observations: Mapped[list[Observation]] = relationship(back_populates="source_document")
    project_relationships: Mapped[list[ProjectRelationship]] = relationship(
        back_populates="source_document"
    )


class ProjectRelationship(Base):
    """One source-backed directed assertion linking two canonical scopes."""

    __tablename__ = "project_relationships"
    __table_args__ = (
        CheckConstraint("parent_project_id != child_project_id", name="ck_relationship_not_self"),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_relationship_confidence"),
        CheckConstraint(
            "valid_until IS NULL OR valid_from IS NULL OR valid_until >= valid_from",
            name="ck_relationship_valid_range",
        ),
        UniqueConstraint(
            "parent_project_id",
            "child_project_id",
            "relationship_type",
            "source_document_id",
            name="uq_project_relationship",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    parent_project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    child_project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    relationship_type: Mapped[ProjectRelationshipType] = mapped_column(
        Enum(ProjectRelationshipType, **enum_options), index=True
    )
    capacity_rollup_policy: Mapped[CapacityRollupPolicy] = mapped_column(
        Enum(CapacityRollupPolicy, **enum_options)
    )
    source_document_id: Mapped[str] = mapped_column(ForeignKey("source_documents.id"), index=True)
    quoted_evidence: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    valid_from: Mapped[date | None] = mapped_column(Date)
    valid_until: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    analyst_notes: Mapped[str | None] = mapped_column(Text)

    parent: Mapped[Project] = relationship(
        back_populates="child_relationships", foreign_keys=[parent_project_id]
    )
    child: Mapped[Project] = relationship(
        back_populates="parent_relationships", foreign_keys=[child_project_id]
    )
    source_document: Mapped[SourceDocument] = relationship(back_populates="project_relationships")


class Claim(Base):
    """An immutable assertion extracted from a source document."""

    __tablename__ = "claims"
    __table_args__ = (
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_claim_confidence"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    source_document_id: Mapped[str] = mapped_column(ForeignKey("source_documents.id"), index=True)
    field_name: Mapped[str] = mapped_column(String(100), index=True)
    value_text: Mapped[str | None] = mapped_column(Text)
    value_number: Mapped[float | None] = mapped_column(Float)
    value_date: Mapped[date | None] = mapped_column(Date)
    unit: Mapped[str | None] = mapped_column(String(50))
    quoted_evidence: Mapped[str | None] = mapped_column(Text)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    valid_from: Mapped[date | None] = mapped_column(Date)
    valid_until: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    supersedes_claim_id: Mapped[str | None] = mapped_column(ForeignKey("claims.id"))
    analyst_notes: Mapped[str | None] = mapped_column(Text)

    project: Mapped[Project] = relationship(back_populates="claims", foreign_keys=[project_id])
    source_document: Mapped[SourceDocument] = relationship(back_populates="claims")
    supersedes: Mapped[Claim | None] = relationship(
        remote_side=[id], foreign_keys=[supersedes_claim_id]
    )


class Observation(Base):
    """A time-bound observation about project progress or status."""

    __tablename__ = "observations"
    __table_args__ = (
        CheckConstraint(
            "progress_percent IS NULL OR (progress_percent >= 0 AND progress_percent <= 100)",
            name="ck_observation_progress",
        ),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ck_observation_confidence"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    project_id: Mapped[str] = mapped_column(ForeignKey("projects.id"), index=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    observation_type: Mapped[ObservationType] = mapped_column(Enum(ObservationType, **enum_options))
    observed_status: Mapped[str | None] = mapped_column(String(100))
    progress_percent: Mapped[float | None] = mapped_column(Float)
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    description: Mapped[str] = mapped_column(Text)
    asset_reference: Mapped[str | None] = mapped_column(Text)
    source_document_id: Mapped[str | None] = mapped_column(ForeignKey("source_documents.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    project: Mapped[Project] = relationship(back_populates="observations")
    source_document: Mapped[SourceDocument | None] = relationship(back_populates="observations")


class DiscoveryCandidate(Base):
    """A source-specific site lead kept outside the canonical project register."""

    __tablename__ = "discovery_candidates"
    __table_args__ = (
        UniqueConstraint("source_name", "source_external_id", name="uq_candidate_source_record"),
        CheckConstraint(
            "dedupe_score IS NULL OR (dedupe_score >= 0 AND dedupe_score <= 100)",
            name="ck_candidate_dedupe_score",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    raw_name: Mapped[str] = mapped_column(String(500), index=True)
    raw_operator: Mapped[str | None] = mapped_column(String(300), index=True)
    raw_address: Mapped[str | None] = mapped_column(Text)
    raw_city: Mapped[str | None] = mapped_column(String(200), index=True)
    postal_code: Mapped[str | None] = mapped_column(String(30), index=True)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    source_name: Mapped[str] = mapped_column(String(100), index=True)
    source_external_id: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str] = mapped_column(Text)
    source_record_status: Mapped[str | None] = mapped_column(String(100))
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    discovered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    review_status: Mapped[CandidateReviewStatus] = mapped_column(
        Enum(CandidateReviewStatus, **enum_options),
        default=CandidateReviewStatus.NEW,
        index=True,
    )
    possible_match_project_id: Mapped[str | None] = mapped_column(
        ForeignKey("projects.id"), index=True
    )
    dedupe_score: Mapped[float | None] = mapped_column(Float)
    review_notes: Mapped[str | None] = mapped_column(Text)

    possible_match_project: Mapped[Project | None] = relationship()
    snapshots: Mapped[list[CandidateSnapshot]] = relationship(
        back_populates="candidate", cascade="all, delete-orphan"
    )


class CandidateSnapshot(Base):
    """Immutable raw-payload history for a discovery candidate."""

    __tablename__ = "candidate_snapshots"
    __table_args__ = (
        UniqueConstraint("candidate_id", "content_hash", name="uq_candidate_snapshot_hash"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    candidate_id: Mapped[str] = mapped_column(ForeignKey("discovery_candidates.id"), index=True)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    raw_file_path: Mapped[str | None] = mapped_column(Text)
    snapshot_json: Mapped[str] = mapped_column(Text)

    candidate: Mapped[DiscoveryCandidate] = relationship(back_populates="snapshots")
