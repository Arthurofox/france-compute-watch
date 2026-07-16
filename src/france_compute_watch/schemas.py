"""Pydantic validation schemas for import and service boundaries."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from france_compute_watch.models import ProjectStatus, ScopeType, SourceType


def empty_to_none(value: object) -> object:
    """Convert empty CSV cells to None."""
    if isinstance(value, str) and not value.strip():
        return None
    return value


class ProjectImportRow(BaseModel):
    """One evidence-bearing row from the project CSV import format."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")

    canonical_name: str = Field(min_length=1, max_length=300)
    operator_name: str | None = None
    owner_name: str | None = None
    developer_name: str | None = None
    country: str = "France"
    region: str | None = None
    department: str | None = None
    municipality: str | None = None
    claimed_municipality: str | None = None
    address: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    scope_type: ScopeType = ScopeType.UNKNOWN
    status: ProjectStatus = ProjectStatus.UNKNOWN
    announced_it_mw: float | None = Field(default=None, ge=0)
    announced_total_mw: float | None = Field(default=None, ge=0)
    estimated_it_mw: float | None = Field(default=None, ge=0)
    investment_eur: float | None = Field(default=None, ge=0)
    announcement_date: date | None = None
    construction_start_date: date | None = None
    expected_ready_date: date | None = None
    notes: str | None = None
    source_publisher: str = Field(min_length=1)
    source_title: str = Field(min_length=1)
    source_url: str | None = None
    source_type: SourceType = SourceType.OTHER
    source_published_at: date | None = None
    is_primary: bool = False
    authority_score: float = Field(default=50, ge=0, le=100)
    quoted_evidence: str | None = None
    claim_confidence: float = Field(default=0.5, ge=0, le=1)
    project_aliases: str | None = None
    alias_type: str | None = "press_name"

    @field_validator("*", mode="before")
    @classmethod
    def convert_empty_cells(cls, value: object) -> object:
        return empty_to_none(value)

    @field_validator("is_primary", mode="before")
    @classmethod
    def parse_boolean(cls, value: object) -> object:
        if isinstance(value, str):
            normalized = value.strip().casefold()
            if normalized in {"true", "1", "yes", "y"}:
                return True
            if normalized in {"false", "0", "no", "n", ""}:
                return False
        return value

    @model_validator(mode="after")
    def require_evidence_for_factual_values(self) -> ProjectImportRow:
        factual_values = (
            self.announced_it_mw,
            self.announced_total_mw,
            self.estimated_it_mw,
            self.investment_eur,
            self.announcement_date,
            self.construction_start_date,
            self.expected_ready_date,
        )
        if any(value is not None for value in factual_values) and not (
            self.source_url or self.quoted_evidence
        ):
            raise ValueError("factual values require a source URL or quoted evidence")
        return self


class CandidateImportRow(BaseModel):
    """One normalized, source-specific discovery record."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    raw_name: str = Field(min_length=1, max_length=500)
    raw_operator: str | None = Field(default=None, max_length=300)
    raw_address: str | None = None
    raw_city: str | None = Field(default=None, max_length=200)
    postal_code: str | None = Field(default=None, max_length=30)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    source_name: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    source_external_id: str = Field(min_length=1, max_length=200)
    source_url: str
    source_record_status: str | None = Field(default=None, max_length=100)
    source_updated_at: datetime | None = None
    raw_payload: dict[str, Any]

    @field_validator("source_url")
    @classmethod
    def validate_source_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("must be an absolute HTTP(S) URL")
        return value


class CandidateImportEnvelope(BaseModel):
    """Versioned file written by a discovery collector."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = Field(ge=1, le=1)
    source_name: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    retrieved_at: datetime
    raw_snapshot_path: str
    raw_content_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    retrieval_metadata: dict[str, Any] = Field(default_factory=dict)
    excluded_inactive: int = Field(default=0, ge=0)
    candidates: list[CandidateImportRow]

    @model_validator(mode="after")
    def require_consistent_source_name(self) -> CandidateImportEnvelope:
        if self.retrieved_at.tzinfo is None:
            raise ValueError("retrieved_at must include a timezone")
        if any(candidate.source_name != self.source_name for candidate in self.candidates):
            raise ValueError("all candidates must match the envelope source_name")
        return self
