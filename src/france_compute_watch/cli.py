"""Command-line interface for France Compute Watch."""

from __future__ import annotations

import csv
import json
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from sqlalchemy import select

from france_compute_watch.administrative.candidate_enrichment import (
    CandidateEnrichmentError,
    collect_candidate_enrichment,
)
from france_compute_watch.administrative.carto import (
    AdministrativeCollectionError,
    collect_api_carto,
)
from france_compute_watch.administrative.casefile_reporting import (
    CasefileReportError,
    write_casefile_report,
)
from france_compute_watch.administrative.casefiles import CasefileBuildError, build_casefiles
from france_compute_watch.administrative.icpe import IcpeCollectionError, collect_icpe
from france_compute_watch.administrative.reporting import (
    AdministrativeReportError,
    write_administrative_report,
    write_candidate_enrichment_report,
    write_icpe_report,
    write_residual_enrichment_report,
    write_sitadel_report,
)
from france_compute_watch.administrative.residual_enrichment import (
    ResidualEnrichmentError,
    collect_residual_enrichment,
)
from france_compute_watch.administrative.sitadel import (
    SitadelCollectionError,
    collect_sitadel,
)
from france_compute_watch.config import get_database_path
from france_compute_watch.dashboard import write_dashboard_html
from france_compute_watch.database import create_database_engine, initialize_database, session_scope
from france_compute_watch.discovery.candidate_importer import (
    CandidateImportError,
    CandidateImportSummary,
    import_candidates,
)
from france_compute_watch.discovery.clustering import build_cluster_inventory
from france_compute_watch.discovery.collectors import (
    CollectionError,
    CollectionResult,
    collect_official_operators,
    collect_osm,
    collect_peeringdb,
)
from france_compute_watch.discovery.gap_queue import (
    GapQueueError,
    build_national_gap_queue_from_files,
)
from france_compute_watch.discovery.jev import (
    JevClient,
    JevError,
    prepare_triage_batch,
    triage_candidates,
    write_audit_json,
)
from france_compute_watch.discovery.matching import candidate_pairs, refresh_project_matches
from france_compute_watch.discovery.monitor import (
    MONITOR_DEFAULT_METHODS,
    MonitorError,
    assess_registry_health,
    build_monitor_digest_markdown,
    load_previous_monitor_state,
    run_source_monitor,
    write_monitor_digest,
    write_monitor_manifest,
)
from france_compute_watch.discovery.ovh import (
    DEFAULT_OVH_EVIDENCE_PACK,
    OvhEvidenceError,
    collect_ovh_evidence_pack,
)
from france_compute_watch.discovery.public_inventories import (
    CatalogCollectionResult,
    collect_datagouv_catalog,
    collect_drieat,
    collect_enrezo,
)
from france_compute_watch.discovery.review_decisions import (
    CandidateReviewDecisionError,
    CandidateReviewSummary,
    apply_candidate_reviews,
)
from france_compute_watch.importers.csv_importer import (
    CsvImportError,
    ImportSummary,
    import_projects_csv,
)
from france_compute_watch.importers.relationship_importer import (
    RelationshipImportError,
    RelationshipImportSummary,
    import_relationships_csv,
)
from france_compute_watch.lifecycle import communication_stage
from france_compute_watch.models import (
    CandidateReviewStatus,
    CapacityRollupPolicy,
    DiscoveryCandidate,
    Project,
    ProjectRelationshipType,
)
from france_compute_watch.reporting import write_markdown_report, write_portfolio_summary_json
from france_compute_watch.repositories import (
    AmbiguousProjectIdError,
    AmbiguousSourceDocumentIdError,
    ProjectNotFoundError,
    ProjectRelationshipError,
    SourceDocumentNotFoundError,
    add_project_relationship,
    get_project_by_id,
    get_source_document_by_id,
    list_projects,
    load_all_project_relationships,
    load_all_projects_with_evidence,
    project_relationship_record,
    resolved_project_record,
)
from france_compute_watch.resolution import resolve_claims
from france_compute_watch.satellite import (
    SatelliteCollectionError,
    collect_satellite_observations,
)
from france_compute_watch.source_registry import (
    DEFAULT_SOURCE_REGISTRY_PATH,
    CollectionMethod,
    DiscoveryCadence,
    SourceRegistryError,
    load_source_registry,
)

app = typer.Typer(
    name="fcw",
    help="Manage the local France Compute Watch evidence database.",
    no_args_is_help=True,
)
console = Console()
error_console = Console(stderr=True)
sources_app = typer.Typer(help="Validate and inspect discovery sources.", no_args_is_help=True)
discover_app = typer.Typer(
    help="Collect public site inventories into quarantine.", no_args_is_help=True
)
admin_app = typer.Typer(
    help="Collect administrative evidence into quarantine.", no_args_is_help=True
)
satellite_app = typer.Typer(
    help="Discover free satellite observations into evidence quarantine.", no_args_is_help=True
)
monitor_app = typer.Typer(
    help="Run recurring, quarantine-only source monitoring and registry health checks.",
    no_args_is_help=True,
)
app.add_typer(sources_app, name="sources")
app.add_typer(discover_app, name="discover")
app.add_typer(admin_app, name="admin")
app.add_typer(satellite_app, name="satellite")
app.add_typer(monitor_app, name="monitor")


def _spreadsheet_safe_record(record: dict[str, object]) -> dict[str, object]:
    """Neutralize formula-like strings in CSV output without changing canonical JSON."""
    safe: dict[str, object] = {}
    for field_name, value in record.items():
        stripped = value.lstrip(" \t\r\n") if isinstance(value, str) else ""
        formula_candidate = stripped.lstrip("'")
        if formula_candidate.startswith(("=", "+", "-", "@")):
            safe[field_name] = f"'{value}"
        else:
            safe[field_name] = value
    return safe


@satellite_app.command("collect")
def collect_satellite_command(
    aoi: Annotated[
        Path,
        typer.Option("--aoi", help="Provenance-bearing monitoring AOI GeoJSON Feature."),
    ],
    output_root: Annotated[
        Path,
        typer.Option(help="Satellite root containing raw/ and inbox/ directories."),
    ] = Path("data/satellite"),
    start: Annotated[str, typer.Option(help="First acquisition date (YYYY-MM-DD).")] = (
        "2015-06-23"
    ),
    end: Annotated[
        str | None,
        typer.Option(help="Last acquisition date (YYYY-MM-DD); defaults to today in UTC."),
    ] = None,
    max_cloud: Annotated[
        float,
        typer.Option("--max-cloud", min=0, max=100, help="Maximum scene cloud cover percent."),
    ] = 20,
    limit: Annotated[int, typer.Option(min=1, max=100)] = 20,
    download_previews: Annotated[
        bool,
        typer.Option("--download-previews", help="Download 1024x768 true-colour AOI crops."),
    ] = False,
) -> None:
    """Collect Sentinel-2 L2A scene metadata and optional free AOI previews."""
    try:
        result = collect_satellite_observations(
            aoi,
            output_root,
            start=start,
            end=end or datetime.now(UTC).date().isoformat(),
            max_cloud=max_cloud,
            limit=limit,
            download_previews=download_previews,
        )
    except SatelliteCollectionError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(
        f"Collected {result.observations} Sentinel-2 observations "
        f"and {result.previews} AOI previews ({result.preview_failures} preview failures)."
    )
    console.print(f"Raw catalog snapshot: {result.raw_path.resolve()}")
    console.print(f"Observation manifest: {result.manifest_path.resolve()}")
    console.print("No canonical project status was changed.")


def _engine_with_schema():
    engine = create_database_engine()
    initialize_database(engine)
    return engine


def _display_import_summary(summary: ImportSummary) -> None:
    table = Table(title="Import summary")
    table.add_column("Metric")
    table.add_column("Count", justify="right")
    values = (
        ("Rows read", summary.rows_read),
        ("Projects created", summary.projects_created),
        ("Projects found", summary.projects_found),
        ("Sources created", summary.sources_created),
        ("Aliases created", summary.aliases_created),
        ("Claims created", summary.claims_created),
        ("Exact duplicates ignored", summary.duplicates_ignored),
        ("Invalid rows", summary.invalid_rows),
        ("Potential duplicates", len(summary.potential_duplicates)),
        ("Status updates", len(summary.status_updates)),
        ("Field updates", len(summary.field_updates)),
    )
    for label, value in values:
        table.add_row(label, str(value))
    console.print(table)
    if summary.dry_run:
        console.print("Dry run complete; no changes were saved.")
    for error in summary.errors:
        error_console.print(f"Row {error.row_number}: {error.message}")
    for duplicate in summary.potential_duplicates:
        console.print(
            f"Potential duplicate: {duplicate.imported_name!r} and "
            f"{duplicate.existing_name!r} ({duplicate.existing_id[:8]}, "
            f"score {duplicate.score:.0%}) — {duplicate.explanation}"
        )
    for update in summary.status_updates:
        console.print(
            f"Status updated: {update.project_name!r} ({update.project_id[:8]}) "
            f"{update.previous_status} → {update.resolved_status}"
        )
    for update in summary.field_updates:
        console.print(
            f"Field updated: {update.project_name!r} ({update.project_id[:8]}) "
            f"{update.field_name}: {update.previous_value!r} → {update.resolved_value!r}"
        )


