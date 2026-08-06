"""Offline tests for quarantined administrative enrichment."""

from __future__ import annotations

import csv
import io
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from france_compute_watch.administrative.carto import (
    AdministrativeCollectionError,
    collect_api_carto,
)
from france_compute_watch.administrative.icpe import (
    IcpeCollectionError,
    collect_icpe,
    lambert93_to_wgs84,
)
from france_compute_watch.administrative.reporting import (
    write_administrative_report,
    write_icpe_report,
    write_sitadel_report,
)
from france_compute_watch.administrative.schemas import AdministrativeManifest
from france_compute_watch.administrative.sitadel import (
    SITADEL_COLUMNS,
    SitadelCollectionError,
    collect_sitadel,
)


def _cluster_inventory(path: Path) -> Path:
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "sites": [
                    {
                        "id": "site-fictional",
                        "candidate_ids": ["candidate-a", "candidate-b"],
                    }
                ],
                "candidates": [
                    {
                        "id": "candidate-a",
                        "latitude": 48.85,
                        "longitude": 2.35,
                        "source_url": "https://example.invalid/a",
                    },
                    {
                        "id": "candidate-b",
                        "latitude": 48.85,
                        "longitude": 2.35,
                        "source_url": "https://example.invalid/b",
                    },
                ],
                "priority_sites": [
                    {
                        "site_id": "site-fictional",
                        "campus_id": "campus-fictional",
                        "priority_score": 90,
                        "member_candidate_ids": ["candidate-a", "candidate-b"],
                        "evidence": [
                            {
                                "name": "Fictional DC1",
                                "operator": "Fictional Operator",
                                "address": "1 Example Road",
                                "city": "Exampleville",
                                "latitude": 48.85,
                                "longitude": 2.35,
                            }
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def test_api_carto_collection_archives_raw_responses_and_deduplicates_points(
    tmp_path: Path,
) -> None:
    inventory_path = _cluster_inventory(tmp_path / "clusters.json")

    def fetch(url: str) -> bytes:
        if "/cadastre/parcelle" in url:
            feature = {
                "type": "Feature",
                "id": "parcel.fictional",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[2.34, 48.84], [2.36, 48.84], [2.34, 48.84]]],
                },
                "properties": {
                    "idu": "FICTIONAL-PARCEL-1",
                    "code_insee": "99999",
                },
            }
        else:
            feature = {
                "type": "Feature",
                "id": "zone.fictional",
                "geometry": None,
                "properties": {"typezone": "UX-fictional"},
            }
        return json.dumps({"type": "FeatureCollection", "features": [feature]}).encode()

    result = collect_api_carto(
        inventory_path,
        tmp_path / "administrative",
        fetch=fetch,
        now=datetime(2026, 7, 16, 12, tzinfo=UTC),
    )

    assert result.clusters == 1
    assert result.queries == 2
    assert result.successful_queries == 2
    assert result.features == 2
    manifest = AdministrativeManifest.model_validate_json(
        result.manifest_path.read_text(encoding="utf-8")
    )
    assert manifest.status_claims_created == 0
    assert manifest.clusters[0].queries[0].candidate_ids == ["candidate-a", "candidate-b"]
    assert all(
        Path(query.raw_snapshot_path).exists()
        for query in manifest.clusters[0].queries
        if query.raw_snapshot_path
    )


def test_api_carto_collection_records_partial_failures_without_losing_successes(
    tmp_path: Path,
) -> None:
    inventory_path = _cluster_inventory(tmp_path / "clusters.json")

    def fetch(url: str) -> bytes:
        if "/gpu/zone-urba" in url:
            raise OSError("fictional timeout")
        return b'{"type":"FeatureCollection","features":[]}'

    result = collect_api_carto(
        inventory_path,
        tmp_path / "administrative",
        fetch=fetch,
        now=datetime(2026, 7, 16, 12, tzinfo=UTC),
    )

    assert result.successful_queries == 1
    assert result.failed_queries == 1
    manifest = AdministrativeManifest.model_validate_json(
        result.manifest_path.read_text(encoding="utf-8")
    )
    failed = [query for query in manifest.clusters[0].queries if query.error]
    assert len(failed) == 1
    assert failed[0].raw_snapshot_path is None


def test_api_carto_manifest_preserves_unparseable_raw_response_provenance(
    tmp_path: Path,
) -> None:
    inventory_path = _cluster_inventory(tmp_path / "clusters.json")
    result = collect_api_carto(
        inventory_path,
        tmp_path / "administrative",
        layers=("cadastre_parcelle",),
        fetch=lambda _url: b"not-json",
        now=datetime(2026, 7, 16, 12, tzinfo=UTC),
    )

    manifest = AdministrativeManifest.model_validate_json(
        result.manifest_path.read_text(encoding="utf-8")
    )
    query = manifest.clusters[0].queries[0]
    assert query.error is not None
    assert query.raw_snapshot_path is not None
    assert Path(query.raw_snapshot_path).read_bytes() == b"not-json"
    assert query.content_hash is not None


