"""Second-pass enrichment for candidates left unresolved by the national RNB pass."""

from __future__ import annotations

import hashlib
import json
import re
import time
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from pydantic import ValidationError

from france_compute_watch.administrative.candidate_enrichment import (
    CADASTRE_ENDPOINT,
    MAX_MANIFEST_BYTES,
    MAX_RESPONSE_BYTES,
    RNB_BASE_URL,
    RNB_CLOSEST_ENDPOINT,
    RNB_DOCUMENTATION_URL,
    CandidateEnrichmentError,
    _parse_rnb,
    _read_inventory,
    _request_bytes,
    _rnb_closest_url,
    _stable_id,
    validate_candidate_enrichment_manifest_plan,
    verify_candidate_enrichment_query,
)
from france_compute_watch.administrative.carto import (
    API_CARTO_DOCUMENTATION_URL,
    AdministrativeCollectionError,
    _feature_summary,
    _parse_feature_collection,
    _query_url,
)
from france_compute_watch.administrative.schemas import (
    CandidateEnrichmentManifest,
    ResidualEnrichmentManifest,
)
from france_compute_watch.safe_io import (
    UnsafeFileError,
    read_regular_file,
    write_new_regular_file,
)

GEOCODER_BASE_URL = "https://data.geopf.fr"
GEOCODER_ENDPOINT = "/geocodage/search"
GEOCODER_DOCUMENTATION_URL = (
    "https://cartes.gouv.fr/aide/fr/guides-utilisateur/"
    "utiliser-les-services-de-la-geoplateforme/geocodage/"
)
BAN_DOCUMENTATION_URL = "https://adresse.data.gouv.fr/outils/api-doc/adresse"
RNB_PLOT_ENDPOINT = "/api/alpha/buildings/plot"
RNB_ADDRESS_ENDPOINT = "/api/alpha/buildings/address/"
POSTCODE = re.compile(r"\b\d{5}\b")
PARENTHETICAL = re.compile(r"\s*\([^)]*\)")
WHITESPACE = re.compile(r"\s+")


class ResidualEnrichmentError(ValueError):
    """Raised when the residual pass cannot preserve its evidence boundary."""


@dataclass(frozen=True)
class ResidualEnrichmentResult:
    """Counts and manifest path produced by a residual pass."""

    manifest_path: Path
    unresolved_candidates: int
    recovered_rnb_candidates: int
    reused_site_candidates: int
    manual_review_candidates: int
    requests: int
    successful_requests: int
    failed_requests: int


def clean_candidate_address(candidate: dict[str, Any]) -> str | None:
    """Build a conservative Géoplateforme query without duplicating locality fields."""
    raw_address = candidate.get("address")
    if not isinstance(raw_address, str) or not raw_address.strip():
        return None
    address = unicodedata.normalize("NFC", raw_address)
    address = address.translate(
        str.maketrans(
            {
                "–": "-",
                "—": "-",
                "‑": "-",
                "’": "'",
            }
        )
    )
    address = PARENTHETICAL.sub("", address)
    address = re.sub(r"(?:,\s*)?France\s*$", "", address, flags=re.IGNORECASE)
    address = re.sub(r"\s*,\s*", ", ", address)
    address = WHITESPACE.sub(" ", address).strip(" ,")
    if POSTCODE.search(address):
        return address or None
    locality = " ".join(
        str(value).strip()
        for value in (candidate.get("postal_code"), candidate.get("city"))
        if value is not None and str(value).strip()
    )
    return f"{address}, {WHITESPACE.sub(' ', locality)}" if locality else address


def _geocoder_url(address: str, postcode: str | None) -> str:
    parameters = {
        "q": address,
        "index": "address",
        "limit": 5,
        "autocomplete": 0,
    }
    if postcode and POSTCODE.fullmatch(postcode.strip()):
        parameters["postcode"] = postcode.strip()
    return f"{GEOCODER_BASE_URL}{GEOCODER_ENDPOINT}?{urlencode(parameters)}"


def _rnb_plot_url(parcel_id: str) -> str:
    if not re.fullmatch(r"[0-9A-Z]{10,20}", parcel_id):
        raise ResidualEnrichmentError(f"Unsafe cadastral parcel ID: {parcel_id!r}")
    return f"{RNB_BASE_URL}{RNB_PLOT_ENDPOINT}/{parcel_id}/"