def _load_source_registry_or_exit(path: Path):
    try:
        return load_source_registry(path)
    except SourceRegistryError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error


def _display_collection_result(result: CollectionResult) -> None:
    console.print(
        f"{result.source_name}: {result.candidates} candidates, "
        f"{result.excluded_inactive} source records excluded."
    )
    console.print(f"Raw snapshot: {result.raw_path.resolve()}")
    console.print(f"Candidate file: {result.candidate_path.resolve()}")


def _display_catalog_collection_result(result: CatalogCollectionResult) -> None:
    console.print(
        f"data.gouv catalog: {result.datasets} datasets across {result.queries} queries; "
        f"{result.new_datasets} new, {result.changed_datasets} changed, "
        f"{result.missing_datasets} missing since the previous manifest."
    )
    console.print(f"Raw snapshot: {result.raw_path.resolve()}")
    console.print(f"Monitoring manifest: {result.manifest_path.resolve()}")


@admin_app.command("collect-carto")
def collect_carto_command(
    inventory: Annotated[
        Path, typer.Option("--inventory", help="Campus-aware cluster review JSON.")
    ] = Path("reports/france_data_center_cluster_review.json"),
    output_root: Annotated[
        Path, typer.Option(help="Administrative root containing raw/ and inbox/ directories.")
    ] = Path("data/administrative"),
    layers: Annotated[
        str,
        typer.Option(
            help=(
                "Comma-separated API Carto layers: cadastre_parcelle, gpu_zone_urba, "
                "gpu_prescription_surf, gpu_info_surf, gpu_assiette_sup_s."
            )
        ),
    ] = "cadastre_parcelle,gpu_zone_urba",
    limit: Annotated[int, typer.Option(min=1, max=1000)] = 50,
) -> None:
    """Archive parcel and planning features for priority site proposals."""
    selected_layers = tuple(item.strip() for item in layers.split(",") if item.strip())
    try:
        result = collect_api_carto(
            inventory,
            output_root,
            layers=selected_layers,
            limit=limit,
        )
    except AdministrativeCollectionError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(
        f"API Carto: {result.clusters} clusters, {result.queries} queries, "
        f"{result.successful_queries} successful, {result.failed_queries} failed, "
        f"{result.features} features."
    )
    console.print(f"Administrative manifest: {result.manifest_path.resolve()}")
    console.print("No canonical projects, claims, or operational statuses were changed.")


@admin_app.command("enrich-candidates")
def enrich_candidates_command(
    inventory: Annotated[
        Path, typer.Option("--inventory", help="Complete candidate cluster inventory JSON.")
    ] = Path("reports/france_data_center_cluster_review_with_public_inventories.json"),
    output_root: Annotated[
        Path, typer.Option(help="Administrative root containing raw/ and inbox/ directories.")
    ] = Path("data/administrative"),
    rnb_radius_m: Annotated[
        int, typer.Option("--rnb-radius", min=0, max=1000, help="RNB point radius in metres.")
    ] = 50,
    rnb_min_address_score: Annotated[
        float,
        typer.Option(
            "--min-address-score",
            min=0,
            max=1,
            help="Minimum BAN score used by the RNB address endpoint.",
        ),
    ] = 0.8,
    request_interval: Annotated[
        float,
        typer.Option(
            "--request-interval",
            min=0,
            help="Minimum delay in seconds between public API requests.",
        ),
    ] = 0.2,
    checkpoint_every: Annotated[
        int,
        typer.Option(
            "--checkpoint-every",
            min=1,
            help="Persist the resumable manifest after this many requests.",
        ),
    ] = 25,
    resume_manifest: Annotated[
        Path | None,
        typer.Option(
            "--resume-manifest",
            help="Existing candidate enrichment manifest; retries only unfinished requests.",
        ),
    ] = None,
) -> None:
    """Archive RNB building and cadastre parcel context for every candidate."""

    def display_progress(done: int, total: int) -> None:
        if done == total or done % 100 == 0:
            console.print(f"Enrichment progress: {done}/{total} requests processed.")

    try:
        result = collect_candidate_enrichment(
            inventory,
            output_root,
            rnb_radius_m=rnb_radius_m,
            rnb_min_address_score=rnb_min_address_score,
            request_interval=request_interval,
            checkpoint_every=checkpoint_every,
            resume_manifest=resume_manifest,
            progress=display_progress,
        )
    except CandidateEnrichmentError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(
        f"Candidate enrichment: {result.candidates} candidates in "
        f"{result.query_groups} deduplicated query groups; {result.successful_requests}/"
        f"{result.requests} requests succeeded and {result.failed_requests} failed."
    )
    console.print(
        f"RNB matches: {result.rnb_matched_candidates} candidates; "
        f"parcel matches: {result.parcel_matched_candidates} candidates."
    )
    console.print(f"Candidate enrichment manifest: {result.manifest_path.resolve()}")
    console.print("No candidate coordinates, canonical projects, claims, or statuses were changed.")


@admin_app.command("report")
def administrative_report_command(
    manifest: Annotated[Path, typer.Argument(help="Administrative enrichment manifest JSON.")],
    output: Annotated[Path, typer.Option("--output", help="Destination Markdown report.")] = Path(
        "reports/api_carto_administrative_enrichment.md"
    ),
) -> None:
    """Write a review report without promoting administrative features to claims."""
    try:
        write_administrative_report(manifest, output)
    except AdministrativeReportError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(f"Administrative review report written to {output.resolve()}")


@admin_app.command("report-candidate-enrichment")
def candidate_enrichment_report_command(
    manifest: Annotated[Path, typer.Argument(help="Candidate enrichment manifest JSON.")],
    output: Annotated[Path, typer.Option("--output", help="Destination Markdown report.")] = Path(
        "reports/CANDIDATE_ENRICHMENT_REVIEW.md"
    ),
) -> None:
    """Write a verified RNB and cadastre whole-inventory review report."""
    try:
        write_candidate_enrichment_report(manifest, output)
    except AdministrativeReportError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(f"Candidate enrichment review written to {output.resolve()}")


@admin_app.command("refine-candidate-gaps")
def refine_candidate_gaps_command(
    inventory: Annotated[
        Path, typer.Option("--inventory", help="Complete candidate cluster inventory JSON.")
    ] = Path("reports/france_data_center_cluster_review_with_public_inventories.json"),
    base_manifest: Annotated[
        Path,
        typer.Option(
            "--base-manifest",
            help="Completed whole-inventory candidate enrichment manifest.",
        ),
    ] = Path("data/administrative/inbox/candidate-enrichment.json"),
    output_root: Annotated[
        Path, typer.Option(help="Administrative root containing raw/ and inbox/ directories.")
    ] = Path("data/administrative"),
    expanded_rnb_radius_m: Annotated[
        int,
        typer.Option(
            "--expanded-rnb-radius",
            min=51,
            max=1000,
            help="Single fallback RNB radius for unresolved source coordinates.",
        ),
    ] = 150,
    geocoder_minimum_score: Annotated[
        float,
        typer.Option(
            "--geocoder-min-score",
            min=0,
            max=1,
            help="Minimum precise housenumber score allowed to drive downstream lookups.",
        ),
    ] = 0.7,
    request_interval: Annotated[
        float,
        typer.Option(
            "--request-interval",
            min=0,
            help="Minimum delay in seconds between public API requests.",
        ),
    ] = 0.1,
) -> None:
    """Refine every unresolved candidate with free official public services."""

    def display_progress(done: int) -> None:
        if done % 25 == 0:
            console.print(f"Residual enrichment progress: {done} requests processed.")

    try:
        result = collect_residual_enrichment(
            inventory,
            base_manifest,
            output_root,
            expanded_rnb_radius_m=expanded_rnb_radius_m,
            geocoder_minimum_score=geocoder_minimum_score,
            request_interval=request_interval,
            progress=display_progress,
        )
    except ResidualEnrichmentError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(
        f"Residual enrichment: {result.unresolved_candidates} unresolved candidates; "
        f"{result.recovered_rnb_candidates} direct RNB suggestions, "
        f"{result.reused_site_candidates} semantic-site evidence reuses, and "
        f"{result.manual_review_candidates} still manual."
    )
    console.print(
        f"Requests: {result.successful_requests}/{result.requests} succeeded; "
        f"{result.failed_requests} failed."
    )
    console.print(f"Residual enrichment manifest: {result.manifest_path.resolve()}")
    console.print("No candidate coordinates, canonical projects, claims, or statuses were changed.")


