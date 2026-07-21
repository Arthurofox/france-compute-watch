"""Deterministic coverage-gap queue for newly collected national inventory sources."""

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from france_compute_watch.discovery.candidate_importer import (
    CandidateImportError,
    load_verified_candidate_envelope,
)
from france_compute_watch.discovery.public_inventories import (
    DRIEAT_SOURCE_NAME,
    ENREZO_SOURCE_NAME,
)
from france_compute_watch.models import DiscoveryCandidate
from france_compute_watch.safe_io import UnsafeFileError, read_regular_file
from france_compute_watch.schemas import CandidateImportRow

MAX_BASELINE_INVENTORY_BYTES = 250 * 1024 * 1024

NATIONAL_REFERENCE_SOURCES = {ENREZO_SOURCE_NAME, DRIEAT_SOURCE_NAME}


class GapQueueError(ValueError):
    """Raised when gap-queue inputs are unsafe or incoherent."""


def _reference_record(
    candidate: DiscoveryCandidate,
    nearest: DiscoveryCandidate | None,
    distance_m: float | None,
) -> dict[str, Any]:
    return {
        "source_name": candidate.source_name,
        "source_external_id": candidate.source_external_id,
        "name": candidate.raw_name,
        "operator": candidate.raw_operator,
        "address": candidate.raw_address,
        "city": candidate.raw_city,
        "postal_code": candidate.postal_code,
        "latitude": candidate.latitude,
        "longitude": candidate.longitude,
        "source_url": candidate.source_url,
        "source_record_status": candidate.source_record_status,
        "nearest_baseline": (
            {
                "source_name": nearest.source_name,
                "source_external_id": nearest.source_external_id,
                "name": nearest.raw_name,
                "operator": nearest.raw_operator,
                "distance_m": distance_m,
            }
            if nearest is not None
            else None
        ),
        "requires_human_review": True,
    }


def _nearest_baseline(
    candidate: DiscoveryCandidate, baseline: list[DiscoveryCandidate]
) -> tuple[DiscoveryCandidate | None, float | None]:
    scored = [
        (distance, item)
        for item in baseline
        if (
            distance := _distance_m(
                candidate.latitude,
                candidate.longitude,
                item.latitude,
                item.longitude,
            )
        )
        is not None
    ]
    if not scored:
        return None, None
    distance, nearest = min(
        scored,
        key=lambda item: (item[0], item[1].source_name, item[1].source_external_id),
    )
    return nearest, distance


def _distance_m(
    left_latitude: float | None,
    left_longitude: float | None,
    right_latitude: float | None,
    right_longitude: float | None,
) -> float | None:
    if None in (left_latitude, left_longitude, right_latitude, right_longitude):
        return None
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


