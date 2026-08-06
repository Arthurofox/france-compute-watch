"""Offline tests for satellite-scene discovery and evidence quarantine."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import pytest
from typer.testing import CliRunner

from france_compute_watch.cli import app
from france_compute_watch.satellite import (
    SatelliteCollectionError,
    _request_bytes,
    collect_satellite_observations,
    load_monitoring_aoi,
    normalize_stac_items,
)

runner = CliRunner()


class _FakeHttpResponse:
    def __init__(self, content: bytes, *, final_url: str, content_length: int | None = None):
        self._stream = BytesIO(content)
        self._final_url = final_url
        self.headers = {}
        if content_length is not None:
            self.headers["Content-Length"] = str(content_length)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def geturl(self) -> str:
        return self._final_url

    def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)


def _write_fictional_aoi(path: Path) -> Path:
    path.write_text(
        json.dumps(
            {
                "type": "Feature",
                "properties": {
                    "target_id": "fictional-campus-alpha",
                    "target_name": "Fictional Campus Alpha",
                    "geometry_source_url": "https://example.invalid/official-plan.pdf",
                    "geometry_method": "manual_georeferencing_of_official_plan",
                    "geometry_accuracy": "monitoring_only_not_cadastral",
                },
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [2.0, 48.0],
                            [2.02, 48.0],
                            [2.02, 48.01],
                            [2.0, 48.01],
                            [2.0, 48.0],
                        ]
                    ],
                },
            }
        ),
        encoding="utf-8",
    )
    return path


def _stac_payload() -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "id": "S2B_FICTIONAL_20260601_T31XXX",
                "properties": {
                    "datetime": "2026-06-01T10:45:00Z",
                    "eo:cloud_cover": 2.5,
                    "s2:mgrs_tile": "31XXX",
                },
            },
            {
                "type": "Feature",
                "id": "S2A_FICTIONAL_20260501_T31XXX",
                "properties": {
                    "datetime": "2026-05-01T10:45:00Z",
                    "eo:cloud_cover": 0.2,
                    "s2:mgrs_tile": "31XXX",
                },
            },
        ],
    }


def test_load_monitoring_aoi_requires_provenance_and_computes_bbox(tmp_path: Path) -> None:
    aoi = load_monitoring_aoi(_write_fictional_aoi(tmp_path / "aoi.geojson"))

    assert aoi.target_id == "fictional-campus-alpha"
    assert aoi.bbox == (2.0, 48.0, 2.02, 48.01)
    assert aoi.geometry_accuracy == "monitoring_only_not_cadastral"

    invalid = json.loads((tmp_path / "aoi.geojson").read_text(encoding="utf-8"))
    del invalid["properties"]["geometry_source_url"]
    (tmp_path / "invalid.geojson").write_text(json.dumps(invalid), encoding="utf-8")
    with pytest.raises(SatelliteCollectionError, match="geometry_source_url"):
        load_monitoring_aoi(tmp_path / "invalid.geojson")


def test_normalize_stac_items_builds_stable_provenance_urls() -> None:
    scenes = normalize_stac_items(_stac_payload(), bbox=(2.0, 48.0, 2.02, 48.01))

    assert [scene.acquired_at.date().isoformat() for scene in scenes] == [
        "2026-05-01",
        "2026-06-01",
    ]
    assert scenes[0].scene_cloud_cover == 0.2
    assert scenes[0].stac_item_url.endswith("/S2A_FICTIONAL_20260501_T31XXX")
    assert "/bbox/2.0,48.0,2.02,48.01/" in scenes[0].preview_url
    assert parse_qs(urlsplit(scenes[0].preview_url).query)["asset_bidx"] == ["visual|1,2,3"]


def test_satellite_network_reader_is_bounded_and_rejects_redirects(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "france_compute_watch.safe_http._open_request",
        lambda *_args, **_kwargs: _FakeHttpResponse(
            b"{}",
            final_url="https://planetarycomputer.microsoft.com/api/stac/v1/search",
            content_length=2,
        ),
    )
    assert _request_bytes("https://planetarycomputer.microsoft.com/api/stac/v1/search") == b"{}"

    monkeypatch.setattr(
        "france_compute_watch.safe_http._open_request",
        lambda *_args, **_kwargs: _FakeHttpResponse(
            b"{}",
            final_url="https://example.invalid/redirect",
        ),
    )
    with pytest.raises(SatelliteCollectionError, match="Unsafe HTTP redirect"):
        _request_bytes("https://planetarycomputer.microsoft.com/api/stac/v1/search")

    monkeypatch.setattr(
        "france_compute_watch.safe_http._open_request",
        lambda *_args, **_kwargs: _FakeHttpResponse(
            b"oversized",
            final_url="https://planetarycomputer.microsoft.com/api/stac/v1/search",
            content_length=9,
        ),
    )
    with pytest.raises(SatelliteCollectionError, match="4 byte limit"):
        _request_bytes(
            "https://planetarycomputer.microsoft.com/api/stac/v1/search",
            max_bytes=4,
        )


def test_satellite_network_reader_retries_transient_http_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    attempts = 0

    def flaky_urlopen(*_args, **_kwargs):
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise HTTPError("https://example.invalid", 500, "temporary", {}, None)
        return _FakeHttpResponse(
            b"{}",
            final_url="https://planetarycomputer.microsoft.com/api/stac/v1/search",
        )

    monkeypatch.setattr("france_compute_watch.safe_http._open_request", flaky_urlopen)
    monkeypatch.setattr("france_compute_watch.safe_http.sleep", lambda _seconds: None)

    assert _request_bytes("https://planetarycomputer.microsoft.com/api/stac/v1/search") == b"{}"
    assert attempts == 3


def test_satellite_preview_get_does_not_send_json_content_type(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def inspect_request(request, **_kwargs):
        assert request.get_method() == "GET"
        assert request.get_header("Content-type") is None
        return _FakeHttpResponse(
            b"preview",
            final_url="https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png",
        )

    monkeypatch.setattr("france_compute_watch.safe_http._open_request", inspect_request)

    assert _request_bytes(
        "https://planetarycomputer.microsoft.com/api/data/v1/item/preview.png"
    ) == (b"preview")


def test_collect_satellite_observations_writes_immutable_raw_manifest_and_previews(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw_payload = (json.dumps(_stac_payload(), separators=(",", ":")) + "\n").encode()
    preview_bytes = b"\x89PNG\r\n\x1a\nfictional-preview"
    requested: list[tuple[str, bytes | None]] = []

    def fake_request(url: str, *, data: bytes | None = None, **_kwargs) -> bytes:
        requested.append((url, data))
        return raw_payload if data is not None else preview_bytes

    monkeypatch.setattr("france_compute_watch.satellite._request_bytes", fake_request)
    result = collect_satellite_observations(
        _write_fictional_aoi(tmp_path / "aoi.geojson"),
        tmp_path / "satellite",
        start="2026-05-01",
        end="2026-06-30",
        max_cloud=10,
        limit=20,
        download_previews=True,
        retrieved_at=datetime(2026, 7, 1, 12, tzinfo=UTC),
    )

    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))
    raw_snapshot = result.raw_path.read_bytes()
    preview_paths = [Path(item["preview_path"]) for item in manifest["observations"]]

    assert raw_snapshot == raw_payload
    assert result.observations == 2
    assert manifest["canonical_status_changed"] is False
    assert manifest["dataset"]["ground_sample_distance_m"] == 10
    assert manifest["aoi"]["geometry_accuracy"] == "monitoring_only_not_cadastral"
    assert manifest["query"]["datetime"] == "2026-05-01T00:00:00Z/2026-06-30T23:59:59Z"
    assert all(path.read_bytes() == preview_bytes for path in preview_paths)
    assert all(item["human_review_status"] == "unreviewed" for item in manifest["observations"])
    assert len(requested) == 3


def test_preview_failures_are_recorded_without_losing_catalog_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw_payload = json.dumps(_stac_payload()).encode()

    def fail_previews(url: str, *, data: bytes | None = None, **_kwargs) -> bytes:
        if data is not None:
            return raw_payload
        raise SatelliteCollectionError(f"temporary preview failure for {url}")

    monkeypatch.setattr("france_compute_watch.satellite._request_bytes", fail_previews)
    result = collect_satellite_observations(
        _write_fictional_aoi(tmp_path / "aoi.geojson"),
        tmp_path / "satellite",
        start="2026-05-01",
        end="2026-06-30",
        download_previews=True,
        retrieved_at=datetime(2026, 7, 1, 13, tzinfo=UTC),
    )
    manifest = json.loads(result.manifest_path.read_text(encoding="utf-8"))

    assert result.observations == 2
    assert result.previews == 0
    assert result.preview_failures == 2
    assert all(
        observation["preview_download_status"] == "failed"
        for observation in manifest["observations"]
    )
    assert all(
        "temporary preview failure" in observation["preview_error"]
        for observation in manifest["observations"]
    )


def test_collect_rejects_invalid_ranges_and_unsafe_stac_ids(tmp_path: Path) -> None:
    aoi_path = _write_fictional_aoi(tmp_path / "aoi.geojson")
    with pytest.raises(SatelliteCollectionError, match="start date"):
        collect_satellite_observations(
            aoi_path,
            tmp_path / "satellite",
            start="2026-07-01",
            end="2026-06-01",
        )

    payload = _stac_payload()
    payload["features"][0]["id"] = "../../unsafe"
    with pytest.raises(SatelliteCollectionError, match="unsafe item id"):
        normalize_stac_items(payload, bbox=(2.0, 48.0, 2.02, 48.01))


def test_satellite_cli_reports_quarantine_without_status_change(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    aoi_path = _write_fictional_aoi(tmp_path / "aoi.geojson")
    raw_payload = json.dumps(_stac_payload()).encode()

    monkeypatch.setattr(
        "france_compute_watch.satellite._request_bytes",
        lambda _url, *, data=None, **_kwargs: raw_payload if data is not None else b"",
    )
    result = runner.invoke(
        app,
        [
            "satellite",
            "collect",
            "--aoi",
            str(aoi_path),
            "--output-root",
            str(tmp_path / "satellite"),
            "--start",
            "2026-05-01",
            "--end",
            "2026-06-30",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "2 Sentinel-2 observations" in result.output
    assert "No canonical project status was changed" in result.output


def test_satellite_cli_calculates_default_end_date_when_invoked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class _FrozenDateTime:
        @classmethod
        def now(cls, _timezone):
            return datetime(2030, 1, 2, 12, tzinfo=UTC)

    aoi_path = _write_fictional_aoi(tmp_path / "aoi.geojson")
    monkeypatch.setattr("france_compute_watch.cli.datetime", _FrozenDateTime)
    monkeypatch.setattr(
        "france_compute_watch.satellite._request_bytes",
        lambda _url, *, data=None, **_kwargs: json.dumps(_stac_payload()).encode(),
    )

    result = runner.invoke(
        app,
        [
            "satellite",
            "collect",
            "--aoi",
            str(aoi_path),
            "--output-root",
            str(tmp_path / "satellite"),
            "--start",
            "2026-05-01",
        ],
    )

    assert result.exit_code == 0, result.output
    manifest_path = next((tmp_path / "satellite" / "inbox").glob("*.json"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["query"]["datetime"].endswith("/2030-01-02T23:59:59Z")