@admin_app.command("report-residual-enrichment")
def residual_enrichment_report_command(
    manifest: Annotated[Path, typer.Argument(help="Residual enrichment manifest JSON.")],
    output: Annotated[Path, typer.Option("--output", help="Destination Markdown report.")] = Path(
        "reports/RESIDUAL_CANDIDATE_ENRICHMENT_REVIEW.md"
    ),
) -> None:
    """Write a verified review report for the complete residual pass."""
    try:
        write_residual_enrichment_report(manifest, output)
    except AdministrativeReportError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(f"Residual candidate review written to {output.resolve()}")


@admin_app.command("collect-icpe")
def collect_icpe_command(
    inventory: Annotated[
        Path, typer.Option("--inventory", help="Campus-aware cluster review JSON.")
    ] = Path("reports/france_data_center_cluster_review.json"),
    output_root: Annotated[
        Path, typer.Option(help="Administrative root containing raw/ and inbox/ directories.")
    ] = Path("data/administrative"),
    limit: Annotated[int, typer.Option(min=1, max=1000)] = 50,
    threshold: Annotated[
        int, typer.Option(min=0, max=100, help="Minimum explainable ICPE review score.")
    ] = 45,
    maximum_distance_m: Annotated[
        float, typer.Option(min=1, max=10000, help="Maximum distance to a site evidence point.")
    ] = 1000,
) -> None:
    """Snapshot the public ICPE CSV and retain nearby review matches."""
    try:
        result = collect_icpe(
            inventory,
            output_root,
            limit=limit,
            match_threshold=threshold,
            maximum_distance_m=maximum_distance_m,
        )
    except IcpeCollectionError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(
        f"Géorisques ICPE: {result.rows} rows, {result.matches} review matches across "
        f"{result.matched_clusters} clusters."
    )
    console.print(f"Raw ICPE snapshot: {result.raw_path.resolve()}")
    console.print(f"ICPE review manifest: {result.manifest_path.resolve()}")
    console.print("No data-center operational-status claims were created.")


@admin_app.command("report-icpe")
def icpe_report_command(
    manifest: Annotated[Path, typer.Argument(help="Géorisques ICPE review manifest JSON.")],
    output: Annotated[Path, typer.Option("--output", help="Destination Markdown report.")] = Path(
        "reports/georisques_icpe_administrative_enrichment.md"
    ),
) -> None:
    """Write an ICPE review report with explicit status boundaries."""
    try:
        write_icpe_report(manifest, output)
    except AdministrativeReportError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(f"ICPE review report written to {output.resolve()}")


@admin_app.command("collect-sitadel")
def collect_sitadel_command(
    carto_manifest: Annotated[
        Path,
        typer.Option(
            "--carto-manifest",
            help="API Carto manifest providing cadastral commune and parcel context.",
        ),
    ],
    inventory: Annotated[
        Path, typer.Option("--inventory", help="Campus-aware cluster review JSON.")
    ] = Path("reports/france_data_center_cluster_review.json"),
    output_root: Annotated[
        Path, typer.Option(help="Administrative root containing raw/ and inbox/ directories.")
    ] = Path("data/administrative"),
    limit: Annotated[int, typer.Option(min=1, max=1000)] = 50,
    threshold: Annotated[
        int, typer.Option(min=0, max=100, help="Minimum explainable SITADEL review score.")
    ] = 45,
) -> None:
    """Snapshot commune-filtered SITADEL authorizations and retain review matches."""
    try:
        result = collect_sitadel(
            inventory,
            carto_manifest,
            output_root,
            limit=limit,
            match_threshold=threshold,
        )
    except SitadelCollectionError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(
        f"SITADEL {result.millesime}: {result.filtered_rows} commune-filtered rows, "
        f"{result.matches} review matches across {result.matched_clusters} clusters."
    )
    console.print(f"Raw SITADEL snapshot: {result.raw_csv_path.resolve()}")
    console.print(f"SITADEL review manifest: {result.manifest_path.resolve()}")
    console.print("No construction, completion, or operational-status claims were created.")


@admin_app.command("report-sitadel")
def sitadel_report_command(
    manifest: Annotated[Path, typer.Argument(help="SITADEL review manifest JSON.")],
    output: Annotated[Path, typer.Option("--output", help="Destination Markdown report.")] = Path(
        "reports/sitadel_administrative_enrichment.md"
    ),
) -> None:
    """Write a SITADEL review report with explicit lifecycle-event boundaries."""
    try:
        write_sitadel_report(manifest, output)
    except AdministrativeReportError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(f"SITADEL review report written to {output.resolve()}")


@admin_app.command("build-casefiles")
def build_casefiles_command(
    carto_manifest: Annotated[
        Path, typer.Option("--carto-manifest", help="Validated API Carto manifest JSON.")
    ],
    icpe_manifest: Annotated[
        Path, typer.Option("--icpe-manifest", help="Validated Géorisques ICPE manifest JSON.")
    ],
    sitadel_manifest: Annotated[
        Path, typer.Option("--sitadel-manifest", help="Validated SITADEL manifest JSON.")
    ],
    inventory: Annotated[
        Path, typer.Option("--inventory", help="Campus-aware cluster review JSON.")
    ] = Path("reports/france_data_center_cluster_review.json"),
    output: Annotated[
        Path, typer.Option("--output", help="Destination casefile manifest JSON.")
    ] = Path("reports/france_data_center_administrative_casefiles.json"),
) -> None:
    """Join coherent administrative snapshots into non-canonical site casefiles."""
    try:
        result = build_casefiles(
            inventory,
            carto_manifest,
            icpe_manifest,
            sitadel_manifest,
            output,
        )
    except CasefileBuildError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(
        f"Administrative casefiles: {result.casefiles} casefiles, "
        f"{result.evidence_records} deduplicated evidence records, "
        f"{result.shared_records} shared administrative records."
    )
    console.print(f"Casefile manifest: {result.manifest_path.resolve()}")
    console.print("No canonical claims or automatic site merges were created.")


@admin_app.command("report-casefiles")
def report_casefiles_command(
    manifest: Annotated[Path, typer.Argument(help="Administrative casefile manifest JSON.")],
    output: Annotated[Path, typer.Option("--output", help="Destination Markdown report.")] = Path(
        "reports/ADMINISTRATIVE_EVIDENCE_CASEFILES.md"
    ),
) -> None:
    """Write a hash-verified casefile review report."""
    try:
        write_casefile_report(manifest, output)
    except CasefileReportError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(f"Administrative casefile report written to {output.resolve()}")


def _run_collector(collector, output_root: Path) -> None:
    try:
        result = collector(output_root)
    except CollectionError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    _display_collection_result(result)


@discover_app.command("peeringdb")
def discover_peeringdb(
    output_root: Annotated[
        Path, typer.Option(help="Discovery root containing raw/ and inbox/ directories.")
    ] = Path("data/discovery"),
) -> None:
    """Collect French PeeringDB facilities into quarantine."""
    _run_collector(collect_peeringdb, output_root)


@discover_app.command("osm")
def discover_osm(
    output_root: Annotated[
        Path, typer.Option(help="Discovery root containing raw/ and inbox/ directories.")
    ] = Path("data/discovery"),
) -> None:
    """Collect active-tagged French OSM data-center objects into quarantine."""
    _run_collector(collect_osm, output_root)


@discover_app.command("enrezo")
def discover_enrezo(
    output_root: Annotated[
        Path, typer.Option(help="Discovery root containing raw/ and inbox/ directories.")
    ] = Path("data/discovery"),
) -> None:
    """Collect the national Cerema EnRezo layer into quarantine."""
    _run_collector(collect_enrezo, output_root)


@discover_app.command("drieat-idf")
def discover_drieat(
    output_root: Annotated[
        Path, typer.Option(help="Discovery root containing raw/ and inbox/ directories.")
    ] = Path("data/discovery"),
) -> None:
    """Collect the DRIEAT Île-de-France data-center layer into quarantine."""
    _run_collector(collect_drieat, output_root)


@discover_app.command("datagouv-catalog")
def discover_datagouv_catalog(
    output_root: Annotated[
        Path, typer.Option(help="Discovery root containing raw/ and state/ directories.")
    ] = Path("data/discovery"),
    previous_manifest: Annotated[
        Path | None,
        typer.Option(
            "--previous-manifest",
            help="Prior catalog manifest used to report new, changed, and missing datasets.",
        ),
    ] = None,
) -> None:
    """Archive data.gouv catalog searches without creating site candidates."""
    try:
        result = collect_datagouv_catalog(
            output_root,
            previous_manifest_path=previous_manifest,
        )
    except CollectionError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    _display_catalog_collection_result(result)
    console.print("Catalog metadata was monitored; no site candidates were created.")


