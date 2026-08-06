"""Free Sentinel-2 scene discovery with immutable evidence quarantine."""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlsplit

from france_compute_watch.safe_http import SafeHttpError, request_bytes
from france_compute_watch.safe_io import (
    UnsafeFileError,
    read_regular_file,
    write_new_regular_file,
)

STAC_SEARCH_URL = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
STAC_ITEM_ROOT = (
    "https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-2-l2a/items"
)
DATA_API_ROOT = "https://planetarycomputer.microsoft.com/api/data/v1/item"
SENTINEL_LICENSE_URL = "https://cds.climate.copernicus.eu/licences/ec-sentinel"
USER_AGENT = "FranceComputeWatch/0.1 evidence-first-satellite-research"
MAX_AOI_BYTES = 2 * 1024 * 1024
MAX_STAC_BYTES = 16 * 1024 * 1024
MAX_PREVIEW_BYTES = 32 * 1024 * 1024
_ITEM_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,249}")
_TARGET_ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9-]{0,99}")


class SatelliteCollectionError(RuntimeError):
    """Raised when satellite evidence cannot be collected safely."""


@dataclass(frozen=True)
class MonitoringAoi:
    """One provenance-bearing monitoring geometry."""

    target_id: str
    target_name: str
    geometry_source_url: str
    geometry_method: str
    geometry_accuracy: str
    bbox: tuple[float, float, float, float]
    feature: dict[str, Any]
    content_hash: str


@dataclass(frozen=True)
class SatelliteScene:
    """Normalized catalog evidence for one Sentinel-2 acquisition."""

    item_id: str
    acquired_at: datetime
    scene_cloud_cover: float
    mgrs_tile: str | None
    stac_item_url: str
    preview_url: str


@dataclass(frozen=True)
class SatelliteCollectionResult:
    """Immutable artifacts created by one satellite collection run."""

    raw_path: Path
    manifest_path: Path
    observations: int
    previews: int
    preview_failures: int


def _required_property(properties: dict[str, Any], name: str) -> str:
    value = properties.get(name)
    if not isinstance(value, str) or not value.strip():
        raise SatelliteCollectionError(f"AOI property {name} must be a non-empty string")
    return value.strip()


def _polygon_bbox(geometry: Any) -> tuple[float, float, float, float]:
    if not isinstance(geometry, dict) or geometry.get("type") != "Polygon":
        raise SatelliteCollectionError("AOI geometry must be a GeoJSON Polygon")
    coordinates = geometry.get("coordinates")
    if not isinstance(coordinates, list) or not coordinates or not isinstance(coordinates[0], list):
        raise SatelliteCollectionError("AOI Polygon must contain an exterior ring")
    exterior = coordinates[0]
    if len(exterior) < 4 or exterior[0] != exterior[-1]:
        raise SatelliteCollectionError("AOI exterior ring must be closed and contain four points")
    points: list[tuple[float, float]] = []
    for position in exterior:
        if not isinstance(position, list) or len(position) < 2:
            raise SatelliteCollectionError("AOI positions must contain longitude and latitude")
        longitude, latitude = position[:2]
        if (
            isinstance(longitude, bool)
            or isinstance(latitude, bool)
            or not isinstance(longitude, int | float)
            or not isinstance(latitude, int | float)
            or not math.isfinite(longitude)
            or not math.isfinite(latitude)
            or not -180 <= longitude <= 180
            or not -90 <= latitude <= 90
        ):
            raise SatelliteCollectionError("AOI positions must be finite WGS84 coordinates")
        points.append((float(longitude), float(latitude)))
    longitudes, latitudes = zip(*points, strict=True)
    bbox = (min(longitudes), min(latitudes), max(longitudes), max(latitudes))
    if bbox[0] == bbox[2] or bbox[1] == bbox[3]:
        raise SatelliteCollectionError("AOI Polygon must have a non-zero bounding box")
    return bbox


