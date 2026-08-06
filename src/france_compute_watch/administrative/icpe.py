"""Bulk Géorisques ICPE matching for priority site proposals."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from france_compute_watch.administrative.schemas import IcpeManifest
from france_compute_watch.normalization import (
    normalize_municipality,
    normalize_operator_family,
    normalize_text,
)
from france_compute_watch.safe_http import SafeHttpError, request_bytes
from france_compute_watch.safe_io import UnsafeFileError, write_new_regular_file

ICPE_DOCUMENTATION_URL = (
    "https://www.georisques.gouv.fr/donnees/bases-de-donnees/installations-industrielles"
)
ICPE_DOWNLOAD_URL = (
    "https://mapsref.brgm.fr/wxs/georisques/georisques_dl?&service=wfs&version=2.0.0"
    "&request=getfeature&typename=InstallationsClassees&outputformat=CSVTEXT"
)
MAX_RESPONSE_BYTES = 128 * 1024 * 1024


class IcpeCollectionError(ValueError):
    """Raised when the ICPE snapshot or cluster inventory is invalid."""


@dataclass(frozen=True)
class IcpeCollectionResult:
    """Paths and counts produced by a bulk ICPE match run."""

    manifest_path: Path
    raw_path: Path
    rows: int
    matched_clusters: int
    matches: int


def _request_bytes(url: str, *, timeout: int = 120) -> bytes:
    try:
        return request_bytes(
            url,
            allowed_hosts={"mapsref.brgm.fr"},
            accept="text/csv",
            user_agent="FranceComputeWatch/0.1 administrative-research",
            timeout=timeout,
            max_bytes=MAX_RESPONSE_BYTES,
        )
    except SafeHttpError as error:
        raise IcpeCollectionError(f"Géorisques ICPE download failed: {error}") from error


def _load_inventory(path: Path) -> tuple[dict[str, Any], bytes]:
    try:
        raw = path.read_bytes()
        inventory = json.loads(raw)
    except OSError as error:
        raise IcpeCollectionError(f"Could not read cluster inventory {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise IcpeCollectionError(f"Invalid cluster inventory JSON {path}: {error}") from error
    if not isinstance(inventory, dict) or not isinstance(inventory.get("priority_sites"), list):
        raise IcpeCollectionError("Cluster inventory must contain priority_sites")
    if not isinstance(inventory.get("sites"), list):
        raise IcpeCollectionError("Cluster inventory must contain sites")
    return inventory, raw


def lambert93_to_wgs84(x: float, y: float) -> tuple[float, float]:
    """Convert EPSG:2154 Lambert-93 coordinates to WGS84 latitude/longitude."""
    n = 0.7256077650532670
    c = 11754255.426096
    x_s = 700000.0
    y_s = 12655612.049876
    eccentricity = 0.081819191042816
    longitude_origin = math.radians(3)
    radius = math.hypot(x - x_s, y - y_s)
    if radius == 0:
        raise ValueError("Lambert-93 coordinate is at the projection pole")
    gamma = math.atan2(x - x_s, y_s - y)
    longitude = longitude_origin + gamma / n
    latitude_iso = -math.log(radius / c) / n
    latitude = 2 * math.atan(math.exp(latitude_iso)) - math.pi / 2
    for _ in range(12):
        next_latitude = (
            2
            * math.atan(
                ((1 + eccentricity * math.sin(latitude)) / (1 - eccentricity * math.sin(latitude)))
                ** (eccentricity / 2)
                * math.exp(latitude_iso)
            )
            - math.pi / 2
        )
        if abs(next_latitude - latitude) < 1e-12:
            latitude = next_latitude
            break
        latitude = next_latitude
    return math.degrees(latitude), math.degrees(longitude)


def _distance_m(
    left_latitude: float,
    left_longitude: float,
    right_latitude: float,
    right_longitude: float,
) -> float:
    lat1, lon1, lat2, lon2 = map(
        math.radians,
        (left_latitude, left_longitude, right_latitude, right_longitude),
    )
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    value = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    )
    return 6_371_000 * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))


def _same_operator_family(left: str, right: str) -> bool:
    if not left or not right:
        return False
    return left == right or left.startswith(f"{right} ") or right.startswith(f"{left} ")


def _site_context(priority: dict[str, Any], site: dict[str, Any]) -> dict[str, Any]:
    evidence = priority.get("evidence", [])
    names = {
        normalized
        for item in evidence
        for value in (item.get("name"), item.get("operator"))
        if (normalized := normalize_text(value))
    }
    operators = {
        normalized
        for item in evidence
        if (normalized := normalize_operator_family(item.get("operator")))
    }
    municipalities = {
        normalized for item in evidence if (normalized := normalize_municipality(item.get("city")))
    }
    addresses = {
        normalized for item in evidence if (normalized := normalize_text(item.get("address")))
    }
    points = [
        (float(item["latitude"]), float(item["longitude"]))
        for item in evidence
        if item.get("latitude") is not None and item.get("longitude") is not None
    ]
    if not points:
        centroid = site.get("centroid") or {}
        if centroid.get("latitude") is not None and centroid.get("longitude") is not None:
            points.append((float(centroid["latitude"]), float(centroid["longitude"])))
    return {
        "site_id": priority["site_id"],
        "campus_id": priority.get("campus_id"),
        "priority_score": priority["priority_score"],
        "names": names,
        "operators": operators,
        "municipalities": municipalities,
        "addresses": addresses,
        "points": points,
    }


def _row_coordinates(row: dict[str, str]) -> tuple[float, float] | None:
    try:
        x = float(row["x"])
        y = float(row["y"])
        epsg = row.get("code_epsg", "").strip()
    except (KeyError, TypeError, ValueError):
        return None
    if epsg == "2154":
        return lambert93_to_wgs84(x, y)
    if epsg == "4326":
        return y, x
    return None


def _score_match(
    row: dict[str, str], context: dict[str, Any], distance: float
) -> tuple[int, list[str]]:
    score = 0
    signals: list[str] = []
    if distance <= 50:
        score += 50
        signals.append("within 50 m")
    elif distance <= 150:
        score += 35
        signals.append("within 150 m")
    elif distance <= 500:
        score += 20
        signals.append("within 500 m")
    else:
        signals.append("within 1 km")

    row_name = normalize_text(row.get("nom_ets"))
    row_operator = normalize_operator_family(row.get("nom_ets"))
    similarity = max(
        (SequenceMatcher(None, row_name, name).ratio() for name in context["names"]),
        default=0.0,
    )
    operator_match = any(
        _same_operator_family(row_operator, operator) for operator in context["operators"]
    )
    if operator_match or similarity >= 0.7:
        score += 30
        signals.append(
            "operator family matches" if operator_match else f"name similarity {similarity:.0%}"
        )

    municipality = normalize_municipality(row.get("commune"))
    if municipality and municipality in context["municipalities"]:
        score += 10
        signals.append("municipality matches")

    row_address = normalize_text(row.get("adresse"))
    if row_address and any(
        address == row_address or address in row_address or row_address in address
        for address in context["addresses"]
    ):
        score += 10
        signals.append("address matches")
    return min(score, 100), signals


def _record(row: dict[str, str], distance: float, score: int, signals: list[str]) -> dict[str, Any]:
    return {
        "code_aiot": row.get("code_aiot", ""),
        "name": row.get("nom_ets", ""),
        "distance_m": round(distance, 1),
        "match_score": score,
        "match_signals": signals,
        "municipality": row.get("commune") or None,
        "postal_code": row.get("cd_postal") or None,
        "address": row.get("adresse") or None,
        "regime": row.get("lib_regime") or None,
        "seveso": row.get("lib_seveso") or None,
        "industry": row.get("industrie") or None,
        "authorization_headings": row.get("rubriques_autorisation") or None,
        "registration_headings": row.get("rubriques_enregistrement") or None,
        "declaration_headings": row.get("rubriques_declaration") or None,
        "modified_at": row.get("date_modification") or None,
        "last_inspection_at": row.get("derniere_inspection") or None,
        "source_url": row.get("url_fiche") or ICPE_DOCUMENTATION_URL,
        "status_interpretation": (
            "This status applies to the named regulated installation only and is not a "
            "data-center operational-status claim."
        ),
    }


def collect_icpe(
    inventory_path: Path,
    output_root: Path,
    *,
    limit: int = 50,
    match_threshold: int = 45,
    maximum_distance_m: float = 1000,
    fetch: Callable[[str], bytes] = _request_bytes,
    now: datetime | None = None,
) -> IcpeCollectionResult:
    """Download one ICPE snapshot and retain explainable nearby review matches."""
    if limit < 1:
        raise IcpeCollectionError("Cluster limit must be at least 1")
    if not 0 <= match_threshold <= 100:
        raise IcpeCollectionError("Match threshold must be between 0 and 100")
    inventory, inventory_raw = _load_inventory(inventory_path)
    retrieved_at = now or datetime.now(UTC)
    stamp = retrieved_at.strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{stamp}-georisques-icpe"
    raw_path = output_root / "raw" / "georisques-icpe" / stamp / "installations.csv"
    manifest_path = output_root / "inbox" / f"georisques-icpe-{stamp}.json"
    raw = fetch(ICPE_DOWNLOAD_URL)
    try:
        write_new_regular_file(raw_path, raw, label="raw Géorisques ICPE snapshot")
    except UnsafeFileError as error:
        raise IcpeCollectionError(str(error)) from error
    sites_by_id = {site["id"]: site for site in inventory["sites"]}
    contexts = [
        _site_context(priority, sites_by_id[priority["site_id"]])
        for priority in inventory["priority_sites"][:limit]
    ]
    matches_by_site: dict[str, list[dict[str, Any]]] = {
        context["site_id"]: [] for context in contexts
    }
    row_count = 0
    geocoded_row_count = 0
    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise IcpeCollectionError(f"ICPE CSV is not valid UTF-8: {error}") from error
    reader = csv.DictReader(io.StringIO(decoded), delimiter=";")
    required = {"code_aiot", "x", "y", "code_epsg", "nom_ets", "url_fiche"}
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise IcpeCollectionError("ICPE CSV is missing required columns")
    for row in reader:
        row_count += 1
        coordinates = _row_coordinates(row)
        if coordinates is None:
            continue
        geocoded_row_count += 1
        latitude, longitude = coordinates
        for context in contexts:
            if not context["points"]:
                continue
            distance = min(
                _distance_m(latitude, longitude, point_latitude, point_longitude)
                for point_latitude, point_longitude in context["points"]
            )
            if distance > maximum_distance_m:
                continue
            score, signals = _score_match(row, context, distance)
            if score >= match_threshold:
                matches_by_site[context["site_id"]].append(_record(row, distance, score, signals))

    cluster_records = []
    for context in contexts:
        records = sorted(
            matches_by_site[context["site_id"]],
            key=lambda item: (-item["match_score"], item["distance_m"], item["code_aiot"]),
        )
        cluster_records.append(
            {
                "site_id": context["site_id"],
                "campus_id": context["campus_id"],
                "priority_score": context["priority_score"],
                "records": records,
            }
        )
    match_count = sum(len(cluster["records"]) for cluster in cluster_records)
    manifest_data = {
        "schema_version": 1,
        "run_id": run_id,
        "source_name": "georisques-icpe",
        "source_documentation_url": ICPE_DOCUMENTATION_URL,
        "download_url": ICPE_DOWNLOAD_URL,
        "retrieved_at": retrieved_at.isoformat(),
        "cluster_inventory_path": str(inventory_path),
        "cluster_inventory_hash": hashlib.sha256(inventory_raw).hexdigest(),
        "raw_snapshot_path": str(raw_path),
        "raw_content_hash": hashlib.sha256(raw).hexdigest(),
        "row_count": row_count,
        "geocoded_row_count": geocoded_row_count,
        "cluster_count": len(cluster_records),
        "matched_cluster_count": sum(bool(cluster["records"]) for cluster in cluster_records),
        "match_count": match_count,
        "match_threshold": match_threshold,
        "maximum_distance_m": maximum_distance_m,
        "status_claims_created": 0,
        "clusters": cluster_records,
    }
    try:
        manifest = IcpeManifest.model_validate(manifest_data)
    except ValidationError as error:
        raise IcpeCollectionError(f"Invalid ICPE manifest: {error}") from error
    manifest_bytes = (
        json.dumps(manifest.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
    ).encode()
    try:
        write_new_regular_file(manifest_path, manifest_bytes, label="Géorisques ICPE manifest")
    except UnsafeFileError as error:
        raise IcpeCollectionError(str(error)) from error
    return IcpeCollectionResult(
        manifest_path=manifest_path,
        raw_path=raw_path,
        rows=row_count,
        matched_clusters=manifest.matched_cluster_count,
        matches=match_count,
    )