def test_api_carto_collection_refuses_to_overwrite_an_existing_run(tmp_path: Path) -> None:
    inventory_path = _cluster_inventory(tmp_path / "clusters.json")
    output_root = tmp_path / "administrative"
    now = datetime(2026, 7, 16, 12, tzinfo=UTC)

    def fetch(_url: str) -> bytes:
        return b'{"type":"FeatureCollection","features":[]}'

    collect_api_carto(inventory_path, output_root, fetch=fetch, now=now)

    with pytest.raises(AdministrativeCollectionError, match="Could not create"):
        collect_api_carto(inventory_path, output_root, fetch=fetch, now=now)


def test_api_carto_rejects_site_ids_that_could_escape_snapshot_directory(
    tmp_path: Path,
) -> None:
    inventory_path = _cluster_inventory(tmp_path / "clusters.json")
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    inventory["sites"][0]["id"] = "../escape"
    inventory["priority_sites"][0]["site_id"] = "../escape"
    inventory_path.write_text(json.dumps(inventory), encoding="utf-8")

    with pytest.raises(AdministrativeCollectionError, match="site ID"):
        collect_api_carto(
            inventory_path,
            tmp_path / "administrative",
            fetch=lambda _url: b'{"type":"FeatureCollection","features":[]}',
            now=datetime(2026, 7, 16, 12, tzinfo=UTC),
        )

    assert not (tmp_path / "administrative" / "raw" / "escape-1-cadastre_parcelle.json").exists()


def test_administrative_report_keeps_status_boundary(tmp_path: Path) -> None:
    inventory_path = _cluster_inventory(tmp_path / "clusters.json")

    def fetch(_url: str) -> bytes:
        return b'{"type":"FeatureCollection","features":[]}'

    result = collect_api_carto(
        inventory_path,
        tmp_path / "administrative",
        fetch=fetch,
        now=datetime(2026, 7, 16, 12, tzinfo=UTC),
    )
    report_path = tmp_path / "report.md"

    write_administrative_report(result.manifest_path, report_path)

    report = report_path.read_text(encoding="utf-8")
    assert "created no canonical project, claim, or operational-status decision" in report
    assert "No parcel or zone returned" in report


def test_lambert93_conversion_uses_expected_projection_origin() -> None:
    latitude, longitude = lambert93_to_wgs84(700000, 6600000)

    assert latitude == pytest.approx(46.5, abs=1e-6)
    assert longitude == pytest.approx(3.0, abs=1e-6)


def test_icpe_bulk_match_preserves_regulated_status_boundary(tmp_path: Path) -> None:
    inventory_path = _cluster_inventory(tmp_path / "clusters.json")
    csv_bytes = (
        b"code_aiot;x;y;code_epsg;nom_ets;commune;cd_postal;adresse;lib_regime;"
        b"lib_seveso;industrie;rubriques_autorisation;rubriques_enregistrement;"
        b"rubriques_declaration;date_modification;derniere_inspection;url_fiche\n"
        b"FIC001;2.35;48.85;4326;Fictional Operator;Exampleville;99999;"
        b"1 Example Road;Autorisation;Non Seveso;1;2910;;;2026/07/01;;"
        b"https://example.invalid/icpe/FIC001\n"
        b"FIC002;7.0;43.0;4326;Far Away Factory;Elsewhere;99998;"
        b"2 Remote Road;Enregistrement;Non Seveso;1;;1510;;2026/07/01;;"
        b"https://example.invalid/icpe/FIC002\n"
    )

    result = collect_icpe(
        inventory_path,
        tmp_path / "administrative",
        fetch=lambda _url: csv_bytes,
        now=datetime(2026, 7, 16, 12, tzinfo=UTC),
    )

    assert result.rows == 2
    assert result.matches == 1
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    match = manifest["clusters"][0]["records"][0]
    assert match["code_aiot"] == "FIC001"
    assert match["match_score"] == 100
    assert "named regulated installation only" in match["status_interpretation"]
    assert manifest["status_claims_created"] == 0

    report_path = tmp_path / "icpe-report.md"
    write_icpe_report(result.manifest_path, report_path)
    report = report_path.read_text(encoding="utf-8")
    assert "was not converted into a data-center operational-status claim" in report
    assert "Fictional Operator" in report


def test_icpe_collection_refuses_to_overwrite_an_existing_run(tmp_path: Path) -> None:
    inventory_path = _cluster_inventory(tmp_path / "clusters.json")
    output_root = tmp_path / "administrative"
    now = datetime(2026, 7, 16, 12, tzinfo=UTC)
    csv_bytes = b"code_aiot;x;y;code_epsg;nom_ets;url_fiche\n"
    collect_icpe(inventory_path, output_root, fetch=lambda _url: csv_bytes, now=now)

    with pytest.raises(IcpeCollectionError, match="Could not create"):
        collect_icpe(inventory_path, output_root, fetch=lambda _url: csv_bytes, now=now)


