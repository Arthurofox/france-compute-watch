"""Strict models for consolidated, non-canonical administrative casefiles."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

EvidenceAxisName = Literal[
    "location",
    "existence",
    "construction",
    "completion",
    "operation",
]
EvidenceSignal = Literal["no_signal", "lead", "strong_lead", "conflicted"]
EvidenceSourceKind = Literal[
    "discovery_inventory",
    "carto",
    "icpe",
    "sitadel",
]


class CasefileInputSnapshot(BaseModel):
    """One content-addressed input used to build the casefiles."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["inventory", "carto", "icpe", "sitadel"]
    path: str
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    run_id: str | None = None
    source_name: str | None = None
    retrieved_at: datetime | None = None


class EvidenceAssociation(BaseModel):
    """Site-specific association data kept separate from factual source payload."""

    model_config = ConfigDict(extra="forbid")

    site_id: str
    campus_id: str | None
    match_score: int | None = Field(default=None, ge=0, le=100)
    match_signals: list[str]
    distance_m: float | None = Field(default=None, ge=0)
    candidate_ids: list[str]
    scope_ambiguous: bool


class EvidenceCatalogRecord(BaseModel):
    """One deduplicated source record with verified provenance and associations."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: str
    source_kind: EvidenceSourceKind
    natural_key: str
    payload_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    factual_payload: dict[str, Any]
    source_url: str | None = None
    source_manifest_path: str
    source_manifest_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    raw_snapshot_path: str
    raw_snapshot_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    provenance_status: Literal["verified"]
    associations: list[EvidenceAssociation]


class EvidenceAxis(BaseModel):
    """Review signal for one independent evidence axis; never a canonical claim."""

    model_config = ConfigDict(extra="forbid")

    axis: EvidenceAxisName
    signal: EvidenceSignal
    rationale: str
    evidence_refs: list[str]
    limitations: list[str]
    contradictions: list[str]


class SharedAdministrativeRecord(BaseModel):
    """One permit or AIOT linked to multiple site proposals without merging them."""

    model_config = ConfigDict(extra="forbid")

    source_kind: Literal["icpe", "sitadel"]
    record_key: str
    evidence_id: str
    site_ids: list[str] = Field(min_length=2)
    campus_ids: list[str]
    overlap_type: Literal[
        "same_campus_scope_overlap",
        "cross_campus_proximity_overlap",
        "cross_campus_identity_conflict",
        "unknown_campus_scope_overlap",
    ]
    automatic_merge: Literal[False]
    requires_review: Literal[True]
    review_note: str


class AdministrativeCasefile(BaseModel):
    """One site-proposal dossier joining discovery and administrative review evidence."""

    model_config = ConfigDict(extra="forbid")

    site_id: str
    campus_id: str | None
    discovery_priority_score: int = Field(ge=0, le=100)
    review_priority_score: int = Field(ge=0, le=100)
    review_priority_reasons: list[str]
    candidate_names: list[str]
    operators: list[str]
    source_families: list[str]
    source_urls: list[str]
    upstream_status_assessment: str
    upstream_status_rationale: str
    contradictions: list[str]
    research_gaps: list[str]
    parcel_ids: list[str]
    commune_codes: list[str]
    gpu_zones: list[str]
    carto_query_errors: list[str]
    evidence_refs: list[str]
    shared_record_refs: list[str]
    evidence_axes: list[EvidenceAxis]
    automatic_merge: Literal[False]
    status_claims_created: Literal[0]

    @model_validator(mode="after")
    def validate_axes(self) -> AdministrativeCasefile:
        expected = ["location", "existence", "construction", "completion", "operation"]
        if [axis.axis for axis in self.evidence_axes] != expected:
            raise ValueError("casefile evidence axes must use the canonical five-axis order")
        return self


class ReviewQueueItem(BaseModel):
    """Deterministically ranked analyst work item."""

    model_config = ConfigDict(extra="forbid")

    rank: int = Field(ge=1)
    site_id: str
    review_priority_score: int = Field(ge=0, le=100)
    reasons: list[str]


class CasefileManifest(BaseModel):
    """Content-addressed output of administrative casefile consolidation."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1]
    run_id: str
    generated_at: datetime
    inputs: list[CasefileInputSnapshot] = Field(min_length=4, max_length=4)
    casefile_count: int = Field(ge=0)
    evidence_record_count: int = Field(ge=0)
    shared_record_count: int = Field(ge=0)
    automatic_merge: Literal[False]
    status_claims_created: Literal[0]
    evidence_catalog: list[EvidenceCatalogRecord]
    shared_records: list[SharedAdministrativeRecord]
    review_queue: list[ReviewQueueItem]
    casefiles: list[AdministrativeCasefile]

    @model_validator(mode="after")
    def validate_counts(self) -> CasefileManifest:
        if self.casefile_count != len(self.casefiles):
            raise ValueError("casefile_count does not match casefiles")
        if self.evidence_record_count != len(self.evidence_catalog):
            raise ValueError("evidence_record_count does not match evidence_catalog")
        if self.shared_record_count != len(self.shared_records):
            raise ValueError("shared_record_count does not match shared_records")
        if len(self.review_queue) != len(self.casefiles):
            raise ValueError("review_queue must contain every casefile")
        input_kinds = [item.kind for item in self.inputs]
        if sorted(input_kinds) != ["carto", "icpe", "inventory", "sitadel"]:
            raise ValueError("inputs must contain each canonical input kind exactly once")
        evidence_ids = [item.evidence_id for item in self.evidence_catalog]
        if len(evidence_ids) != len(set(evidence_ids)):
            raise ValueError("evidence_catalog contains duplicate evidence IDs")
        site_ids = [item.site_id for item in self.casefiles]
        if len(site_ids) != len(set(site_ids)):
            raise ValueError("casefiles contain duplicate site IDs")
        evidence_id_set = set(evidence_ids)
        site_id_set = set(site_ids)
        catalog_by_id = {record.evidence_id: record for record in self.evidence_catalog}
        for record in self.evidence_catalog:
            if not record.associations:
                raise ValueError(f"evidence {record.evidence_id} has no site association")
            association_sites = [item.site_id for item in record.associations]
            if len(association_sites) != len(set(association_sites)):
                raise ValueError(f"evidence {record.evidence_id} repeats a site association")
            if any(item.site_id not in site_id_set for item in record.associations):
                raise ValueError(f"evidence {record.evidence_id} references an unknown site")
        shared_evidence_ids = [item.evidence_id for item in self.shared_records]
        if len(shared_evidence_ids) != len(set(shared_evidence_ids)):
            raise ValueError("shared_records contain duplicate evidence IDs")
        for overlap in self.shared_records:
            if overlap.evidence_id not in evidence_id_set:
                raise ValueError("shared record references unknown evidence")
            if not set(overlap.site_ids).issubset(site_id_set):
                raise ValueError("shared record references an unknown site")
            evidence = catalog_by_id[overlap.evidence_id]
            if evidence.source_kind != overlap.source_kind:
                raise ValueError("shared record source kind differs from its evidence")
            associated_sites = {item.site_id for item in evidence.associations}
            if set(overlap.site_ids) != associated_sites:
                raise ValueError("shared record site scope differs from its evidence")
        shared_evidence_id_set = set(shared_evidence_ids)
        for casefile in self.casefiles:
            if not set(casefile.evidence_refs).issubset(evidence_id_set):
                raise ValueError(f"casefile {casefile.site_id} references unknown evidence")
            if not set(casefile.shared_record_refs).issubset(shared_evidence_id_set):
                raise ValueError(f"casefile {casefile.site_id} references unknown shared evidence")
            for axis in casefile.evidence_axes:
                if not set(axis.evidence_refs).issubset(evidence_id_set):
                    raise ValueError(
                        f"casefile {casefile.site_id} axis references unknown evidence"
                    )
        queue_sites = [item.site_id for item in self.review_queue]
        if set(queue_sites) != site_id_set or len(queue_sites) != len(set(queue_sites)):
            raise ValueError("review_queue must reference each casefile exactly once")
        if [item.rank for item in self.review_queue] != list(range(1, len(site_ids) + 1)):
            raise ValueError("review_queue ranks must be contiguous and ordered")
        return self
