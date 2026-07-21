"""Resumable RNB and cadastre enrichment for every discovery candidate."""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from pydantic import ValidationError

from france_compute_watch.administrative.carto import (
    API_CARTO_DOCUMENTATION_URL,
    AdministrativeCollectionError,
    _feature_summary,
    _parse_feature_collection,
    _query_url,
)
from france_compute_watch.administrative.schemas import CandidateEnrichmentManifest
from france_compute_watch.safe_io import (
    UnsafeFileError,
    read_regular_file,
    write_new_regular_file,
)

RNB_BASE_URL = "https://rnb-api.beta.gouv.fr"
RNB_CLOSEST_ENDPOINT = "/api/alpha/buildings/closest/"
RNB_ADDRESS_ENDPOINT = "/api/alpha/buildings/address/"
CADASTRE_ENDPOINT = "/api/cadastre/parcelle"
RNB_DOCUMENTATION_URL = (
    "https://rnb-fr.gitbook.io/documentation/api-et-outils/api-batiments/"
    "rechercher-un-batiment"
)
RNB_MATCHING_GUIDE_URL = (
    "https://rnb-fr.gitbook.io/documentation/guides/"
    "faire-et-refaire-un-rapprochement-avec-le-rnb"
)
WHITESPACE = re.compile(r"\s+")
MAX_MANIFEST_BYTES = 64 * 1024 * 1024
MAX_INVENTORY_BYTES = 512 * 1024 * 1024
MAX_RESPONSE_BYTES = 64 * 1024 * 1024


class CandidateEnrichmentError(ValueError):
    """Raised when an all-candidate enrichment input or response is invalid."""


@dataclass(frozen=True)
class CandidateEnrichmentResult:
    """Counts and manifest path produced by an enrichment run."""

    manifest_path: Path
    candidates: int
    query_groups: int
    requests: int
    successful_requests: int
    failed_requests: int
    rnb_matched_candidates: int
    parcel_matched_candidates: int


def _request_bytes(url: str, *, timeout: int = 45, attempts: int = 3) -> bytes:
    request = Request(
        url,
        headers={
            "Accept": "application/json, application/geo+json",
            "User-Agent": "FranceComputeWatch/0.1 candidate-enrichment",
        },
    )
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            with urlopen(request, timeout=timeout) as response:  # noqa: S310 - fixed HTTPS hosts
                return response.read()
        except HTTPError as error:
            last_error = error
            retryable = error.code == 429 or 500 <= error.code < 600
            if not retryable or attempt == attempts:
                break
            retry_after = error.headers.get("Retry-After")
            delay = (
                float(retry_after)
                if retry_after and retry_after.isdigit()
                else 2 ** (attempt - 1)
            )
            time.sleep(delay)
        except (URLError, TimeoutError) as error:
            last_error = error
            if attempt == attempts:
                break
            time.sleep(2 ** (attempt - 1))
    raise CandidateEnrichmentError(f"Enrichment request failed: {last_error}") from last_error