def _carto_manifest_with_fictional_parcel(inventory_path: Path, root: Path) -> Path:
    def fetch(url: str) -> bytes:
        features = []
        if "/cadastre/parcelle" in url:
            features.append(
                {
                    "type": "Feature",
                    "id": "parcel.fictional",
                    "geometry": None,
                    "properties": {
                        "idu": "99999000AB0123",
                        "code_insee": "99999",
                        "section": "AB",
                        "numero": "0123",
                    },
                }
            )
        return json.dumps({"type": "FeatureCollection", "features": features}).encode()

    return collect_api_carto(
        inventory_path,
        root,
        fetch=fetch,
        now=datetime(2026, 7, 16, 11, tzinfo=UTC),
    ).manifest_path


def _sitadel_csv(rows: list[dict[str, str]]) -> bytes:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=SITADEL_COLUMNS, delimiter=";")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return output.getvalue().encode()


def test_sitadel_filters_by_carto_commune_and_preserves_lifecycle_boundary(
    tmp_path: Path,
) -> None:
    inventory_path = _cluster_inventory(tmp_path / "clusters.json")
    administrative_root = tmp_path / "administrative"
    carto_manifest = _carto_manifest_with_fictional_parcel(inventory_path, administrative_root)
    metadata = {
        "rid": "f8f0700f-806c-40a7-83b1-f21cf507e7c4",
        "title": "Fictional non-residential authorizations",
        "millesime": "2026-07",
        "rows": 2,
        "columns": [{"name": name} for name in SITADEL_COLUMNS],
    }
    csv_bytes = _sitadel_csv(
        [
            {
                "COMM": "99999",
                "TYPE_DAU": "PC",
                "NUM_DAU": "PC-FICTIONAL-001",
                "ETAT_DAU": "4",
                "DATE_REELLE_AUTORISATION": "2025-01-10",
                "DATE_REELLE_DOC": "2025-04-15",
                "DATE_REELLE_DAACT": "",
                "AN_DEPOT": "2024",
                "DENOM_DEM": "Fictional Operator",
                "SIREN_DEM": "000000000",
                "SIRET_DEM": "00000000000000",
                "ADR_NUM_TER": "1",
                "ADR_LIBVOIE_TER": "Example Road",
                "ADR_CODPOST_TER": "99999",
                "SEC_CADASTRE1": "AB",
                "NUM_CADASTRE1": "123",
                "NATURE_PROJET_DECLAREE": "Fictional technical building",
                "DESTINATION_PRINCIPALE": "INDUSTRIE",
                "SURF_IND_CREEE": "1000",
            },
            {
                "COMM": "99999",
                "TYPE_DAU": "PC",
                "NUM_DAU": "PC-UNRELATED-002",
                "DENOM_DEM": "Unrelated Applicant",
                "ADR_LIBVOIE_TER": "Remote Road",
                "SEC_CADASTRE1": "ZZ",
                "NUM_CADASTRE1": "999",
            },
        ]
    )
    requested_urls: list[str] = []

    def fetch(url: str) -> bytes:
        requested_urls.append(url)
        return json.dumps(metadata).encode() if url.endswith(metadata["rid"]) else csv_bytes

    result = collect_sitadel(
        inventory_path,
        carto_manifest,
        administrative_root,
        fetch=fetch,
        now=datetime(2026, 7, 16, 12, tzinfo=UTC),
    )

    assert result.filtered_rows == 2
    assert result.matches == 1
    assert "COMM=in%3A99999" in requested_urls[1]
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    match = manifest["clusters"][0]["records"][0]
    assert match["match_score"] == 100
    assert "exact cadastral parcel AB-123" in match["match_signals"]
    assert match["work_start_date"] == "2025-04-15"
    assert match["completion_date"] is None
    assert manifest["status_claims_created"] == 0

    report_path = tmp_path / "sitadel-report.md"
    write_sitadel_report(result.manifest_path, report_path)
    report = report_path.read_text(encoding="utf-8")
    assert "were not converted into construction" in report
    assert "DOC 2025-04-15" in report
    assert "Missing events are not negative evidence" in report


def test_sitadel_collection_refuses_to_overwrite_an_existing_run(tmp_path: Path) -> None:
    inventory_path = _cluster_inventory(tmp_path / "clusters.json")
    output_root = tmp_path / "administrative"
    carto_manifest = _carto_manifest_with_fictional_parcel(inventory_path, output_root)
    metadata = {
        "rid": "f8f0700f-806c-40a7-83b1-f21cf507e7c4",
        "title": "Fictional non-residential authorizations",
        "millesime": "2026-07",
        "rows": 0,
        "columns": [{"name": name} for name in SITADEL_COLUMNS],
    }
    csv_bytes = _sitadel_csv([])

    def fetch(url: str) -> bytes:
        return json.dumps(metadata).encode() if url.endswith(metadata["rid"]) else csv_bytes

    now = datetime(2026, 7, 16, 12, tzinfo=UTC)
    collect_sitadel(inventory_path, carto_manifest, output_root, fetch=fetch, now=now)

    with pytest.raises(SitadelCollectionError, match="Could not create"):
        collect_sitadel(inventory_path, carto_manifest, output_root, fetch=fetch, now=now)
