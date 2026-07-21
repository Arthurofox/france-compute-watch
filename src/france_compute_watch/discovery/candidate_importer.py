"""Persistent ingestion for quarantined discovery candidate files."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from france_compute_watch.models import CandidateSnapshot, DiscoveryCandidate
from france_compute_watch.safe_io import UnsafeFileError, read_regular_file
from france_compute_watch.schemas import CandidateImportEnvelope, CandidateImportRow

MAX_CANDIDATE_FILE_BYTES = 100 * 1024 * 1024
MAX_RAW_SNAPSHOT_BYTES = 250 * 1024 * 1024
COLLECTOR_MANAGED_SOURCES = {
    "cerema-enrezo",
    "drieat-idf-datacenters",
    "official-operator-portfolios",
    "openstreetmap",
    "ovhcloud-manual-evidence",
    "peeringdb",
}


class CandidateImportError(ValueError):
    """Raised when a candidate file does not satisfy the quarantine contract."""


@dataclass
class CandidateImportSummary:
    rows_read: int = 0
    candidates_created: int = 0
    candidates_updated: int = 0
    snapshots_created: int = 0
    snapshots_unchanged: int = 0
    dry_run: bool = False


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise CandidateImportError(f"Candidate file contains duplicate JSON key: {key}")
        result[key] = value
    return result


def _read_envelope(path: Path) -> CandidateImportEnvelope:
    try:
        content = read_regular_file(
            path,
            max_bytes=MAX_CANDIDATE_FILE_BYTES,
            label="candidate file",
        )
        raw = json.loads(content, object_pairs_hook=_reject_duplicate_keys)
        return CandidateImportEnvelope.model_validate(raw)
    except (OSError, UnsafeFileError) as error:
        raise CandidateImportError(f"Could not read candidate file {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise CandidateImportError(f"Invalid candidate JSON in {path}: {error}") from error
    except ValidationError as error:
        raise CandidateImportError(f"Invalid candidate file {path}: {error}") from error


def _snapshot_json(row: CandidateImportRow) -> tuple[str, str]:
    serialized = json.dumps(
        row.raw_payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return serialized, hashlib.sha256(serialized.encode()).hexdigest()


def _derive_candidates(
    source_name: str, raw_snapshot: bytes
) -> tuple[list[CandidateImportRow], int]:
    try:
        if source_name == "ovhcloud-manual-evidence":
            from france_compute_watch.discovery.ovh import (
                normalize_ovh_evidence_pack,
                parse_ovh_evidence_pack,
            )

            rows = normalize_ovh_evidence_pack(parse_ovh_evidence_pack(raw_snapshot))
            excluded = 0
        else:
            from france_compute_watch.discovery.collectors import (
                normalize_official_operator_pages,
                normalize_osm,
                normalize_peeringdb,
            )
            from france_compute_watch.discovery.public_inventories import (
                normalize_drieat,
                normalize_enrezo,
            )

            if source_name == "peeringdb":
                payload = json.loads(raw_snapshot, object_pairs_hook=_reject_duplicate_keys)
                rows, excluded = normalize_peeringdb(payload)
            elif source_name == "openstreetmap":
                payload = json.loads(raw_snapshot, object_pairs_hook=_reject_duplicate_keys)
                rows, excluded = normalize_osm(payload)
            elif source_name == "official-operator-portfolios":
                payload = json.loads(raw_snapshot, object_pairs_hook=_reject_duplicate_keys)
                rows, excluded = normalize_official_operator_pages(payload)
            elif source_name == "cerema-enrezo":
                payload = json.loads(raw_snapshot, object_pairs_hook=_reject_duplicate_keys)
                rows, excluded = normalize_enrezo(payload)
            elif source_name == "drieat-idf-datacenters":
                rows, excluded = normalize_drieat(raw_snapshot)
            else:
                raise CandidateImportError(
                    f"No deterministic normalizer is registered for source {source_name}"
                )
        return [CandidateImportRow.model_validate(row) for row in rows], excluded
    except CandidateImportError:
        raise
    except (AttributeError, KeyError, TypeError, ValidationError, ValueError) as error:
        raise CandidateImportError(
            f"Could not reproduce {source_name} candidates from the raw snapshot: {error}"
        ) from error


def _verify_derivation(envelope: CandidateImportEnvelope, raw_snapshot: bytes | None) -> None:
    if envelope.source_name not in COLLECTOR_MANAGED_SOURCES:
        return
    if envelope.raw_content_hash is None or raw_snapshot is None:
        raise CandidateImportError(
            f"Collector-managed source {envelope.source_name} requires raw_content_hash"
        )
    expected_rows, expected_excluded = _derive_candidates(envelope.source_name, raw_snapshot)

    def row_key(row: CandidateImportRow) -> tuple[str, str]:
        return row.source_name, row.source_external_id

    actual = [row.model_dump(mode="json") for row in sorted(envelope.candidates, key=row_key)]
    expected = [row.model_dump(mode="json") for row in sorted(expected_rows, key=row_key)]
    if actual != expected or envelope.excluded_inactive != expected_excluded:
        raise CandidateImportError(
            "Candidate rows do not match deterministic normalization of the raw snapshot"
        )


def load_verified_candidate_envelope(path: Path) -> CandidateImportEnvelope:
    """Read an envelope, verify its raw hash, and reproduce collector-managed rows."""
    envelope = _read_envelope(path)
    raw_snapshot: bytes | None = None
    if envelope.raw_content_hash is not None:
        try:
            raw_snapshot = read_regular_file(
                Path(envelope.raw_snapshot_path),
                max_bytes=MAX_RAW_SNAPSHOT_BYTES,
                label="raw discovery snapshot",
            )
        except UnsafeFileError as error:
            raise CandidateImportError(str(error)) from error
        observed_hash = hashlib.sha256(raw_snapshot).hexdigest()
        if observed_hash != envelope.raw_content_hash:
            raise CandidateImportError(
                "Raw discovery snapshot hash does not match the candidate envelope"
            )
    _verify_derivation(envelope, raw_snapshot)
    return envelope


def import_candidates(
    session: Session, path: Path, *, dry_run: bool = False
) -> CandidateImportSummary:
    """Upsert current candidate views while preserving every distinct raw payload snapshot."""
    envelope = load_verified_candidate_envelope(path)
    summary = CandidateImportSummary(rows_read=len(envelope.candidates), dry_run=dry_run)
    for row in envelope.candidates:
        candidate = session.scalar(
            select(DiscoveryCandidate).where(
                DiscoveryCandidate.source_name == row.source_name,
                DiscoveryCandidate.source_external_id == row.source_external_id,
            )
        )
        if candidate is None:
            candidate = DiscoveryCandidate(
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
                discovered_at=envelope.retrieved_at,
                last_seen_at=envelope.retrieved_at,
            )
            session.add(candidate)
            session.flush()
            summary.candidates_created += 1
        else:
            stored_last_seen = candidate.last_seen_at
            if stored_last_seen.tzinfo is None:
                stored_last_seen = stored_last_seen.replace(tzinfo=envelope.retrieved_at.tzinfo)
            if envelope.retrieved_at < stored_last_seen:
                raise CandidateImportError(
                    f"Candidate file is older than stored state for {row.source_name}:"
                    f"{row.source_external_id}"
                )
            candidate.raw_name = row.raw_name
            candidate.raw_operator = row.raw_operator
            candidate.raw_address = row.raw_address
            candidate.raw_city = row.raw_city
            candidate.postal_code = row.postal_code
            candidate.latitude = row.latitude
            candidate.longitude = row.longitude
            candidate.source_url = row.source_url
            candidate.source_record_status = row.source_record_status
            candidate.source_updated_at = row.source_updated_at
            candidate.last_seen_at = envelope.retrieved_at
            summary.candidates_updated += 1

        snapshot_json, content_hash = _snapshot_json(row)
        snapshot = session.scalar(
            select(CandidateSnapshot).where(
                CandidateSnapshot.candidate_id == candidate.id,
                CandidateSnapshot.content_hash == content_hash,
            )
        )
        if snapshot is None:
            session.add(
                CandidateSnapshot(
                    candidate_id=candidate.id,
                    retrieved_at=envelope.retrieved_at,
                    content_hash=content_hash,
                    raw_file_path=envelope.raw_snapshot_path,
                    snapshot_json=snapshot_json,
                )
            )
            summary.snapshots_created += 1
        else:
            summary.snapshots_unchanged += 1
    session.flush()
    if dry_run:
        session.rollback()
    return summary
