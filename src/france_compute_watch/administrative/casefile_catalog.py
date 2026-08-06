"""Content-addressed evidence catalog construction for administrative casefiles."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any

from france_compute_watch.administrative import carto as carto_collector
from france_compute_watch.administrative import icpe as icpe_collector
from france_compute_watch.administrative import sitadel as sitadel_collector
from france_compute_watch.administrative.casefile_errors import CasefileBuildError
from france_compute_watch.administrative.casefile_io import (
    UnsafeCasefileInput,
    read_regular_bytes,
)
from france_compute_watch.administrative.schemas import (
    AdministrativeManifest,
    IcpeManifest,
    SitadelManifest,
)

MAX_RAW_SNAPSHOT_BYTES = 512 * 1024 * 1024

IDENTITY_SIGNAL_PREFIXES = (
    "operator family",
    "name similarity",
    "address matches",
    "applicant operator",
    "applicant/name",
    "terrain address",
)


def _resolve_snapshot(reference: str, manifest_path: Path) -> Path:
    path = Path(reference)
    if path.is_absolute() or path.exists():
        return path
    return manifest_path.parent / path


def _verify_snapshot(
    reference: str, expected_hash: str, manifest_path: Path, label: str
) -> tuple[str, str, bytes]:
    path = _resolve_snapshot(reference, manifest_path)
    try:
        resolved, raw = read_regular_bytes(path, f"{label} snapshot", MAX_RAW_SNAPSHOT_BYTES)
        manifest_directory = manifest_path.resolve().parent
        allowed_root = (
            manifest_directory.parent if manifest_directory.name == "inbox" else manifest_directory
        )
        if not resolved.is_relative_to(allowed_root):
            raise CasefileBuildError(
                f"{label} snapshot is outside the administrative snapshot root: {path}"
            )
        actual_hash = hashlib.sha256(raw).hexdigest()
    except UnsafeCasefileInput as error:
        raise CasefileBuildError(str(error)) from error
    if actual_hash != expected_hash:
        raise CasefileBuildError(f"{label} snapshot hash mismatch for {path}")
    return str(resolved), actual_hash, raw


def verify_snapshot_reference(
    reference: str, expected_hash: str, manifest_path: Path, label: str
) -> tuple[str, str]:
    """Verify a referenced raw snapshot for report-time provenance checks."""
    path, content_hash, _ = _verify_snapshot(reference, expected_hash, manifest_path, label)
    return path, content_hash


def _csv_rows(raw: bytes, required: set[str], label: str) -> list[dict[str, str]]:
    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise CasefileBuildError(f"{label} snapshot is not valid UTF-8: {error}") from error
    reader = csv.DictReader(io.StringIO(decoded), delimiter=";")
    if not reader.fieldnames or not required.issubset(reader.fieldnames):
        raise CasefileBuildError(f"{label} snapshot is missing required columns")
    return [dict(row) for row in reader]


def _stable_payload_hash(payload: dict[str, Any]) -> str:
    serialized = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(serialized.encode()).hexdigest()


def _evidence_id(source_kind: str, natural_key: str) -> str:
    digest = hashlib.sha256(f"{source_kind}:{natural_key}".encode()).hexdigest()[:16]
    return f"evidence-{digest}"


def _association(
    site_id: str,
    campus_id: str | None,
    *,
    match_score: int | None = None,
    match_signals: list[str] | None = None,
    distance_m: float | None = None,
    candidate_ids: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "site_id": site_id,
        "campus_id": campus_id,
        "match_score": match_score,
        "match_signals": sorted(set(match_signals or [])),
        "distance_m": distance_m,
        "candidate_ids": sorted(set(candidate_ids or [])),
        "scope_ambiguous": False,
    }


def _add_catalog_record(
    records: dict[tuple[str, str], dict[str, Any]],
    *,
    source_kind: str,
    natural_key: str,
    factual_payload: dict[str, Any],
    source_url: str | None,
    manifest_path: Path,
    manifest_hash: str,
    raw_snapshot_path: str,
    raw_snapshot_hash: str,
    association: dict[str, Any],
) -> None:
    key = source_kind, natural_key
    payload_hash = _stable_payload_hash(factual_payload)
    existing = records.get(key)
    if existing is not None and existing["payload_hash"] != payload_hash:
        raise CasefileBuildError(
            f"Conflicting payloads found for {source_kind} record {natural_key}"
        )
    associations = [] if existing is None else existing["associations"]
    association_key = (
        association["site_id"],
        association["match_score"],
        tuple(association["match_signals"]),
        association["distance_m"],
        tuple(association["candidate_ids"]),
    )
    existing_keys = {
        (
            item["site_id"],
            item["match_score"],
            tuple(item["match_signals"]),
            item["distance_m"],
            tuple(item["candidate_ids"]),
        )
        for item in associations
    }
    next_associations = (
        associations if association_key in existing_keys else [*associations, association]
    )
    records[key] = {
        "evidence_id": _evidence_id(source_kind, natural_key),
        "source_kind": source_kind,
        "natural_key": natural_key,
        "payload_hash": payload_hash,
        "factual_payload": factual_payload,
        "source_url": source_url,
        "source_manifest_path": str(manifest_path),
        "source_manifest_hash": manifest_hash,
        "raw_snapshot_path": raw_snapshot_path,
        "raw_snapshot_hash": raw_snapshot_hash,
        "provenance_status": "verified",
        "associations": next_associations,
    }


def identity_signals(signals: list[str]) -> bool:
    """Return whether match signals contain an identity-bearing signal."""
    return any(signal.startswith(IDENTITY_SIGNAL_PREFIXES) for signal in signals)


def _carto_natural_key(layer: str, feature: Any) -> str:
    properties = feature.properties
    if layer == "cadastre_parcelle":
        return str(
            properties.get("idu")
            or feature.feature_id
            or feature.geometry_hash
            or _stable_payload_hash(properties)
        )
    components = (
        properties.get("gpu_doc_id"),
        properties.get("idurba"),
        properties.get("idzone"),
        properties.get("libelle") or properties.get("typezone"),
        feature.geometry_hash,
    )
    value = ":".join(str(component) for component in components if component not in (None, ""))
    return value or str(feature.feature_id or _stable_payload_hash(properties))


def _add_inventory_records(
    records: dict[tuple[str, str], dict[str, Any]],
    priorities: list[dict[str, Any]],
    inventory_path: Path,
    inventory_hash: str,
) -> None:
    for priority in priorities:
        for item in priority.get("evidence", []):
            source_url = item.get("source_url")
            natural_key = ":".join(
                str(value)
                for value in (
                    item.get("source_name") or item.get("source_family") or "inventory",
                    item.get("source_external_id") or source_url or item.get("name") or "unknown",
                )
            )
            _add_catalog_record(
                records,
                source_kind="discovery_inventory",
                natural_key=natural_key,
                factual_payload={
                    "name": item.get("name"),
                    "operator": item.get("operator"),
                    "source_family": item.get("source_family"),
                    "source_record_status": item.get("source_record_status"),
                },
                source_url=source_url,
                manifest_path=inventory_path,
                manifest_hash=inventory_hash,
                raw_snapshot_path=str(inventory_path),
                raw_snapshot_hash=inventory_hash,
                association=_association(
                    priority["site_id"],
                    priority.get("campus_id"),
                    candidate_ids=[item["id"]] if item.get("id") else [],
                ),
            )


def _add_carto_records(
    records: dict[tuple[str, str], dict[str, Any]],
    carto: AdministrativeManifest,
    carto_path: Path,
    carto_hash: str,
) -> None:
    for cluster in carto.clusters:
        for query in cluster.queries:
            if query.error:
                if query.raw_snapshot_path and query.content_hash:
                    _verify_snapshot(
                        query.raw_snapshot_path,
                        query.content_hash,
                        carto_path,
                        f"failed API Carto {query.layer}",
                    )
                continue
            if not query.raw_snapshot_path or not query.content_hash:
                raise CasefileBuildError(
                    f"Successful API Carto {query.layer} query has no raw provenance"
                )
            raw_path, raw_hash, raw = _verify_snapshot(
                query.raw_snapshot_path,
                query.content_hash,
                carto_path,
                f"API Carto {query.layer}",
            )
            try:
                raw_features = carto_collector._parse_feature_collection(raw)
            except carto_collector.AdministrativeCollectionError as error:
                raise CasefileBuildError(
                    f"Invalid API Carto {query.layer} snapshot: {error}"
                ) from error
            raw_summaries = [carto_collector._feature_summary(item) for item in raw_features]
            manifest_summaries = [feature.model_dump(mode="json") for feature in query.features]
            if raw_summaries != manifest_summaries or query.feature_count != len(raw_summaries):
                raise CasefileBuildError(
                    f"API Carto {query.layer} feature summaries do not match the raw snapshot"
                )
            for feature in query.features:
                natural_key = f"{query.layer}:{_carto_natural_key(query.layer, feature)}"
                _add_catalog_record(
                    records,
                    source_kind="carto",
                    natural_key=natural_key,
                    factual_payload={
                        "layer": query.layer,
                        "properties": feature.properties,
                        "geometry_hash": feature.geometry_hash,
                    },
                    source_url=query.request_url,
                    manifest_path=carto_path,
                    manifest_hash=carto_hash,
                    raw_snapshot_path=raw_path,
                    raw_snapshot_hash=raw_hash,
                    association=_association(
                        cluster.site_id,
                        cluster.campus_id,
                        candidate_ids=query.candidate_ids,
                    ),
                )


def _add_icpe_records(
    records: dict[tuple[str, str], dict[str, Any]],
    inventory: dict[str, Any],
    priorities: list[dict[str, Any]],
    icpe: IcpeManifest,
    icpe_path: Path,
    icpe_hash: str,
) -> None:
    raw_path, raw_hash, raw = _verify_snapshot(
        icpe.raw_snapshot_path, icpe.raw_content_hash, icpe_path, "ICPE"
    )
    rows = _csv_rows(
        raw,
        {"code_aiot", "x", "y", "code_epsg", "nom_ets", "url_fiche"},
        "ICPE",
    )
    if len(rows) != icpe.row_count:
        raise CasefileBuildError("ICPE row count does not match the raw snapshot")
    geocoded_count = sum(icpe_collector._row_coordinates(row) is not None for row in rows)
    if geocoded_count != icpe.geocoded_row_count:
        raise CasefileBuildError("ICPE geocoded row count does not match the raw snapshot")
    rows_by_aiot: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        rows_by_aiot.setdefault(row.get("code_aiot", ""), []).append(row)
    priorities_by_id = {priority["site_id"]: priority for priority in priorities}
    sites_by_id = {site["id"]: site for site in inventory.get("sites", [])}
    for cluster in icpe.clusters:
        priority = priorities_by_id[cluster.site_id]
        site = sites_by_id.get(cluster.site_id, {})
        context = icpe_collector._site_context(priority, site)
        for record in cluster.records:
            verified_record = None
            for row in rows_by_aiot.get(record.code_aiot, []):
                coordinates = icpe_collector._row_coordinates(row)
                if coordinates is None or not context["points"]:
                    continue
                latitude, longitude = coordinates
                distance = min(
                    icpe_collector._distance_m(latitude, longitude, point_lat, point_lon)
                    for point_lat, point_lon in context["points"]
                )
                score, signals = icpe_collector._score_match(row, context, distance)
                candidate = icpe_collector._record(row, distance, score, signals)
                if candidate == record.model_dump(mode="json"):
                    verified_record = candidate
                    break
            if verified_record is None:
                raise CasefileBuildError(
                    f"ICPE record {record.code_aiot} does not reproduce from the raw snapshot"
                )
            payload = {
                key: verified_record[key]
                for key in (
                    "code_aiot",
                    "name",
                    "municipality",
                    "regime",
                    "seveso",
                    "industry",
                    "authorization_headings",
                    "registration_headings",
                    "declaration_headings",
                    "modified_at",
                    "last_inspection_at",
                    "status_interpretation",
                )
            }
            _add_catalog_record(
                records,
                source_kind="icpe",
                natural_key=record.code_aiot,
                factual_payload=payload,
                source_url=verified_record["source_url"],
                manifest_path=icpe_path,
                manifest_hash=icpe_hash,
                raw_snapshot_path=raw_path,
                raw_snapshot_hash=raw_hash,
                association=_association(
                    cluster.site_id,
                    cluster.campus_id,
                    match_score=verified_record["match_score"],
                    match_signals=verified_record["match_signals"],
                    distance_m=verified_record["distance_m"],
                ),
            )


def _add_sitadel_records(
    records: dict[tuple[str, str], dict[str, Any]],
    inventory: dict[str, Any],
    priorities: list[dict[str, Any]],
    carto: AdministrativeManifest,
    sitadel: SitadelManifest,
    sitadel_path: Path,
    sitadel_hash: str,
) -> None:
    raw_path, raw_hash, raw = _verify_snapshot(
        sitadel.raw_filtered_csv_path,
        sitadel.raw_filtered_csv_hash,
        sitadel_path,
        "SITADEL filtered CSV",
    )
    _, _, metadata_raw = _verify_snapshot(
        sitadel.raw_metadata_path,
        sitadel.raw_metadata_hash,
        sitadel_path,
        "SITADEL metadata",
    )
    try:
        metadata = sitadel_collector._parse_metadata(metadata_raw)
    except sitadel_collector.SitadelCollectionError as error:
        raise CasefileBuildError(f"Invalid SITADEL metadata snapshot: {error}") from error
    if (
        metadata["rid"] != sitadel.datafile_rid
        or metadata["title"] != sitadel.datafile_title
        or metadata["millesime"] != sitadel.millesime
        or int(metadata["rows"]) != sitadel.source_row_count
    ):
        raise CasefileBuildError("SITADEL metadata does not match the collection manifest")
    rows = _csv_rows(raw, set(sitadel_collector.SITADEL_COLUMNS), "SITADEL")
    if len(rows) != sitadel.filtered_row_count:
        raise CasefileBuildError("SITADEL row count does not match the raw snapshot")
    rows_by_key: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        key = ":".join(
            (
                row.get("COMM", "").strip(),
                row.get("TYPE_DAU", "").strip(),
                row.get("NUM_DAU", "").strip(),
            )
        )
        rows_by_key.setdefault(key, []).append(row)
    contexts = sitadel_collector._carto_contexts(
        inventory, carto.model_dump(mode="json"), len(priorities)
    )
    contexts_by_id = {context["site_id"]: context for context in contexts}
    for cluster in sitadel.clusters:
        context = contexts_by_id[cluster.site_id]
        for record in cluster.records:
            natural_key = f"{record.commune_code}:{record.permit_type}:{record.permit_number}"
            verified_record = None
            for row in rows_by_key.get(natural_key, []):
                score, signals = sitadel_collector._score_match(row, context)
                candidate = sitadel_collector._record(row, score, signals, sitadel.millesime)
                manifest_record = record.model_dump(mode="json")
                candidate_without_locator = {
                    key: value for key, value in candidate.items() if key != "source_record_locator"
                }
                manifest_without_locator = {
                    key: value
                    for key, value in manifest_record.items()
                    if key != "source_record_locator"
                }
                if candidate_without_locator == manifest_without_locator:
                    verified_record = candidate
                    break
            if verified_record is None:
                raise CasefileBuildError(
                    f"SITADEL record {natural_key} does not reproduce from the raw snapshot"
                )
            payload = {
                key: verified_record[key]
                for key in (
                    "commune_code",
                    "permit_type",
                    "permit_number",
                    "project_state_code",
                    "applicant_name",
                    "parcels",
                    "authorization_date",
                    "work_start_date",
                    "completion_date",
                    "project_nature",
                    "primary_destination",
                    "non_residential_surfaces_m2",
                )
            }
            _add_catalog_record(
                records,
                source_kind="sitadel",
                natural_key=natural_key,
                factual_payload=payload,
                source_url=verified_record["source_url"],
                manifest_path=sitadel_path,
                manifest_hash=sitadel_hash,
                raw_snapshot_path=raw_path,
                raw_snapshot_hash=raw_hash,
                association=_association(
                    cluster.site_id,
                    cluster.campus_id,
                    match_score=verified_record["match_score"],
                    match_signals=verified_record["match_signals"],
                ),
            )


def build_evidence_catalog(
    inventory: dict[str, Any],
    priorities: list[dict[str, Any]],
    inventory_path: Path,
    inventory_hash: str,
    carto: AdministrativeManifest,
    carto_path: Path,
    carto_hash: str,
    icpe: IcpeManifest,
    icpe_path: Path,
    icpe_hash: str,
    sitadel: SitadelManifest,
    sitadel_path: Path,
    sitadel_hash: str,
) -> list[dict[str, Any]]:
    """Build a deduplicated catalog while verifying every raw snapshot hash."""
    records: dict[tuple[str, str], dict[str, Any]] = {}
    _add_inventory_records(records, priorities, inventory_path, inventory_hash)
    _add_carto_records(records, carto, carto_path, carto_hash)
    _add_icpe_records(records, inventory, priorities, icpe, icpe_path, icpe_hash)
    _add_sitadel_records(
        records,
        inventory,
        priorities,
        carto,
        sitadel,
        sitadel_path,
        sitadel_hash,
    )
    catalog: list[dict[str, Any]] = []
    for record in sorted(
        records.values(), key=lambda item: (item["source_kind"], item["natural_key"])
    ):
        associations_by_site: dict[str, list[dict[str, Any]]] = {}
        for association in record["associations"]:
            associations_by_site.setdefault(association["site_id"], []).append(association)
        site_ids = set(associations_by_site)
        associations: list[dict[str, Any]] = []
        for site_id, site_associations in sorted(associations_by_site.items()):
            campus_ids = {item["campus_id"] for item in site_associations}
            if len(campus_ids) != 1:
                raise CasefileBuildError(
                    f"Evidence {record['natural_key']} has inconsistent campus scope for {site_id}"
                )
            scored = [
                item["match_score"] for item in site_associations if item["match_score"] is not None
            ]
            distances = [
                item["distance_m"] for item in site_associations if item["distance_m"] is not None
            ]
            associations.append(
                {
                    "site_id": site_id,
                    "campus_id": next(iter(campus_ids)),
                    "match_score": max(scored) if scored else None,
                    "match_signals": sorted(
                        {signal for item in site_associations for signal in item["match_signals"]}
                    ),
                    "distance_m": min(distances) if distances else None,
                    "candidate_ids": sorted(
                        {
                            candidate_id
                            for item in site_associations
                            for candidate_id in item["candidate_ids"]
                        }
                    ),
                    "scope_ambiguous": len(site_ids) > 1,
                }
            )
        catalog.append({**record, "associations": associations})
    return catalog


def shared_administrative_records(catalog: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Identify multi-site permit and AIOT associations without merging proposals."""
    shared: list[dict[str, Any]] = []
    for record in catalog:
        if record["source_kind"] not in {"icpe", "sitadel"}:
            continue
        site_ids = sorted({association["site_id"] for association in record["associations"]})
        if len(site_ids) < 2:
            continue
        campus_ids = sorted(
            {
                association["campus_id"]
                for association in record["associations"]
                if association["campus_id"]
            }
        )
        all_campuses_known = all(association["campus_id"] for association in record["associations"])
        same_known_campus = all_campuses_known and len(campus_ids) == 1
        cross_campus = all_campuses_known and len(campus_ids) > 1
        identity_site_ids = {
            association["site_id"]
            for association in record["associations"]
            if identity_signals(association["match_signals"])
        }
        cross_campus_identity = cross_campus and (
            record["source_kind"] == "sitadel" or len(identity_site_ids) > 1
        )
        overlap_type = (
            "same_campus_scope_overlap"
            if same_known_campus
            else "cross_campus_identity_conflict"
            if cross_campus_identity
            else "cross_campus_proximity_overlap"
            if cross_campus
            else "unknown_campus_scope_overlap"
        )
        review_note = (
            "Shared same-campus record requires building or phase scope review; "
            "no site merge was made."
            if same_known_campus
            else "Cross-campus identity association requires review; no site merge was made."
            if cross_campus_identity
            else "Cross-campus proximity overlap is not an identity match; review the nearby "
            "regulated installation before association."
            if cross_campus
            else "Campus scope is unknown for one or more associations; review before any "
            "site-level interpretation."
        )
        shared.append(
            {
                "source_kind": record["source_kind"],
                "record_key": record["natural_key"],
                "evidence_id": record["evidence_id"],
                "site_ids": site_ids,
                "campus_ids": campus_ids,
                "overlap_type": overlap_type,
                "automatic_merge": False,
                "requires_review": True,
                "review_note": review_note,
            }
        )
    return sorted(shared, key=lambda item: (item["source_kind"], item["record_key"]))