@discover_app.command("national")
def discover_national(
    output_root: Annotated[
        Path,
        typer.Option(help="Discovery root containing raw/, inbox/, and state/ directories."),
    ] = Path("data/discovery"),
) -> None:
    """Collect EnRezo, DRIEAT, and the data.gouv catalog monitoring snapshot."""
    _run_collector(collect_enrezo, output_root)
    _run_collector(collect_drieat, output_root)
    try:
        catalog = collect_datagouv_catalog(output_root)
    except CollectionError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    _display_catalog_collection_result(catalog)
    console.print("No canonical claims or automatic site merges were created.")


@discover_app.command("all")
def discover_all(
    output_root: Annotated[
        Path, typer.Option(help="Discovery root containing raw/ and inbox/ directories.")
    ] = Path("data/discovery"),
) -> None:
    """Collect all built-in site inventories sequentially into quarantine."""
    for collector in (
        collect_peeringdb,
        collect_osm,
        collect_official_operators,
        collect_enrezo,
        collect_drieat,
    ):
        _run_collector(collector, output_root)
    try:
        catalog = collect_datagouv_catalog(output_root)
    except CollectionError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    _display_catalog_collection_result(catalog)
    console.print("No canonical claims or automatic site merges were created.")


@discover_app.command("operators")
def discover_operators(
    output_root: Annotated[
        Path, typer.Option(help="Discovery root containing raw/ and inbox/ directories.")
    ] = Path("data/discovery"),
) -> None:
    """Collect five priority official operator portfolios into quarantine."""
    _run_collector(collect_official_operators, output_root)


@discover_app.command("ovh")
def discover_ovh(
    evidence_pack: Annotated[
        Path,
        typer.Option(
            "--evidence-pack",
            help="Manually sourced OVHcloud facility-code evidence JSON.",
        ),
    ] = DEFAULT_OVH_EVIDENCE_PACK,
    output_root: Annotated[
        Path, typer.Option(help="Discovery root containing raw/ and inbox/ directories.")
    ] = Path("data/discovery"),
) -> None:
    """Normalize an offline OVHcloud evidence pack without scraping its website."""
    try:
        result = collect_ovh_evidence_pack(evidence_pack, output_root)
    except OvhEvidenceError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    _display_collection_result(result)
    console.print(
        "No OVHcloud website was scraped. Facility codes remain review leads, not "
        "operational claims."
    )


def _display_candidate_import_summary(summary: CandidateImportSummary) -> None:
    table = Table(title="Candidate import summary")
    table.add_column("Metric")
    table.add_column("Count", justify="right")
    for label, value in (
        ("Rows read", summary.rows_read),
        ("Candidates created", summary.candidates_created),
        ("Candidates refreshed", summary.candidates_updated),
        ("Snapshots created", summary.snapshots_created),
        ("Unchanged snapshots", summary.snapshots_unchanged),
    ):
        table.add_row(label, str(value))
    console.print(table)
    if summary.dry_run:
        console.print("Dry run complete; no changes were saved.")


@app.command("import-candidates")
def import_candidates_command(
    path: Annotated[Path, typer.Argument(help="Normalized candidate JSON file.")],
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Validate without saving.")] = False,
) -> None:
    """Import quarantined source records without creating canonical projects."""
    engine = _engine_with_schema()
    try:
        with session_scope(engine) as session:
            summary = import_candidates(session, path, dry_run=dry_run)
    except CandidateImportError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    _display_candidate_import_summary(summary)


def _display_candidate_review_summary(summary: CandidateReviewSummary) -> None:
    table = Table(title="Candidate review summary")
    table.add_column("Metric")
    table.add_column("Count", justify="right")
    for label, value in (
        ("Decisions read", summary.decisions_read),
        ("Candidates updated", summary.candidates_updated),
        ("Candidates unchanged", summary.candidates_unchanged),
    ):
        table.add_row(label, str(value))
    console.print(table)
    if summary.dry_run:
        console.print("Dry run complete; no changes were saved.")


@app.command("apply-candidate-reviews")
def apply_candidate_reviews_command(
    manifest: Annotated[Path, typer.Argument(help="Hash-bound review decision manifest JSON.")],
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Validate without saving.")] = False,
) -> None:
    """Record reviewed queue fields without promoting candidates to canonical evidence."""
    engine = _engine_with_schema()
    try:
        with session_scope(engine) as session:
            summary = apply_candidate_reviews(session, manifest, dry_run=dry_run)
    except CandidateReviewDecisionError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    _display_candidate_review_summary(summary)


@app.command("duplicates")
def duplicates_command(
    threshold: Annotated[float, typer.Option(min=0, max=100, help="Minimum review score.")] = 45,
    limit: Annotated[int, typer.Option(min=1, max=10000)] = 200,
    output_format: Annotated[
        str, typer.Option("--format", help="Output format: table or json.")
    ] = "table",
) -> None:
    """Score cross-source candidate pairs and hints against existing projects."""
    normalized_format = output_format.casefold()
    if normalized_format not in {"table", "json"}:
        error_console.print("Duplicate output format must be 'table' or 'json'.")
        raise typer.Exit(code=2)
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        project_match_count = refresh_project_matches(session)
        pairs = candidate_pairs(session, threshold=threshold)[:limit]
        if normalized_format == "json":
            console.print_json(
                data={
                    "threshold": threshold,
                    "project_match_hints": project_match_count,
                    "pair_count": len(pairs),
                    "pairs": [
                        {
                            "score": pair.match.score,
                            "left": {
                                "id": pair.left.id,
                                "source": pair.left.source_name,
                                "external_id": pair.left.source_external_id,
                                "name": pair.left.raw_name,
                            },
                            "right": {
                                "id": pair.right.id,
                                "source": pair.right.source_name,
                                "external_id": pair.right.source_external_id,
                                "name": pair.right.raw_name,
                            },
                            "conflicts": list(pair.conflicts),
                            "explanation": pair.match.explanation,
                        }
                        for pair in pairs
                    ],
                }
            )
            return
        table = Table(title="Cross-source candidate pairs")
        table.add_column("Score", justify="right")
        table.add_column("Left")
        table.add_column("Right")
        table.add_column("Signals", overflow="fold")
        for pair in pairs:
            table.add_row(
                f"{pair.match.score:.0f}",
                f"{pair.left.source_name}: {pair.left.raw_name}",
                f"{pair.right.source_name}: {pair.right.raw_name}",
                (
                    f"conflicts: {', '.join(pair.conflicts)}; {pair.match.explanation}"
                    if pair.conflicts
                    else pair.match.explanation
                ),
            )
        console.print(table)
        console.print(
            f"{len(pairs)} pairs shown; {project_match_count} candidates have an existing-project "
            "match hint. No records were merged."
        )


@app.command("triage-candidates")
def triage_candidates_command(
    output: Annotated[
        Path, typer.Option("--output", help="New immutable Jev shadow-audit JSON file.")
    ],
    status: Annotated[
        str, typer.Option(help="Candidate review status to triage.")
    ] = CandidateReviewStatus.NEW.value,
    limit: Annotated[int, typer.Option(min=1, max=10000)] = 100,
    prepare_only: Annotated[
        bool,
        typer.Option(
            "--prepare-only",
            help="Write requests without an API key or network calls.",
        ),
    ] = False,
    as_of: Annotated[
        str | None,
        typer.Option(
            "--as-of",
            help="Audit timestamp in ISO 8601; defaults to the current UTC time.",
        ),
    ] = None,
) -> None:
    """Classify quarantined candidates with Jev without changing database records."""
    try:
        selected_status = CandidateReviewStatus(status)
    except ValueError as error:
        error_console.print(f"Unknown candidate review status: {status}")
        raise typer.Exit(code=2) from error
    try:
        generated_at = datetime.fromisoformat(as_of.replace("Z", "+00:00")) if as_of else None
        if generated_at is not None and generated_at.tzinfo is None:
            raise ValueError("timestamp must include a timezone")
    except ValueError as error:
        error_console.print(f"Invalid --as-of timestamp: {as_of}")
        raise typer.Exit(code=2) from error

    try:
        if output.exists():
            raise JevError(f"Jev audit already exists: {output}")
        engine = _engine_with_schema()
        with session_scope(engine) as session:
            if prepare_only:
                audit = prepare_triage_batch(
                    session,
                    status=selected_status,
                    limit=limit,
                    generated_at=generated_at,
                )
            else:
                audit = triage_candidates(
                    session,
                    client=JevClient.from_environment(),
                    status=selected_status,
                    limit=limit,
                    generated_at=generated_at,
                )
        write_audit_json(output, audit)
    except JevError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    console.print(
        f"Wrote {len(audit['candidates'])} Jev shadow triage records to {output.resolve()}. "
        "No canonical projects, claims, candidate reviews, or statuses were changed."
    )