def _rnb_address_id_url(ban_id: str) -> str:
    if not re.fullmatch(r"[0-9A-Za-z_-]{3,100}", ban_id):
        raise ResidualEnrichmentError(f"Unsafe BAN interoperability ID: {ban_id!r}")
    return f"{RNB_BASE_URL}{RNB_ADDRESS_ENDPOINT}?{urlencode({'cle_interop_ban': ban_id})}"


def _parse_geocoder(raw: bytes) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ResidualEnrichmentError(f"Géoplateforme returned invalid JSON: {error}") from error
    if not isinstance(payload, dict) or payload.get("type") != "FeatureCollection":
        raise ResidualEnrichmentError("Géoplateforme response is not a FeatureCollection")
    features = payload.get("features")
    if not isinstance(features, list) or any(not isinstance(item, dict) for item in features):
        raise ResidualEnrichmentError("Géoplateforme response has an invalid feature list")
    summaries: list[dict[str, Any]] = []
    for feature in features:
        geometry = feature.get("geometry")
        properties = feature.get("properties")
        if (
            not isinstance(geometry, dict)
            or geometry.get("type") != "Point"
            or not isinstance(geometry.get("coordinates"), list)
            or len(geometry["coordinates"]) < 2
            or not isinstance(properties, dict)
        ):
            raise ResidualEnrichmentError("Géoplateforme feature is not a valid address point")
        longitude, latitude = geometry["coordinates"][:2]
        score = properties.get("score")
        if (
            isinstance(longitude, bool)
            or not isinstance(longitude, (int, float))
            or isinstance(latitude, bool)
            or not isinstance(latitude, (int, float))
            or isinstance(score, bool)
            or not isinstance(score, (int, float))
            or not -180 <= float(longitude) <= 180
            or not -90 <= float(latitude) <= 90
            or not 0 <= float(score) <= 1
        ):
            raise ResidualEnrichmentError("Géoplateforme feature has invalid coordinates or score")
        summaries.append(
            {
                "id": str(properties["id"]) if properties.get("id") is not None else None,
                "label": properties.get("label"),
                "score": float(score),
                "type": properties.get("type"),
                "postcode": properties.get("postcode"),
                "city": properties.get("city"),
                "context": properties.get("context"),
                "latitude": float(latitude),
                "longitude": float(longitude),
            }
        )
    return summaries, {"returned_feature_count": len(summaries)}