def load_monitoring_aoi(path: Path) -> MonitoringAoi:
    """Load a bounded AOI and require provenance suitable for evidence collection."""
    try:
        content = read_regular_file(path, max_bytes=MAX_AOI_BYTES, label="satellite AOI")
        feature = json.loads(content)
    except (UnsafeFileError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SatelliteCollectionError(f"Could not load satellite AOI {path}: {error}") from error
    if not isinstance(feature, dict) or feature.get("type") != "Feature":
        raise SatelliteCollectionError("AOI must be one GeoJSON Feature")
    properties = feature.get("properties")
    if not isinstance(properties, dict):
        raise SatelliteCollectionError("AOI Feature must contain properties")
    target_id = _required_property(properties, "target_id")
    if not _TARGET_ID_PATTERN.fullmatch(target_id):
        raise SatelliteCollectionError("AOI target_id must be a lowercase hyphenated identifier")
    source_url = _required_property(properties, "geometry_source_url")
    parsed_source = urlsplit(source_url)
    if parsed_source.scheme != "https" or not parsed_source.hostname:
        raise SatelliteCollectionError("AOI geometry_source_url must be an HTTPS URL")
    return MonitoringAoi(
        target_id=target_id,
        target_name=_required_property(properties, "target_name"),
        geometry_source_url=source_url,
        geometry_method=_required_property(properties, "geometry_method"),
        geometry_accuracy=_required_property(properties, "geometry_accuracy"),
        bbox=_polygon_bbox(feature.get("geometry")),
        feature=feature,
        content_hash=hashlib.sha256(content).hexdigest(),
    )


def _format_bbox(bbox: tuple[float, float, float, float]) -> str:
    return ",".join(str(value) for value in bbox)


def _preview_url(item_id: str, bbox: tuple[float, float, float, float]) -> str:
    parameters = urlencode(
        {
            "collection": "sentinel-2-l2a",
            "item": item_id,
            "assets": "visual",
            "asset_bidx": "visual|1,2,3",
            "nodata": 0,
            "format": "png",
        }
    )
    return f"{DATA_API_ROOT}/bbox/{_format_bbox(bbox)}/1024x768.png?{parameters}"


def _parse_datetime(value: Any, *, item_id: str) -> datetime:
    if not isinstance(value, str):
        raise SatelliteCollectionError(f"STAC item {item_id} has no acquisition datetime")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise SatelliteCollectionError(
            f"STAC item {item_id} has an invalid acquisition datetime"
        ) from error
    if parsed.tzinfo is None:
        raise SatelliteCollectionError(f"STAC item {item_id} datetime must include a timezone")
    return parsed.astimezone(UTC)


def normalize_stac_items(
    payload: dict[str, Any], *, bbox: tuple[float, float, float, float]
) -> list[SatelliteScene]:
    """Normalize STAC features without interpreting physical project status."""
    features = payload.get("features")
    if not isinstance(features, list):
        raise SatelliteCollectionError("STAC response does not contain a feature list")
    scenes: list[SatelliteScene] = []
    for feature in features:
        if not isinstance(feature, dict):
            raise SatelliteCollectionError("STAC response contains a non-object feature")
        item_id = feature.get("id")
        if not isinstance(item_id, str) or not _ITEM_ID_PATTERN.fullmatch(item_id):
            raise SatelliteCollectionError(f"STAC response contains an unsafe item id: {item_id!r}")
        properties = feature.get("properties")
        if not isinstance(properties, dict):
            raise SatelliteCollectionError(f"STAC item {item_id} has no properties")
        cloud_cover = properties.get("eo:cloud_cover")
        if (
            isinstance(cloud_cover, bool)
            or not isinstance(cloud_cover, int | float)
            or not math.isfinite(cloud_cover)
            or not 0 <= cloud_cover <= 100
        ):
            raise SatelliteCollectionError(f"STAC item {item_id} has invalid cloud cover")
        tile = properties.get("s2:mgrs_tile")
        scenes.append(
            SatelliteScene(
                item_id=item_id,
                acquired_at=_parse_datetime(properties.get("datetime"), item_id=item_id),
                scene_cloud_cover=float(cloud_cover),
                mgrs_tile=str(tile) if tile is not None else None,
                stac_item_url=f"{STAC_ITEM_ROOT}/{item_id}",
                preview_url=_preview_url(item_id, bbox),
            )
        )
    return sorted(scenes, key=lambda scene: (scene.acquired_at, scene.item_id))


def _request_bytes(
    url: str,
    *,
    data: bytes | None = None,
    timeout: int = 120,
    max_bytes: int = MAX_STAC_BYTES,
    retries: int = 2,
) -> bytes:
    try:
        return request_bytes(
            url,
            allowed_hosts={"planetarycomputer.microsoft.com"},
            accept="application/json" if data is not None else "image/png",
            user_agent=USER_AGENT,
            timeout=timeout,
            max_bytes=max_bytes,
            attempts=retries + 1,
            data=data,
            content_type="application/json" if data is not None else None,
        )
    except SafeHttpError as error:
        raise SatelliteCollectionError(f"Could not collect {url}: {error}") from error


def _date_range(start: str, end: str) -> tuple[date, date, str]:
    try:
        start_date = date.fromisoformat(start)
        end_date = date.fromisoformat(end)
    except ValueError as error:
        raise SatelliteCollectionError("Satellite dates must use YYYY-MM-DD") from error
    if start_date > end_date:
        raise SatelliteCollectionError("Satellite start date must not be after the end date")
    interval = f"{start_date.isoformat()}T00:00:00Z/{end_date.isoformat()}T23:59:59Z"
    return start_date, end_date, interval


def collect_satellite_observations(
    aoi_path: Path,
    output_root: Path,
    *,
    start: str,
    end: str,
    max_cloud: float = 20,
    limit: int = 20,
    download_previews: bool = False,
    retrieved_at: datetime | None = None,
) -> SatelliteCollectionResult:
    """Discover Sentinel-2 L2A scenes and quarantine raw evidence and optional crops."""
    aoi = load_monitoring_aoi(aoi_path)
    _, _, interval = _date_range(start, end)
    if not math.isfinite(max_cloud) or not 0 <= max_cloud <= 100:
        raise SatelliteCollectionError("Maximum cloud cover must be between 0 and 100")
    if isinstance(limit, bool) or not 1 <= limit <= 100:
        raise SatelliteCollectionError("Satellite result limit must be between 1 and 100")
    timestamp = (retrieved_at or datetime.now(UTC)).astimezone(UTC)
    query = {
        "collections": ["sentinel-2-l2a"],
        "bbox": list(aoi.bbox),
        "datetime": interval,
        "query": {"eo:cloud_cover": {"lt": max_cloud}},
        "limit": limit,
        "sortby": [{"field": "properties.datetime", "direction": "asc"}],
    }
    query_bytes = json.dumps(query, separators=(",", ":")).encode()
    raw_bytes = _request_bytes(STAC_SEARCH_URL, data=query_bytes, max_bytes=MAX_STAC_BYTES)
    try:
        raw_payload = json.loads(raw_bytes)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SatelliteCollectionError(f"STAC response is not valid JSON: {error}") from error
    if not isinstance(raw_payload, dict):
        raise SatelliteCollectionError("STAC response must be a JSON object")
    scenes = normalize_stac_items(raw_payload, bbox=aoi.bbox)

    stamp = timestamp.strftime("%Y%m%dT%H%M%SZ")
    raw_hash = hashlib.sha256(raw_bytes).hexdigest()
    stem = f"sentinel-2-l2a-{aoi.target_id}-{stamp}-{raw_hash[:12]}"
    raw_path = output_root / "raw" / f"{stem}.json"
    manifest_path = output_root / "inbox" / f"{stem}.json"
    try:
        write_new_regular_file(raw_path, raw_bytes, label="raw satellite catalog snapshot")
    except UnsafeFileError as error:
        raise SatelliteCollectionError(str(error)) from error

    observations: list[dict[str, Any]] = []
    preview_count = 0
    preview_failures = 0
    for scene in scenes:
        observation: dict[str, Any] = {
            "item_id": scene.item_id,
            "acquired_at": scene.acquired_at.isoformat().replace("+00:00", "Z"),
            "scene_cloud_cover_percent": scene.scene_cloud_cover,
            "mgrs_tile": scene.mgrs_tile,
            "stac_item_url": scene.stac_item_url,
            "preview_url": scene.preview_url,
            "preview_path": None,
            "preview_content_hash_sha256": None,
            "preview_download_status": "not_requested",
            "preview_error": None,
            "human_review_status": "unreviewed",
            "physical_interpretation": None,
        }
        if download_previews:
            try:
                preview_bytes = _request_bytes(
                    scene.preview_url,
                    max_bytes=MAX_PREVIEW_BYTES,
                )
                if not preview_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
                    raise SatelliteCollectionError(
                        f"Preview response for {scene.item_id} is not a PNG image"
                    )
                preview_path = (
                    output_root
                    / "raw"
                    / "previews"
                    / aoi.target_id
                    / stem
                    / f"{scene.acquired_at.date().isoformat()}-{scene.item_id}.png"
                )
                write_new_regular_file(
                    preview_path,
                    preview_bytes,
                    label="satellite preview",
                )
            except (SatelliteCollectionError, UnsafeFileError) as error:
                observation["preview_download_status"] = "failed"
                observation["preview_error"] = str(error)[:2000]
                preview_failures += 1
            else:
                observation["preview_path"] = str(preview_path)
                observation["preview_content_hash_sha256"] = hashlib.sha256(
                    preview_bytes
                ).hexdigest()
                observation["preview_download_status"] = "downloaded"
                preview_count += 1
        observations.append(observation)

    manifest = {
        "schema_version": 1,
        "source_name": "copernicus-sentinel-2-l2a-via-planetary-computer",
        "retrieved_at": timestamp.isoformat().replace("+00:00", "Z"),
        "raw_snapshot_path": str(raw_path),
        "raw_content_hash_sha256": raw_hash,
        "canonical_status_changed": False,
        "aoi": {
            "target_id": aoi.target_id,
            "target_name": aoi.target_name,
            "aoi_path": str(aoi_path),
            "aoi_content_hash_sha256": aoi.content_hash,
            "bbox_wgs84": list(aoi.bbox),
            "geometry_source_url": aoi.geometry_source_url,
            "geometry_method": aoi.geometry_method,
            "geometry_accuracy": aoi.geometry_accuracy,
        },
        "dataset": {
            "mission": "Copernicus Sentinel-2",
            "collection": "sentinel-2-l2a",
            "product_level": "L2A surface reflectance",
            "visual_asset": "true-colour B04/B03/B02",
            "ground_sample_distance_m": 10,
            "upstream_provider": "European Union Copernicus programme",
            "access_platform": "Microsoft Planetary Computer",
            "access_cost": "free_of_charge",
            "license_url": SENTINEL_LICENSE_URL,
        },
        "query": {
            "endpoint": STAC_SEARCH_URL,
            **query,
            "limitations": [
                "Scene cloud cover is not cloud cover measured only over the AOI.",
                "A 10 m visual crop supports change screening, not cadastral measurement.",
                "Satellite observations require human review and corroborating sources.",
            ],
        },
        "observations": observations,
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()
    try:
        write_new_regular_file(manifest_path, manifest_bytes, label="satellite manifest")
    except UnsafeFileError as error:
        raise SatelliteCollectionError(str(error)) from error
    return SatelliteCollectionResult(
        raw_path=raw_path,
        manifest_path=manifest_path,
        observations=len(observations),
        previews=preview_count,
        preview_failures=preview_failures,
    )