def build_national_gap_queue(
    candidates: Iterable[DiscoveryCandidate],
    *,
    max_distance_m: float = 500,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Compare reference-source records only against pre-existing source evidence."""
    if max_distance_m <= 0:
        raise GapQueueError("max_distance_m must be greater than zero")
    all_candidates = list(candidates)
    baseline = [
        candidate
        for candidate in all_candidates
        if candidate.source_name not in NATIONAL_REFERENCE_SOURCES
        and candidate.latitude is not None
        and candidate.longitude is not None
    ]
    references = [
        candidate
        for candidate in all_candidates
        if candidate.source_name in NATIONAL_REFERENCE_SOURCES
    ]
    covered: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    unlocated: list[dict[str, Any]] = []
    building_coverage: list[dict[str, Any]] = []
    site_coverage: list[dict[str, Any]] = []
    campus_proximity: list[dict[str, Any]] = []
    national_gap_coverage: list[dict[str, Any]] = []
    for candidate in references:
        if candidate.latitude is None or candidate.longitude is None:
            record = _reference_record(candidate, None, None)
            record["coverage_class"] = "unlocated"
            unlocated.append(record)
            continue
        nearest, distance = _nearest_baseline(candidate, baseline)
        record = _reference_record(candidate, nearest, distance)
        if distance is not None and distance <= 50:
            record["coverage_class"] = "building_coverage"
            building_coverage.append(record)
        elif distance is not None and distance <= 150:
            record["coverage_class"] = "site_coverage"
            site_coverage.append(record)
        elif distance is not None and distance <= 500:
            record["coverage_class"] = "campus_proximity"
            campus_proximity.append(record)
        else:
            record["coverage_class"] = "national_gap"
            national_gap_coverage.append(record)
        if distance is not None and distance <= max_distance_m:
            covered.append(record)
        else:
            gaps.append(record)

    source_priority = {DRIEAT_SOURCE_NAME: 1, ENREZO_SOURCE_NAME: 2}

    def sort_key(item: dict[str, Any]) -> tuple[int, str]:
        return (
            source_priority.get(item["source_name"], 99),
            item["source_external_id"],
        )

    covered.sort(key=sort_key)
    gaps.sort(key=sort_key)
    unlocated.sort(key=sort_key)
    campus_proximity.sort(key=sort_key)
    national_gap_coverage.sort(key=sort_key)
    review_queue = [*national_gap_coverage, *campus_proximity, *unlocated]
    generated_at = now or max(
        (candidate.last_seen_at for candidate in all_candidates),
        default=datetime(1970, 1, 1, tzinfo=UTC),
    )
    if generated_at.tzinfo is None:
        generated_at = generated_at.replace(tzinfo=UTC)
    return {
        "schema_version": 1,
        "generated_at": generated_at.isoformat(),
        "max_distance_m": max_distance_m,
        "reference_sources": sorted(NATIONAL_REFERENCE_SOURCES),
        "automatic_merge": False,
        "interpretation": (
            "Each row is a source record requiring review, not a count of distinct physical sites. "
            "Reference sources are never used as their own baseline."
        ),
        "summary": {
            "baseline_candidate_count": len(baseline),
            "source_candidate_count": len(references),
            "located_source_candidate_count": len(references) - len(unlocated),
            "building_coverage_count": len(building_coverage),
            "site_coverage_count": len(site_coverage),
            "campus_proximity_count": len(campus_proximity),
            "covered_within_radius_count": len(covered),
            "gap_count": len(gaps),
            "unlocated_count": len(unlocated),
            "review_queue_count": len(review_queue),
        },
        "gap_queue": gaps,
        "review_queue": review_queue,
        "covered_records": covered,
        "unlocated_records": unlocated,
    }


def _candidate_from_record(record: dict[str, Any]) -> DiscoveryCandidate:
    required = ("name", "source_name", "source_external_id", "source_url")
    missing = [field for field in required if not record.get(field)]
    if missing:
        raise GapQueueError(f"Baseline candidate is missing fields: {', '.join(missing)}")
    try:
        last_seen = datetime.fromisoformat(
            str(record.get("last_seen_at", "1970-01-01T00:00:00+00:00")).replace(
                "Z", "+00:00"
            )
        )
    except ValueError as error:
        raise GapQueueError(
            f"Baseline candidate {record['source_name']}:{record['source_external_id']} "
            "has an invalid last_seen_at timestamp"
        ) from error
    try:
        latitude = float(record["latitude"]) if record.get("latitude") is not None else None
        longitude = float(record["longitude"]) if record.get("longitude") is not None else None
    except (TypeError, ValueError) as error:
        raise GapQueueError(
            f"Baseline candidate {record['source_name']}:{record['source_external_id']} "
            "has invalid coordinates"
        ) from error
    if latitude is not None and not -90 <= latitude <= 90:
        raise GapQueueError("Baseline candidate latitude is outside the valid range")
    if longitude is not None and not -180 <= longitude <= 180:
        raise GapQueueError("Baseline candidate longitude is outside the valid range")
    return DiscoveryCandidate(
        raw_name=record["name"],
        raw_operator=record.get("operator"),
        raw_address=record.get("address"),
        raw_city=record.get("city"),
        postal_code=record.get("postal_code"),
        latitude=latitude,
        longitude=longitude,
        source_name=record["source_name"],
        source_external_id=str(record["source_external_id"]),
        source_url=record["source_url"],
        source_record_status=record.get("source_record_status"),
        last_seen_at=last_seen,
    )


def _candidate_from_envelope_row(
    row: CandidateImportRow, retrieved_at: datetime
) -> DiscoveryCandidate:
    return DiscoveryCandidate(
        raw_name=row.raw_name,
        raw_operator=row.raw_operator,
        raw_address=row.raw_address,
        raw_city=row.raw_city,
        postal_code=row.postal_code,
        latitude=row.latitude,
        longitude=row.longitude,
        source_name=row.source_name,
        source_external_id=row.source_external_id,
        source_url=row.source_url,
        source_record_status=row.source_record_status,
        source_updated_at=row.source_updated_at,
        last_seen_at=retrieved_at,
    )


def build_national_gap_queue_from_files(
    baseline_inventory_path: Path,
    candidate_envelope_paths: Iterable[Path],
    *,
    max_distance_m: float = 500,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Build a replayable gap queue from a frozen cluster inventory and verified envelopes."""
    try:
        baseline_bytes = read_regular_file(
            baseline_inventory_path,
            max_bytes=MAX_BASELINE_INVENTORY_BYTES,
            label="baseline cluster inventory",
        )
        inventory = json.loads(baseline_bytes)
    except (UnsafeFileError, json.JSONDecodeError) as error:
        raise GapQueueError(
            f"Could not read baseline inventory {baseline_inventory_path}: {error}"
        ) from error
    if not isinstance(inventory, dict) or not isinstance(inventory.get("candidates"), list):
        raise GapQueueError("Baseline inventory must contain a candidates list")
    if inventory.get("method", {}).get("automatic_merge") is not False:
        raise GapQueueError(
            "Baseline inventory must be a review-only automatic_merge=false artifact"
        )

    if any(not isinstance(record, dict) for record in inventory["candidates"]):
        raise GapQueueError("Baseline inventory candidates must be objects")
    contaminated_sources = sorted(
        {
            record["source_name"]
            for record in inventory["candidates"]
            if record.get("source_name") in NATIONAL_REFERENCE_SOURCES
        }
    )
    if contaminated_sources:
        raise GapQueueError(
            "Expected a pre-import baseline without national reference sources; found "
            + ", ".join(contaminated_sources)
        )
    baseline = [_candidate_from_record(record) for record in inventory["candidates"]]
    references: list[DiscoveryCandidate] = []
    envelope_inputs: list[dict[str, Any]] = []
    paths = list(candidate_envelope_paths)
    if not paths:
        raise GapQueueError("At least one candidate envelope is required")
    for path in paths:
        try:
            envelope = load_verified_candidate_envelope(path)
        except CandidateImportError as error:
            raise GapQueueError(str(error)) from error
        if envelope.source_name not in NATIONAL_REFERENCE_SOURCES:
            raise GapQueueError(
                f"Unsupported national gap source in {path}: {envelope.source_name}"
            )
        references.extend(
            _candidate_from_envelope_row(row, envelope.retrieved_at) for row in envelope.candidates
        )
        envelope_inputs.append(
            {
                "path": str(path),
                "source_name": envelope.source_name,
                "retrieved_at": envelope.retrieved_at.isoformat(),
                "raw_snapshot_path": envelope.raw_snapshot_path,
                "raw_content_hash": envelope.raw_content_hash,
                "candidate_count": len(envelope.candidates),
            }
        )

    report = build_national_gap_queue(
        [*baseline, *references],
        max_distance_m=max_distance_m,
        now=now,
    )
    return {
        **report,
        "inputs": {
            "baseline_inventory": {
                "path": str(baseline_inventory_path),
                "sha256": hashlib.sha256(baseline_bytes).hexdigest(),
                "candidate_count": len(baseline),
            },
            "candidate_envelopes": envelope_inputs,
        },
    }