def _parse_response(
    service: str, raw: bytes
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if service == "geoplateforme_address":
        return _parse_geocoder(raw)
    if service.startswith("rnb_"):
        return _parse_rnb(raw)
    try:
        features = _parse_feature_collection(raw)
    except AdministrativeCollectionError as error:
        raise ResidualEnrichmentError(str(error)) from error
    return [_feature_summary(feature) for feature in features], {}


def _load_base_manifest(
    path: Path,
    inventory_path: Path,
    inventory: dict[str, Any],
    inventory_raw: bytes,
) -> tuple[CandidateEnrichmentManifest, bytes]:
    try:
        raw = read_regular_file(
            path,
            max_bytes=MAX_MANIFEST_BYTES,
            label="base candidate enrichment manifest",
        )
        manifest = CandidateEnrichmentManifest.model_validate_json(raw)
    except (OSError, UnsafeFileError, ValidationError) as error:
        raise ResidualEnrichmentError(
            f"Invalid base candidate enrichment manifest: {error}"
        ) from error
    if manifest.inventory_hash != hashlib.sha256(inventory_raw).hexdigest():
        raise ResidualEnrichmentError("Candidate inventory does not match the base enrichment pass")
    try:
        validate_candidate_enrichment_manifest_plan(
            manifest,
            path,
            inventory_path,
            inventory,
            inventory_raw,
            path.parent.parent,
        )
        for group in manifest.query_groups:
            for query in group.queries:
                verify_candidate_enrichment_query(query.model_dump(mode="json"))
    except CandidateEnrichmentError as error:
        raise ResidualEnrichmentError(str(error)) from error
    return manifest, raw


def _successful_rnb_ids(group: Any | None) -> list[str]:
    if group is None:
        return []
    return sorted(
        {
            str(result["rnb_id"])
            for query in group.queries
            if query.status == "success" and query.service.startswith("rnb_")
            for result in query.results
            if result.get("rnb_id")
        }
    )


def _parcel_ids(group: Any | None) -> list[str]:
    if group is None:
        return []
    return sorted(
        {
            str(parcel_id)
            for query in group.queries
            if query.status == "success" and query.service == "cadastre_parcelle"
            for result in query.results
            for parcel_id in [result.get("properties", {}).get("idu")]
            if parcel_id
        }
    )


def _accepted_geocode(
    suggestions: list[dict[str, Any]],
    candidate_postcodes: set[str],
    minimum_score: float,
) -> dict[str, Any] | None:
    if not suggestions:
        return None
    top = suggestions[0]
    if (
        top.get("type") != "housenumber"
        or top.get("score", 0) < minimum_score
        or not top.get("id")
    ):
        return None
    returned_postcode = top.get("postcode")
    if candidate_postcodes and returned_postcode not in candidate_postcodes:
        return None
    return top


def _located_reason(recovered: bool) -> str:
    return (
        "RNB building returned by parcel or expanded-radius lookup; identity review required"
        if recovered
        else "No RNB building returned by parcel or expanded-radius lookup"
    )


def _address_reason(recovered: bool, accepted: dict[str, Any] | None) -> str:
    if recovered:
        return (
            "Precise BAN address and RNB building returned; coordinate remains a review suggestion"
        )
    if accepted is not None:
        return "Precise BAN address retained, but no RNB building was returned"
    return "No precise housenumber geocode met the automatic threshold"


def _semantic_reason(reused: bool) -> str:
    return (
        "Reused RNB evidence from located members of the uniquely linked review site"
        if reused
        else "No safe coordinate, precise address, or reusable linked-site RNB evidence"
    )


def _execute(
    *,
    service: str,
    endpoint: str,
    request_url: str,
    candidate_ids: list[str],
    raw_root: Path,
    fetch: Callable[[str], bytes],
    retrieved_at: datetime,
) -> dict[str, Any]:
    query_id = _stable_id(service, request_url)
    snapshot_path = raw_root / f"{query_id}.json"
    query: dict[str, Any] = {
        "query_id": query_id,
        "service": service,
        "endpoint": endpoint,
        "request_url": request_url,
        "candidate_ids": sorted(candidate_ids),
        "status": "error",
        "retrieved_at": None,
        "raw_snapshot_path": None,
        "content_hash": None,
        "result_count": 0,
        "results": [],
        "metadata": {},
        "error": None,
    }
    try:
        raw = fetch(request_url)
        write_new_regular_file(snapshot_path, raw, label="residual enrichment response")
        results, metadata = _parse_response(service, raw)
        query.update(
            {
                "status": "success",
                "retrieved_at": retrieved_at.isoformat(),
                "raw_snapshot_path": str(snapshot_path),
                "content_hash": hashlib.sha256(raw).hexdigest(),
                "result_count": len(results),
                "results": results,
                "metadata": metadata,
                "error": None,
            }
        )
    except (OSError, UnsafeFileError, ValueError) as error:
        query["error"] = str(error)
    return query


def _query_rnb_ids(query: dict[str, Any]) -> list[str]:
    if query["status"] != "success":
        return []
    return sorted({item["rnb_id"] for item in query["results"] if item.get("rnb_id")})


def _query_parcel_ids(query: dict[str, Any]) -> list[str]:
    if query["status"] != "success":
        return []
    return sorted(
        {
            item["properties"]["idu"]
            for item in query["results"]
            if item.get("properties", {}).get("idu")
        }
    )


def collect_residual_enrichment(
    inventory_path: Path,
    base_manifest_path: Path,
    output_root: Path,
    *,
    expanded_rnb_radius_m: int = 150,
    geocoder_minimum_score: float = 0.7,
    request_interval: float = 0.1,
    fetch: Callable[[str], bytes] = _request_bytes,
    now: datetime | None = None,
    progress: Callable[[int], None] | None = None,
) -> ResidualEnrichmentResult:
    """Refine every base-pass gap without updating candidate or canonical coordinates."""
    if not 51 <= expanded_rnb_radius_m <= 1000:
        raise ResidualEnrichmentError("Expanded RNB radius must be between 51 and 1000 metres")
    if not 0 <= geocoder_minimum_score <= 1:
        raise ResidualEnrichmentError("Geocoder minimum score must be between 0 and 1")
    if request_interval < 0:
        raise ResidualEnrichmentError("Request interval cannot be negative")
    inventory, inventory_raw = _read_inventory(inventory_path)
    base, base_raw = _load_base_manifest(
        base_manifest_path, inventory_path, inventory, inventory_raw
    )
    retrieved_at = now or datetime.now(UTC)
    stamp = retrieved_at.strftime("%Y%m%dT%H%M%SZ")
    raw_root = output_root / "raw" / "residual-enrichment" / stamp
    manifest_path = output_root / "inbox" / f"residual-enrichment-{stamp}.json"

    groups = {group.query_group_id: group for group in base.query_groups}
    bindings = {binding.candidate_id: binding for binding in base.candidate_bindings}
    candidates = {item["id"]: item for item in inventory["candidates"]}
    unresolved_ids = sorted(
        candidate_id
        for candidate_id, binding in bindings.items()
        if binding.method == "skipped"
        or not _successful_rnb_ids(groups.get(binding.query_group_id))
    )
    sites = {item.get("id"): item for item in inventory.get("sites", []) if item.get("id")}
    lead_links = {
        item.get("candidate", {}).get("id"): item.get("linked_site_ids", [])
        for item in inventory.get("unlocated_leads", [])
        if isinstance(item, dict) and isinstance(item.get("candidate"), dict)
    }

    query_cache: dict[tuple[str, str], dict[str, Any]] = {}
    query_order: list[dict[str, Any]] = []

    def request(
        service: str, endpoint: str, url: str, candidate_ids: list[str]
    ) -> dict[str, Any]:
        key = service, url
        existing = query_cache.get(key)
        if existing is not None:
            existing["candidate_ids"] = sorted(
                set(existing["candidate_ids"]).union(candidate_ids)
            )
            return existing
        if query_order and request_interval:
            time.sleep(request_interval)
        query = _execute(
            service=service,
            endpoint=endpoint,
            request_url=url,
            candidate_ids=candidate_ids,
            raw_root=raw_root,
            fetch=fetch,
            retrieved_at=retrieved_at,
        )
        query_cache[key] = query
        query_order.append(query)
        if progress is not None:
            progress(len(query_order))
        return query

    records: list[dict[str, Any]] = []
    handled: set[str] = set()

    # Located gaps are processed per deduplicated base point.
    located_groups: dict[str, list[str]] = {}
    for candidate_id in unresolved_ids:
        binding = bindings[candidate_id]
        if binding.method == "coordinates" and binding.query_group_id:
            located_groups.setdefault(binding.query_group_id, []).append(candidate_id)
    for group_id, candidate_ids in sorted(located_groups.items()):
        group = groups[group_id]
        rnb_ids: set[str] = set()
        parcel_ids = _parcel_ids(group)
        query_ids: list[str] = []
        for parcel_id in parcel_ids:
            query = request(
                "rnb_plot",
                f"{RNB_PLOT_ENDPOINT}/{{plot_id}}/",
                _rnb_plot_url(parcel_id),
                candidate_ids,
            )
            query_ids.append(query["query_id"])
            rnb_ids.update(_query_rnb_ids(query))
        if not rnb_ids:
            query = request(
                "rnb_closest_expanded",
                RNB_CLOSEST_ENDPOINT,
                _rnb_closest_url(group.latitude, group.longitude, expanded_rnb_radius_m),
                candidate_ids,
            )
            query_ids.append(query["query_id"])
            rnb_ids.update(_query_rnb_ids(query))
        for candidate_id in sorted(candidate_ids):
            candidate = candidates[candidate_id]
            recovered = bool(rnb_ids)
            records.append(
                {
                    "candidate_id": candidate_id,
                    "candidate_name": candidate.get("name") or candidate_id,
                    "base_method": "coordinates",
                    "strategy": "located_gap_recovery",
                    "outcome": "recovered_rnb" if recovered else "manual_required",
                    "query_ids": query_ids,
                    "cleaned_address": None,
                    "geocoder_suggestions": [],
                    "suggested_latitude": None,
                    "suggested_longitude": None,
                    "suggested_ban_id": None,
                    "linked_site_id": None,
                    "evidence_candidate_ids": [],
                    "rnb_ids": sorted(rnb_ids),
                    "parcel_ids": parcel_ids,
                    "reason": _located_reason(recovered),
                }
            )
            handled.add(candidate_id)

    # Address gaps are processed per cleaned query, then only precise points continue downstream.
    address_groups: dict[str, list[str]] = {}
    for candidate_id in unresolved_ids:
        if candidate_id in handled:
            continue
        binding = bindings[candidate_id]
        if binding.method != "address":
            continue
        cleaned = clean_candidate_address(candidates[candidate_id])
        if cleaned:
            address_groups.setdefault(cleaned.casefold(), []).append(candidate_id)
    for _, candidate_ids in sorted(address_groups.items()):
        first = candidates[candidate_ids[0]]
        cleaned = clean_candidate_address(first)
        postcodes = {
            str(candidates[candidate_id]["postal_code"]).strip()
            for candidate_id in candidate_ids
            if candidates[candidate_id].get("postal_code")
        }
        postcode = next(iter(postcodes)) if len(postcodes) == 1 else None
        geocoder = request(
            "geoplateforme_address",
            GEOCODER_ENDPOINT,
            _geocoder_url(cleaned, postcode),
            candidate_ids,
        )
        suggestions = geocoder["results"] if geocoder["status"] == "success" else []
        accepted = _accepted_geocode(suggestions, postcodes, geocoder_minimum_score)
        query_ids = [geocoder["query_id"]]
        rnb_ids: set[str] = set()
        parcel_ids: set[str] = set()
        if accepted is not None:
            address_query = request(
                "rnb_address_id",
                RNB_ADDRESS_ENDPOINT,
                _rnb_address_id_url(accepted["id"]),
                candidate_ids,
            )
            parcel_query = request(
                "cadastre_parcelle",
                CADASTRE_ENDPOINT,
                _query_url(
                    CADASTRE_ENDPOINT,
                    accepted["latitude"],
                    accepted["longitude"],
                ),
                candidate_ids,
            )
            query_ids.extend([address_query["query_id"], parcel_query["query_id"]])
            rnb_ids.update(_query_rnb_ids(address_query))
            parcel_ids.update(_query_parcel_ids(parcel_query))
            if not rnb_ids:
                closest_query = request(
                    "rnb_closest_geocoded",
                    RNB_CLOSEST_ENDPOINT,
                    _rnb_closest_url(
                        accepted["latitude"],
                        accepted["longitude"],
                        base.rnb_radius_m,
                    ),
                    candidate_ids,
                )
                query_ids.append(closest_query["query_id"])
                rnb_ids.update(_query_rnb_ids(closest_query))
        for candidate_id in sorted(candidate_ids):
            candidate = candidates[candidate_id]
            recovered = bool(rnb_ids)
            records.append(
                {
                    "candidate_id": candidate_id,
                    "candidate_name": candidate.get("name") or candidate_id,
                    "base_method": "address",
                    "strategy": "clean_address_geocoding",
                    "outcome": "recovered_rnb" if recovered else "manual_required",
                    "query_ids": query_ids,
                    "cleaned_address": cleaned,
                    "geocoder_suggestions": suggestions,
                    "suggested_latitude": accepted["latitude"] if accepted else None,
                    "suggested_longitude": accepted["longitude"] if accepted else None,
                    "suggested_ban_id": accepted["id"] if accepted else None,
                    "linked_site_id": None,
                    "evidence_candidate_ids": [],
                    "rnb_ids": sorted(rnb_ids),
                    "parcel_ids": sorted(parcel_ids),
                    "reason": _address_reason(recovered, accepted),
                }
            )
            handled.add(candidate_id)

    # Unqueryable aliases may reuse evidence only through one pre-existing semantic site link.
    for candidate_id in unresolved_ids:
        if candidate_id in handled:
            continue
        candidate = candidates[candidate_id]
        binding = bindings[candidate_id]
        linked_site_ids = lead_links.get(candidate_id, [])
        linked_site_id = linked_site_ids[0] if len(linked_site_ids) == 1 else None
        evidence_candidate_ids: list[str] = []
        rnb_ids: set[str] = set()
        if linked_site_id and linked_site_id in sites:
            for member_id in sites[linked_site_id].get("candidate_ids", []):
                member_binding = bindings.get(member_id)
                if member_binding is None:
                    continue
                member_rnb_ids = _successful_rnb_ids(
                    groups.get(member_binding.query_group_id)
                )
                if member_rnb_ids:
                    evidence_candidate_ids.append(member_id)
                    rnb_ids.update(member_rnb_ids)
        reused = bool(rnb_ids and evidence_candidate_ids)
        records.append(
            {
                "candidate_id": candidate_id,
                "candidate_name": candidate.get("name") or candidate_id,
                "base_method": binding.method,
                "strategy": "semantic_site_reuse" if linked_site_id else "manual_review",
                "outcome": "reused_site_evidence" if reused else "manual_required",
                "query_ids": [],
                "cleaned_address": None,
                "geocoder_suggestions": [],
                "suggested_latitude": None,
                "suggested_longitude": None,
                "suggested_ban_id": None,
                "linked_site_id": linked_site_id,
                "evidence_candidate_ids": sorted(evidence_candidate_ids),
                "rnb_ids": sorted(rnb_ids),
                "parcel_ids": [],
                "reason": _semantic_reason(reused),
            }
        )

    records.sort(key=lambda item: item["candidate_id"])
    completed_at = datetime.now(UTC)
    manifest_data = {
        "schema_version": 1,
        "run_id": f"{stamp}-residual-enrichment",
        "source_names": ["geoplateforme-geocoder", "rnb", "api-carto-ign"],
        "source_documentation_urls": [
            GEOCODER_DOCUMENTATION_URL,
            BAN_DOCUMENTATION_URL,
            RNB_DOCUMENTATION_URL,
            API_CARTO_DOCUMENTATION_URL,
        ],
        "retrieved_at": retrieved_at.isoformat(),
        "completed_at": completed_at.isoformat(),
        "inventory_path": str(inventory_path),
        "inventory_hash": hashlib.sha256(inventory_raw).hexdigest(),
        "base_manifest_path": str(base_manifest_path),
        "base_manifest_hash": hashlib.sha256(base_raw).hexdigest(),
        "expanded_rnb_radius_m": expanded_rnb_radius_m,
        "geocoder_minimum_score": geocoder_minimum_score,
        "unresolved_candidate_count": len(records),
        "recovered_rnb_candidate_count": sum(
            item["outcome"] == "recovered_rnb" for item in records
        ),
        "reused_site_candidate_count": sum(
            item["outcome"] == "reused_site_evidence" for item in records
        ),
        "manual_review_candidate_count": sum(
            item["outcome"] == "manual_required" for item in records
        ),
        "precise_geocode_candidate_count": sum(
            item["suggested_ban_id"] is not None for item in records
        ),
        "request_count": len(query_order),
        "successful_request_count": sum(item["status"] == "success" for item in query_order),
        "failed_request_count": sum(item["status"] == "error" for item in query_order),
        "candidate_updates_created": 0,
        "automatic_merge": False,
        "status_claims_created": 0,
        "candidates": records,
        "queries": query_order,
    }
    try:
        manifest = ResidualEnrichmentManifest.model_validate(manifest_data)
    except ValidationError as error:
        raise ResidualEnrichmentError(f"Invalid residual enrichment manifest: {error}") from error
    from france_compute_watch.administrative.residual_validation import (
        validate_residual_enrichment_manifest_plan,
    )

    validate_residual_enrichment_manifest_plan(
        manifest,
        manifest_path,
        inventory,
        base,
        output_root,
    )
    content = (
        json.dumps(manifest.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
    ).encode()
    try:
        write_new_regular_file(manifest_path, content, label="residual enrichment manifest")
    except (OSError, UnsafeFileError) as error:
        raise ResidualEnrichmentError(str(error)) from error
    return ResidualEnrichmentResult(
        manifest_path=manifest_path,
        unresolved_candidates=manifest.unresolved_candidate_count,
        recovered_rnb_candidates=manifest.recovered_rnb_candidate_count,
        reused_site_candidates=manifest.reused_site_candidate_count,
        manual_review_candidates=manifest.manual_review_candidate_count,
        requests=manifest.request_count,
        successful_requests=manifest.successful_request_count,
        failed_requests=manifest.failed_request_count,
    )


def verify_residual_enrichment_query(query: dict[str, Any]) -> None:
    """Reparse a successful residual snapshot and compare its complete summary."""
    if query["status"] != "success":
        return
    path = Path(query["raw_snapshot_path"])
    try:
        raw = read_regular_file(path, max_bytes=MAX_RESPONSE_BYTES, label="residual response")
    except (OSError, UnsafeFileError) as error:
        raise ResidualEnrichmentError(str(error)) from error
    if hashlib.sha256(raw).hexdigest() != query["content_hash"]:
        raise ResidualEnrichmentError(f"Residual snapshot hash mismatch for {path}")
    results, metadata = _parse_response(query["service"], raw)
    if (
        results != query["results"]
        or metadata != query["metadata"]
        or len(results) != query["result_count"]
    ):
        raise ResidualEnrichmentError(
            f"Residual raw snapshot disagrees with {query['query_id']}"
        )
