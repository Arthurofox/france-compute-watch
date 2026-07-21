"""Offline tests for national public inventories and coverage-gap reporting."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy.orm import Session
from typer.testing import CliRunner

from france_compute_watch.cli import app
from france_compute_watch.discovery.candidate_importer import (
    CandidateImportError,
    import_candidates,
)
from france_compute_watch.discovery.collectors import HttpResponse
from france_compute_watch.discovery.gap_queue import (
    GapQueueError,
    build_national_gap_queue,
    build_national_gap_queue_from_files,
)
from france_compute_watch.discovery.public_inventories import (
    DATAGOUV_DATASET_SEARCH_URL,
    DRIEAT_DATASET_URL,
    DRIEAT_WFS_URL,
    ENREZO_DATASET_URL,
    ENREZO_QUERY_URL,
    collect_datagouv_catalog,
    collect_drieat,
    collect_enrezo,
    normalize_datagouv_catalog,
    normalize_drieat,
    normalize_enrezo,
)
from france_compute_watch.models import DiscoveryCandidate

NOW = datetime(2026, 7, 21, 9, 30, tzinfo=UTC)
runner = CliRunner()


def _enrezo_payload() -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": 7,
                "geometry": {"type": "Point", "coordinates": [2.35, 48.85]},
                "properties": {
                    "id_datacenter": "DC-EXAMPLE-7",
                    "nom_datacenter": "Fictional Paris Alpha",
                    "nom_operateur": "Example Compute",
                    "usage_batiment": "Dedicated building",
                    "potentiel_estime_tier_3_gwh_an": 12.5,
                    "commune": "Example-sur-Seine",
                    "source": "Fictional directory",
                    "confiance": 2,
                },
            }
        ],
        "properties": {"exceededTransferLimit": False},
    }


def _drieat_gml() -> bytes:
    return b"""<?xml version='1.0' encoding='UTF-8'?>
<wfs:FeatureCollection xmlns:ms="http://mapserver.gis.umn.edu/mapserver"
 xmlns:gml="http://www.opengis.net/gml" xmlns:wfs="http://www.opengis.net/wfs">
  <gml:featureMember>
    <ms:L_DATA_CENTER_P_R11>
      <ms:geometry>
        <gml:Point srsName="EPSG:4326"><gml:pos>48.86 2.36</gml:pos></gml:Point>
      </ms:geometry>
      <ms:id_dc>99</ms:id_dc>
      <ms:adresse>99 Fictional Avenue, 75000 Example-sur-Seine</ms:adresse>
      <ms:an_mes_min>2028</ms:an_mes_min>
      <ms:bornes_mw>between 40 and 100 MW</ms:bornes_mw>
      <ms:cod_dep>75</ms:cod_dep>
      <ms:etat_av>planned</ms:etat_av>
      <ms:icpe>Registration</ms:icpe>
      <ms:nom>Fictional Paris Beta</ms:nom>
      <ms:nom_com>Example-sur-Seine</ms:nom_com>
      <ms:nom_site>EX1</ms:nom_site>
      <ms:operateur>Example Compute</ms:operateur>
      <ms:cat_mw_dri>3</ms:cat_mw_dri>
    </ms:L_DATA_CENTER_P_R11>
  </gml:featureMember>