def _read_inventory(path: Path) -> tuple[dict[str, Any], bytes]:
    try:
        raw = read_regular_file(path, max_bytes=MAX_INVENTORY_BYTES, label="candidate inventory")
        inventory = json.loads(raw)
    except (OSError, UnsafeFileError) as error:
        raise CandidateEnrichmentError(f"Could not read inventory {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise CandidateEnrichmentError(f"Invalid inventory JSON {path}: {error}") from error
    if not isinstance(inventory, dict) or not isinstance(inventory.get("candidates"), list):
        raise CandidateEnrichmentError("Cluster inventory must contain a candidate list")
    candidates = inventory["candidates"]
    if any(not isinstance(candidate, dict) for candidate in candidates):
        raise CandidateEnrichmentError("Cluster inventory contains an invalid candidate")
    candidate_ids = [candidate.get("id") for candidate in candidates]
    if any(not isinstance(candidate_id, str) or not candidate_id for candidate_id in candidate_ids):
        raise CandidateEnrichmentError("Every inventory candidate must have a non-empty string ID")
    if len(candidate_ids) != len(set(candidate_ids)):
        raise CandidateEnrichmentError("Cluster inventory contains a duplicate candidate ID")
    summary = inventory.get("summary")
    if isinstance(summary, dict) and summary.get("candidate_count") != len(candidates):
        raise CandidateEnrichmentError(
            "Inventory summary candidate count does not match candidates"
        )
    return inventory, raw


def _stable_id(prefix: str, payload: str) -> str:
    digest = hashlib.sha256(payload.encode()).hexdigest()[:20]
    return f"{prefix}-{digest}"


def _address_query(candidate: dict[str, Any]) -> str | None:
    street = candidate.get("address")
    if not isinstance(street, str) or not street.strip():
        return None
    locality = " ".join(
        str(value).strip()
        for value in (candidate.get("postal_code"), candidate.get("city"))
        if value is not None and str(value).strip()
    )
    pieces = [WHITESPACE.sub(" ", street.strip())]
    if locality:
        pieces.append(WHITESPACE.sub(" ", locality))
    return ", ".join(pieces)


def _rnb_closest_url(latitude: float, longitude: float, radius: int) -> str:
    query = urlencode({"point": f"{latitude:.7f},{longitude:.7f}", "radius": radius})
    return f"{RNB_BASE_URL}{RNB_CLOSEST_ENDPOINT}?{query}"


def _rnb_address_url(address: str, minimum_score: float) -> str:
    query = urlencode({"q": address, "min_score": f"{minimum_score:g}"})
    return f"{RNB_BASE_URL}{RNB_ADDRESS_ENDPOINT}?{query}"


def _geometry_hash(geometry: Any) -> str | None:
    if geometry is None:
        return None
    serialized = json.dumps(geometry, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode()).hexdigest()


def _rnb_summary(result: dict[str, Any]) -> dict[str, Any]:
    rnb_id = result.get("rnb_id")
    if not isinstance(rnb_id, str) or not rnb_id:
        raise CandidateEnrichmentError("RNB response contains a result without rnb_id")
    shape = result.get("shape")
    return {
        "rnb_id": rnb_id,
        "status": result.get("status"),
        "is_active": result.get("is_active"),
        "distance_m": result.get("distance"),
        "point": result.get("point"),
        "addresses": result.get("addresses") or [],
        "external_ids": result.get("ext_ids") or [],
        "shape_type": shape.get("type") if isinstance(shape, dict) else None,
        "shape_geometry_hash": _geometry_hash(shape),
    }


def _parse_rnb(raw: bytes) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as error:
        raise CandidateEnrichmentError(f"RNB returned invalid JSON: {error}") from error
    if not isinstance(payload, dict) or "results" not in payload:
        raise CandidateEnrichmentError("RNB response must contain a results field")
    raw_results = payload["results"]
    if raw_results is None:
        raw_results = []
    if not isinstance(raw_results, list):
        raise CandidateEnrichmentError("RNB response results must be a list or null")
    if any(not isinstance(result, dict) for result in raw_results):
        raise CandidateEnrichmentError("RNB response contains an invalid result")
    metadata = {
        key: payload.get(key)
        for key in ("next", "previous", "status", "score_ban", "cle_interop_ban")
        if key in payload
    }
    metadata["truncated"] = bool(payload.get("next"))
    return [_rnb_summary(result) for result in raw_results], metadata


def _build_manifest(
    inventory_path: Path,
    inventory: dict[str, Any],
    inventory_raw: bytes,
    output_root: Path,
    *,
    radius: int,
    minimum_score: float,
    retrieved_at: datetime,
) -> tuple[dict[str, Any], Path]:
    stamp = retrieved_at.strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{stamp}-candidate-enrichment"
    raw_root = output_root / "raw" / "candidate-enrichment" / stamp
    manifest_path = output_root / "inbox" / f"candidate-enrichment-{stamp}.json"

    coordinate_groups: dict[tuple[float, float], dict[str, Any]] = {}
    address_groups: dict[str, dict[str, Any]] = {}
    bindings: list[dict[str, Any]] = []
    located_count = 0
    address_count = 0
    skipped_count = 0
    for candidate in inventory["candidates"]:
        candidate_id = candidate["id"]
        binding = {
            "candidate_id": candidate_id,
            "source_name": candidate.get("source_name"),
            "source_external_id": candidate.get("source_external_id"),
            "source_url": candidate.get("source_url"),
            "method": None,
            "query_group_id": None,
            "skipped_reason": None,
        }
        latitude = candidate.get("latitude")
        longitude = candidate.get("longitude")
        if latitude is not None and longitude is not None:
            point = round(float(latitude), 7), round(float(longitude), 7)
            group_id = _stable_id("coordinates", f"{point[0]:.7f},{point[1]:.7f}")
            group = coordinate_groups.setdefault(
                point,
                {
                    "query_group_id": group_id,
                    "method": "coordinates",
                    "candidate_ids": [],
                    "latitude": point[0],
                    "longitude": point[1],
                    "address_query": None,
                    "queries": [],
                },
            )
            group["candidate_ids"].append(candidate_id)
            binding.update({"method": "coordinates", "query_group_id": group_id})
            located_count += 1
        else:
            address = _address_query(candidate)
            if address:
                normalized = WHITESPACE.sub(" ", address.casefold()).strip()
                group_id = _stable_id("address", normalized)
                group = address_groups.setdefault(
                    normalized,
                    {
                        "query_group_id": group_id,
                        "method": "address",
                        "candidate_ids": [],
                        "latitude": None,
                        "longitude": None,
                        "address_query": address,
                        "queries": [],
                    },
                )
                group["candidate_ids"].append(candidate_id)
                binding.update({"method": "address", "query_group_id": group_id})
                address_count += 1
            else:
                binding.update(
                    {
                        "method": "skipped",
                        "skipped_reason": "missing coordinates and street address",
                    }
                )
                skipped_count += 1
        bindings.append(binding)

    groups = [coordinate_groups[key] for key in sorted(coordinate_groups)] + [
        address_groups[key] for key in sorted(address_groups)
    ]
    for group in groups:
        group["candidate_ids"].sort()
        group_id = group["query_group_id"]
        if group["method"] == "coordinates":
            latitude = group["latitude"]
            longitude = group["longitude"]
            specs = (
                (
                    "rnb_closest",
                    RNB_CLOSEST_ENDPOINT,
                    _rnb_closest_url(latitude, longitude, radius),
                ),
                (
                    "cadastre_parcelle",
                    CADASTRE_ENDPOINT,
                    _query_url(CADASTRE_ENDPOINT, latitude, longitude),
                ),
            )
        else:
            specs = (
                (
                    "rnb_address",
                    RNB_ADDRESS_ENDPOINT,
                    _rnb_address_url(group["address_query"], minimum_score),
                ),
            )
        for service, endpoint, request_url in specs:
            query_id = f"{group_id}-{service}"
            group["queries"].append(
                {
                    "query_id": query_id,
                    "service": service,
                    "endpoint": endpoint,
                    "request_url": request_url,
                    "status": "pending",
                    "retrieved_at": None,
                    "raw_snapshot_path": str(raw_root / f"{query_id}.json"),
                    "content_hash": None,
                    "result_count": 0,
                    "results": [],
                    "metadata": {},
                    "error": None,
                }
            )

    manifest = {
        "schema_version": 1,
        "run_id": run_id,
        "source_names": ["rnb", "api-carto-ign"],
        "source_documentation_urls": [
            RNB_DOCUMENTATION_URL,
            RNB_MATCHING_GUIDE_URL,
            API_CARTO_DOCUMENTATION_URL,
        ],
        "retrieved_at": retrieved_at.isoformat(),
        "completed_at": None,
        "inventory_path": str(inventory_path),
        "inventory_hash": hashlib.sha256(inventory_raw).hexdigest(),
        "rnb_radius_m": radius,
        "rnb_min_address_score": minimum_score,
        "candidate_count": len(bindings),
        "located_candidate_count": located_count,
        "address_candidate_count": address_count,
        "skipped_candidate_count": skipped_count,
        "query_group_count": len(groups),
        "request_count": sum(len(group["queries"]) for group in groups),
        "successful_request_count": 0,
        "failed_request_count": 0,
        "rnb_match_candidate_count": 0,
        "parcel_match_candidate_count": 0,
        "resume_count": 0,
        "candidate_updates_created": 0,
        "automatic_merge": False,
        "status_claims_created": 0,
        "candidate_bindings": bindings,
        "query_groups": groups,
    }
    return manifest, manifest_path


def _recalculate_counts(manifest: dict[str, Any]) -> None:
    queries = [query for group in manifest["query_groups"] for query in group["queries"]]
    manifest["successful_request_count"] = sum(
        query["status"] == "success" for query in queries
    )
    manifest["failed_request_count"] = sum(query["status"] == "error" for query in queries)
    rnb_candidate_ids: set[str] = set()
    parcel_candidate_ids: set[str] = set()
    for group in manifest["query_groups"]:
        for query in group["queries"]:
            if query["status"] != "success" or query["result_count"] == 0:
                continue
            if query["service"].startswith("rnb_"):
                rnb_candidate_ids.update(group["candidate_ids"])
            elif query["service"] == "cadastre_parcelle":
                parcel_candidate_ids.update(group["candidate_ids"])
    manifest["rnb_match_candidate_count"] = len(rnb_candidate_ids)
    manifest["parcel_match_candidate_count"] = len(parcel_candidate_ids)


def _write_manifest(
    manifest: dict[str, Any], path: Path, *, create: bool = False
) -> CandidateEnrichmentManifest:
    _recalculate_counts(manifest)
    try:
        validated = CandidateEnrichmentManifest.model_validate(manifest)
    except ValidationError as error:
        raise CandidateEnrichmentError(f"Invalid candidate enrichment manifest: {error}") from error
    content = (
        json.dumps(validated.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
    ).encode()
    try:
        if create:
            write_new_regular_file(path, content, label="candidate enrichment manifest")
        else:
            temporary = path.with_name(f".{path.name}.tmp-{secrets.token_hex(8)}")
            write_new_regular_file(
                temporary,
                content,
                label="candidate enrichment manifest checkpoint",
            )
            os.replace(temporary, path)
    except (OSError, UnsafeFileError) as error:
        raise CandidateEnrichmentError(str(error)) from error
    return validated


def _query_plan_signature(manifest: dict[str, Any]) -> dict[str, Any]:
    return {
        "source_names": manifest["source_names"],
        "source_documentation_urls": manifest["source_documentation_urls"],
        "candidate_bindings": manifest["candidate_bindings"],
        "query_groups": [
            {
                "query_group_id": group["query_group_id"],
                "method": group["method"],
                "candidate_ids": group["candidate_ids"],
                "latitude": group["latitude"],
                "longitude": group["longitude"],
                "address_query": group["address_query"],
                "queries": [
                    {
                        "query_id": query["query_id"],
                        "service": query["service"],
                        "endpoint": query["endpoint"],
                        "request_url": query["request_url"],
                    }
                    for query in group["queries"]
                ],
            }
            for group in manifest["query_groups"]
        ],
    }


def validate_candidate_enrichment_manifest_plan(
    manifest: CandidateEnrichmentManifest,
    manifest_path: Path,
    inventory_path: Path,
    inventory: dict[str, Any],
    inventory_raw: bytes,
    output_root: Path,
) -> None:
    """Prove that a manifest's URLs and paths derive from its frozen inventory."""
    expected, expected_path = _build_manifest(
        inventory_path,
        inventory,
        inventory_raw,
        output_root,
        radius=manifest.rnb_radius_m,
        minimum_score=manifest.rnb_min_address_score,
        retrieved_at=manifest.retrieved_at,
    )
    actual = manifest.model_dump(mode="json")
    if manifest_path.absolute() != expected_path.absolute():
        raise CandidateEnrichmentError(
            "Candidate enrichment manifest path is outside its derived query plan"
        )
    if _query_plan_signature(actual) != _query_plan_signature(expected):
        raise CandidateEnrichmentError(
            "Candidate enrichment query plan was not derived from the frozen inventory"
        )
    expected_queries = {
        query["query_id"]: Path(query["raw_snapshot_path"])
        for group in expected["query_groups"]
        for query in group["queries"]
    }
    for group in actual["query_groups"]:
        for query in group["queries"]:
            expected_path = expected_queries[query["query_id"]].absolute()
            actual_path = Path(query["raw_snapshot_path"]).absolute()
            retry_prefix = f"{expected_path.stem}-retry-"
            valid_retry = (
                actual_path.parent == expected_path.parent
                and actual_path.suffix == ".json"
                and actual_path.stem.startswith(retry_prefix)
            )
            if actual_path != expected_path and not valid_retry:
                raise CandidateEnrichmentError(
                    "Candidate enrichment raw path is outside its derived query plan"
                )


def _parse_query_response(
    query: dict[str, Any], raw: bytes
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if query["service"].startswith("rnb_"):
        return _parse_rnb(raw)
    features = _parse_feature_collection(raw)
    return [_feature_summary(feature) for feature in features], {}


def _read_verified_snapshot(query: dict[str, Any]) -> bytes:
    snapshot_path = Path(query["raw_snapshot_path"])
    try:
        raw = read_regular_file(
            snapshot_path,
            max_bytes=MAX_RESPONSE_BYTES,
            label="candidate enrichment response",
        )
    except UnsafeFileError as error:
        raise CandidateEnrichmentError(str(error)) from error
    if hashlib.sha256(raw).hexdigest() != query["content_hash"]:
        raise CandidateEnrichmentError(f"Completed snapshot hash mismatch for {snapshot_path}")
    return raw


def verify_candidate_enrichment_query(query: dict[str, Any]) -> None:
    """Reparse one successful raw response and compare every derived summary."""
    if query["status"] != "success":
        return
    raw = _read_verified_snapshot(query)
    try:
        results, metadata = _parse_query_response(query, raw)
    except (CandidateEnrichmentError, AdministrativeCollectionError) as error:
        raise CandidateEnrichmentError(
            f"Could not reproduce derived result for {query['query_id']}: {error}"
        ) from error
    if (
        results != query["results"]
        or metadata != query["metadata"]
        or len(results) != query["result_count"]
    ):
        raise CandidateEnrichmentError(
            f"Raw snapshot disagrees with derived result for {query['query_id']}"
        )


def _load_resume_manifest(
    path: Path,
    inventory_path: Path,
    inventory: dict[str, Any],
    inventory_raw: bytes,
    output_root: Path,
    *,
    radius: int,
    minimum_score: float,
) -> dict[str, Any]:
    try:
        raw_manifest = read_regular_file(
            path,
            max_bytes=MAX_MANIFEST_BYTES,
            label="candidate enrichment resume manifest",
        )
        validated = CandidateEnrichmentManifest.model_validate_json(
            raw_manifest
        )
    except (OSError, UnsafeFileError, ValidationError) as error:
        raise CandidateEnrichmentError(f"Could not load resume manifest {path}: {error}") from error
    expected_hash = hashlib.sha256(inventory_raw).hexdigest()
    if validated.inventory_hash != expected_hash:
        raise CandidateEnrichmentError("Resume manifest inventory hash does not match the input")
    if validated.rnb_radius_m != radius or validated.rnb_min_address_score != minimum_score:
        raise CandidateEnrichmentError("Resume manifest parameters do not match this request")
    validate_candidate_enrichment_manifest_plan(
        validated,
        path,
        inventory_path,
        inventory,
        inventory_raw,
        output_root,
    )
    manifest = validated.model_dump(mode="json")
    manifest["inventory_path"] = str(inventory_path)
    manifest["resume_count"] += 1
    manifest["completed_at"] = None
    for group in manifest["query_groups"]:
        for query in group["queries"]:
            if query["status"] == "success":
                verify_candidate_enrichment_query(query)
                continue
            if query["content_hash"] is None:
                continue
            try:
                raw = _read_verified_snapshot(query)
                results, metadata = _parse_query_response(query, raw)
            except (CandidateEnrichmentError, AdministrativeCollectionError):
                continue
            query.update(
                {
                    "status": "success",
                    "result_count": len(results),
                    "results": results,
                    "metadata": metadata,
                    "error": None,
                }
            )
            if query["retrieved_at"] is None:
                raise CandidateEnrichmentError(
                    "Recovered raw response is missing its retrieval timestamp"
                )
    return manifest


def _execute_query(
    query: dict[str, Any],
    *,
    fetch: Callable[[str], bytes],
    retrieved_at: datetime,
) -> None:
    query.update(
        {
            "status": "pending",
            "retrieved_at": None,
            "content_hash": None,
            "result_count": 0,
            "results": [],
            "metadata": {},
            "error": None,
        }
    )
    snapshot_path = Path(query["raw_snapshot_path"])
    try:
        raw = fetch(query["request_url"])
        if os.path.lexists(snapshot_path):
            snapshot_path = snapshot_path.with_name(
                f"{snapshot_path.stem}-retry-{secrets.token_hex(8)}.json"
            )
            query["raw_snapshot_path"] = str(snapshot_path)
        write_new_regular_file(
            snapshot_path,
            raw,
            label="candidate enrichment raw response",
        )
        query["retrieved_at"] = retrieved_at.isoformat()
        query["content_hash"] = hashlib.sha256(raw).hexdigest()
        results, metadata = _parse_query_response(query, raw)
        query.update(
            {
                "status": "success",
                "result_count": len(results),
                "results": results,
                "metadata": metadata,
            }
        )
    except (
        CandidateEnrichmentError,
        AdministrativeCollectionError,
        OSError,
        UnsafeFileError,
        ValueError,
    ) as error:
        query["status"] = "error"
        query["error"] = str(error)


def collect_candidate_enrichment(
    inventory_path: Path,
    output_root: Path,
    *,
    rnb_radius_m: int = 50,
    rnb_min_address_score: float = 0.8,
    request_interval: float = 0.2,
    checkpoint_every: int = 25,
    fetch: Callable[[str], bytes] = _request_bytes,
    now: datetime | None = None,
    resume_manifest: Path | None = None,
    progress: Callable[[int, int], None] | None = None,
) -> CandidateEnrichmentResult:
    """Enrich every inventory candidate without creating canonical claims."""
    if not 0 <= rnb_radius_m <= 1000:
        raise CandidateEnrichmentError("RNB radius must be between 0 and 1000 metres")
    if not 0 <= rnb_min_address_score <= 1:
        raise CandidateEnrichmentError("RNB address score must be between 0 and 1")
    if request_interval < 0:
        raise CandidateEnrichmentError("Request interval cannot be negative")
    if checkpoint_every < 1:
        raise CandidateEnrichmentError("Checkpoint interval must be at least 1")
    inventory, inventory_raw = _read_inventory(inventory_path)
    retrieved_at = now or datetime.now(UTC)
    if resume_manifest is None:
        manifest, manifest_path = _build_manifest(
            inventory_path,
            inventory,
            inventory_raw,
            output_root,
            radius=rnb_radius_m,
            minimum_score=rnb_min_address_score,
            retrieved_at=retrieved_at,
        )
    else:
        manifest_path = resume_manifest
        manifest = _load_resume_manifest(
            manifest_path,
            inventory_path,
            inventory,
            inventory_raw,
            output_root,
            radius=rnb_radius_m,
            minimum_score=rnb_min_address_score,
        )
    _write_manifest(manifest, manifest_path, create=resume_manifest is None)

    pending = [
        query
        for group in manifest["query_groups"]
        for query in group["queries"]
        if query["status"] != "success"
    ]
    total = len(pending)
    for index, query in enumerate(pending, start=1):
        if index > 1 and request_interval:
            time.sleep(request_interval)
        _execute_query(query, fetch=fetch, retrieved_at=retrieved_at)
        if index % checkpoint_every == 0:
            _write_manifest(manifest, manifest_path)
        if progress is not None:
            progress(index, total)
    manifest["completed_at"] = datetime.now(UTC).isoformat()
    validated = _write_manifest(manifest, manifest_path)
    return CandidateEnrichmentResult(
        manifest_path=manifest_path,
        candidates=validated.candidate_count,
        query_groups=validated.query_group_count,
        requests=validated.request_count,
        successful_requests=validated.successful_request_count,
        failed_requests=validated.failed_request_count,
        rnb_matched_candidates=validated.rnb_match_candidate_count,
        parcel_matched_candidates=validated.parcel_match_candidate_count,
    )
