"""API Carto cadastre and urban-planning collection for priority site proposals."""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from pydantic import ValidationError

from france_compute_watch.administrative.schemas import AdministrativeManifest
from france_compute_watch.safe_http import SafeHttpError, request_bytes
from france_compute_watch.safe_io import UnsafeFileError, write_new_regular_file

API_CARTO_BASE_URL = "https://apicarto.ign.fr"
API_CARTO_DOCUMENTATION_URL = "https://apicarto.ign.fr/api/doc/"
GPU_DOCUMENTATION_URL = (
    "https://www.geoportail-urbanisme.gouv.fr/services/?subcategory=services_api"
)
LAYER_ENDPOINTS = {
    "cadastre_parcelle": "/api/cadastre/parcelle",
    "gpu_zone_urba": "/api/gpu/zone-urba",
    "gpu_prescription_surf": "/api/gpu/prescription-surf",
    "gpu_info_surf": "/api/gpu/info-surf",
    "gpu_assiette_sup_s": "/api/gpu/assiette-sup-s",
}
DEFAULT_LAYERS = ("cadastre_parcelle", "gpu_zone_urba")
SAFE_SNAPSHOT_COMPONENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
MAX_RESPONSE_BYTES = 64 * 1024 * 1024


class AdministrativeCollectionError(ValueError):
    """Raised when an administrative collection request or input is invalid."""


@dataclass(frozen=True)
class AdministrativeCollectionResult:
    """Paths and counts produced by one API Carto collection run."""

    manifest_path: Path
    clusters: int
    queries: int
    successful_queries: int
    failed_queries: int
    features: int


def _request_bytes(url: str, *, timeout: int = 30) -> bytes:
    try:
        return request_bytes(
            url,
            allowed_hosts={"apicarto.ign.fr"},
            accept="application/geo+json, application/json",
            user_agent="FranceComputeWatch/0.1 administrative-research",
            timeout=timeout,
            max_bytes=MAX_RESPONSE_BYTES,
        )
    except SafeHttpError as error:
        raise AdministrativeCollectionError(f"API Carto request failed: {error}") from error


def _load_inventory(path: Path) -> tuple[dict[str, Any], bytes]:
    try:
        raw = path.read_bytes()
        inventory = json.loads(raw)
    except OSError as error:
        raise AdministrativeCollectionError(
            f"Could not read cluster inventory {path}: {error}"
        ) from error
    except json.JSONDecodeError as error:
        raise AdministrativeCollectionError(
            f"Invalid cluster inventory JSON {path}: {error}"
        ) from error
    if not isinstance(inventory, dict) or not isinstance(inventory.get("priority_sites"), list):
        raise AdministrativeCollectionError("Cluster inventory must contain priority_sites")
    if not isinstance(inventory.get("sites"), list) or not isinstance(
        inventory.get("candidates"), list
    ):
        raise AdministrativeCollectionError("Cluster inventory must contain sites and candidates")
    return inventory, raw


def _query_url(endpoint: str, latitude: float, longitude: float) -> str:
    geometry = json.dumps(
        {"type": "Point", "coordinates": [longitude, latitude]},
        separators=(",", ":"),
    )
    return f"{API_CARTO_BASE_URL}{endpoint}?{urlencode({'geom': geometry})}"


def _validated_snapshot_component(value: str, label: str) -> str:
    if not SAFE_SNAPSHOT_COMPONENT.fullmatch(value) or value in {".", ".."}:
        raise AdministrativeCollectionError(f"Unsafe {label} for snapshot filename: {value!r}")
    return value


