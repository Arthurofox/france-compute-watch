"""Offline tests for deterministic administrative casefile consolidation."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from france_compute_watch.administrative.casefile_catalog import shared_administrative_records
from france_compute_watch.administrative.casefile_reporting import CasefileReportError, _safe_link
from france_compute_watch.administrative.casefile_schemas import CasefileManifest
from france_compute_watch.administrative.casefiles import (
    CasefileBuildError,
    build_casefiles,
    write_casefile_report,
)
from france_compute_watch.administrative.sitadel import (
    SITADEL_COLUMNS,
    SITADEL_DATAFILE_URL,
    SITADEL_NON_RESIDENTIAL_RID,
)
from france_compute_watch.cli import app

runner = CliRunner()


def _write_json(path: Path, value: dict[str, Any]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    return path


def _write_snapshot(path: Path, content: bytes) -> tuple[str, str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return str(path), hashlib.sha256(content).hexdigest()


def _csv_bytes(fieldnames: list[str] | tuple[str, ...], rows: list[dict[str, str]]) -> bytes:
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=fieldnames, delimiter=";", lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def _fictional_inputs(tmp_path: Path) -> dict[str, Path]:
    inventory_path = _write_json(
        tmp_path / "clusters.json",
        {
            "schema_version": 1,
            "sites": [
                {"id": "site-alpha", "candidate_ids": ["candidate-alpha"]},
                {"id": "site-beta", "candidate_ids": ["candidate-beta"]},
            ],
            "candidates": [],
            "priority_sites": [
                {
                    "site_id": "site-alpha",
                    "campus_id": "campus-fictional",
                    "priority_score": 80,
                    "member_candidate_ids": ["candidate-alpha"],
                    "source_families": ["official_operator", "peeringdb"],
                    "status_assessment": {
                        "status": "operational_probable",
                        "rationale": "Fictional inventory-only rationale.",
                    },
                    "conflicts": [
                        "inventory suggests probable operation while linked project status is: "
                        "planning"
                    ],
                    "research_gaps": ["direct operational proof missing"],
                    "evidence": [
                        {
                            "name": "Fictional Alpha DC",
                            "operator": "Fictional Operator",
                            "address": "1 Example Road",
                            "latitude": 48.0,
                            "longitude": 2.0,
                            "source_family": "official_operator",
                            "source_url": "https://example.invalid/operator/alpha",
                        },
                        {
                            "name": "Fictional Alpha Facility",
                            "operator": "Fictional Operator",
                            "address": "1 Example Road",
                            "latitude": 48.0,
                            "longitude": 2.0,
                            "source_family": "peeringdb",
                            "source_url": "https://example.invalid/inventory/alpha",
                        },
                    ],
                },
                {
                    "site_id": "site-beta",
                    "campus_id": "campus-fictional",
                    "priority_score": 60,
                    "member_candidate_ids": ["candidate-beta"],
                    "source_families": ["openstreetmap"],
                    "status_assessment": {
                        "status": "unknown",
                        "rationale": "Fictional single-source rationale.",
                    },
                    "conflicts": [],
                    "research_gaps": ["operator identity not independently confirmed"],
                    "evidence": [
                        {
                            "name": "Fictional Beta Building",
                            "operator": None,
                            "latitude": 48.0,
                            "longitude": 2.0,
                            "source_family": "openstreetmap",
                            "source_url": "https://example.invalid/map/beta",
                        }
                    ],
                },
            ],
        },
    )
    inventory_hash = hashlib.sha256(inventory_path.read_bytes()).hexdigest()

    parcel_feature = {
        "feature_id": "parcel.fictional",
        "properties": {
            "idu": "99999000AB0123",
            "code_insee": "99999",
            "section": "AB",
            "numero": "0123",
        },
        "geometry_hash": None,
    }
    zone_feature = {
        "feature_id": "zone.fictional",
        "properties": {"typezone": "UX"},
        "geometry_hash": None,
    }

    def carto_cluster(site_id: str, priority_score: int) -> dict[str, Any]:
        site_zone_feature = {**zone_feature, "feature_id": f"zone.{site_id}"}
        raw_parcel_feature = {
            "type": "Feature",
            "id": parcel_feature["feature_id"],
            "properties": parcel_feature["properties"],
            "geometry": None,
        }
        raw_zone_feature = {
            "type": "Feature",
            "id": site_zone_feature["feature_id"],
            "properties": site_zone_feature["properties"],
            "geometry": None,
        }
        parcel_path, parcel_hash = _write_snapshot(
            tmp_path / "raw" / f"{site_id}-parcel.json",
            json.dumps({"type": "FeatureCollection", "features": [raw_parcel_feature]}).encode(),
        )
        zone_path, zone_hash = _write_snapshot(
            tmp_path / "raw" / f"{site_id}-zone.json",
            json.dumps({"type": "FeatureCollection", "features": [raw_zone_feature]}).encode(),
        )
        return {
            "site_id": site_id,
            "campus_id": "campus-fictional",
            "priority_score": priority_score,
            "candidate_source_urls": [f"https://example.invalid/{site_id}"],
            "skipped_reason": None,
            "queries": [
                {
                    "layer": "cadastre_parcelle",
                    "endpoint": "/api/cadastre/parcelle",
                    "request_url": f"https://example.invalid/carto/{site_id}/parcel",
                    "latitude": 48.0,
                    "longitude": 2.0,
                    "candidate_ids": [f"candidate-{site_id}"],
                    "retrieved_at": "2026-07-16T12:00:00Z",
                    "raw_snapshot_path": parcel_path,
                    "content_hash": parcel_hash,
                    "feature_count": 1,
                    "features": [parcel_feature],
                    "error": None,
                },
                {
                    "layer": "gpu_zone_urba",
                    "endpoint": "/api/gpu/zone-urba",
                    "request_url": f"https://example.invalid/carto/{site_id}/zone",
                    "latitude": 48.0,
                    "longitude": 2.0,
                    "candidate_ids": [f"candidate-{site_id}"],
                    "retrieved_at": "2026-07-16T12:00:00Z",
                    "raw_snapshot_path": zone_path,
                    "content_hash": zone_hash,
                    "feature_count": 1,
                    "features": [site_zone_feature],
                    "error": None,
                },
            ],
        }

    carto_path = _write_json(
        tmp_path / "api-carto.json",
        {
            "schema_version": 1,
            "run_id": "fictional-carto-run",
            "source_name": "api-carto-ign",
            "source_documentation_urls": ["https://example.invalid/carto-docs"],
            "retrieved_at": "2026-07-16T12:00:00Z",
            "cluster_inventory_path": str(inventory_path),
            "cluster_inventory_hash": inventory_hash,
            "requested_layers": ["cadastre_parcelle", "gpu_zone_urba"],
            "cluster_count": 2,
            "query_count": 4,
            "successful_query_count": 4,
            "failed_query_count": 0,
            "feature_count": 4,
            "status_claims_created": 0,
            "clusters": [carto_cluster("site-alpha", 80), carto_cluster("site-beta", 60)],
        },
    )

    icpe_record = {
        "code_aiot": "AIOT-FICTIONAL-001",
        "name": "Fictional Operator",
        "distance_m": 0.0,
        "match_score": 90,
        "match_signals": ["within 50 m", "operator family matches", "address matches"],
        "municipality": "Exampleville",
        "postal_code": "99999",
        "address": "1 Example Road",
        "regime": "Autorisation",
        "seveso": "Non Seveso",
        "industry": "1",
        "authorization_headings": "2910",
        "registration_headings": None,
        "declaration_headings": None,
        "modified_at": "2026-07-01",
        "last_inspection_at": None,
        "source_url": "https://example.invalid/icpe/AIOT-FICTIONAL-001",
        "status_interpretation": (
            "This status applies to the named regulated installation only and is not a "
            "data-center operational-status claim."
        ),
    }
    proximity_record = {
        **icpe_record,
        "match_score": 50,
        "match_signals": ["within 50 m"],
    }
    icpe_fields = [
        "code_aiot",
        "x",
        "y",
        "code_epsg",
        "nom_ets",
        "commune",
        "cd_postal",
        "adresse",
        "lib_regime",
        "lib_seveso",
        "industrie",
        "rubriques_autorisation",
        "rubriques_enregistrement",
        "rubriques_declaration",
        "date_modification",
        "derniere_inspection",
        "url_fiche",
    ]
    icpe_snapshot_path, icpe_snapshot_hash = _write_snapshot(
        tmp_path / "raw" / "icpe.csv",
        _csv_bytes(
            icpe_fields,
            [
                {
                    "code_aiot": "AIOT-FICTIONAL-001",
                    "x": "2.0",
                    "y": "48.0",
                    "code_epsg": "4326",
                    "nom_ets": "Fictional Operator",
                    "commune": "Exampleville",
                    "cd_postal": "99999",
                    "adresse": "1 Example Road",
                    "lib_regime": "Autorisation",
                    "lib_seveso": "Non Seveso",
                    "industrie": "1",
                    "rubriques_autorisation": "2910",
                    "rubriques_enregistrement": "",
                    "rubriques_declaration": "",
                    "date_modification": "2026-07-01",
                    "derniere_inspection": "",
                    "url_fiche": "https://example.invalid/icpe/AIOT-FICTIONAL-001",
                }
            ],
        ),
    )
    icpe_path = _write_json(
        tmp_path / "icpe.json",
        {
            "schema_version": 1,
            "run_id": "fictional-icpe-run",
            "source_name": "georisques-icpe",
            "source_documentation_url": "https://example.invalid/icpe-docs",
            "download_url": "https://example.invalid/icpe.csv",
            "retrieved_at": "2026-07-16T12:05:00Z",
            "cluster_inventory_path": str(inventory_path),
            "cluster_inventory_hash": inventory_hash,
            "raw_snapshot_path": icpe_snapshot_path,
            "raw_content_hash": icpe_snapshot_hash,
            "row_count": 1,
            "geocoded_row_count": 1,
            "cluster_count": 2,
            "matched_cluster_count": 2,
            "match_count": 2,
            "match_threshold": 45,
            "maximum_distance_m": 1000,
            "status_claims_created": 0,
            "clusters": [
                {
                    "site_id": "site-alpha",
                    "campus_id": "campus-fictional",
                    "priority_score": 80,
                    "records": [icpe_record],
                },
                {
                    "site_id": "site-beta",
                    "campus_id": "campus-fictional",
                    "priority_score": 60,
                    "records": [proximity_record],
                },
            ],
        },
    )

    sitadel_record = {
        "permit_type": "PC",
        "permit_number": "PC-FICTIONAL-001",
        "project_state_code": "4",
        "match_score": 100,
        "match_signals": [
            "exact cadastral parcel AB-123",
            "applicant operator family matches",
            "terrain address matches",
        ],
        "commune_code": "99999",
        "applicant_name": "Fictional Operator",
        "applicant_siren": "000000000",
        "applicant_siret": "00000000000000",
        "terrain_address": "1 Example Road 99999",
        "parcels": ["AB-123"],
        "authorization_date": "2025-01-10",
        "work_start_date": "2025-04-15",
        "completion_date": None,
        "deposit_year": "2024",
        "project_nature": "Fictional technical building",
        "primary_destination": "INDUSTRIE",
        "non_residential_surfaces_m2": {"industrial": "1000"},
        "source_url": SITADEL_DATAFILE_URL,
        "source_record_locator": "2026-07:99999:PC:PC-FICTIONAL-001",
        "status_interpretation": (
            "Authorization, DOC, and DAACT dates describe the named planning authorization. "
            "They require identity and scope review and do not prove commercial operation."
        ),
    }
    parcel_only_record = {
        **sitadel_record,
        "match_score": 60,
        "match_signals": ["exact cadastral parcel AB-123"],
    }
    sitadel_metadata_path, sitadel_metadata_hash = _write_snapshot(
        tmp_path / "raw" / "sitadel-metadata.json",
        json.dumps(
            {
                "rid": SITADEL_NON_RESIDENTIAL_RID,
                "title": "Fictional authorizations",
                "millesime": "2026-07",
                "rows": 2,
                "columns": [{"name": column} for column in SITADEL_COLUMNS],
            }
        ).encode(),
    )
    sitadel_row = {column: "" for column in SITADEL_COLUMNS}
    sitadel_row.update(
        {
            "COMM": "99999",
            "TYPE_DAU": "PC",
            "NUM_DAU": "PC-FICTIONAL-001",
            "ETAT_DAU": "4",
            "DATE_REELLE_AUTORISATION": "2025-01-10",
            "DATE_REELLE_DOC": "2025-04-15",
            "AN_DEPOT": "2024",
            "DENOM_DEM": "Fictional Operator",
            "SIREN_DEM": "000000000",
            "SIRET_DEM": "00000000000000",
            "ADR_NUM_TER": "1",
            "ADR_LIBVOIE_TER": "Example Road",
            "ADR_CODPOST_TER": "99999",
            "SEC_CADASTRE1": "AB",
            "NUM_CADASTRE1": "123",
            "NATURE_PROJET_COMPLETEE": "Fictional technical building",
            "DESTINATION_PRINCIPALE": "INDUSTRIE",
            "SURF_IND_CREEE": "1000",
        }
    )
    sitadel_csv_path, sitadel_csv_hash = _write_snapshot(
        tmp_path / "raw" / "sitadel.csv", _csv_bytes(SITADEL_COLUMNS, [sitadel_row])
    )
    sitadel_path = _write_json(
        tmp_path / "sitadel.json",
        {
            "schema_version": 1,
            "run_id": "fictional-sitadel-run",
            "source_name": "sitadel-dido",
            "source_documentation_urls": ["https://example.invalid/sitadel-docs"],
            "api_documentation_url": "https://example.invalid/dido-api",
            "dataset_id": "fictional-dataset",
            "datafile_rid": SITADEL_NON_RESIDENTIAL_RID,
            "datafile_title": "Fictional authorizations",
            "millesime": "2026-07",
            "retrieved_at": "2026-07-16T12:10:00Z",
            "metadata_url": "https://example.invalid/sitadel/metadata",
            "filtered_download_url": "https://example.invalid/sitadel/data.csv",
            "cluster_inventory_path": str(inventory_path),
            "cluster_inventory_hash": inventory_hash,
            "carto_manifest_path": str(carto_path),
            "carto_manifest_hash": hashlib.sha256(carto_path.read_bytes()).hexdigest(),
            "raw_metadata_path": sitadel_metadata_path,
            "raw_metadata_hash": sitadel_metadata_hash,
            "raw_filtered_csv_path": sitadel_csv_path,
            "raw_filtered_csv_hash": sitadel_csv_hash,
            "source_row_count": 2,
            "filtered_commune_codes": ["99999"],
            "filtered_row_count": 1,
            "cluster_count": 2,
            "matched_cluster_count": 2,
            "match_count": 2,
            "match_threshold": 45,
            "status_claims_created": 0,
            "clusters": [
                {
                    "site_id": "site-alpha",
                    "campus_id": "campus-fictional",
                    "priority_score": 80,
                    "commune_codes": ["99999"],
                    "cadastral_parcels": ["AB-123"],
                    "skipped_reason": None,
                    "records": [sitadel_record],
                },
                {
                    "site_id": "site-beta",
                    "campus_id": "campus-fictional",
                    "priority_score": 60,
                    "commune_codes": ["99999"],
                    "cadastral_parcels": ["AB-123"],
                    "skipped_reason": None,
                    "records": [parcel_only_record],
                },
            ],
        },
    )
    return {
        "inventory": inventory_path,
        "carto": carto_path,
        "icpe": icpe_path,
        "sitadel": sitadel_path,
    }


def test_casefiles_keep_axes_separate_and_surface_shared_records(tmp_path: Path) -> None:
    inputs = _fictional_inputs(tmp_path)
    output_path = tmp_path / "casefiles.json"

    result = build_casefiles(
        inputs["inventory"],
        inputs["carto"],
        inputs["icpe"],
        inputs["sitadel"],
        output_path,
        now=datetime(2026, 7, 16, 13, tzinfo=UTC),
    )

    manifest = CasefileManifest.model_validate_json(output_path.read_text(encoding="utf-8"))
    assert result.casefiles == 2
    assert manifest.status_claims_created == 0
    assert manifest.automatic_merge is False
    assert {item.kind for item in manifest.inputs} == {"inventory", "carto", "icpe", "sitadel"}
    assert all(
        item.content_hash == hashlib.sha256(Path(item.path).read_bytes()).hexdigest()
        for item in manifest.inputs
    )
    assert [casefile.site_id for casefile in manifest.casefiles] == ["site-alpha", "site-beta"]
    alpha = manifest.casefiles[0]
    axes = {axis.axis: axis for axis in alpha.evidence_axes}
    assert axes["location"].signal == "strong_lead"
    assert axes["construction"].signal == "strong_lead"
    assert axes["completion"].signal == "no_signal"
    assert axes["operation"].signal == "conflicted"
    assert "direct operational proof missing" in alpha.research_gaps
    assert {overlap.source_kind for overlap in manifest.shared_records} == {
        "icpe",
        "sitadel",
    }
    assert all(
        overlap.site_ids == ["site-alpha", "site-beta"] for overlap in manifest.shared_records
    )
    assert all("review" in overlap.review_note.lower() for overlap in manifest.shared_records)


def test_casefile_builder_hashes_inputs_and_rejects_snapshot_mismatch(tmp_path: Path) -> None:
    inputs = _fictional_inputs(tmp_path)
    mismatched_icpe = json.loads(inputs["icpe"].read_text(encoding="utf-8"))
    mismatched_icpe["cluster_inventory_hash"] = "f" * 64
    _write_json(inputs["icpe"], mismatched_icpe)

    with pytest.raises(CasefileBuildError, match="hash"):
        build_casefiles(
            inputs["inventory"],
            inputs["carto"],
            inputs["icpe"],
            inputs["sitadel"],
            tmp_path / "casefiles.json",
        )


def test_casefile_builder_rejects_tampered_counts_and_raw_snapshots(tmp_path: Path) -> None:
    inputs = _fictional_inputs(tmp_path)
    invalid_icpe = json.loads(inputs["icpe"].read_text(encoding="utf-8"))
    invalid_icpe["match_count"] = 99
    _write_json(inputs["icpe"], invalid_icpe)

    with pytest.raises(CasefileBuildError, match="aggregate counts"):
        build_casefiles(
            inputs["inventory"],
            inputs["carto"],
            inputs["icpe"],
            inputs["sitadel"],
            tmp_path / "invalid-counts.json",
        )

    inputs = _fictional_inputs(tmp_path / "raw-tamper")
    icpe = json.loads(inputs["icpe"].read_text(encoding="utf-8"))
    Path(icpe["raw_snapshot_path"]).write_bytes(b"tampered\n")
    with pytest.raises(CasefileBuildError, match="snapshot hash mismatch"):
        build_casefiles(
            inputs["inventory"],
            inputs["carto"],
            inputs["icpe"],
            inputs["sitadel"],
            tmp_path / "raw-tamper.json",
        )


def test_cross_campus_icpe_proximity_is_not_an_identity_conflict() -> None:
    catalog = [
        {
            "evidence_id": "evidence-fictional-aiot",
            "source_kind": "icpe",
            "natural_key": "AIOT-FICTIONAL-NEARBY",
            "associations": [
                {
                    "site_id": "site-alpha",
                    "campus_id": "campus-alpha",
                    "match_signals": ["within 50 m", "operator family matches"],
                },
                {
                    "site_id": "site-beta",
                    "campus_id": "campus-beta",
                    "match_signals": ["within 50 m"],
                },
            ],
        }
    ]

    overlaps = shared_administrative_records(catalog)

    assert overlaps[0]["overlap_type"] == "cross_campus_proximity_overlap"
    assert "proximity" in overlaps[0]["review_note"].lower()


def test_casefile_output_is_deterministic_and_report_preserves_boundaries(
    tmp_path: Path,
) -> None:
    inputs = _fictional_inputs(tmp_path)
    first_path = tmp_path / "casefiles-first.json"
    second_path = tmp_path / "casefiles-second.json"
    fixed_now = datetime(2026, 7, 16, 13, tzinfo=UTC)

    build_casefiles(
        inputs["inventory"],
        inputs["carto"],
        inputs["icpe"],
        inputs["sitadel"],
        first_path,
        now=fixed_now,
    )
    build_casefiles(
        inputs["inventory"],
        inputs["carto"],
        inputs["icpe"],
        inputs["sitadel"],
        second_path,
        now=fixed_now,
    )

    assert first_path.read_bytes() == second_path.read_bytes()
    report_path = tmp_path / "casefiles.md"
    write_casefile_report(first_path, report_path)
    report = report_path.read_text(encoding="utf-8")
    assert "Shared records are review links, not merge instructions" in report
    assert "created no canonical claim or status change" in report
    assert "site-alpha" in report
    assert "PC-FICTIONAL-001" in report


def test_casefile_report_rejects_changed_input_manifest(tmp_path: Path) -> None:
    inputs = _fictional_inputs(tmp_path)
    output_path = tmp_path / "casefiles.json"
    build_casefiles(
        inputs["inventory"],
        inputs["carto"],
        inputs["icpe"],
        inputs["sitadel"],
        output_path,
        now=datetime(2026, 7, 16, 13, tzinfo=UTC),
    )
    inputs["icpe"].write_text(inputs["icpe"].read_text(encoding="utf-8") + " ", encoding="utf-8")

    with pytest.raises(CasefileReportError, match="input hash mismatch"):
        write_casefile_report(output_path, tmp_path / "stale.md")


def test_casefile_cli_builds_and_reports_offline_fixtures(tmp_path: Path) -> None:
    inputs = _fictional_inputs(tmp_path)
    output_path = tmp_path / "casefiles.json"
    report_path = tmp_path / "casefiles.md"

    build_result = runner.invoke(
        app,
        [
            "admin",
            "build-casefiles",
            "--inventory",
            str(inputs["inventory"]),
            "--carto-manifest",
            str(inputs["carto"]),
            "--icpe-manifest",
            str(inputs["icpe"]),
            "--sitadel-manifest",
            str(inputs["sitadel"]),
            "--output",
            str(output_path),
        ],
    )

    assert build_result.exit_code == 0, build_result.output
    assert "2 casefiles" in build_result.output
    assert "No canonical claims or automatic site merges" in build_result.output
    report_result = runner.invoke(
        app,
        [
            "admin",
            "report-casefiles",
            str(output_path),
            "--output",
            str(report_path),
        ],
    )
    assert report_result.exit_code == 0, report_result.output
    assert report_path.exists()


def test_casefile_builder_recomputes_manifest_records_from_raw_data(tmp_path: Path) -> None:
    inputs = _fictional_inputs(tmp_path)
    icpe = json.loads(inputs["icpe"].read_text(encoding="utf-8"))
    icpe["clusters"][0]["records"][0]["name"] = "Fabricated Facility"
    _write_json(inputs["icpe"], icpe)

    with pytest.raises(CasefileBuildError, match="does not reproduce from the raw snapshot"):
        build_casefiles(
            inputs["inventory"],
            inputs["carto"],
            inputs["icpe"],
            inputs["sitadel"],
            tmp_path / "casefiles.json",
        )


def test_casefile_builder_rejects_inconsistent_carto_query_provenance(tmp_path: Path) -> None:
    inputs = _fictional_inputs(tmp_path)
    carto = json.loads(inputs["carto"].read_text(encoding="utf-8"))
    carto["clusters"][0]["queries"][0]["raw_snapshot_path"] = None
    carto["clusters"][0]["queries"][0]["content_hash"] = None
    _write_json(inputs["carto"], carto)
    sitadel = json.loads(inputs["sitadel"].read_text(encoding="utf-8"))
    sitadel["carto_manifest_hash"] = hashlib.sha256(inputs["carto"].read_bytes()).hexdigest()
    _write_json(inputs["sitadel"], sitadel)

    with pytest.raises(CasefileBuildError, match="query-level provenance"):
        build_casefiles(
            inputs["inventory"],
            inputs["carto"],
            inputs["icpe"],
            inputs["sitadel"],
            tmp_path / "casefiles.json",
        )


def test_casefile_builder_accepts_failed_carto_parse_with_raw_provenance(tmp_path: Path) -> None:
    inputs = _fictional_inputs(tmp_path)
    carto = json.loads(inputs["carto"].read_text(encoding="utf-8"))
    failed_query = carto["clusters"][0]["queries"][1]
    raw_path = Path(failed_query["raw_snapshot_path"])
    invalid_raw = b"not valid GeoJSON"
    raw_path.write_bytes(invalid_raw)
    failed_query.update(
        {
            "content_hash": hashlib.sha256(invalid_raw).hexdigest(),
            "feature_count": 0,
            "features": [],
            "error": "Invalid API Carto JSON",
        }
    )
    carto["successful_query_count"] -= 1
    carto["failed_query_count"] += 1
    carto["feature_count"] -= 1
    _write_json(inputs["carto"], carto)
    sitadel = json.loads(inputs["sitadel"].read_text(encoding="utf-8"))
    sitadel["carto_manifest_hash"] = hashlib.sha256(inputs["carto"].read_bytes()).hexdigest()
    _write_json(inputs["sitadel"], sitadel)

    result = build_casefiles(
        inputs["inventory"],
        inputs["carto"],
        inputs["icpe"],
        inputs["sitadel"],
        tmp_path / "casefiles.json",
    )

    assert result.casefiles == 2


def test_casefile_report_rejects_changed_raw_or_derived_content(tmp_path: Path) -> None:
    inputs = _fictional_inputs(tmp_path)
    output_path = tmp_path / "casefiles.json"
    build_casefiles(
        inputs["inventory"],
        inputs["carto"],
        inputs["icpe"],
        inputs["sitadel"],
        output_path,
        now=datetime(2026, 7, 16, 13, tzinfo=UTC),
    )
    manifest = json.loads(output_path.read_text(encoding="utf-8"))
    manifest["casefiles"][0]["candidate_names"] = ["Fabricated Facility"]
    _write_json(output_path, manifest)
    with pytest.raises(CasefileReportError, match="derived content mismatch"):
        write_casefile_report(output_path, tmp_path / "derived-tamper.md")

    build_casefiles(
        inputs["inventory"],
        inputs["carto"],
        inputs["icpe"],
        inputs["sitadel"],
        output_path,
        now=datetime(2026, 7, 16, 13, tzinfo=UTC),
    )
    icpe = json.loads(inputs["icpe"].read_text(encoding="utf-8"))
    Path(icpe["raw_snapshot_path"]).write_bytes(b"tampered\n")
    with pytest.raises(CasefileReportError, match="snapshot hash mismatch"):
        write_casefile_report(output_path, tmp_path / "raw-tamper.md")


def test_casefile_manifest_enforces_referential_integrity(tmp_path: Path) -> None:
    inputs = _fictional_inputs(tmp_path)
    output_path = tmp_path / "casefiles.json"
    build_casefiles(
        inputs["inventory"],
        inputs["carto"],
        inputs["icpe"],
        inputs["sitadel"],
        output_path,
    )
    manifest = json.loads(output_path.read_text(encoding="utf-8"))
    manifest["casefiles"][0]["evidence_refs"].append("evidence-missing")

    with pytest.raises(ValueError, match="references unknown evidence"):
        CasefileManifest.model_validate(manifest)


def test_shared_records_do_not_infer_a_campus_when_scope_is_unknown() -> None:
    catalog = [
        {
            "evidence_id": "evidence-fictional-aiot",
            "source_kind": "icpe",
            "natural_key": "AIOT-FICTIONAL-UNKNOWN",
            "associations": [
                {"site_id": "site-alpha", "campus_id": None, "match_signals": []},
                {
                    "site_id": "site-beta",
                    "campus_id": "campus-beta",
                    "match_signals": [],
                },
            ],
        }
    ]

    overlaps = shared_administrative_records(catalog)

    assert overlaps[0]["overlap_type"] == "unknown_campus_scope_overlap"


def test_casefile_markdown_links_reject_controls_and_credentials() -> None:
    assert _safe_link("source", "https://example.invalid/path\n<script>") == "source"
    assert _safe_link("source", "https://user:secret@example.invalid/path") == "source"
    assert _safe_link("source", "https://example.invalid/a path") == (
        "[source](https://example.invalid/a%20path)"
    )


def test_casefile_builder_rejects_raw_snapshot_outside_quarantine(tmp_path: Path) -> None:
    inputs = _fictional_inputs(tmp_path)
    icpe = json.loads(inputs["icpe"].read_text(encoding="utf-8"))
    icpe["raw_snapshot_path"] = "/dev/zero"
    _write_json(inputs["icpe"], icpe)

    with pytest.raises(CasefileBuildError, match="not a regular file"):
        build_casefiles(
            inputs["inventory"],
            inputs["carto"],
            inputs["icpe"],
            inputs["sitadel"],
            tmp_path / "casefiles.json",
        )
