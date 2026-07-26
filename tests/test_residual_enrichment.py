"""Offline tests for the second-pass candidate gap enrichment."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

from france_compute_watch.administrative.candidate_enrichment import (
    collect_candidate_enrichment,
)
from france_compute_watch.administrative.reporting import (
    AdministrativeReportError,
    write_residual_enrichment_report,
)
from france_compute_watch.administrative.residual_enrichment import (
    ResidualEnrichmentError,
    ResidualEnrichmentResult,
    clean_candidate_address,
    collect_residual_enrichment,
)
from france_compute_watch.administrative.schemas import ResidualEnrichmentManifest
from france_compute_watch.cli import app

NOW = datetime(2026, 7, 21, 18, tzinfo=UTC)


def _inventory(path: Path) -> Path:
    candidates = [
        {
            "id": "located-gap",
            "name": "Fictional Parcel DC",
            "address": "1 Parcel Road",
            "city": "Exampleville",
            "postal_code": "99999",
            "latitude": 48.8,
            "longitude": 2.3,
            "source_url": "https://example.invalid/located-gap",
        },
        {
            "id": "address-gap",
            "name": "Fictional Address DC",
            "address": "2 Research Road (Fictional campus), 99998 Test-sur-Seine",
            "city": "Wrong City",
            "postal_code": "99998",
            "latitude": None,
            "longitude": None,
            "source_url": "https://example.invalid/address-gap",
        },
        {
            "id": "site-member",
            "name": "Fictional Located Member",
            "address": "3 Member Road",
            "city": "Exampleville",
            "postal_code": "99999",
            "latitude": 48.81,
            "longitude": 2.31,
            "source_url": "https://example.invalid/site-member",
        },
        {
            "id": "linked-gap",
            "name": "Fictional Linked Alias",
            "address": None,
            "city": "Exampleville",
            "postal_code": None,
            "latitude": None,
            "longitude": None,
            "source_url": "https://example.invalid/linked-gap",
        },
        {
            "id": "manual-gap",
            "name": "Fictional Manual Lead",
            "address": None,
            "city": "Unknown",
            "postal_code": None,
            "latitude": None,
            "longitude": None,
            "source_url": "https://example.invalid/manual-gap",
        },
    ]
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "generated_at": NOW.isoformat(),
                "summary": {"candidate_count": len(candidates)},
                "candidates": candidates,
                "sites": [
                    {
                        "id": "site-fictional",
                        "candidate_ids": ["site-member"],
                        "centroid": {"latitude": 48.81, "longitude": 2.31},
                    }
                ],
                "unlocated_leads": [
                    {
                        "candidate": candidates[1],
                        "linked_site_ids": [],
                        "requires_human_review": True,
                    },
                    {
                        "candidate": candidates[3],
                        "linked_site_ids": ["site-fictional"],
                        "requires_human_review": True,
                    },
                    {
                        "candidate": candidates[4],
                        "linked_site_ids": [],
                        "requires_human_review": True,
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def _building(rnb_id: str) -> dict[str, object]:
    return {
        "rnb_id": rnb_id,
        "status": "constructed",
        "is_active": True,
        "distance": 0,
        "point": {"type": "Point", "coordinates": [2.31, 48.81]},
        "shape": None,
        "addresses": [],
        "ext_ids": [],
    }


def _base_fetch(url: str) -> bytes:
    if "/buildings/closest/" in url:
        point = parse_qs(urlparse(url).query)["point"][0]
        results = [_building("RNB-SITE-MEMBER")] if point == "48.8100000,2.3100000" else []
        return json.dumps({"next": None, "previous": None, "results": results}).encode()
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
    if "/api/cadastre/parcelle" in url:
        point = json.loads(parse_qs(urlparse(url).query)["geom"][0])["coordinates"]
        features = []
        if point == [2.3, 48.8]:
            features = [
                {
                    "type": "Feature",
                    "id": "parcel.fictional",
                    "geometry": None,
                    "properties": {"idu": "99999000AB0001"},
                }
            ]
        return json.dumps({"type": "FeatureCollection", "features": features}).encode()
    raise AssertionError(f"Unexpected base URL: {url}")


def _base_manifest(inventory_path: Path, output_root: Path) -> Path:
    return collect_candidate_enrichment(
        inventory_path,
        output_root,
        fetch=_base_fetch,
        request_interval=0,
        now=NOW,
    ).manifest_path


def _residual_fetch(url: str) -> bytes:
    if "data.geopf.fr/geocodage/search" in url:
        return json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [2.4, 48.9]},
                        "properties": {
                            "id": "99998_0002_00002",
                            "label": "2 Research Road 99998 Test-sur-Seine",
                            "score": 0.91,
                            "type": "housenumber",
                            "postcode": "99998",
                            "city": "Test-sur-Seine",
                        },
                    }
                ],
            }
        ).encode()
    if "/buildings/address/" in url:
        assert "cle_interop_ban=99998_0002_00002" in url
        return json.dumps(
            {"next": None, "previous": None, "results": [_building("RNB-ADDRESS-GAP")]}
        ).encode()
    if "/buildings/plot/" in url:
        assert "/99999000AB0001/" in url
        return json.dumps(
            {"next": None, "previous": None, "results": [_building("RNB-PARCEL-GAP")]}
        ).encode()
    if "/buildings/closest/" in url:
        return json.dumps({"next": None, "previous": None, "results": []}).encode()
    if "/api/cadastre/parcelle" in url:
        return json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {
                        "type": "Feature",
                        "id": "parcel.geocoded",
                        "geometry": None,
                        "properties": {"idu": "99998000AC0002"},
                    }
                ],
            }
        ).encode()
    raise AssertionError(f"Unexpected residual URL: {url}")


def test_clean_address_preserves_existing_postcode_and_removes_annotation() -> None:
    assert (
        clean_candidate_address(
            {
                "address": "2 Research Road (Fictional campus), 99998 Test-sur-Seine, France",
                "postal_code": "99998",
                "city": "Wrong City",
            }
        )
        == "2 Research Road, 99998 Test-sur-Seine"
    )


def test_residual_pass_recovers_parcel_and_precise_address_and_reuses_site_evidence(
    tmp_path: Path,
) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    output_root = tmp_path / "administrative"
    base_manifest = _base_manifest(inventory_path, output_root)

    result = collect_residual_enrichment(
        inventory_path,
        base_manifest,
        output_root,
        fetch=_residual_fetch,
        request_interval=0,
        now=NOW.replace(hour=19),
    )

    assert result.unresolved_candidates == 4
    assert result.recovered_rnb_candidates == 2
    assert result.reused_site_candidates == 1
    assert result.manual_review_candidates == 1
    manifest = ResidualEnrichmentManifest.model_validate_json(
        result.manifest_path.read_text(encoding="utf-8")
    )
    assert manifest.inventory_hash == hashlib.sha256(inventory_path.read_bytes()).hexdigest()
    assert manifest.base_manifest_hash == hashlib.sha256(base_manifest.read_bytes()).hexdigest()
    assert manifest.candidate_updates_created == 0
    assert manifest.automatic_merge is False
    assert manifest.status_claims_created == 0
    assert {record.candidate_id for record in manifest.candidates} == {
        "located-gap",
        "address-gap",
        "linked-gap",
        "manual-gap",
    }
    located = next(item for item in manifest.candidates if item.candidate_id == "located-gap")
    assert located.outcome == "recovered_rnb"
    assert located.rnb_ids == ["RNB-PARCEL-GAP"]
    address = next(item for item in manifest.candidates if item.candidate_id == "address-gap")
    assert address.outcome == "recovered_rnb"
    assert address.suggested_latitude == 48.9
    assert address.suggested_longitude == 2.4
    assert address.suggested_ban_id == "99998_0002_00002"
    linked = next(item for item in manifest.candidates if item.candidate_id == "linked-gap")
    assert linked.outcome == "reused_site_evidence"
    assert linked.linked_site_id == "site-fictional"
    assert linked.evidence_candidate_ids == ["site-member"]
    assert linked.rnb_ids == ["RNB-SITE-MEMBER"]
    assert len(manifest.queries) == 4
    assert all(query.status == "success" for query in manifest.queries)

    report_path = tmp_path / "residual-report.md"
    write_residual_enrichment_report(result.manifest_path, report_path)
    report = report_path.read_text(encoding="utf-8")
    assert "Residual Candidate Enrichment Review" in report
    assert "Recovered with a direct RNB suggestion: 2" in report
    assert "Fictional Manual Lead" in report
    assert "No candidate coordinate or canonical claim was changed" in report


def test_low_precision_geocoder_result_is_retained_without_downstream_queries(
    tmp_path: Path,
) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    output_root = tmp_path / "administrative"
    base_manifest = _base_manifest(inventory_path, output_root)
    calls: list[str] = []

    def fetch(url: str) -> bytes:
        calls.append(url)
        if "data.geopf.fr/geocodage/search" in url:
            return json.dumps(
                {
                    "type": "FeatureCollection",
                    "features": [
                        {
                            "type": "Feature",
                            "geometry": {"type": "Point", "coordinates": [2.4, 48.9]},
                            "properties": {
                                "id": "99998_0002",
                                "label": "Research Road 99998 Test-sur-Seine",
                                "score": 0.95,
                                "type": "street",
                                "postcode": "99998",
                            },
                        }
                    ],
                }
            ).encode()
        return _residual_fetch(url)

    result = collect_residual_enrichment(
        inventory_path,
        base_manifest,
        output_root,
        fetch=fetch,
        request_interval=0,
        now=NOW.replace(hour=20),
    )

    manifest = ResidualEnrichmentManifest.model_validate_json(
        result.manifest_path.read_text(encoding="utf-8")
    )
    address = next(item for item in manifest.candidates if item.candidate_id == "address-gap")
    assert address.outcome == "manual_required"
    assert address.geocoder_suggestions[0]["type"] == "street"
    assert address.suggested_latitude is None
    assert sum("data.geopf.fr" in url for url in calls) == 1
    assert not any("cle_interop_ban" in url for url in calls)


def test_precise_address_uses_one_closest_fallback_when_rnb_key_is_empty(
    tmp_path: Path,
) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    output_root = tmp_path / "administrative"
    base_manifest = _base_manifest(inventory_path, output_root)
    calls: list[str] = []

    def fetch(url: str) -> bytes:
        calls.append(url)
        if "/buildings/address/" in url:
            return json.dumps({"next": None, "previous": None, "results": []}).encode()
        if "/buildings/closest/" in url:
            assert "point=48.9000000%2C2.4000000" in url
            assert "radius=50" in url
            return json.dumps(
                {"next": None, "previous": None, "results": [_building("RNB-FALLBACK")]}
            ).encode()
        return _residual_fetch(url)

    result = collect_residual_enrichment(
        inventory_path,
        base_manifest,
        output_root,
        fetch=fetch,
        request_interval=0,
        now=NOW.replace(hour=20, minute=30),
    )

    manifest = ResidualEnrichmentManifest.model_validate_json(
        result.manifest_path.read_text(encoding="utf-8")
    )
    address = next(item for item in manifest.candidates if item.candidate_id == "address-gap")
    assert address.outcome == "recovered_rnb"
    assert address.rnb_ids == ["RNB-FALLBACK"]
    assert sum("/buildings/closest/" in url for url in calls) == 1


def test_residual_manifest_rejects_tampered_counts_and_report_rejects_changed_base(
    tmp_path: Path,
) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    output_root = tmp_path / "administrative"
    base_manifest = _base_manifest(inventory_path, output_root)
    result = collect_residual_enrichment(
        inventory_path,
        base_manifest,
        output_root,
        fetch=_residual_fetch,
        request_interval=0,
        now=NOW.replace(hour=21),
    )
    payload = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    payload["recovered_rnb_candidate_count"] += 1
    with pytest.raises(ValidationError, match="recovered RNB count"):
        ResidualEnrichmentManifest.model_validate(payload)

    payload["recovered_rnb_candidate_count"] -= 1
    recovered = next(item for item in payload["candidates"] if item["outcome"] == "recovered_rnb")
    recovered["rnb_ids"] = ["FABRICATED-RNB"]
    with pytest.raises(ValidationError, match="RNB IDs disagree"):
        ResidualEnrichmentManifest.model_validate(payload)

    hidden_raw = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    query = next(item for item in hidden_raw["queries"] if item["status"] == "success")
    query.update(
        {
            "status": "error",
            "result_count": 0,
            "results": [],
            "metadata": {},
            "error": "fabricated failure",
        }
    )
    with pytest.raises(ValidationError, match="failed residual queries cannot retain raw"):
        ResidualEnrichmentManifest.model_validate(hidden_raw)

    base_manifest.write_text("{}", encoding="utf-8")
    with pytest.raises(AdministrativeReportError, match="base enrichment manifest changed"):
        write_residual_enrichment_report(result.manifest_path, tmp_path / "report.md")


def test_report_rejects_residual_candidate_set_and_query_plan_tampering(
    tmp_path: Path,
) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    output_root = tmp_path / "administrative"
    base_manifest = _base_manifest(inventory_path, output_root)
    result = collect_residual_enrichment(
        inventory_path,
        base_manifest,
        output_root,
        fetch=_residual_fetch,
        request_interval=0,
        now=NOW.replace(hour=21, minute=30),
    )
    original = json.loads(result.manifest_path.read_text(encoding="utf-8"))

    wrong_set = json.loads(json.dumps(original))
    manual = next(item for item in wrong_set["candidates"] if not item["query_ids"])
    manual["candidate_id"] = "fabricated-residual"
    result.manifest_path.write_text(json.dumps(wrong_set), encoding="utf-8")
    with pytest.raises(AdministrativeReportError, match="exact parent unresolved set"):
        write_residual_enrichment_report(result.manifest_path, tmp_path / "wrong-set.md")

    injected_url = json.loads(json.dumps(original))
    query = injected_url["queries"][0]
    query["request_url"] = "https://example.invalid/injected"
    query["query_id"] = "rnb_plot-" + hashlib.sha256(query["request_url"].encode()).hexdigest()[:20]
    for candidate in injected_url["candidates"]:
        candidate["query_ids"] = [
            query["query_id"] if value == original["queries"][0]["query_id"] else value
            for value in candidate["query_ids"]
        ]
    result.manifest_path.write_text(json.dumps(injected_url), encoding="utf-8")
    with pytest.raises(AdministrativeReportError, match="approved official host"):
        write_residual_enrichment_report(result.manifest_path, tmp_path / "injected.md")

    external_path = json.loads(json.dumps(original))
    query = next(item for item in external_path["queries"] if item["status"] == "success")
    query["raw_snapshot_path"] = str(tmp_path / f"{query['query_id']}.json")
    result.manifest_path.write_text(json.dumps(external_path), encoding="utf-8")
    with pytest.raises(AdministrativeReportError, match="derived raw directory"):
        write_residual_enrichment_report(result.manifest_path, tmp_path / "outside.md")

    fabricated_reason = json.loads(json.dumps(original))
    fabricated_reason["candidates"][0]["reason"] = "Fabricated interpretation"
    result.manifest_path.write_text(json.dumps(fabricated_reason), encoding="utf-8")
    with pytest.raises(AdministrativeReportError, match="disposition disagrees"):
        write_residual_enrichment_report(result.manifest_path, tmp_path / "reason.md")


def test_refine_candidate_gaps_cli_processes_all_unresolved_candidates(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    inventory_path = tmp_path / "inventory.json"
    base_manifest = tmp_path / "base.json"
    result_manifest = tmp_path / "residual.json"
    for path in (inventory_path, base_manifest, result_manifest):
        path.write_text("{}", encoding="utf-8")
    captured: dict[str, object] = {}

    def fake_collect(
        inventory: Path,
        base: Path,
        output_root: Path,
        **kwargs: object,
    ) -> ResidualEnrichmentResult:
        captured.update(
            {"inventory": inventory, "base": base, "output_root": output_root, **kwargs}
        )
        return ResidualEnrichmentResult(
            manifest_path=result_manifest,
            unresolved_candidates=92,
            recovered_rnb_candidates=20,
            reused_site_candidates=17,
            manual_review_candidates=55,
            requests=80,
            successful_requests=80,
            failed_requests=0,
        )

    monkeypatch.setattr("france_compute_watch.cli.collect_residual_enrichment", fake_collect)
    result = CliRunner().invoke(
        app,
        [
            "admin",
            "refine-candidate-gaps",
            "--inventory",
            str(inventory_path),
            "--base-manifest",
            str(base_manifest),
            "--output-root",
            str(tmp_path / "administrative"),
            "--request-interval",
            "0",
        ],
    )

    assert result.exit_code == 0, result.output
    assert captured["inventory"] == inventory_path
    assert captured["base"] == base_manifest
    assert "92 unresolved candidates" in result.output
    assert (
        "No candidate coordinates, canonical projects, claims, or statuses were changed"
        in result.output
    )


def test_residual_collector_rejects_inventory_not_bound_to_base_manifest(
    tmp_path: Path,
) -> None:
    inventory_path = _inventory(tmp_path / "inventory.json")
    output_root = tmp_path / "administrative"
    base_manifest = _base_manifest(inventory_path, output_root)
    inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
    inventory["candidates"][0]["name"] = "Changed after base pass"
    inventory_path.write_text(json.dumps(inventory), encoding="utf-8")

    with pytest.raises(ResidualEnrichmentError, match="does not match the base"):
        collect_residual_enrichment(
            inventory_path,
            base_manifest,
            output_root,
            fetch=lambda _url: pytest.fail("must fail before network access"),
            request_interval=0,
            now=NOW.replace(hour=22),
        )
