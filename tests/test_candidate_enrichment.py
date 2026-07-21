"""Offline tests for whole-inventory geospatial candidate enrichment."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from france_compute_watch.administrative.candidate_enrichment import (
    CandidateEnrichmentError,
    CandidateEnrichmentResult,
    collect_candidate_enrichment,
)
from france_compute_watch.administrative.reporting import (
    AdministrativeReportError,
    write_candidate_enrichment_report,
)
from france_compute_watch.administrative.schemas import CandidateEnrichmentManifest
from france_compute_watch.cli import app

NOW = datetime(2026, 7, 21, 16, tzinfo=UTC)


def _inventory(path: Path) -> Path:
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "generated_at": NOW.isoformat(),
                "summary": {"candidate_count": 4},
                "candidates": [
                    {
                        "id": "candidate-a",
                        "name": "Fictional DC A",
                        "address": "1 Example Road",
                        "city": "Exampleville",
                        "postal_code": "99999",
                        "latitude": 48.85,
                        "longitude": 2.35,
                        "source_url": "https://example.invalid/a",
                    },
                    {
                        "id": "candidate-b",
                        "name": "Fictional DC B",
                        "address": "1 Example Road",
                        "city": "Exampleville",
                        "postal_code": "99999",
                        "latitude": 48.85,
                        "longitude": 2.35,
                        "source_url": "https://example.invalid/b",
                    },
                    {
                        "id": "candidate-c",
                        "name": "Fictional Address DC",
                        "address": "2 Research Avenue",
                        "city": "Test-sur-Seine",
                        "postal_code": "99998",
                        "latitude": None,
                        "longitude": None,
                        "source_url": "https://example.invalid/c",
                    },
                    {
                        "id": "candidate-d",
                        "name": "Fictional Unlocated DC",
                        "address": None,
                        "city": "Nowhere",
                        "postal_code": None,
                        "latitude": None,
                        "longitude": None,
                        "source_url": "https://example.invalid/d",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def _rnb_building(*, distance: float | None = 0.0) -> dict[str, object]:
    result: dict[str, object] = {
        "rnb_id": "FICTIONALRNB1",
        "status": "constructed",
        "is_active": True,
        "point": {"type": "Point", "coordinates": [2.35, 48.85]},
        "shape": {
            "type": "Polygon",
            "coordinates": [[[2.349, 48.849], [2.351, 48.849], [2.349, 48.849]]],
        },
        "addresses": [
            {
                "id": "99999_0001_00001",
                "ban_id": "fictional-ban-id",
                "street_number": "1",
                "street": "Example Road",
                "city_name": "Exampleville",
                "city_zipcode": "99999",
            }
        ],
        "ext_ids": [{"id": "fictional-bdtopo-id", "source": "bdtopo"}],
    }
    if distance is not None:
        result["distance"] = distance
    return result


def _successful_fetch(url: str) -> bytes:
    if "/buildings/closest/" in url:
        return json.dumps(
            {"next": None, "previous": None, "results": [_rnb_building()]}
        ).encode()
    if "/buildings/address/" in url:
        return json.dumps(
            {
                "next": None,
                "previous": None,
                "status": "ok",
                "score_ban": 0.97,
                "cle_interop_ban": "99998_0002_00002",
                "results": [_rnb_building(distance=None)],
            }
        ).encode()
    if "/api/cadastre/parcelle" in url:
        return json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "id": "parcel.fictional",
                        "geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[2.349, 48.849], [2.351, 48.849], [2.349, 48.849]]
                            ],
                        },
                        "properties": {
                            "idu": "99999000AB0001",
                            "code_insee": "99999",
                            "section": "AB",
                            "numero": "0001",
                        },
                    }
                ],
            }
        ).encode()
    raise AssertionError(f"Unexpected URL: {url}")


def test_whole_inventory_enrichment_deduplicates_queries_and_preserves_provenance(
    tmp_path: Path,
) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")

    result = collect_candidate_enrichment(
        inventory_path,
        tmp_path / "administrative",
        fetch=_successful_fetch,
        request_interval=0,
        now=NOW,
    )

    assert result.candidates == 4
    assert result.query_groups == 2
    assert result.requests == 3
    assert result.successful_requests == 3
    assert result.failed_requests == 0
    manifest = CandidateEnrichmentManifest.model_validate_json(
        result.manifest_path.read_text(encoding="utf-8")
    )
    assert manifest.inventory_hash == hashlib.sha256(inventory_path.read_bytes()).hexdigest()
    assert manifest.located_candidate_count == 2
    assert manifest.address_candidate_count == 1
    assert manifest.skipped_candidate_count == 1
    assert manifest.candidate_updates_created == 0
    assert manifest.automatic_merge is False
    assert manifest.status_claims_created == 0
    assert len(manifest.candidate_bindings) == 4

    coordinate_group = next(
        group for group in manifest.query_groups if group.method == "coordinates"
    )
    assert coordinate_group.candidate_ids == ["candidate-a", "candidate-b"]
    assert {query.service for query in coordinate_group.queries} == {
        "rnb_closest",
        "cadastre_parcelle",
    }
    assert all(query.status == "success" for query in coordinate_group.queries)
    rnb_query = next(query for query in coordinate_group.queries if query.service == "rnb_closest")
    assert rnb_query.result_count == 1
    assert rnb_query.results[0]["rnb_id"] == "FICTIONALRNB1"
    assert rnb_query.results[0]["shape_geometry_hash"]
    assert "shape" not in rnb_query.results[0]

    address_group = next(group for group in manifest.query_groups if group.method == "address")
    assert address_group.address_query == "2 Research Avenue, 99998 Test-sur-Seine"
    assert address_group.queries[0].metadata["score_ban"] == 0.97
    skipped = next(
        item for item in manifest.candidate_bindings if item.candidate_id == "candidate-d"
    )
    assert skipped.method == "skipped"
    assert skipped.skipped_reason == "missing coordinates and street address"

    for query in (item for group in manifest.query_groups for item in group.queries):
        assert query.raw_snapshot_path is not None
        snapshot = Path(query.raw_snapshot_path)
        assert snapshot.exists()
        assert hashlib.sha256(snapshot.read_bytes()).hexdigest() == query.content_hash

    report_path = tmp_path / "candidate-enrichment.md"
    write_candidate_enrichment_report(result.manifest_path, report_path)
    report = report_path.read_text(encoding="utf-8")
    assert "Whole-Inventory Candidate Enrichment Review" in report
    assert "Candidates represented: 4" in report
    assert "Coordinate groups whose point falls inside one RNB building: 1" in report
    assert "No candidate coordinate or canonical claim was changed" in report


def test_enrichment_records_errors_and_resume_retries_only_failed_requests(tmp_path: Path) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    calls: list[str] = []

    def partial_fetch(url: str) -> bytes:
        calls.append(url)
        if "/api/cadastre/parcelle" in url:
            raise OSError("fictional API Carto timeout")
        return _successful_fetch(url)

    first = collect_candidate_enrichment(
        inventory_path,
        tmp_path / "administrative",
        fetch=partial_fetch,
        request_interval=0,
        now=NOW,
    )

    assert first.successful_requests == 2
    assert first.failed_requests == 1
    first_call_count = len(calls)

    resumed = collect_candidate_enrichment(
        inventory_path,
        tmp_path / "administrative",
        fetch=_successful_fetch,
        request_interval=0,
        resume_manifest=first.manifest_path,
    )

    assert resumed.manifest_path == first.manifest_path
    assert resumed.successful_requests == 3
    assert resumed.failed_requests == 0
    manifest = CandidateEnrichmentManifest.model_validate_json(
        resumed.manifest_path.read_text(encoding="utf-8")
    )
    assert manifest.resume_count == 1
    assert manifest.completed_at is not None
    assert first_call_count == 3


def test_rnb_address_null_results_are_a_successful_empty_match(tmp_path: Path) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")

    def fetch(url: str) -> bytes:
        if "/buildings/address/" in url:
            return json.dumps(
                {
                    "next": None,
                    "previous": None,
                    "status": "geocoding_no_result",
                    "score_ban": None,
                    "cle_interop_ban": None,
                    "results": None,
                }
            ).encode()
        return _successful_fetch(url)

    result = collect_candidate_enrichment(
        inventory_path,
        tmp_path / "administrative",
        fetch=fetch,
        request_interval=0,
        now=NOW,
    )

    manifest = CandidateEnrichmentManifest.model_validate_json(
        result.manifest_path.read_text(encoding="utf-8")
    )
    query = next(
        query
        for group in manifest.query_groups
        for query in group.queries
        if query.service == "rnb_address"
    )
    assert query.status == "success"
    assert query.result_count == 0
    assert query.metadata["status"] == "geocoding_no_result"

    report_path = tmp_path / "empty-address-report.md"
    write_candidate_enrichment_report(result.manifest_path, report_path)
    report = report_path.read_text(encoding="utf-8")
    assert "## Candidates without an RNB building result" in report
    assert "Fictional Address DC" in report
    assert "geocoding_no_result" in report


def test_resume_rejects_a_query_plan_not_derived_from_the_inventory(tmp_path: Path) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    result = collect_candidate_enrichment(
        inventory_path,
        tmp_path / "administrative",
        fetch=_successful_fetch,
        request_interval=0,
        now=NOW,
    )
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    manifest["query_groups"][0]["queries"][0]["request_url"] = (
        "https://example.invalid/injected"
    )
    result.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(CandidateEnrichmentError, match="query plan"):
        collect_candidate_enrichment(
            inventory_path,
            tmp_path / "administrative",
            fetch=lambda _url: pytest.fail("tampered URL must not be fetched"),
            request_interval=0,
            resume_manifest=result.manifest_path,
        )


def test_report_and_resume_reject_derived_results_that_disagree_with_raw_snapshot(
    tmp_path: Path,
) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    result = collect_candidate_enrichment(
        inventory_path,
        tmp_path / "administrative",
        fetch=_successful_fetch,
        request_interval=0,
        now=NOW,
    )
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    rnb_query = next(
        query
        for group in manifest["query_groups"]
        for query in group["queries"]
        if query["service"] == "rnb_closest"
    )
    rnb_query["results"][0]["rnb_id"] = "FABRICATEDRNB"
    result.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(AdministrativeReportError, match="derived result"):
        write_candidate_enrichment_report(
            result.manifest_path,
            tmp_path / "tampered-report.md",
        )
    with pytest.raises(CandidateEnrichmentError, match="derived result"):
        collect_candidate_enrichment(
            inventory_path,
            tmp_path / "administrative",
            fetch=lambda _url: pytest.fail("tampered success must not be fetched"),
            request_interval=0,
            resume_manifest=result.manifest_path,
        )


def test_fresh_run_refuses_to_overwrite_an_existing_run(tmp_path: Path) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    output_root = tmp_path / "administrative"
    collect_candidate_enrichment(
        inventory_path,
        output_root,
        fetch=_successful_fetch,
        request_interval=0,
        now=NOW,
    )

    with pytest.raises(CandidateEnrichmentError, match="Could not create"):
        collect_candidate_enrichment(
            inventory_path,
            output_root,
            fetch=_successful_fetch,
            request_interval=0,
            now=NOW,
        )


def test_candidate_report_rejects_a_symlinked_inventory(tmp_path: Path) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    result = collect_candidate_enrichment(
        inventory_path,
        tmp_path / "administrative",
        fetch=_successful_fetch,
        request_interval=0,
        now=NOW,
    )
    inventory_link = tmp_path / "inventory-link.json"
    inventory_link.symlink_to(inventory_path)
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    manifest["inventory_path"] = str(inventory_link)
    result.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(AdministrativeReportError, match="Could not open candidate inventory"):
        write_candidate_enrichment_report(
            result.manifest_path,
            tmp_path / "unsafe-report.md",
        )


def test_manifest_rejects_error_results_and_tampered_match_aggregates(tmp_path: Path) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    result = collect_candidate_enrichment(
        inventory_path,
        tmp_path / "administrative",
        fetch=_successful_fetch,
        request_interval=0,
        now=NOW,
    )
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    manifest["rnb_match_candidate_count"] += 1
    with pytest.raises(ValidationError, match="RNB match candidate count"):
        CandidateEnrichmentManifest.model_validate(manifest)

    manifest["rnb_match_candidate_count"] -= 1
    query = manifest["query_groups"][0]["queries"][0]
    query.update(
        {
            "status": "error",
            "error": "fictional parse failure",
            "result_count": 1,
            "results": [{"rnb_id": "FABRICATEDRNB"}],
        }
    )
    with pytest.raises(ValidationError, match="failed queries cannot retain derived results"):
        CandidateEnrichmentManifest.model_validate(manifest)


def test_enrichment_rejects_duplicate_candidate_ids(tmp_path: Path) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    inventory["candidates"][1]["id"] = "candidate-a"
    inventory_path.write_text(json.dumps(inventory), encoding="utf-8")

    with pytest.raises(CandidateEnrichmentError, match="duplicate candidate ID"):
        collect_candidate_enrichment(
            inventory_path,
            tmp_path / "administrative",
            fetch=_successful_fetch,
            request_interval=0,
            now=NOW,
        )


def test_enrich_candidates_cli_processes_the_complete_inventory_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    manifest_path = tmp_path / "candidate-enrichment.json"
    manifest_path.write_text("{}", encoding="utf-8")
    captured: dict[str, object] = {}

    def fake_collect(
        inventory: Path,
        output_root: Path,
        **kwargs: object,
    ) -> CandidateEnrichmentResult:
        captured.update({"inventory": inventory, "output_root": output_root, **kwargs})
        return CandidateEnrichmentResult(
            manifest_path=manifest_path,
            candidates=4,
            query_groups=2,
            requests=3,
            successful_requests=3,
            failed_requests=0,
            rnb_matched_candidates=3,
            parcel_matched_candidates=2,
        )

    monkeypatch.setattr(
        "france_compute_watch.cli.collect_candidate_enrichment",
        fake_collect,
    )
    result = CliRunner().invoke(
        app,
        [
            "admin",
            "enrich-candidates",
            "--inventory",
            str(inventory_path),
            "--output-root",
            str(tmp_path / "administrative"),
            "--request-interval",
            "0",
            "--checkpoint-every",
            "1",
        ],
    )

    assert result.exit_code == 0, result.output
    assert captured["inventory"] == inventory_path
    assert "4 candidates" in result.output
    assert (
        "No candidate coordinates, canonical projects, claims, or statuses were changed"
        in result.output
    )