def _query_points(
    member_candidate_ids: list[str], candidates_by_id: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    points: dict[tuple[float, float], set[str]] = {}
    for candidate_id in member_candidate_ids:
        candidate = candidates_by_id.get(candidate_id)
        if not candidate:
            continue
        latitude = candidate.get("latitude")
        longitude = candidate.get("longitude")
        if latitude is None or longitude is None:
            continue
        key = round(float(latitude), 7), round(float(longitude), 7)
        points.setdefault(key, set()).add(candidate_id)
    return [
        {
            "latitude": latitude,
            "longitude": longitude,
            "candidate_ids": sorted(candidate_ids),
        }
        for (latitude, longitude), candidate_ids in sorted(points.items())
    ]


def _feature_summary(feature: dict[str, Any]) -> dict[str, Any]:
    geometry = feature.get("geometry")
    geometry_hash = None
    if geometry is not None:
        serialized = json.dumps(geometry, sort_keys=True, separators=(",", ":"))
        geometry_hash = hashlib.sha256(serialized.encode()).hexdigest()
    feature_id = feature.get("id")
    return {
        "feature_id": str(feature_id) if feature_id is not None else None,
        "properties": feature.get("properties") or {},
        "geometry_hash": geometry_hash,
    }


def _parse_feature_collection(raw: bytes) -> list[dict[str, Any]]:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as error:
        raise AdministrativeCollectionError(f"API Carto returned invalid JSON: {error}") from error
    if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection":
        raise AdministrativeCollectionError("API Carto response is not a GeoJSON FeatureCollection")
    features = payload.get("features")
    if not isinstance(features, list):
        raise AdministrativeCollectionError("API Carto response has no feature list")
    if any(not isinstance(feature, dict) for feature in features):
        raise AdministrativeCollectionError("API Carto response contains an invalid feature")
    return features


def collect_api_carto(
    inventory_path: Path,
    output_root: Path,
    *,
    layers: tuple[str, ...] = DEFAULT_LAYERS,
    limit: int = 50,
    fetch: Callable[[str], bytes] = _request_bytes,
    now: datetime | None = None,
) -> AdministrativeCollectionResult:
    """Collect raw parcel and planning features without creating canonical claims."""
    unknown_layers = sorted(set(layers).difference(LAYER_ENDPOINTS))
    if unknown_layers:
        raise AdministrativeCollectionError(
            "Unknown API Carto layer(s): " + ", ".join(unknown_layers)
        )
    if limit < 1:
        raise AdministrativeCollectionError("Cluster limit must be at least 1")
    inventory, inventory_raw = _load_inventory(inventory_path)
    retrieved_at = now or datetime.now(UTC)
    stamp = retrieved_at.strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{stamp}-api-carto"
    raw_root = output_root / "raw" / "api-carto" / stamp
    inbox_path = output_root / "inbox" / f"api-carto-{stamp}.json"
    raw_root.mkdir(parents=True, exist_ok=True)
    inbox_path.parent.mkdir(parents=True, exist_ok=True)

    sites_by_id = {site["id"]: site for site in inventory["sites"]}
    candidates_by_id = {candidate["id"]: candidate for candidate in inventory["candidates"]}
    clusters: list[dict[str, Any]] = []
    successful_queries = 0
    failed_queries = 0
    feature_count = 0
    query_count = 0
    for priority in inventory["priority_sites"][:limit]:
        site_id = _validated_snapshot_component(priority["site_id"], "site ID")
        site = sites_by_id.get(site_id)
        if site is None:
            raise AdministrativeCollectionError(f"Priority site {site_id} is missing from sites")
        points = _query_points(priority["member_candidate_ids"], candidates_by_id)
        source_urls = sorted(
            {
                candidates_by_id[candidate_id]["source_url"]
                for candidate_id in priority["member_candidate_ids"]
                if candidate_id in candidates_by_id
            }
        )
        cluster_record: dict[str, Any] = {
            "site_id": site_id,
            "campus_id": priority.get("campus_id"),
            "priority_score": priority["priority_score"],
            "candidate_source_urls": source_urls,
            "skipped_reason": None if points else "no geocoded member candidate",
            "queries": [],
        }
        for point_index, point in enumerate(points, start=1):
            for layer in layers:
                endpoint = LAYER_ENDPOINTS[layer]
                request_url = _query_url(endpoint, point["latitude"], point["longitude"])
                query_count += 1
                query_record: dict[str, Any] = {
                    "layer": layer,
                    "endpoint": endpoint,
                    "request_url": request_url,
                    "latitude": point["latitude"],
                    "longitude": point["longitude"],
                    "candidate_ids": point["candidate_ids"],
                    "retrieved_at": None,
                    "raw_snapshot_path": None,
                    "content_hash": None,
                    "feature_count": 0,
                    "features": [],
                    "error": None,
                }
                try:
                    raw = fetch(request_url)
                except (AdministrativeCollectionError, OSError) as error:
                    query_record["error"] = str(error)
                    failed_queries += 1
                else:
                    snapshot_path = raw_root / f"{site_id}-{point_index}-{layer}.json"
                    try:
                        write_new_regular_file(
                            snapshot_path,
                            raw,
                            label="raw API Carto snapshot",
                        )
                    except UnsafeFileError as error:
                        raise AdministrativeCollectionError(str(error)) from error
                    query_record.update(
                        {
                            "retrieved_at": retrieved_at.isoformat(),
                            "raw_snapshot_path": str(snapshot_path),
                            "content_hash": hashlib.sha256(raw).hexdigest(),
                        }
                    )
                    try:
                        features = _parse_feature_collection(raw)
                    except AdministrativeCollectionError as error:
                        query_record["error"] = str(error)
                        failed_queries += 1
                    else:
                        query_record.update(
                            {
                                "feature_count": len(features),
                                "features": [_feature_summary(feature) for feature in features],
                            }
                        )
                        successful_queries += 1
                        feature_count += len(features)
                cluster_record["queries"].append(query_record)
        clusters.append(cluster_record)

    manifest_data = {
        "schema_version": 1,
        "run_id": run_id,
        "source_name": "api-carto-ign",
        "source_documentation_urls": [
            API_CARTO_DOCUMENTATION_URL,
            GPU_DOCUMENTATION_URL,
        ],
        "retrieved_at": retrieved_at.isoformat(),
        "cluster_inventory_path": str(inventory_path),
        "cluster_inventory_hash": hashlib.sha256(inventory_raw).hexdigest(),
        "requested_layers": list(layers),
        "cluster_count": len(clusters),
        "query_count": query_count,
        "successful_query_count": successful_queries,
        "failed_query_count": failed_queries,
        "feature_count": feature_count,
        "status_claims_created": 0,
        "clusters": clusters,
    }
    try:
        manifest = AdministrativeManifest.model_validate(manifest_data)
    except ValidationError as error:
        raise AdministrativeCollectionError(f"Invalid administrative manifest: {error}") from error
    manifest_bytes = (
        json.dumps(manifest.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
    ).encode()
    try:
        write_new_regular_file(inbox_path, manifest_bytes, label="API Carto manifest")
    except UnsafeFileError as error:
        raise AdministrativeCollectionError(str(error)) from error
    return AdministrativeCollectionResult(
        manifest_path=inbox_path,
        clusters=len(clusters),
        queries=query_count,
        successful_queries=successful_queries,
        failed_queries=failed_queries,
        features=feature_count,
    )
