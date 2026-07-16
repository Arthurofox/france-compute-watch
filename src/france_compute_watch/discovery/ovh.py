"""Offline normalization of manually sourced OVHcloud facility-code evidence."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime, time
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from france_compute_watch.discovery.collectors import (
    CollectionError,
    CollectionResult,
    _write_collection,
)
from france_compute_watch.safe_io import UnsafeFileError, read_regular_file

OVH_SOURCE_NAME = "ovhcloud-manual-evidence"
DEFAULT_OVH_EVIDENCE_PACK = Path("data/config/ovhcloud_evidence_pack.json")
MAX_EVIDENCE_PACK_BYTES = 2 * 1024 * 1024
OVH_SOURCE_HOSTS = {
    "corporate.ovhcloud.com",
    "help.ovhcloud.com",
    "www.ovhcloud.com",
}


class OvhEvidenceError(ValueError):
    """Raised when a manual OVHcloud evidence pack is unsafe or incoherent."""


class OvhEvidenceSource(BaseModel):
    """One official source referenced by the manually compiled pack."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    title: str = Field(min_length=1, max_length=300)
    url: str
    source_date: date
    locator: str = Field(min_length=1, max_length=300)

    @field_validator("url")
    @classmethod
    def validate_official_url(cls, value: str) -> str:
        if any(ord(character) < 32 or ord(character) == 127 for character in value):
            raise ValueError("source URL contains a control character")
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or parsed.hostname not in OVH_SOURCE_HOSTS
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise ValueError("source URL must use an official OVHcloud host")
        return value


class OvhFacilityEvidence(BaseModel):
    """One source-scoped facility-code lead, never an operational claim."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    code: str = Field(pattern=r"^[A-Z]{2,5}[0-9]{1,3}[A-Z]?$")
    city: str = Field(min_length=1, max_length=200)
    evidence_scope: Literal["datacenter_code", "service_location_code"]
    source_record_status: Literal[
        "official_product_location_current",
        "official_datacenter_historical",
    ]
    status_as_of: date
    source_ids: list[str] = Field(min_length=1)
    notes: str = Field(min_length=1, max_length=500)


class OvhEvidencePack(BaseModel):
    """Strict manual input used when automated collection is not authorized."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    schema_version: Literal[1]
    publisher: Literal["OVHcloud"]
    compiled_at: datetime
    sources: list[OvhEvidenceSource] = Field(min_length=1)
    facilities: list[OvhFacilityEvidence] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_references(self) -> OvhEvidencePack:
        if self.compiled_at.tzinfo is None:
            raise ValueError("compiled_at must include a timezone")
        source_ids = [source.id for source in self.sources]
        if len(source_ids) != len(set(source_ids)):
            raise ValueError("evidence pack contains duplicate source IDs")
        facility_codes = [facility.code for facility in self.facilities]
        if len(facility_codes) != len(set(facility_codes)):
            raise ValueError("evidence pack contains duplicate facility codes")
        known_sources = set(source_ids)
        sources_by_id = {source.id: source for source in self.sources}
        for source in self.sources:
            if source.source_date > self.compiled_at.date():
                raise ValueError(f"source {source.id} is dated after compiled_at")
        for facility in self.facilities:
            unknown = sorted(set(facility.source_ids).difference(known_sources))
            if unknown:
                raise ValueError(
                    f"facility {facility.code} references unknown source: {', '.join(unknown)}"
                )
            if facility.status_as_of > self.compiled_at.date():
                raise ValueError(f"facility {facility.code} is dated after compiled_at")
            source_dates = {
                sources_by_id[source_id].source_date for source_id in facility.source_ids
            }
            if max(source_dates) != facility.status_as_of:
                raise ValueError(
                    f"facility {facility.code} status_as_of must match its newest source date"
                )
        return self


def _validate_pack(payload: object) -> OvhEvidencePack:
    try:
        return OvhEvidencePack.model_validate(payload)
    except ValidationError as error:
        raise OvhEvidenceError(f"Invalid OVHcloud evidence pack: {error}") from error


def normalize_ovh_evidence_pack(payload: object) -> list[dict]:
    """Normalize a strict manual pack without promoting facility leads to site claims."""
    pack = _validate_pack(payload)
    sources_by_id = {source.id: source for source in pack.sources}
    candidates: list[dict] = []
    for facility in sorted(pack.facilities, key=lambda item: item.code):
        sources = sorted(
            (sources_by_id[source_id] for source_id in facility.source_ids),
            key=lambda source: (source.source_date, source.id),
            reverse=True,
        )
        observed_at = datetime.combine(facility.status_as_of, time(), tzinfo=UTC)
        candidates.append(
            {
                "raw_name": f"OVHcloud {facility.code}",
                "raw_operator": "OVHcloud",
                "raw_address": None,
                "raw_city": facility.city,
                "postal_code": None,
                "latitude": None,
                "longitude": None,
                "source_name": OVH_SOURCE_NAME,
                "source_external_id": facility.code.casefold(),
                "source_url": sources[0].url,
                "source_record_status": facility.source_record_status,
                "source_updated_at": observed_at.isoformat(),
                "raw_payload": {
                    "facility_code": facility.code,
                    "evidence_scope": facility.evidence_scope,
                    "status_as_of": facility.status_as_of.isoformat(),
                    "notes": facility.notes,
                    "sources": [source.model_dump(mode="json") for source in sources],
                    "evidence_boundary": (
                        "This record is a source-scoped facility lead. It does not establish a "
                        "physical building, current operation, or ownership without independent "
                        "review."
                    ),
                },
            }
        )
    return candidates


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise OvhEvidenceError(f"Evidence pack contains duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_ovh_evidence_pack(raw: bytes) -> object:
    """Parse an OVH pack while rejecting ambiguous duplicate JSON keys."""
    try:
        return json.loads(raw, object_pairs_hook=_reject_duplicate_keys)
    except OvhEvidenceError:
        raise
    except json.JSONDecodeError as error:
        raise OvhEvidenceError(f"Invalid OVHcloud evidence pack JSON: {error}") from error


def _read_pack(path: Path) -> tuple[bytes, object]:
    try:
        raw = read_regular_file(
            path,
            max_bytes=MAX_EVIDENCE_PACK_BYTES,
            label="OVHcloud evidence pack",
        )
        return raw, parse_ovh_evidence_pack(raw)
    except OvhEvidenceError:
        raise
    except (OSError, UnsafeFileError) as error:
        raise OvhEvidenceError(f"Could not read OVHcloud evidence pack {path}: {error}") from error


def collect_ovh_evidence_pack(
    evidence_pack_path: Path,
    output_root: Path = Path("data/discovery"),
    *,
    now: datetime | None = None,
) -> CollectionResult:
    """Archive and normalize a manual OVHcloud pack without making a network request."""
    raw, payload = _read_pack(evidence_pack_path)
    candidates = normalize_ovh_evidence_pack(payload)
    try:
        return _write_collection(
            source_name=OVH_SOURCE_NAME,
            raw_bytes=raw,
            candidates=candidates,
            excluded_inactive=0,
            output_root=output_root,
            retrieved_at=now or datetime.now(UTC),
        )
    except CollectionError as error:
        raise OvhEvidenceError(str(error)) from error
