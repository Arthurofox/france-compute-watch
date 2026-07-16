"""Validation models for quarantined administrative enrichment artifacts."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class AdministrativeFeature(BaseModel):
    """One normalized feature retaining its raw-response identity."""

    model_config = ConfigDict(extra="forbid")

    feature_id: str | None = None
    properties: dict[str, Any]
    geometry_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class AdministrativeQueryResult(BaseModel):
    """One immutable API request and its normalized result summary."""

    model_config = ConfigDict(extra="forbid")

    layer: str
    endpoint: str
    request_url: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    candidate_ids: list[str]
    retrieved_at: datetime | None = None
    raw_snapshot_path: str | None = None
    content_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    feature_count: int = Field(default=0, ge=0)
    features: list[AdministrativeFeature] = Field(default_factory=list)
    error: str | None = None


class AdministrativeClusterResult(BaseModel):
    """Administrative query results attached to one review-only site proposal."""

    model_config = ConfigDict(extra="forbid")

    site_id: str
    campus_id: str | None
    priority_score: int = Field(ge=0, le=100)
    candidate_source_urls: list[str]
    skipped_reason: str | None = None
    queries: list[AdministrativeQueryResult]


class AdministrativeManifest(BaseModel):
    """Versioned API Carto collection manifest."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = Field(ge=1, le=1)
    run_id: str
    source_name: str
    source_documentation_urls: list[str]
    retrieved_at: datetime
    cluster_inventory_path: str
    cluster_inventory_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    requested_layers: list[str]
    cluster_count: int = Field(ge=0)
    query_count: int = Field(ge=0)
    successful_query_count: int = Field(ge=0)
    failed_query_count: int = Field(ge=0)
    feature_count: int = Field(ge=0)
    status_claims_created: int = Field(ge=0, le=0)
    clusters: list[AdministrativeClusterResult]


class IcpeMatchRecord(BaseModel):
    """One explainable nearby ICPE record retained for human review."""

    model_config = ConfigDict(extra="forbid")

    code_aiot: str
    name: str
    distance_m: float = Field(ge=0)
    match_score: int = Field(ge=0, le=100)
    match_signals: list[str]
    municipality: str | None = None
    postal_code: str | None = None
    address: str | None = None
    regime: str | None = None
    seveso: str | None = None
    industry: str | None = None
    authorization_headings: str | None = None
    registration_headings: str | None = None
    declaration_headings: str | None = None
    modified_at: str | None = None
    last_inspection_at: str | None = None
    source_url: str
    status_interpretation: str


class IcpeClusterMatches(BaseModel):
    """ICPE review matches for one site proposal."""

    model_config = ConfigDict(extra="forbid")

    site_id: str
    campus_id: str | None
    priority_score: int = Field(ge=0, le=100)
    records: list[IcpeMatchRecord]


class IcpeManifest(BaseModel):
    """Versioned Géorisques ICPE bulk-match manifest."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = Field(ge=1, le=1)
    run_id: str
    source_name: str
    source_documentation_url: str
    download_url: str
    retrieved_at: datetime
    cluster_inventory_path: str
    cluster_inventory_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    raw_snapshot_path: str
    raw_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    row_count: int = Field(ge=0)
    geocoded_row_count: int = Field(ge=0)
    cluster_count: int = Field(ge=0)
    matched_cluster_count: int = Field(ge=0)
    match_count: int = Field(ge=0)
    match_threshold: int = Field(ge=0, le=100)
    maximum_distance_m: float = Field(gt=0)
    status_claims_created: int = Field(ge=0, le=0)
    clusters: list[IcpeClusterMatches]


class SitadelMatchRecord(BaseModel):
    """One explainable SITADEL authorization retained for human review."""

    model_config = ConfigDict(extra="forbid")

    permit_type: str
    permit_number: str
    project_state_code: str | None = None
    match_score: int = Field(ge=0, le=100)
    match_signals: list[str]
    commune_code: str
    applicant_name: str | None = None
    applicant_siren: str | None = None
    applicant_siret: str | None = None
    terrain_address: str | None = None
    parcels: list[str]
    authorization_date: str | None = None
    work_start_date: str | None = None
    completion_date: str | None = None
    deposit_year: str | None = None
    project_nature: str | None = None
    primary_destination: str | None = None
    non_residential_surfaces_m2: dict[str, str]
    source_url: str
    source_record_locator: str
    status_interpretation: str


class SitadelClusterMatches(BaseModel):
    """SITADEL review matches for one site proposal."""

    model_config = ConfigDict(extra="forbid")

    site_id: str
    campus_id: str | None
    priority_score: int = Field(ge=0, le=100)
    commune_codes: list[str]
    cadastral_parcels: list[str]
    skipped_reason: str | None = None
    records: list[SitadelMatchRecord]


class SitadelManifest(BaseModel):
    """Versioned SITADEL Dido filtered-snapshot match manifest."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = Field(ge=1, le=1)
    run_id: str
    source_name: str
    source_documentation_urls: list[str]
    api_documentation_url: str
    dataset_id: str
    datafile_rid: str
    datafile_title: str
    millesime: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    retrieved_at: datetime
    metadata_url: str
    filtered_download_url: str
    cluster_inventory_path: str
    cluster_inventory_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    carto_manifest_path: str
    carto_manifest_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    raw_metadata_path: str
    raw_metadata_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    raw_filtered_csv_path: str
    raw_filtered_csv_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    source_row_count: int = Field(ge=0)
    filtered_commune_codes: list[str]
    filtered_row_count: int = Field(ge=0)
    cluster_count: int = Field(ge=0)
    matched_cluster_count: int = Field(ge=0)
    match_count: int = Field(ge=0)
    match_threshold: int = Field(ge=0, le=100)
    status_claims_created: int = Field(ge=0, le=0)
    clusters: list[SitadelClusterMatches]
