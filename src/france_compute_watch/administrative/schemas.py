"""Validation models for quarantined administrative enrichment artifacts."""

from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, model_validator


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


class CandidateEnrichmentQuery(BaseModel):
    """One archived RNB or cadastre request in an all-candidate enrichment run."""

    model_config = ConfigDict(extra="forbid")

    query_id: str
    service: Literal["rnb_closest", "rnb_address", "cadastre_parcelle"]
    endpoint: str
    request_url: str
    status: Literal["pending", "success", "error"] = "pending"
    retrieved_at: datetime | None = None
    raw_snapshot_path: str | None = None
    content_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    result_count: int = Field(default=0, ge=0)
    results: list[dict[str, Any]] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None

    @model_validator(mode="after")
    def validate_result_provenance(self) -> CandidateEnrichmentQuery:
        if self.result_count != len(self.results):
            raise ValueError("query result count must equal the retained result summaries")
        if self.status == "success":
            if (
                self.retrieved_at is None
                or self.raw_snapshot_path is None
                or self.content_hash is None
                or self.error is not None
            ):
                raise ValueError("successful queries require raw provenance and no error")
        elif self.status == "error":
            if not self.error:
                raise ValueError("failed queries require an error")
            if self.results or self.result_count or self.metadata:
                raise ValueError("failed queries cannot retain derived results")
        elif (
            self.retrieved_at is not None
            or self.content_hash is not None
            or self.results
            or self.error is not None
        ):
            raise ValueError("pending queries cannot contain results or completed provenance")
        if self.content_hash is not None and (
            self.retrieved_at is None or self.raw_snapshot_path is None
        ):
            raise ValueError("content hashes require a retrieval time and raw snapshot path")
        return self


class CandidateEnrichmentQueryGroup(BaseModel):
    """A deduplicated point or address query shared by one or more candidates."""

    model_config = ConfigDict(extra="forbid")

    query_group_id: str
    method: Literal["coordinates", "address"]
    candidate_ids: list[str]
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    address_query: str | None = None
    queries: list[CandidateEnrichmentQuery]

    @model_validator(mode="after")
    def validate_method_inputs(self) -> CandidateEnrichmentQueryGroup:
        if self.method == "coordinates" and (
            self.latitude is None or self.longitude is None or self.address_query is not None
        ):
            raise ValueError("coordinate query groups require only latitude and longitude")
        if self.method == "address" and (
            not self.address_query or self.latitude is not None or self.longitude is not None
        ):
            raise ValueError("address query groups require only an address query")
        if not self.candidate_ids or len(self.candidate_ids) != len(set(self.candidate_ids)):
            raise ValueError("query group candidate IDs must be non-empty and unique")
        return self