</wfs:FeatureCollection>"""


def _datagouv_page() -> dict:
    return {
        "data": [
            {
                "id": "dataset-example",
                "title": "Fictional data centers",
                "page": "https://www.data.gouv.fr/datasets/fictional-data-centers",
                "last_update": "2026-07-20T00:00:00+00:00",
                "frequency": "monthly",
                "organization": {"id": "org-example", "name": "Fictional public agency"},
                "resources": [
                    {
                        "id": "resource-example",
                        "title": "fictional.csv",
                        "format": "csv",
                        "url": "https://example.invalid/fictional.csv",
                        "last_modified": "2026-07-20T00:00:00+00:00",
                    }
                ],
            }
        ],
        "page": 1,
        "page_size": 100,
        "total": 1,
        "next_page": None,
    }


def test_national_inventory_normalizers_preserve_source_boundaries() -> None:
    enrezo, enrezo_excluded = normalize_enrezo(_enrezo_payload())
    drieat, drieat_excluded = normalize_drieat(_drieat_gml())

    assert enrezo_excluded == 0
    assert enrezo[0]["source_name"] == "cerema-enrezo"
    assert enrezo[0]["source_url"] == ENREZO_DATASET_URL
    assert enrezo[0]["source_record_status"] == "inventory_lead_confidence_2"
    assert enrezo[0]["raw_payload"]["source"] == "Fictional directory"
    assert "does not establish current operation" in enrezo[0]["raw_payload"]["evidence_boundary"]

    assert drieat_excluded == 0
    assert drieat[0]["source_name"] == "drieat-idf-datacenters"
    assert drieat[0]["source_url"] == DRIEAT_DATASET_URL
    assert drieat[0]["latitude"] == 48.86
    assert drieat[0]["longitude"] == 2.36
    assert drieat[0]["postal_code"] == "75000"
    assert drieat[0]["raw_payload"]["icpe"] == "Registration"


def test_national_inventory_normalizers_reject_truncation_and_unsafe_xml() -> None:
    truncated = _enrezo_payload()
    truncated["properties"] = {"exceededTransferLimit": True}

    with pytest.raises(ValueError, match="truncated"):
        normalize_enrezo(truncated)
    with pytest.raises(ValueError, match="forbidden XML"):
        normalize_drieat(b"<!DOCTYPE x [<!ENTITY y 'unsafe'>]><x>&y;</x>")


def test_public_inventory_collectors_write_reproducible_quarantine_artifacts(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(
        "france_compute_watch.discovery.public_inventories._request_json",
        lambda url: HttpResponse(
            content=json.dumps(_enrezo_payload()).encode(),
            final_url=url,
        ),
    )
    monkeypatch.setattr(
        "france_compute_watch.discovery.public_inventories._request_bytes",
        lambda url, **_kwargs: HttpResponse(content=_drieat_gml(), final_url=url),
    )

    enrezo = collect_enrezo(tmp_path / "discovery", now=NOW)
    drieat = collect_drieat(tmp_path / "discovery", now=NOW)

    assert enrezo.candidates == 1
    assert enrezo.raw_path.suffix == ".json"
    assert json.loads(enrezo.candidate_path.read_text())["raw_content_hash"]
    assert drieat.candidates == 1
    assert drieat.raw_path.suffix == ".gml"
    assert DRIEAT_WFS_URL in drieat.candidate_path.read_text()
    assert ENREZO_QUERY_URL in enrezo.candidate_path.read_text()


def test_collector_managed_public_inventory_import_is_reproducible(
    db_session: Session, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(
        "france_compute_watch.discovery.public_inventories._request_json",
        lambda url: HttpResponse(
            content=json.dumps(_enrezo_payload()).encode(),
            final_url=url,
        ),
    )
    result = collect_enrezo(tmp_path / "discovery", now=NOW)

    summary = import_candidates(db_session, result.candidate_path)

    assert summary.candidates_created == 1
    assert summary.snapshots_created == 1


def test_drieat_candidate_import_rejects_an_envelope_row_not_derived_from_gml(
    db_session: Session, tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(
        "france_compute_watch.discovery.public_inventories._request_bytes",
        lambda url, **_kwargs: HttpResponse(content=_drieat_gml(), final_url=url),
    )
    result = collect_drieat(tmp_path / "discovery", now=NOW)
    envelope = json.loads(result.candidate_path.read_text())
    envelope["candidates"][0]["raw_city"] = "Tampered City"
    result.candidate_path.write_text(json.dumps(envelope), encoding="utf-8")

    with pytest.raises(CandidateImportError, match="do not match deterministic normalization"):
        import_candidates(db_session, result.candidate_path)


def test_datagouv_catalog_monitor_deduplicates_datasets_and_archives_metadata(
    tmp_path: Path, monkeypatch
) -> None:
    payload = _datagouv_page()
    monitored = normalize_datagouv_catalog(
        {"datacenter": [payload], "centre de donnees": [payload]}
    )
    assert monitored[0]["dataset_id"] == "dataset-example"
    assert monitored[0]["matched_queries"] == ["centre de donnees", "datacenter"]
    assert monitored[0]["resources"][0]["resource_id"] == "resource-example"

    monkeypatch.setattr(
        "france_compute_watch.discovery.public_inventories._request_json",
        lambda url: HttpResponse(content=json.dumps(payload).encode(), final_url=url),
    )
    result = collect_datagouv_catalog(
        tmp_path / "discovery",
        search_terms=("datacenter",),
        now=NOW,
    )

    assert result.datasets == 1
    assert result.queries == 1
    manifest = json.loads(result.manifest_path.read_text())
    assert manifest["automatic_candidate_import"] is False
    assert manifest["changes"]["new_dataset_ids"] == ["dataset-example"]
    assert manifest["datasets"][0]["dataset_id"] == "dataset-example"
    assert (
        DATAGOUV_DATASET_SEARCH_URL
        in manifest["retrieval_metadata"]["requests"][0]["requested_url"]
    )

    second = collect_datagouv_catalog(
        tmp_path / "discovery",
        search_terms=("datacenter",),
        previous_manifest_path=result.manifest_path,
        now=NOW + timedelta(minutes=1),
    )
    second_manifest = json.loads(second.manifest_path.read_text())
    assert second.new_datasets == 0
    assert second.changed_datasets == 0
    assert second.missing_datasets == 0
    assert second_manifest["previous_manifest"]["sha256"]


def test_gap_queue_compares_national_sources_only_to_preexisting_evidence() -> None:
    baseline = DiscoveryCandidate(
        raw_name="Fictional baseline facility",
        raw_operator="Example Compute",
        raw_city="Example-sur-Seine",
        latitude=48.85,
        longitude=2.35,
        source_name="peeringdb",
        source_external_id="baseline-1",
        source_url="https://example.invalid/baseline-1",
        last_seen_at=NOW,
    )
    covered = DiscoveryCandidate(
        raw_name="Fictional covered inventory lead",
        raw_operator="Example Compute",
        raw_city="Example-sur-Seine",
        latitude=48.8501,
        longitude=2.3501,
        source_name="cerema-enrezo",
        source_external_id="covered-1",
        source_url=ENREZO_DATASET_URL,
        source_record_status="inventory_lead_confidence_1",
        last_seen_at=NOW,
    )
    gap = DiscoveryCandidate(
        raw_name="Fictional regional project",
        raw_operator="Another Example Operator",
        raw_city="Far Example",
        latitude=47.0,
        longitude=1.0,
        source_name="drieat-idf-datacenters",
        source_external_id="gap-1",
        source_url=DRIEAT_DATASET_URL,
        source_record_status="planned",
        last_seen_at=NOW,
    )
    campus_nearby = DiscoveryCandidate(
        raw_name="Fictional nearby campus lead",
        raw_operator="Example Compute",
        raw_city="Example-sur-Seine",
        latitude=48.852,
        longitude=2.35,
        source_name="cerema-enrezo",
        source_external_id="campus-nearby-1",
        source_url=ENREZO_DATASET_URL,
        source_record_status="inventory_lead_confidence_1",
        last_seen_at=NOW,
    )
    nearby_target_only = DiscoveryCandidate(
        raw_name="Fictional consolidated record near regional project",
        raw_operator="Another Example Operator",
        raw_city="Far Example",
        latitude=47.0001,
        longitude=1.0001,
        source_name="cerema-enrezo",
        source_external_id="target-only-1",
        source_url=ENREZO_DATASET_URL,
        source_record_status="inventory_lead_confidence_2",
        last_seen_at=NOW,
    )

    report = build_national_gap_queue(
        [baseline, covered, gap, campus_nearby, nearby_target_only],
        max_distance_m=500,
        now=NOW,
    )

    assert report["summary"] == {
        "baseline_candidate_count": 1,
        "source_candidate_count": 4,
        "located_source_candidate_count": 4,
        "building_coverage_count": 1,
        "site_coverage_count": 0,
        "campus_proximity_count": 1,
        "covered_within_radius_count": 2,
        "gap_count": 2,
        "unlocated_count": 0,
        "review_queue_count": 3,
    }
    assert report["automatic_merge"] is False
    assert [item["source_external_id"] for item in report["gap_queue"]] == [
        "gap-1",
        "target-only-1",
    ]
    assert report["gap_queue"][0]["nearest_baseline"]["source_external_id"] == "baseline-1"
    assert report["gap_queue"][0]["nearest_baseline"]["distance_m"] > 500
    assert report["review_queue"][2]["source_external_id"] == "campus-nearby-1"
    assert report["review_queue"][2]["coverage_class"] == "campus_proximity"

    custom_radius = build_national_gap_queue(
        [baseline, campus_nearby],
        max_distance_m=100,
        now=NOW,
    )
    review_ids = [item["source_external_id"] for item in custom_radius["review_queue"]]
    assert review_ids == ["campus-nearby-1"]


def test_gap_queue_from_files_binds_the_baseline_and_verified_candidate_snapshot(
    tmp_path: Path, monkeypatch
) -> None:
    baseline_path = tmp_path / "baseline.json"
    baseline_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "method": {"automatic_merge": False},
                "candidates": [
                    {
                        "name": "Fictional baseline facility",
                        "operator": "Example Compute",
                        "address": None,
                        "city": "Example-sur-Seine",
                        "postal_code": None,
                        "latitude": 48.85,
                        "longitude": 2.35,
                        "source_name": "peeringdb",
                        "source_external_id": "baseline-1",
                        "source_url": "https://example.invalid/baseline-1",
                        "source_record_status": "ok",
                        "last_seen_at": NOW.isoformat(),
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "france_compute_watch.discovery.public_inventories._request_json",
        lambda url: HttpResponse(
            content=json.dumps(_enrezo_payload()).encode(),
            final_url=url,
        ),
    )
    collected = collect_enrezo(tmp_path / "discovery", now=NOW)

    report = build_national_gap_queue_from_files(
        baseline_path,
        [collected.candidate_path],
        max_distance_m=500,
        now=NOW,
    )

    assert report["summary"]["covered_within_radius_count"] == 1
    assert report["inputs"]["baseline_inventory"]["sha256"]
    assert report["inputs"]["candidate_envelopes"][0]["raw_content_hash"]

    contaminated = json.loads(baseline_path.read_text())
    contaminated["candidates"][0]["source_name"] = "cerema-enrezo"
    baseline_path.write_text(json.dumps(contaminated), encoding="utf-8")
    with pytest.raises(GapQueueError, match="pre-import baseline"):
        build_national_gap_queue_from_files(
            baseline_path,
            [collected.candidate_path],
            now=NOW,
        )


def test_national_discovery_and_gap_queue_cli_are_explicit_and_non_canonical(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(
        "france_compute_watch.discovery.public_inventories._request_json",
        lambda url: HttpResponse(
            content=json.dumps(
                _enrezo_payload() if "cartagene" in url else _datagouv_page()
            ).encode(),
            final_url=url,
        ),
    )
    monkeypatch.setattr(
        "france_compute_watch.discovery.public_inventories._request_bytes",
        lambda url, **_kwargs: HttpResponse(content=_drieat_gml(), final_url=url),
    )
    output_root = tmp_path / "discovery"

    discovery_result = runner.invoke(
        app,
        ["discover", "national", "--output-root", str(output_root)],
    )

    assert discovery_result.exit_code == 0, discovery_result.output
    assert "cerema-enrezo: 1 candidates" in discovery_result.output
    assert "drieat-idf-datacenters: 1 candidates" in discovery_result.output
    assert "data.gouv catalog: 1 datasets" in discovery_result.output
    assert "No canonical claims or automatic site merges" in discovery_result.output

    baseline_path = tmp_path / "baseline.json"
    baseline_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "method": {"automatic_merge": False},
                "candidates": [
                    {
                        "name": "Fictional baseline facility",
                        "operator": "Example Compute",
                        "address": None,
                        "city": "Example-sur-Seine",
                        "postal_code": None,
                        "latitude": 48.85,
                        "longitude": 2.35,
                        "source_name": "peeringdb",
                        "source_external_id": "baseline-1",
                        "source_url": "https://example.invalid/baseline-1",
                        "source_record_status": "ok",
                        "last_seen_at": NOW.isoformat(),
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    envelope_paths = sorted(output_root.glob("inbox/*.json"))
    report_path = tmp_path / "national-gaps.json"

    gap_result = runner.invoke(
        app,
        [
            "build-national-gap-queue",
            "--inventory",
            str(baseline_path),
            "--candidate-file",
            str(envelope_paths[0]),
            "--candidate-file",
            str(envelope_paths[1]),
            "--output",
            str(report_path),
            "--as-of",
            NOW.isoformat(),
        ],
    )

    assert gap_result.exit_code == 0, gap_result.output
    assert report_path.exists()
    assert json.loads(report_path.read_text())["automatic_merge"] is False