@app.command("cluster-candidates")
def cluster_candidates_command(
    output: Annotated[
        Path, typer.Option("--output", help="Destination JSON review inventory.")
    ] = Path("reports/france_data_center_cluster_review.json"),
    priority_limit: Annotated[
        int, typer.Option(min=1, max=10000, help="Number of priority site proposals to retain.")
    ] = 50,
    include_rejected: Annotated[
        bool, typer.Option("--include-rejected", help="Include rejected source records.")
    ] = False,
    as_of: Annotated[
        str | None,
        typer.Option(
            "--as-of",
            help="Assessment timestamp; defaults to the newest candidate observation.",
        ),
    ] = None,
) -> None:
    """Build review-only Campus -> Site -> Building proximity proposals."""
    try:
        parsed_as_of = datetime.fromisoformat(as_of.replace("Z", "+00:00")) if as_of else None
    except ValueError as error:
        raise typer.BadParameter("must be an ISO 8601 date-time", param_hint="--as-of") from error
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        refresh_project_matches(session)
        statement = select(DiscoveryCandidate).order_by(
            DiscoveryCandidate.source_name,
            DiscoveryCandidate.source_external_id,
        )
        if not include_rejected:
            statement = statement.where(
                DiscoveryCandidate.review_status != CandidateReviewStatus.REJECTED
            )
        candidates = list(session.scalars(statement).all())
        inventory_as_of = parsed_as_of or max(
            (candidate.last_seen_at for candidate in candidates),
            default=datetime(1970, 1, 1, tzinfo=UTC),
        )
        inventory = build_cluster_inventory(candidates, now=inventory_as_of)
        inventory["priority_sites"] = inventory["priority_sites"][:priority_limit]
        inventory["summary"]["priority_site_count"] = len(inventory["priority_sites"])

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(inventory, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    summary = inventory["summary"]
    console.print(
        f"Built {summary['campus_proposal_count']} campus, "
        f"{summary['site_proposal_count']} site, and "
        f"{summary['building_proposal_count']} building proximity proposals from "
        f"{summary['candidate_count']} candidates."
    )
    console.print(
        f"Wrote {summary['priority_site_count']} priority site proposals to {output.resolve()}. "
        "No candidates or canonical projects were merged."
    )


@app.command("build-national-gap-queue")
def build_national_gap_queue_command(
    inventory: Annotated[
        Path,
        typer.Option("--inventory", help="Frozen pre-import cluster inventory JSON."),
    ],
    candidate_files: Annotated[
        list[Path] | None,
        typer.Option(
            "--candidate-file",
            help="Verified EnRezo or DRIEAT candidate envelope; repeat for each source.",
        ),
    ] = None,
    output: Annotated[
        Path, typer.Option("--output", help="Destination national gap queue JSON.")
    ] = Path("reports/france_data_center_national_gap_queue.json"),
    max_distance_m: Annotated[
        float,
        typer.Option(
            "--max-distance-m",
            min=1,
            max=10000,
            help="Maximum distance to pre-existing evidence before a row enters the gap queue.",
        ),
    ] = 500,
    as_of: Annotated[
        str | None,
        typer.Option("--as-of", help="Deterministic report timestamp in ISO 8601 format."),
    ] = None,
) -> None:
    """Compare new national reference records with an explicit pre-import baseline."""
    try:
        parsed_as_of = datetime.fromisoformat(as_of.replace("Z", "+00:00")) if as_of else None
    except ValueError as error:
        raise typer.BadParameter("must be an ISO 8601 date-time", param_hint="--as-of") from error
    try:
        report = build_national_gap_queue_from_files(
            inventory,
            candidate_files or [],
            max_distance_m=max_distance_m,
            now=parsed_as_of,
        )
    except GapQueueError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = report["summary"]
    console.print(
        f"National review queue: {summary['review_queue_count']} source records beyond the "
        f"150 m site band; {summary['gap_count']} are beyond {max_distance_m:g} m, "
        f"{summary['unlocated_count']} are unlocated."
    )
    console.print(f"Gap queue written to {output.resolve()}")
    console.print("No candidates, canonical claims, or site records were merged.")


@app.command("export-candidates")
def export_candidates_command(
    output_format: Annotated[
        str, typer.Option("--format", help="Export format: csv or json.")
    ] = "csv",
    output: Annotated[Path, typer.Option("--output", help="Destination file.")] = Path(
        "reports/france_data_center_candidates.csv"
    ),
) -> None:
    """Export the source-specific review queue with provenance and match hints."""
    normalized_format = output_format.casefold()
    if normalized_format not in {"csv", "json"}:
        error_console.print("Candidate export format must be 'csv' or 'json'.")
        raise typer.Exit(code=2)
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        refresh_project_matches(session)
        candidates = list(
            session.scalars(
                select(DiscoveryCandidate).order_by(
                    DiscoveryCandidate.source_name,
                    DiscoveryCandidate.source_external_id,
                )
            ).all()
        )
        records = [
            {
                "id": candidate.id,
                "raw_name": candidate.raw_name,
                "raw_operator": candidate.raw_operator,
                "raw_address": candidate.raw_address,
                "raw_city": candidate.raw_city,
                "postal_code": candidate.postal_code,
                "latitude": candidate.latitude,
                "longitude": candidate.longitude,
                "source_name": candidate.source_name,
                "source_external_id": candidate.source_external_id,
                "source_url": candidate.source_url,
                "source_record_status": candidate.source_record_status,
                "source_updated_at": candidate.source_updated_at.isoformat()
                if candidate.source_updated_at
                else None,
                "discovered_at": candidate.discovered_at.isoformat(),
                "last_seen_at": candidate.last_seen_at.isoformat(),
                "review_status": candidate.review_status.value,
                "possible_match_project_id": candidate.possible_match_project_id,
                "possible_match_project_name": candidate.possible_match_project.canonical_name
                if candidate.possible_match_project
                else None,
                "dedupe_score": candidate.dedupe_score,
                "snapshot_count": len(candidate.snapshots),
                "review_notes": candidate.review_notes,
            }
            for candidate in candidates
        ]
    output.parent.mkdir(parents=True, exist_ok=True)
    if normalized_format == "json":
        output.write_text(
            json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    else:
        fieldnames = (
            list(records[0])
            if records
            else [
                "id",
                "raw_name",
                "raw_operator",
                "raw_address",
                "raw_city",
                "postal_code",
                "latitude",
                "longitude",
                "source_name",
                "source_external_id",
                "source_url",
                "source_record_status",
                "source_updated_at",
                "discovered_at",
                "last_seen_at",
                "review_status",
                "possible_match_project_id",
                "possible_match_project_name",
                "dedupe_score",
                "snapshot_count",
                "review_notes",
            ]
        )
        with output.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(_spreadsheet_safe_record(record) for record in records)
    console.print(f"Exported {len(records)} candidates to {output.resolve()}")


@app.command("review-candidates")
def review_candidates(
    status: Annotated[
        str, typer.Option(help="Review status to display.")
    ] = CandidateReviewStatus.NEW.value,
    limit: Annotated[int, typer.Option(min=1, max=1000)] = 100,
) -> None:
    """Review candidate leads interactively without automatic canonical imports."""
    try:
        selected_status = CandidateReviewStatus(status)
    except ValueError as error:
        error_console.print(f"Unknown candidate review status: {status}")
        raise typer.Exit(code=2) from error
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        refresh_project_matches(session)
        candidates = list(
            session.scalars(
                select(DiscoveryCandidate)
                .where(DiscoveryCandidate.review_status == selected_status)
                .order_by(
                    DiscoveryCandidate.dedupe_score.desc().nullslast(),
                    DiscoveryCandidate.source_name,
                    DiscoveryCandidate.raw_name,
                )
                .limit(limit)
            ).all()
        )
        if not candidates:
            console.print(f"No candidates with status {selected_status.value!r}.")
            return
        for candidate in candidates:
            match = candidate.possible_match_project
            console.print(
                Panel(
                    "\n".join(
                        (
                            f"Operator: {candidate.raw_operator or 'Unknown'}",
                            f"Address: {candidate.raw_address or 'Unknown'}",
                            f"City/postal: {candidate.raw_city or 'Unknown'} / "
                            f"{candidate.postal_code or 'Unknown'}",
                            f"Coordinates: {candidate.latitude}, {candidate.longitude}",
                            f"Source: {candidate.source_name} — {candidate.source_url}",
                            f"Potential match: "
                            f"{match.canonical_name if match else 'None'} "
                            f"({candidate.dedupe_score or 0:.0f}%)",
                        )
                    ),
                    title=candidate.raw_name,
                )
            )
            action = (
                typer.prompt("[V] Validate [M] Mark duplicate [R] Reject [S] Skip").strip().lower()
            )
            if action == "v":
                candidate.review_status = CandidateReviewStatus.VALIDATED
            elif action == "m":
                candidate.review_status = (
                    CandidateReviewStatus.PROBABLE_DUPLICATE
                    if match
                    else CandidateReviewStatus.NEEDS_RESEARCH
                )
                if not match:
                    candidate.possible_match_project_id = None
                    candidate.dedupe_score = None
            elif action == "r":
                candidate.review_status = CandidateReviewStatus.REJECTED
                candidate.possible_match_project_id = None
                candidate.dedupe_score = None
            elif action != "s":
                console.print("Unknown action; candidate skipped.")
        session.flush()


@sources_app.command("validate")
def validate_sources(
    path: Annotated[Path, typer.Argument(help="Path to the source registry YAML file.")] = (
        DEFAULT_SOURCE_REGISTRY_PATH
    ),
) -> None:
    """Validate source registry structure and scheduling metadata."""
    registry = _load_source_registry_or_exit(path)
    enabled = sum(source.enabled for source in registry.sources)
    console.print(
        f"Source registry is valid: {len(registry.sources)} sources, {enabled} enabled, "
        f"version {registry.version}."
    )


@sources_app.command("list")
def list_sources(
    path: Annotated[Path, typer.Option(help="Path to the source registry YAML file.")] = (
        DEFAULT_SOURCE_REGISTRY_PATH
    ),
    enabled_only: Annotated[
        bool, typer.Option("--enabled-only", help="Show only enabled sources.")
    ] = False,
    source_type: Annotated[str | None, typer.Option(help="Filter by an exact source type.")] = None,
    output_format: Annotated[
        str, typer.Option("--format", help="Output format: table or json.")
    ] = "table",
) -> None:
    """List discovery sources in stable scheduling order."""
    registry = _load_source_registry_or_exit(path)
    normalized_format = output_format.casefold()
    if normalized_format not in {"table", "json"}:
        error_console.print("Source output format must be 'table' or 'json'.")
        raise typer.Exit(code=2)

    selected_type = None
    if source_type:
        from france_compute_watch.models import SourceType

        try:
            selected_type = SourceType(source_type)
        except ValueError as error:
            error_console.print(f"Unknown source type: {source_type}")
            raise typer.Exit(code=2) from error

    sources = registry.selected_sources(enabled_only=enabled_only, source_type=selected_type)
    if normalized_format == "json":
        console.print_json(
            data={
                "version": registry.version,
                "updated_at": registry.updated_at.isoformat(),
                "sources": [source.model_dump(mode="json") for source in sources],
            }
        )
        return

    table = Table(title="Discovery sources")
    table.add_column("Priority", justify="right")
    table.add_column("ID")
    table.add_column("Publisher")
    table.add_column("Type")
    table.add_column("Method")
    table.add_column("Cadence")
    table.add_column("Enabled")
    for source in sources:
        table.add_row(
            str(source.priority),
            source.id,
            source.publisher,
            source.source_type.value,
            source.collection_method.value,
            source.cadence.value,
            "Yes" if source.enabled else "No",
        )
    console.print(table)


@app.command()
def init() -> None:
    """Create local directories and initialize the SQLite schema."""
    for directory in (
        "data/config",
        "data/inbox",
        "data/raw",
        "data/processed",
        "data/discovery/inbox",
        "data/discovery/raw",
        "data/discovery/state",
        "reports",
    ):
        Path(directory).mkdir(parents=True, exist_ok=True)
    engine = create_database_engine()
    initialize_database(engine)
    console.print(f"Database initialized at {get_database_path().resolve()}")


@app.command("import-projects")
def import_projects(
    path: Annotated[Path, typer.Argument(help="Path to an evidence-bearing CSV file.")],
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Validate without saving.")] = False,
    strict: Annotated[
        bool, typer.Option("--strict", help="Abort the complete import on any invalid row.")
    ] = False,
) -> None:
    """Import project, source, and claim records from CSV."""
    engine = _engine_with_schema()
    try:
        with session_scope(engine) as session:
            summary = import_projects_csv(session, path, dry_run=dry_run, strict=strict)
    except CsvImportError as error:
        if error.summary:
            _display_import_summary(error.summary)
        error_console.print(f"Import failed: {error}")
        raise typer.Exit(code=1) from error
    _display_import_summary(summary)


def _display_relationship_import_summary(summary: RelationshipImportSummary) -> None:
    console.print(
        f"Rows: {summary.rows_read}; created: {summary.relationships_created}; "
        f"duplicates: {summary.duplicates_ignored}; invalid: {summary.invalid_rows}; "
        f"dry run: {'yes' if summary.dry_run else 'no'}."
    )
    for error in summary.errors:
        error_console.print(error)


@app.command("import-relationships")
def import_relationships_command(
    path: Annotated[Path, typer.Argument(help="Path to a canonical relationship CSV file.")],
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Validate without saving.")] = False,
    strict: Annotated[
        bool, typer.Option("--strict", help="Abort the complete import on any invalid row.")
    ] = False,
) -> None:
    """Import source-backed relationships through stable project names and source URLs."""
    engine = _engine_with_schema()
    try:
        with session_scope(engine) as session:
            summary = import_relationships_csv(session, path, dry_run=dry_run, strict=strict)
    except RelationshipImportError as error:
        if error.summary:
            _display_relationship_import_summary(error.summary)
        error_console.print(f"Relationship import failed: {error}")
        raise typer.Exit(code=1) from error
    _display_relationship_import_summary(summary)


@app.command("list-projects")
def list_projects_command(
    status: Annotated[str | None, typer.Option(help="Filter by exact project status.")] = None,
    operator: Annotated[str | None, typer.Option(help="Filter by operator name.")] = None,
    municipality: Annotated[str | None, typer.Option(help="Filter by municipality.")] = None,
    limit: Annotated[int, typer.Option(min=1, max=10000)] = 100,
) -> None:
    """List projects and their resolved IT power."""
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        projects = list_projects(
            session,
            status=status,
            operator=operator,
            municipality=municipality,
            limit=limit,
        )
        table = Table(title="Projects", padding=(0, 0))
        table.add_column("ID", width=8, no_wrap=True)
        table.add_column("Name", min_width=14, overflow="fold")
        table.add_column("Operator", min_width=8, overflow="fold")
        table.add_column("Municipality", min_width=8, overflow="fold")
        table.add_column("Stage", min_width=8, overflow="fold")
        table.add_column("Status", min_width=8, overflow="fold")
        table.add_column("IT MW", min_width=5, overflow="fold")
        table.add_column("Verified", min_width=8, overflow="fold")
        table.add_column("Conflict", width=8, no_wrap=True)
        for project in projects:
            announced = resolve_claims(project.claims, "announced_it_mw")
            estimated = resolve_claims(project.claims, "estimated_it_mw")
            selected = announced if announced.best else estimated
            power = str(selected.best.value) if selected.best else "Unknown"
            if selected is estimated and estimated.best:
                power = f"{power} estimated"
            has_any_conflict = any(
                resolve_claims(project.claims, field_name).has_conflict
                for field_name in {claim.field_name for claim in project.claims}
            )
            table.add_row(
                project.id[:8],
                project.canonical_name,
                project.operator_name or "—",
                project.municipality or "—",
                communication_stage(project.current_status).display_name,
                project.current_status.value,
                power,
                project.last_verified_at.date().isoformat()
                if project.last_verified_at
                else "Never",
                "Yes" if has_any_conflict else "No",
            )
        console.print(table)


def _project_or_exit(session, identifier: str) -> Project:
    try:
        return get_project_by_id(session, identifier)
    except ProjectNotFoundError as error:
        error_console.print(f"No project matches {identifier!r}.")
        raise typer.Exit(code=1) from error
    except AmbiguousProjectIdError as error:
        error_console.print(f"Project identifier {identifier!r} is ambiguous.")
        raise typer.Exit(code=1) from error


def _source_or_exit(session, identifier: str):
    try:
        return get_source_document_by_id(session, identifier)
    except SourceDocumentNotFoundError as error:
        error_console.print(f"No source document matches {identifier!r}.")
        raise typer.Exit(code=1) from error
    except AmbiguousSourceDocumentIdError as error:
        error_console.print(f"Source document identifier {identifier!r} is ambiguous.")
        raise typer.Exit(code=1) from error


def _relationship_date_or_exit(value: str | None, option_name: str) -> date | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        error_console.print(f"{option_name} must use YYYY-MM-DD format.")
        raise typer.Exit(code=2) from error


@app.command("add-relationship")
def add_relationship_command(
    parent_id: Annotated[str, typer.Argument(help="Parent project ID or unique prefix.")],
    child_id: Annotated[str, typer.Argument(help="Child project ID or unique prefix.")],
    relationship_type: Annotated[
        ProjectRelationshipType,
        typer.Option("--type", help="Directed relationship type."),
    ],
    capacity_rollup_policy: Annotated[
        CapacityRollupPolicy,
        typer.Option(help="How this edge affects portfolio capacity totals."),
    ],
    source_id: Annotated[
        str,
        typer.Option(help="Supporting source-document ID or unique prefix."),
    ],
    quoted_evidence: Annotated[
        str | None,
        typer.Option(help="Exact source excerpt supporting this relationship."),
    ] = None,
    confidence: Annotated[float, typer.Option(min=0, max=1)] = 0.5,
    valid_from: Annotated[
        str | None, typer.Option(help="Validity start date (YYYY-MM-DD).")
    ] = None,
    valid_until: Annotated[str | None, typer.Option(help="Validity end date (YYYY-MM-DD).")] = None,
    analyst_notes: Annotated[str | None, typer.Option(help="Analyst context.")] = None,
) -> None:
    """Add one source-backed directed relationship between canonical projects."""
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        parent = _project_or_exit(session, parent_id)
        child = _project_or_exit(session, child_id)
        source = _source_or_exit(session, source_id)
        try:
            relationship, created = add_project_relationship(
                session,
                parent=parent,
                child=child,
                relationship_type=relationship_type,
                capacity_rollup_policy=capacity_rollup_policy,
                source_document=source,
                quoted_evidence=quoted_evidence,
                confidence=confidence,
                valid_from=_relationship_date_or_exit(valid_from, "--valid-from"),
                valid_until=_relationship_date_or_exit(valid_until, "--valid-until"),
                analyst_notes=analyst_notes,
            )
        except ProjectRelationshipError as error:
            error_console.print(str(error))
            raise typer.Exit(code=1) from error
    action = "created" if created else "already exists"
    console.print(f"Relationship {action}: {relationship.id}")


@app.command()
def show(
    project_id: Annotated[str, typer.Argument(help="Full project ID or unique prefix.")],
) -> None:
    """Show a project, its resolved values, competing claims, and provenance."""
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        project = _project_or_exit(session, project_id)
        console.print(
            Panel(
                "\n".join(
                    (
                        f"ID: {project.id}",
                        f"Operator: {project.operator_name or 'Unknown'}",
                        f"Owner: {project.owner_name or 'Unknown'}",
                        f"Municipality: {project.municipality or 'Unknown'}",
                        f"Scope: {project.scope_type.value}",
                        "Communication stage: "
                        f"{communication_stage(project.current_status).display_name}",
                        f"Status: {project.current_status.value}",
                        f"Last verified: {project.last_verified_at or 'Never'}",
                    )
                ),
                title=project.canonical_name,
            )
        )
        if project.aliases:
            console.print("Aliases: " + ", ".join(alias.alias for alias in project.aliases))

        relationships_table = Table(title="Project relationships")
        for heading in ("Direction", "Related project", "Type", "Capacity policy", "Source"):
            relationships_table.add_column(heading)
        for relationship in project.parent_relationships:
            relationships_table.add_row(
                "Parent",
                relationship.parent.canonical_name,
                relationship.relationship_type.value,
                relationship.capacity_rollup_policy.value,
                relationship.source_document.title,
            )
        for relationship in project.child_relationships:
            relationships_table.add_row(
                "Child",
                relationship.child.canonical_name,
                relationship.relationship_type.value,
                relationship.capacity_rollup_policy.value,
                relationship.source_document.title,
            )
        console.print(relationships_table)
        for relationship in project.parent_relationships:
            console.print(
                f"Parent: {relationship.parent.canonical_name} "
                f"({relationship.relationship_type.value})"
            )
        for relationship in project.child_relationships:
            console.print(
                f"Child: {relationship.child.canonical_name} "
                f"({relationship.relationship_type.value})"
            )

        claims_table = Table(title="Resolved claims and competing evidence")
        for heading in ("Field", "Selected value", "Score", "Conflict", "Competing values"):
            claims_table.add_column(heading)
        for field_name in sorted({claim.field_name for claim in project.claims}):
            resolved = resolve_claims(project.claims, field_name)
            if not resolved.best:
                continue
            competing = ", ".join(str(item.value) for item in resolved.competing) or "—"
            claims_table.add_row(
                field_name,
                str(resolved.best.value),
                f"{resolved.best.score:.1f}",
                "Yes" if resolved.has_conflict else "No",
                competing,
            )
        console.print(claims_table)

        evidence_table = Table(title="Claim evidence", padding=(0, 0))
        evidence_table.add_column("Field", overflow="fold")
        evidence_table.add_column("Value", overflow="fold")
        evidence_table.add_column("Source", overflow="fold")
        evidence_table.add_column("Confidence")
        evidence_table.add_column("Quoted evidence", min_width=16, overflow="fold")
        for claim in sorted(project.claims, key=lambda item: (item.field_name, item.created_at)):
            resolved = resolve_claims([claim], claim.field_name)
            value = resolved.best.value if resolved.best else "—"
            evidence_table.add_row(
                claim.field_name,
                str(value),
                claim.source_document.title,
                f"{claim.confidence:.0%}",
                claim.quoted_evidence or "—",
            )
        console.print(evidence_table)

        sources_table = Table(title="Sources")
        sources_table.add_column("ID")
        sources_table.add_column("Publisher", min_width=12, overflow="fold")
        sources_table.add_column("Title", min_width=18, overflow="fold")
        sources_table.add_column("Published")
        sources_table.add_column("Primary")
        sources_table.add_column("URL", overflow="fold")
        sources = {claim.source_document.id: claim.source_document for claim in project.claims}
        for source in sources.values():
            sources_table.add_row(
                source.id[:8],
                source.publisher,
                source.title,
                source.published_at.isoformat() if source.published_at else "Unknown",
                "Yes" if source.is_primary else "No",
                source.url or "—",
            )
        console.print(sources_table)

        observations_table = Table(title="Observations")
        for heading in ("Date", "Type", "Status", "Progress", "Description"):
            observations_table.add_column(heading)
        for observation in project.observations:
            observations_table.add_row(
                observation.observed_at.isoformat(),
                observation.observation_type.value,
                observation.observed_status or "—",
                f"{observation.progress_percent:g}%"
                if observation.progress_percent is not None
                else "—",
                observation.description,
            )
        console.print(observations_table)


@app.command("export")
def export_projects(
    output_format: Annotated[
        str, typer.Option("--format", help="Export format: csv or json.")
    ] = "json",
    output: Annotated[Path, typer.Option("--output", help="Destination file.")] = Path(
        "reports/france_compute_watch.json"
    ),
) -> None:
    """Export projects with resolved values and explicit conflict flags."""
    normalized_format = output_format.casefold()
    if normalized_format not in {"csv", "json"}:
        error_console.print("Export format must be 'csv' or 'json'.")
        raise typer.Exit(code=2)
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        records = [
            resolved_project_record(project) for project in load_all_projects_with_evidence(session)
        ]
    output.parent.mkdir(parents=True, exist_ok=True)
    if normalized_format == "json":
        output.write_text(
            json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    else:
        fieldnames = list(resolved_project_record_keys())
        with output.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(_spreadsheet_safe_record(record) for record in records)
    console.print(f"Exported {len(records)} projects to {output.resolve()}")


@app.command("export-relationships")
def export_relationships_command(
    output_format: Annotated[
        str, typer.Option("--format", help="Export format: csv or json.")
    ] = "json",
    output: Annotated[Path, typer.Option("--output", help="Destination file.")] = Path(
        "reports/france_compute_watch_relationships.json"
    ),
) -> None:
    """Export canonical project relationships with their source provenance."""
    normalized_format = output_format.casefold()
    if normalized_format not in {"csv", "json"}:
        error_console.print("Relationship export format must be 'csv' or 'json'.")
        raise typer.Exit(code=2)
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        records = [
            project_relationship_record(relationship)
            for relationship in load_all_project_relationships(session)
        ]
    output.parent.mkdir(parents=True, exist_ok=True)
    if normalized_format == "json":
        output.write_text(
            json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    else:
        fieldnames = list(project_relationship_record_keys())
        with output.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
            writer.writeheader()
            writer.writerows(_spreadsheet_safe_record(record) for record in records)
    console.print(f"Exported {len(records)} project relationships to {output.resolve()}")


def project_relationship_record_keys() -> tuple[str, ...]:
    """Return stable canonical-relationship CSV columns."""
    return (
        "id",
        "parent_project_id",
        "parent_project_name",
        "child_project_id",
        "child_project_name",
        "relationship_type",
        "capacity_rollup_policy",
        "source_document_id",
        "source_title",
        "source_url",
        "source_content_hash",
        "quoted_evidence",
        "confidence",
        "valid_from",
        "valid_until",
        "analyst_notes",
    )


def resolved_project_record_keys() -> tuple[str, ...]:
    """Return stable CSV export columns."""
    return (
        "id",
        "canonical_name",
        "country",
        "region",
        "department",
        "municipality",
        "address",
        "latitude",
        "longitude",
        "operator_name",
        "owner_name",
        "developer_name",
        "scope_type",
        "communication_stage",
        "current_status",
        "last_verified_at",
        "announced_it_mw",
        "announced_total_mw",
        "estimated_it_mw",
        "announced_it_mw_conflict",
        "announced_total_mw_conflict",
        "estimated_it_mw_conflict",
        "has_conflict",
    )


@monitor_app.command("registry-health")
def monitor_registry_health_command(
    registry_path: Annotated[
        Path,
        typer.Option("--registry", help="Path to the discovery source registry YAML."),
    ] = DEFAULT_SOURCE_REGISTRY_PATH,
    as_of: Annotated[
        str | None,
        typer.Option("--as-of", help="Reference date (YYYY-MM-DD); defaults to today UTC."),
    ] = None,
    warn_days: Annotated[
        int,
        typer.Option("--warn-days", min=0, help="Warn when review_after is within this many days."),
    ] = 30,
    output_format: Annotated[
        str,
        typer.Option("--format", help="Output format: table or json."),
    ] = "table",
) -> None:
    """Check source registry coverage and overdue or upcoming review_after dates."""
    normalized_format = output_format.casefold()
    if normalized_format not in {"table", "json"}:
        error_console.print("Output format must be 'table' or 'json'.")
        raise typer.Exit(code=2)
    try:
        reference_date = date.fromisoformat(as_of) if as_of else None
    except ValueError as error:
        error_console.print(f"Invalid --as-of date: {as_of}")
        raise typer.Exit(code=2) from error
    try:
        registry = load_source_registry(registry_path)
        health = assess_registry_health(registry, as_of=reference_date, warn_days=warn_days)
    except (SourceRegistryError, MonitorError) as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error

    if normalized_format == "json":
        console.print(json.dumps(health, indent=2, ensure_ascii=False))
        return

    table = Table(title=f"Registry health (v{health['registry_version']} as of {health['as_of']})")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_row("Total sources", str(health["total_sources"]))
    table.add_row("Enabled sources", str(health["enabled_sources"]))
    table.add_row("Disabled sources", str(health["disabled_sources"]))
    table.add_row("Overdue review_after", str(len(health["overdue_review"])))
    table.add_row(f"Due within {warn_days} days", str(len(health["due_soon_review"])))
    console.print(table)
    for item in health["overdue_review"]:
        error_console.print(
            f"OVERDUE: {item['id']} (review_after {item['review_after']}, "
            f"{abs(item['days_remaining'])}d overdue)"
        )
    for item in health["due_soon_review"]:
        console.print(
            f"DUE SOON: {item['id']} (review_after {item['review_after']}, "
            f"{item['days_remaining']}d remaining)"
        )


@monitor_app.command("run")
def monitor_run_command(
    registry_path: Annotated[
        Path,
        typer.Option("--registry", help="Path to the discovery source registry YAML."),
    ] = DEFAULT_SOURCE_REGISTRY_PATH,
    output_root: Annotated[
        Path,
        typer.Option(help="Quarantine root containing raw/ and state/ directories."),
    ] = Path("data/discovery"),
    cadence: Annotated[
        str | None,
        typer.Option("--cadence", help="Filter by cadence: daily, weekly, or monthly."),
    ] = None,
    priority_min: Annotated[
        int,
        typer.Option("--priority-min", min=1, max=5, help="Minimum source priority (1-5)."),
    ] = 1,
    method: Annotated[
        list[str] | None,
        typer.Option("--method", help="Collection method filter (rss, webpage). Repeatable."),
    ] = None,
    source_id: Annotated[
        list[str] | None,
        typer.Option("--source-id", help="Specific source id to monitor. Repeatable."),
    ] = None,
    previous_state: Annotated[
        Path | None,
        typer.Option("--previous-state", help="Prior monitor manifest JSON for diffing."),
    ] = None,
    output: Annotated[
        Path | None,
        typer.Option("--output", help="Destination path for the immutable monitor manifest JSON."),
    ] = None,
    digest_output: Annotated[
        Path | None,
        typer.Option("--digest-output", help="Optional destination path for the Markdown digest."),
    ] = None,
    as_of: Annotated[
        str | None,
        typer.Option("--as-of", help="Explicit UTC ISO-8601 timestamp for reproducible runs."),
    ] = None,
    dry_run: Annotated[
        bool,
        typer.Option("--dry-run", help="Plan monitored sources without performing network calls."),
    ] = False,
) -> None:
    """Poll enabled registry sources into quarantine and report only verified changes."""
    try:
        selected_cadence = DiscoveryCadence(cadence) if cadence else None
    except ValueError as error:
        error_console.print(f"Unknown cadence: {cadence}")
        raise typer.Exit(code=2) from error
    try:
        selected_methods = (
            tuple(CollectionMethod(item) for item in method) if method else MONITOR_DEFAULT_METHODS
        )
    except ValueError as error:
        error_console.print(f"Unknown collection method: {error}")
        raise typer.Exit(code=2) from error
    try:
        generated_at = datetime.fromisoformat(as_of.replace("Z", "+00:00")) if as_of else None
        if generated_at is not None and generated_at.tzinfo is None:
            raise ValueError("timestamp must include a timezone")
    except ValueError as error:
        error_console.print(f"Invalid --as-of timestamp: {as_of}")
        raise typer.Exit(code=2) from error

    try:
        registry = load_source_registry(registry_path)
        baseline = load_previous_monitor_state(previous_state) if previous_state else None
        timestamp = (generated_at or datetime.now(UTC)).astimezone(UTC)
        stamp = timestamp.strftime("%Y%m%dT%H%M%SZ")
        manifest_path = output or (output_root / "state" / f"monitor-run-{stamp}.json")
        if manifest_path.exists():
            raise MonitorError(f"Monitor manifest already exists: {manifest_path}")
        if digest_output is not None and digest_output.exists():
            raise MonitorError(f"Monitor digest already exists: {digest_output}")

        manifest = run_source_monitor(
            registry,
            output_root=output_root,
            cadence=selected_cadence,
            priority_min=priority_min,
            methods=selected_methods,
            source_ids=tuple(source_id) if source_id else None,
            previous_state=baseline,
            generated_at=timestamp,
            dry_run=dry_run,
        )
        write_monitor_manifest(manifest_path, manifest)
        if digest_output is not None:
            write_monitor_digest(digest_output, build_monitor_digest_markdown(manifest))
    except (SourceRegistryError, MonitorError) as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error

    summary = manifest["summary"]
    console.print(
        f"Monitor run complete: {summary['sources_checked']}/{summary['sources_selected']} "
        f"checked, {summary['sources_changed']} changed, {summary['sources_failed']} failed, "
        f"{summary['new_rss_items']} new RSS leads, "
        f"{summary['new_matching_links']} new matching links."
    )
    console.print(f"Manifest written to {manifest_path.resolve()}")
    if digest_output is not None:
        console.print(f"Digest written to {digest_output.resolve()}")
    console.print("No canonical project, source, or claim was changed.")


@app.command("export-summary")
def export_summary_command(
    output: Annotated[
        Path, typer.Option("--output", help="Portfolio summary JSON destination.")
    ] = Path("reports/portfolio_summary.json"),
) -> None:
    """Export a scope-aware portfolio funnel and regulatory-friction JSON summary."""
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        projects = list(load_all_projects_with_evidence(session))
        summary = write_portfolio_summary_json(projects, output)
    console.print(
        f"Exported portfolio summary for {summary['totals']['projects']} projects "
        f"to {output.resolve()}"
    )


@app.command("build-dashboard")
def build_dashboard_command(
    output: Annotated[
        Path, typer.Option("--output", help="Static HTML dashboard destination.")
    ] = Path("dashboard/index.html"),
) -> None:
    """Build the self-contained Kroalist editorial dashboard HTML from canonical evidence."""
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        projects = list(load_all_projects_with_evidence(session))
        payload = write_dashboard_html(projects, output)
    console.print(
        f"Built static dashboard for {payload['summary']['totals']['projects']} projects "
        f"at {output.resolve()}"
    )


@app.command()
def report(
    output: Annotated[Path, typer.Option("--output", help="Markdown report destination.")] = Path(
        "reports/france_compute_watch.md"
    ),
) -> None:
    """Generate a Markdown portfolio report."""
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        projects = list(load_all_projects_with_evidence(session))
        write_markdown_report(projects, output)
    console.print(f"Report written to {output.resolve()}")


if __name__ == "__main__":
    app()