class CandidateEnrichmentBinding(BaseModel):
    """One inventory candidate's explicit enrichment disposition."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str
    source_name: str | None = None
    source_external_id: str | None = None
    source_url: str | None = None
    method: Literal["coordinates", "address", "skipped"]
    query_group_id: str | None = None
    skipped_reason: str | None = None

    @model_validator(mode="after")
    def validate_binding(self) -> CandidateEnrichmentBinding:
        if self.method == "skipped":
            if self.query_group_id is not None or not self.skipped_reason:
                raise ValueError("skipped bindings require only a skipped reason")
        elif self.query_group_id is None or self.skipped_reason is not None:
            raise ValueError("queryable bindings require only a query group ID")
        return self


class CandidateEnrichmentManifest(BaseModel):
    """Versioned, resumable whole-inventory RNB and cadastre enrichment manifest."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = Field(ge=1, le=1)
    run_id: str
    source_names: list[str]
    source_documentation_urls: list[str]
    retrieved_at: datetime
    completed_at: datetime | None = None
    inventory_path: str
    inventory_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    rnb_radius_m: int = Field(ge=0, le=1000)
    rnb_min_address_score: float = Field(ge=0, le=1)
    candidate_count: int = Field(ge=0)
    located_candidate_count: int = Field(ge=0)
    address_candidate_count: int = Field(ge=0)
    skipped_candidate_count: int = Field(ge=0)
    query_group_count: int = Field(ge=0)
    request_count: int = Field(ge=0)
    successful_request_count: int = Field(ge=0)
    failed_request_count: int = Field(ge=0)
    rnb_match_candidate_count: int = Field(ge=0)
    parcel_match_candidate_count: int = Field(ge=0)
    resume_count: int = Field(default=0, ge=0)
    candidate_updates_created: int = Field(ge=0, le=0)
    automatic_merge: Literal[False]
    status_claims_created: int = Field(ge=0, le=0)
    candidate_bindings: list[CandidateEnrichmentBinding]
    query_groups: list[CandidateEnrichmentQueryGroup]

    @model_validator(mode="after")
    def validate_counts_and_bindings(self) -> CandidateEnrichmentManifest:
        bindings = self.candidate_bindings
        binding_ids = [item.candidate_id for item in bindings]
        if len(bindings) != self.candidate_count or len(binding_ids) != len(set(binding_ids)):
            raise ValueError("candidate count and unique bindings must agree")
        if (
            self.located_candidate_count
            + self.address_candidate_count
            + self.skipped_candidate_count
            != self.candidate_count
        ):
            raise ValueError("candidate disposition counts must equal candidate count")
        if len(self.query_groups) != self.query_group_count:
            raise ValueError("query group count must agree with query groups")
        queries = [query for group in self.query_groups for query in group.queries]
        if len(queries) != self.request_count:
            raise ValueError("request count must agree with planned queries")
        if sum(query.status == "success" for query in queries) != self.successful_request_count:
            raise ValueError("successful request count must agree with query statuses")
        if sum(query.status == "error" for query in queries) != self.failed_request_count:
            raise ValueError("failed request count must agree with query statuses")
        group_ids = {group.query_group_id for group in self.query_groups}
        if len(group_ids) != len(self.query_groups):
            raise ValueError("query group IDs must be unique")
        if any(
            binding.query_group_id not in group_ids
            for binding in bindings
            if binding.query_group_id is not None
        ):
            raise ValueError("candidate binding references an unknown query group")
        rnb_candidate_ids: set[str] = set()
        parcel_candidate_ids: set[str] = set()
        for group in self.query_groups:
            for query in group.queries:
                if query.status != "success" or query.result_count == 0:
                    continue
                if query.service.startswith("rnb_"):
                    rnb_candidate_ids.update(group.candidate_ids)
                elif query.service == "cadastre_parcelle":
                    parcel_candidate_ids.update(group.candidate_ids)
        if len(rnb_candidate_ids) != self.rnb_match_candidate_count:
            raise ValueError("RNB match candidate count must agree with successful queries")
        if len(parcel_candidate_ids) != self.parcel_match_candidate_count:
            raise ValueError("parcel match candidate count must agree with successful queries")
        return self


class ResidualEnrichmentQuery(BaseModel):
    """One archived request made while refining unresolved candidate gaps."""

    model_config = ConfigDict(extra="forbid")

    query_id: str
    service: Literal[
        "geoplateforme_address",
        "rnb_address_id",
        "rnb_closest_expanded",
        "rnb_closest_geocoded",
        "rnb_plot",
        "cadastre_parcelle",
    ]
    endpoint: str
    request_url: str
    candidate_ids: list[str]
    status: Literal["success", "error"]
    retrieved_at: datetime | None = None
    raw_snapshot_path: str | None = None
    content_hash: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    result_count: int = Field(default=0, ge=0)
    results: list[dict[str, Any]] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None

    @model_validator(mode="after")
    def validate_provenance(self) -> ResidualEnrichmentQuery:
        if not self.candidate_ids or len(self.candidate_ids) != len(set(self.candidate_ids)):
            raise ValueError("residual query candidate IDs must be non-empty and unique")
        if self.result_count != len(self.results):
            raise ValueError("residual query result count must equal retained summaries")
        if self.status == "success":
            if (
                self.retrieved_at is None
                or self.raw_snapshot_path is None
                or self.content_hash is None
                or self.error is not None
            ):
                raise ValueError("successful residual queries require raw provenance")
        elif not self.error:
            raise ValueError("failed residual queries require an error")
        elif self.results or self.result_count or self.metadata:
            raise ValueError("failed residual queries cannot retain derived results")
        elif (
            self.retrieved_at is not None
            or self.raw_snapshot_path is not None
            or self.content_hash is not None
        ):
            raise ValueError("failed residual queries cannot retain raw provenance")
        expected_query_id = (
            f"{self.service}-"
            f"{hashlib.sha256(self.request_url.encode()).hexdigest()[:20]}"
        )
        if self.query_id != expected_query_id:
            raise ValueError("residual query ID must derive from its service and URL")
        parsed = urlparse(self.request_url)
        allowed_hosts = {
            "geoplateforme_address": "data.geopf.fr",
            "cadastre_parcelle": "apicarto.ign.fr",
            "rnb_address_id": "rnb-api.beta.gouv.fr",
            "rnb_closest_expanded": "rnb-api.beta.gouv.fr",
            "rnb_closest_geocoded": "rnb-api.beta.gouv.fr",
            "rnb_plot": "rnb-api.beta.gouv.fr",
        }
        if parsed.scheme != "https" or parsed.hostname != allowed_hosts[self.service]:
            raise ValueError("residual query URL must use its approved official host")
        if self.raw_snapshot_path is not None and Path(self.raw_snapshot_path).name != (
            f"{self.query_id}.json"
        ):
            raise ValueError("residual raw snapshot filename must derive from its query ID")
        return self


