"""SITADEL Dido filtering and matching for priority site proposals."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from pydantic import ValidationError

from france_compute_watch.administrative.schemas import (
    AdministrativeManifest,
    SitadelManifest,
)
from france_compute_watch.normalization import normalize_operator_family, normalize_text
from france_compute_watch.safe_http import SafeHttpError, request_bytes
from france_compute_watch.safe_io import UnsafeFileError, write_new_regular_file

DIDO_API_BASE_URL = "https://data.statistiques.developpement-durable.gouv.fr/dido/api/v1"
SITADEL_DATASET_ID = "6513f0189d7d312c80ec5b5b"
SITADEL_NON_RESIDENTIAL_RID = "f8f0700f-806c-40a7-83b1-f21cf507e7c4"
SITADEL_DATAFILE_URL = f"{DIDO_API_BASE_URL}/datafiles/{SITADEL_NON_RESIDENTIAL_RID}"
SITADEL_API_DOCUMENTATION_URL = f"{DIDO_API_BASE_URL}/apidoc.html"
SITADEL_DOCUMENTATION_URLS = (
    "https://www.statistiques.developpement-durable.gouv.fr/"
    "donnees-des-permis-de-construire-et-autres-autorisations-durbanisme",
    "https://www.statistiques.developpement-durable.gouv.fr/"
    "la-base-de-donnees-sitadel-methodologie",
)
SITADEL_COLUMNS = (
    "COMM",
    "TYPE_DAU",
    "NUM_DAU",
    "ETAT_DAU",
    "DATE_REELLE_AUTORISATION",
    "DATE_REELLE_DOC",
    "DATE_REELLE_DAACT",
    "AN_DEPOT",
    "DENOM_DEM",
    "SIREN_DEM",
    "SIRET_DEM",
    "ADR_NUM_TER",
    "ADR_LIBVOIE_TER",
    "ADR_LIEUDIT_TER",
    "ADR_LOCALITE_TER",
    "ADR_CODPOST_TER",
    "SEC_CADASTRE1",
    "NUM_CADASTRE1",
    "SEC_CADASTRE2",
    "NUM_CADASTRE2",
    "SEC_CADASTRE3",
    "NUM_CADASTRE3",
    "NATURE_PROJET_DECLAREE",
    "NATURE_PROJET_COMPLETEE",
    "DESTINATION_PRINCIPALE",
    "SURF_COM_CREEE",
    "SURF_PUB_CREEE",
    "SURF_BUR_CREEE",
    "SURF_IND_CREEE",
    "SURF_ENT_CREEE",
)
SURFACE_COLUMNS = {
    "commercial": "SURF_COM_CREEE",
    "public_service": "SURF_PUB_CREEE",
    "office": "SURF_BUR_CREEE",
    "industrial": "SURF_IND_CREEE",
    "warehouse": "SURF_ENT_CREEE",
}
MAX_RESPONSE_BYTES = 128 * 1024 * 1024


class SitadelCollectionError(ValueError):
    """Raised when SITADEL metadata, data, or upstream context is invalid."""


@dataclass(frozen=True)
class SitadelCollectionResult:
    """Paths and counts produced by one filtered SITADEL match run."""

    manifest_path: Path
    raw_csv_path: Path
    filtered_rows: int
    matched_clusters: int
    matches: int
    millesime: str


def _request_bytes(url: str, *, timeout: int = 180) -> bytes:
    try:
        return request_bytes(
            url,
            allowed_hosts={"data.statistiques.developpement-durable.gouv.fr"},
            accept="application/json, text/csv",
            user_agent="FranceComputeWatch/0.1 administrative-research",
            timeout=timeout,
            max_bytes=MAX_RESPONSE_BYTES,
        )
    except SafeHttpError as error:
        raise SitadelCollectionError(f"SITADEL Dido request failed: {error}") from error


def _read_json(path: Path, label: str) -> tuple[dict[str, Any], bytes]:
    try:
        raw = path.read_bytes()
        value = json.loads(raw)
    except OSError as error:
        raise SitadelCollectionError(f"Could not read {label} {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise SitadelCollectionError(f"Invalid {label} JSON {path}: {error}") from error
    if not isinstance(value, dict):
        raise SitadelCollectionError(f"{label.capitalize()} must be a JSON object")
    return value, raw


def _load_inventory(path: Path) -> tuple[dict[str, Any], bytes]:
    inventory, raw = _read_json(path, "cluster inventory")
    if not isinstance(inventory.get("priority_sites"), list):
        raise SitadelCollectionError("Cluster inventory must contain priority_sites")
    return inventory, raw


def _load_carto_manifest(
    path: Path, inventory_hash: str
) -> tuple[AdministrativeManifest, dict[str, Any], bytes]:
    value, raw = _read_json(path, "API Carto manifest")
    try:
        manifest = AdministrativeManifest.model_validate(value)
    except ValidationError as error:
        raise SitadelCollectionError(f"Invalid API Carto manifest: {error}") from error
    if manifest.cluster_inventory_hash != inventory_hash:
        raise SitadelCollectionError(
            "API Carto and cluster inventory hashes differ; refusing to mix snapshots"
        )
    return manifest, value, raw


def _parse_metadata(raw: bytes) -> dict[str, Any]:
    try:
        metadata = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise SitadelCollectionError(f"SITADEL metadata is not valid JSON: {error}") from error
    if not isinstance(metadata, dict):
        raise SitadelCollectionError("SITADEL metadata must be a JSON object")
    required = {"rid", "title", "millesime", "rows", "columns"}
    if not required.issubset(metadata):
        raise SitadelCollectionError("SITADEL metadata is missing required fields")
    if metadata["rid"] != SITADEL_NON_RESIDENTIAL_RID:
        raise SitadelCollectionError("SITADEL metadata returned an unexpected datafile RID")
    column_names = {
        column.get("name") for column in metadata["columns"] if isinstance(column, dict)
    }
    missing_columns = sorted(set(SITADEL_COLUMNS).difference(column_names))
    if missing_columns:
        raise SitadelCollectionError(
            "SITADEL datafile schema is missing columns: " + ", ".join(missing_columns)
        )
    return metadata


def _carto_contexts(
    inventory: dict[str, Any], carto: dict[str, Any], limit: int
) -> list[dict[str, Any]]:
    carto_by_site = {cluster["site_id"]: cluster for cluster in carto["clusters"]}
    contexts: list[dict[str, Any]] = []
    for priority in inventory["priority_sites"][:limit]:
        cluster = carto_by_site.get(priority["site_id"])
        commune_codes: set[str] = set()
        parcels: set[str] = set()
        if cluster:
            for query in cluster["queries"]:
                if query["layer"] != "cadastre_parcelle":
                    continue
                for feature in query["features"]:
                    properties = feature["properties"]
                    code = str(properties.get("code_insee") or "").strip()
                    section = str(properties.get("section") or "").strip().upper()
                    number = _parcel_number(properties.get("numero"))
                    if code:
                        commune_codes.add(code)
                    if section and number:
                        parcels.add(f"{section}-{number}")
        evidence = priority.get("evidence", [])
        operators = {
            normalized
            for item in evidence
            if (normalized := normalize_operator_family(item.get("operator")))
        }
        names = {
            normalized
            for item in evidence
            for value in (item.get("name"), item.get("operator"))
            if (normalized := normalize_text(value))
        }
        addresses = {
            normalized for item in evidence if (normalized := normalize_text(item.get("address")))
        }
        postal_codes = {
            str(item["postal_code"]).strip() for item in evidence if item.get("postal_code")
        }
        contexts.append(
            {
                "site_id": priority["site_id"],
                "campus_id": priority.get("campus_id"),
                "priority_score": priority["priority_score"],
                "commune_codes": commune_codes,
                "parcels": parcels,
                "operators": operators,
                "names": names,
                "addresses": addresses,
                "postal_codes": postal_codes,
            }
        )
    return contexts


def _parcel_number(value: Any) -> str:
    text = str(value or "").strip().upper()
    if not text:
        return ""
    stripped = text.lstrip("0")
    return stripped or "0"


def _row_parcels(row: dict[str, str]) -> set[str]:
    parcels: set[str] = set()
    for index in range(1, 4):
        section = str(row.get(f"SEC_CADASTRE{index}") or "").strip().upper()
        number = _parcel_number(row.get(f"NUM_CADASTRE{index}"))
        if section and number:
            parcels.add(f"{section}-{number}")
    return parcels


def _terrain_address(row: dict[str, str]) -> str:
    return " ".join(
        str(row.get(column) or "").strip()
        for column in (
            "ADR_NUM_TER",
            "ADR_LIBVOIE_TER",
            "ADR_LIEUDIT_TER",
            "ADR_LOCALITE_TER",
            "ADR_CODPOST_TER",
        )
        if str(row.get(column) or "").strip()
    )


def _same_operator_family(left: str, right: str) -> bool:
    if not left or not right:
        return False
    return left == right or left.startswith(f"{right} ") or right.startswith(f"{left} ")


def _score_match(row: dict[str, str], context: dict[str, Any]) -> tuple[int, list[str]]:
    score = 0
    signals: list[str] = []
    shared_parcels = sorted(_row_parcels(row).intersection(context["parcels"]))
    if shared_parcels:
        score += 60
        signals.append("exact cadastral parcel " + ", ".join(shared_parcels))

    applicant = normalize_text(row.get("DENOM_DEM"))
    applicant_family = normalize_operator_family(row.get("DENOM_DEM"))
    operator_match = any(
        _same_operator_family(applicant_family, operator) for operator in context["operators"]
    )
    similarity = max(
        (SequenceMatcher(None, applicant, name).ratio() for name in context["names"]),
        default=0.0,
    )
    if operator_match or similarity >= 0.75:
        score += 35
        signals.append(
            "applicant operator family matches"
            if operator_match
            else f"applicant/name similarity {similarity:.0%}"
        )

    terrain_address = normalize_text(_terrain_address(row))
    if terrain_address and any(
        address == terrain_address or address in terrain_address or terrain_address in address
        for address in context["addresses"]
    ):
        score += 25
        signals.append("terrain address matches")

    postal_code = str(row.get("ADR_CODPOST_TER") or "").strip()
    if postal_code and postal_code in context["postal_codes"]:
        score += 5
        signals.append("postal code matches")
    return min(score, 100), signals


def _record(row: dict[str, str], score: int, signals: list[str], millesime: str) -> dict[str, Any]:
    permit_number = str(row.get("NUM_DAU") or "").strip()
    permit_type = str(row.get("TYPE_DAU") or "").strip()
    project_nature = row.get("NATURE_PROJET_COMPLETEE") or row.get("NATURE_PROJET_DECLAREE")
    return {
        "permit_type": permit_type,
        "permit_number": permit_number,
        "project_state_code": row.get("ETAT_DAU") or None,
        "match_score": score,
        "match_signals": signals,
        "commune_code": row.get("COMM") or "",
        "applicant_name": row.get("DENOM_DEM") or None,
        "applicant_siren": row.get("SIREN_DEM") or None,
        "applicant_siret": row.get("SIRET_DEM") or None,
        "terrain_address": _terrain_address(row) or None,
        "parcels": sorted(_row_parcels(row)),
        "authorization_date": row.get("DATE_REELLE_AUTORISATION") or None,
        "work_start_date": row.get("DATE_REELLE_DOC") or None,
        "completion_date": row.get("DATE_REELLE_DAACT") or None,
        "deposit_year": row.get("AN_DEPOT") or None,
        "project_nature": project_nature or None,
        "primary_destination": row.get("DESTINATION_PRINCIPALE") or None,
        "non_residential_surfaces_m2": {
            label: row[column] for label, column in SURFACE_COLUMNS.items() if row.get(column)
        },
        "source_url": SITADEL_DATAFILE_URL,
        "source_record_locator": (
            f"{millesime}:{row.get('COMM') or ''}:{permit_type}:{permit_number}"
        ),
        "status_interpretation": (
            "Authorization, DOC, and DAACT dates describe the named planning authorization. "
            "They require identity and scope review and do not prove commercial operation."
        ),
    }


def _filtered_download_url(millesime: str, commune_codes: list[str]) -> str:
    parameters = {
        "millesime": millesime,
        "COMM": "in:" + ",".join(commune_codes),
        "columns": ",".join(SITADEL_COLUMNS),
        "withColumnName": "true",
    }
    return f"{SITADEL_DATAFILE_URL}/csv?{urlencode(parameters)}"


def collect_sitadel(
    inventory_path: Path,
    carto_manifest_path: Path,
    output_root: Path,
    *,
    limit: int = 50,
    match_threshold: int = 45,
    fetch: Callable[[str], bytes] = _request_bytes,
    now: datetime | None = None,
) -> SitadelCollectionResult:
    """Archive a commune-filtered SITADEL snapshot and retain explainable matches."""
    if limit < 1:
        raise SitadelCollectionError("Cluster limit must be at least 1")
    if not 0 <= match_threshold <= 100:
        raise SitadelCollectionError("Match threshold must be between 0 and 100")
    inventory, inventory_raw = _load_inventory(inventory_path)
    inventory_hash = hashlib.sha256(inventory_raw).hexdigest()
    _, carto_data, carto_raw = _load_carto_manifest(carto_manifest_path, inventory_hash)
    contexts = _carto_contexts(inventory, carto_data, limit)
    commune_codes = sorted({code for context in contexts for code in context["commune_codes"]})
    if not commune_codes:
        raise SitadelCollectionError("No cadastral commune codes found in the API Carto manifest")

    retrieved_at = now or datetime.now(UTC)
    stamp = retrieved_at.strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{stamp}-sitadel"
    raw_root = output_root / "raw" / "sitadel" / stamp
    metadata_path = raw_root / "datafile-metadata.json"
    csv_path = raw_root / "authorizations-filtered.csv"
    manifest_path = output_root / "inbox" / f"sitadel-{stamp}.json"
    metadata_raw = fetch(SITADEL_DATAFILE_URL)
    try:
        write_new_regular_file(metadata_path, metadata_raw, label="raw SITADEL metadata snapshot")
    except UnsafeFileError as error:
        raise SitadelCollectionError(str(error)) from error
    metadata = _parse_metadata(metadata_raw)
    millesime = str(metadata["millesime"])
    download_url = _filtered_download_url(millesime, commune_codes)
    csv_raw = fetch(download_url)
    try:
        write_new_regular_file(csv_path, csv_raw, label="raw SITADEL filtered CSV snapshot")
    except UnsafeFileError as error:
        raise SitadelCollectionError(str(error)) from error

    try:
        decoded = csv_raw.decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise SitadelCollectionError(f"SITADEL CSV is not valid UTF-8: {error}") from error
    reader = csv.DictReader(io.StringIO(decoded), delimiter=";")
    if not reader.fieldnames or not set(SITADEL_COLUMNS).issubset(reader.fieldnames):
        raise SitadelCollectionError("SITADEL CSV is missing required selected columns")

    contexts_by_commune: dict[str, list[dict[str, Any]]] = {}
    for context in contexts:
        for code in context["commune_codes"]:
            contexts_by_commune.setdefault(code, []).append(context)
    matches_by_site: dict[str, list[dict[str, Any]]] = {
        context["site_id"]: [] for context in contexts
    }
    filtered_row_count = 0
    for row in reader:
        filtered_row_count += 1
        for context in contexts_by_commune.get(str(row.get("COMM") or "").strip(), []):
            score, signals = _score_match(row, context)
            if score >= match_threshold:
                matches_by_site[context["site_id"]].append(_record(row, score, signals, millesime))

    cluster_records: list[dict[str, Any]] = []
    for context in contexts:
        records = sorted(
            matches_by_site[context["site_id"]],
            key=lambda item: (
                -item["match_score"],
                item["authorization_date"] or "",
                item["permit_number"],
            ),
        )
        cluster_records.append(
            {
                "site_id": context["site_id"],
                "campus_id": context["campus_id"],
                "priority_score": context["priority_score"],
                "commune_codes": sorted(context["commune_codes"]),
                "cadastral_parcels": sorted(context["parcels"]),
                "skipped_reason": (
                    None if context["commune_codes"] else "no cadastral commune code"
                ),
                "records": records,
            }
        )
    match_count = sum(len(cluster["records"]) for cluster in cluster_records)
    manifest_data = {
        "schema_version": 1,
        "run_id": run_id,
        "source_name": "sitadel-dido",
        "source_documentation_urls": list(SITADEL_DOCUMENTATION_URLS),
        "api_documentation_url": SITADEL_API_DOCUMENTATION_URL,
        "dataset_id": SITADEL_DATASET_ID,
        "datafile_rid": SITADEL_NON_RESIDENTIAL_RID,
        "datafile_title": metadata["title"],
        "millesime": millesime,
        "retrieved_at": retrieved_at.isoformat(),
        "metadata_url": SITADEL_DATAFILE_URL,
        "filtered_download_url": download_url,
        "cluster_inventory_path": str(inventory_path),
        "cluster_inventory_hash": inventory_hash,
        "carto_manifest_path": str(carto_manifest_path),
        "carto_manifest_hash": hashlib.sha256(carto_raw).hexdigest(),
        "raw_metadata_path": str(metadata_path),
        "raw_metadata_hash": hashlib.sha256(metadata_raw).hexdigest(),
        "raw_filtered_csv_path": str(csv_path),
        "raw_filtered_csv_hash": hashlib.sha256(csv_raw).hexdigest(),
        "source_row_count": int(metadata["rows"]),
        "filtered_commune_codes": commune_codes,
        "filtered_row_count": filtered_row_count,
        "cluster_count": len(cluster_records),
        "matched_cluster_count": sum(bool(cluster["records"]) for cluster in cluster_records),
        "match_count": match_count,
        "match_threshold": match_threshold,
        "status_claims_created": 0,
        "clusters": cluster_records,
    }
    try:
        manifest = SitadelManifest.model_validate(manifest_data)
    except ValidationError as error:
        raise SitadelCollectionError(f"Invalid SITADEL manifest: {error}") from error
    manifest_bytes = (
        json.dumps(manifest.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n"
    ).encode()
    try:
        write_new_regular_file(manifest_path, manifest_bytes, label="SITADEL manifest")
    except UnsafeFileError as error:
        raise SitadelCollectionError(str(error)) from error
    return SitadelCollectionResult(
        manifest_path=manifest_path,
        raw_csv_path=csv_path,
        filtered_rows=filtered_row_count,
        matched_clusters=manifest.matched_cluster_count,
        matches=match_count,
        millesime=millesime,
    )