class ResidualCandidateResult(BaseModel):
    """One formerly unresolved candidate and its review-only second-pass disposition."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str
    candidate_name: str
    base_method: Literal["coordinates", "address", "skipped"]
    strategy: Literal[
        "located_gap_recovery",
        "clean_address_geocoding",
        "semantic_site_reuse",
        "manual_review",
    ]
    outcome: Literal["recovered_rnb", "reused_site_evidence", "manual_required"]
    query_ids: list[str] = Field(default_factory=list)
    cleaned_address: str | None = None
    geocoder_suggestions: list[dict[str, Any]] = Field(default_factory=list)
    suggested_latitude: float | None = Field(default=None, ge=-90, le=90)
    suggested_longitude: float | None = Field(default=None, ge=-180, le=180)
    suggested_ban_id: str | None = None
    linked_site_id: str | None = None
    evidence_candidate_ids: list[str] = Field(default_factory=list)
    rnb_ids: list[str] = Field(default_factory=list)
    parcel_ids: list[str] = Field(default_factory=list)
    reason: str

    @model_validator(mode="after")
    def validate_disposition(self) -> ResidualCandidateResult:
        if len(self.query_ids) != len(set(self.query_ids)):
            raise ValueError("candidate residual query IDs must be unique")
        if len(self.rnb_ids) != len(set(self.rnb_ids)):
            raise ValueError("candidate RNB IDs must be unique")
        if self.outcome == "recovered_rnb" and not self.rnb_ids:
            raise ValueError("recovered candidates require at least one RNB ID")
        if self.outcome == "reused_site_evidence" and (
            self.strategy != "semantic_site_reuse"
            or not self.linked_site_id
            or not self.evidence_candidate_ids
            or not self.rnb_ids
        ):
            raise ValueError("reused site evidence requires a site, members, and RNB IDs")
        suggested = (
            self.suggested_latitude,
            self.suggested_longitude,
            self.suggested_ban_id,
        )
        if any(value is not None for value in suggested) and not all(
            value is not None for value in suggested
        ):
            raise ValueError("accepted geocodes require coordinates and a BAN ID together")
        return self


class ResidualEnrichmentManifest(BaseModel):
    """Versioned second-pass manifest covering every unresolved base candidate."""

    model_config = ConfigDict(extra="forbid")

    schema_version: int = Field(ge=1, le=1)
    run_id: str
    source_names: list[str]
    source_documentation_urls: list[str]
    retrieved_at: datetime
    completed_at: datetime
    inventory_path: str
    inventory_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    base_manifest_path: str
    base_manifest_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    expanded_rnb_radius_m: int = Field(ge=51, le=1000)
    geocoder_minimum_score: float = Field(ge=0, le=1)
    unresolved_candidate_count: int = Field(ge=0)
    recovered_rnb_candidate_count: int = Field(ge=0)
    reused_site_candidate_count: int = Field(ge=0)
    manual_review_candidate_count: int = Field(ge=0)
    precise_geocode_candidate_count: int = Field(ge=0)
    request_count: int = Field(ge=0)
    successful_request_count: int = Field(ge=0)
    failed_request_count: int = Field(ge=0)
    candidate_updates_created: int = Field(ge=0, le=0)
    automatic_merge: Literal[False]
    status_claims_created: int = Field(ge=0, le=0)
    candidates: list[ResidualCandidateResult]
    queries: list[ResidualEnrichmentQuery]

    @model_validator(mode="after")
    def validate_counts(self) -> ResidualEnrichmentManifest:
        candidate_ids = [item.candidate_id for item in self.candidates]
        if (
            len(candidate_ids) != self.unresolved_candidate_count
            or len(candidate_ids) != len(set(candidate_ids))
        ):
            raise ValueError("unresolved candidate count and unique records must agree")
        recovered = sum(item.outcome == "recovered_rnb" for item in self.candidates)
        reused = sum(item.outcome == "reused_site_evidence" for item in self.candidates)
        manual = sum(item.outcome == "manual_required" for item in self.candidates)
        if recovered != self.recovered_rnb_candidate_count:
            raise ValueError("recovered RNB count must agree with candidate outcomes")
        if reused != self.reused_site_candidate_count:
            raise ValueError("reused site count must agree with candidate outcomes")
        if manual != self.manual_review_candidate_count:
            raise ValueError("manual review count must agree with candidate outcomes")
        if recovered + reused + manual != self.unresolved_candidate_count:
            raise ValueError("residual candidate outcomes must cover every unresolved candidate")
        precise = sum(item.suggested_ban_id is not None for item in self.candidates)
        if precise != self.precise_geocode_candidate_count:
            raise ValueError("precise geocode count must agree with accepted suggestions")
        if len(self.queries) != self.request_count:
            raise ValueError("residual request count must agree with queries")
        query_ids = [query.query_id for query in self.queries]
        if len(query_ids) != len(set(query_ids)):
            raise ValueError("residual query IDs must be unique")
        if (
            sum(query.status == "success" for query in self.queries)
            != self.successful_request_count
        ):
            raise ValueError("successful residual request count must agree with queries")
        if sum(query.status == "error" for query in self.queries) != self.failed_request_count:
            raise ValueError("failed residual request count must agree with queries")
        known_queries = set(query_ids)
        if any(
            query_id not in known_queries
            for candidate in self.candidates
            for query_id in candidate.query_ids
        ):
            raise ValueError("candidate references an unknown residual query")
        queries_by_id = {query.query_id: query for query in self.queries}
        for candidate in self.candidates:
            referenced = [queries_by_id[item] for item in candidate.query_ids]
            if any(candidate.candidate_id not in query.candidate_ids for query in referenced):
                raise ValueError("candidate residual query does not include that candidate")
            if candidate.strategy in {"semantic_site_reuse", "manual_review"}:
                if candidate.query_ids:
                    raise ValueError("non-network residual strategies cannot reference queries")
                continue
            expected_rnb_ids = sorted(
                {
                    result["rnb_id"]
                    for query in referenced
                    if query.status == "success" and query.service.startswith("rnb_")
                    for result in query.results
                    if result.get("rnb_id")
                }
            )
            if candidate.rnb_ids != expected_rnb_ids:
                raise ValueError("candidate RNB IDs disagree with referenced residual queries")
            expected_outcome = "recovered_rnb" if expected_rnb_ids else "manual_required"
            if candidate.outcome != expected_outcome:
                raise ValueError("candidate outcome disagrees with referenced residual queries")
            geocoder_results = [
                query.results
                for query in referenced
                if query.service == "geoplateforme_address" and query.status == "success"
            ]
            expected_suggestions = geocoder_results[0] if geocoder_results else []
            if candidate.geocoder_suggestions != expected_suggestions:
                raise ValueError("candidate geocoder suggestions disagree with raw query summary")
            if candidate.strategy == "clean_address_geocoding":
                expected_parcel_ids = sorted(
                    {
                        result["properties"]["idu"]
                        for query in referenced
                        if query.status == "success" and query.service == "cadastre_parcelle"
                        for result in query.results
                        if result.get("properties", {}).get("idu")
                    }
                )
                if candidate.parcel_ids != expected_parcel_ids:
                    raise ValueError("address candidate parcels disagree with residual queries")
        return self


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
