"""Official public inventories and catalog monitoring for national coverage discovery."""

from __future__ import annotations

import hashlib
import json
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from france_compute_watch.discovery.collectors import (
    CollectionError,
    CollectionResult,
    _request_bytes,
    _request_json,
    _write_collection,
)
from france_compute_watch.safe_io import (
    UnsafeFileError,
    read_regular_file,
    write_new_regular_file,
)

ENREZO_SOURCE_NAME = "cerema-enrezo"
ENREZO_DATASET_URL = (
    "https://www.data.gouv.fr/datasets/"
    "enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid"
)
ENREZO_QUERY_BASE_URL = (
    "https://cartagene.cerema.fr/server/rest/services/Hosted/"
    "enrezo_gisement_datacenter/MapServer/0/query"
)
ENREZO_QUERY_PARAMETERS = {
    "where": "1=1",
    "outFields": "*",
    "returnGeometry": "true",
    "outSR": "4326",
    "f": "geojson",
    "resultRecordCount": "2000",
    "orderByFields": "id_datacenter",
}
ENREZO_QUERY_URL = f"{ENREZO_QUERY_BASE_URL}?{urlencode(ENREZO_QUERY_PARAMETERS)}"

DRIEAT_SOURCE_NAME = "drieat-idf-datacenters"
DRIEAT_DATASET_URL = (
    "https://www.data.gouv.fr/datasets/"
    "localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-"
    "construction-en-ile-de-france"
)
DRIEAT_WFS_BASE_URL = "https://ogc.geo-ide.developpement-durable.gouv.fr/wxs"
DRIEAT_MAP_PATH = (
    "/opt/data/stack/mapfiles/1.4/org_3954051/054b0271-080c-4906-8d87-fde30fd1d5e5.internet.map"
)
DRIEAT_WFS_PARAMETERS = {
    "map": DRIEAT_MAP_PATH,
    "SERVICE": "WFS",
    "VERSION": "1.1.0",
    "REQUEST": "GetFeature",
    "TYPENAME": "ms:L_DATA_CENTER_P_R11",
    "SRSNAME": "EPSG:4326",
}
DRIEAT_WFS_URL = f"{DRIEAT_WFS_BASE_URL}?{urlencode(DRIEAT_WFS_PARAMETERS)}"

DATAGOUV_CATALOG_SOURCE_NAME = "datagouv-datacenter-catalog"
DATAGOUV_DATASET_SEARCH_URL = "https://www.data.gouv.fr/api/1/datasets/"
DEFAULT_DATAGOUV_SEARCH_TERMS = (
    "datacenter",
    "data center",
    "centre de donnees",
    "centre de données",
)
DATAGOUV_PAGE_SIZE = 100
MAX_DATAGOUV_PAGES_PER_QUERY = 20
POSTAL_CODE_PATTERN = re.compile(r"\b(?:0[1-9]|[1-8]\d|9[0-5]|2[ABab])\d{3}\b")
GML_NAMESPACE = "http://www.opengis.net/gml"
MAPSERVER_NAMESPACE = "http://mapserver.gis.umn.edu/mapserver"


@dataclass(frozen=True)
class CatalogCollectionResult:
    """Immutable data.gouv catalog snapshot and normalized monitoring manifest."""

    source_name: str
    raw_path: Path
    manifest_path: Path
    datasets: int
    queries: int
    new_datasets: int
    changed_datasets: int
    missing_datasets: int


def _nonempty(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _postal_code(value: str | None) -> str | None:
    match = POSTAL_CODE_PATTERN.search(value or "")
    return match.group(0).upper() if match else None


def normalize_enrezo(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """Normalize Cerema's consolidated national layer as review-only inventory leads."""
    if payload.get("type") != "FeatureCollection" or not isinstance(payload.get("features"), list):
        raise ValueError("EnRezo response is not a GeoJSON FeatureCollection")
    transfer_properties = payload.get("properties") or {}
    if not isinstance(transfer_properties, dict):
        raise ValueError("EnRezo response properties must be an object")
    if payload.get("exceededTransferLimit") or transfer_properties.get("exceededTransferLimit"):
        raise ValueError("EnRezo response is truncated by the ArcGIS transfer limit")

    candidates: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for feature in payload["features"]:
        if not isinstance(feature, dict):
            raise ValueError("EnRezo feature must be an object")
        properties = feature.get("properties")
        geometry = feature.get("geometry")
        if not isinstance(properties, dict) or not isinstance(geometry, dict):
            raise ValueError("EnRezo feature is missing properties or geometry")
        external_id = _nonempty(properties.get("id_datacenter"))
        coordinates = geometry.get("coordinates")
        if not external_id or geometry.get("type") != "Point" or not isinstance(coordinates, list):
            raise ValueError("EnRezo feature requires a stable ID and Point geometry")
        if external_id in seen_ids:
            raise ValueError(f"EnRezo response contains duplicate ID {external_id}")
        seen_ids.add(external_id)
        if len(coordinates) < 2:
            raise ValueError(f"EnRezo feature {external_id} has incomplete coordinates")
        longitude, latitude = float(coordinates[0]), float(coordinates[1])
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError(f"EnRezo feature {external_id} has invalid coordinates")
        confidence = properties.get("confiance")
        raw_payload = {
            **properties,
            "geometry": geometry,
            "evidence_boundary": (
                "This consolidated inventory record is a discovery lead. Its upstream source and "
                "geolocation confidence must be reviewed; it does not establish current operation."
            ),
        }
        candidates.append(
            {
                "raw_name": _nonempty(properties.get("nom_datacenter"))
                or f"EnRezo data center {external_id}",
                "raw_operator": _nonempty(properties.get("nom_operateur")),
                "raw_address": None,
                "raw_city": _nonempty(properties.get("commune")),
                "postal_code": None,
                "latitude": latitude,
                "longitude": longitude,
                "source_name": ENREZO_SOURCE_NAME,
                "source_external_id": external_id,
                "source_url": ENREZO_DATASET_URL,
                "source_record_status": f"inventory_lead_confidence_{confidence}"
                if confidence is not None
                else "inventory_lead_confidence_unknown",
                "source_updated_at": None,
                "raw_payload": raw_payload,
            }
        )
    return candidates, 0


def _xml_text(feature: ET.Element, field: str) -> str | None:
    element = feature.find(f"{{{MAPSERVER_NAMESPACE}}}{field}")
    return _nonempty(element.text if element is not None else None)


def normalize_drieat(raw: bytes) -> tuple[list[dict[str, Any]], int]:
    """Normalize the DRIEAT WFS GML layer while preserving lifecycle and ICPE fields."""
    upper_raw = raw.upper()
    if b"<!DOCTYPE" in upper_raw or b"<!ENTITY" in upper_raw:
        raise ValueError("DRIEAT response contains forbidden XML declarations")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as error:
        raise ValueError(f"DRIEAT response is invalid XML: {error}") from error

    candidates: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for member in root.findall(f".//{{{GML_NAMESPACE}}}featureMember"):
        feature = next(iter(member), None)
        if feature is None:
            continue
        external_id = _xml_text(feature, "id_dc")
        position = feature.find(f".//{{{GML_NAMESPACE}}}pos")
        if not external_id or position is None or not position.text:
            raise ValueError("DRIEAT feature requires id_dc and GML Point coordinates")
        if external_id in seen_ids:
            raise ValueError(f"DRIEAT response contains duplicate ID {external_id}")
        seen_ids.add(external_id)
        parts = position.text.split()
        if len(parts) != 2:
            raise ValueError(f"DRIEAT feature {external_id} has invalid GML coordinates")
        latitude, longitude = map(float, parts)
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise ValueError(f"DRIEAT feature {external_id} has invalid coordinates")
        fields = {
            key: _xml_text(feature, key)
            for key in (
                "adresse",
                "an_mes_min",
                "bornes_mw",
                "cod_dep",
                "etat_av",
                "icpe",
                "nom",
                "nom_com",
                "nom_site",
                "operateur",
                "cat_mw_dri",
            )
        }
        address = fields["adresse"]
        raw_payload = {
            "id_dc": external_id,
            **fields,
            "geometry": {"type": "Point", "latitude": latitude, "longitude": longitude},
            "evidence_boundary": (
                "This regional government inventory record preserves its stated lifecycle. It is "
                "a review lead and does not create a canonical status claim or automatic merge."
            ),
        }
        candidates.append(
            {
                "raw_name": fields["nom"]
                or fields["nom_site"]
                or f"DRIEAT data center {external_id}",
                "raw_operator": fields["operateur"],
                "raw_address": address,
                "raw_city": fields["nom_com"],
                "postal_code": _postal_code(address),
                "latitude": latitude,
                "longitude": longitude,
                "source_name": DRIEAT_SOURCE_NAME,
                "source_external_id": external_id,
                "source_url": DRIEAT_DATASET_URL,
                "source_record_status": fields["etat_av"],
                "source_updated_at": None,
                "raw_payload": raw_payload,
            }
        )
    if not candidates:
        raise ValueError("DRIEAT response contains no data-center features")
    return candidates, 0


def collect_enrezo(
    output_root: Path = Path("data/discovery"), *, now: datetime | None = None
) -> CollectionResult:
    """Archive and normalize the current national Cerema EnRezo layer."""
    response = _request_json(ENREZO_QUERY_URL)
    try:
        payload = json.loads(response.content)
        candidates, excluded = normalize_enrezo(payload)
    except (json.JSONDecodeError, TypeError, ValueError) as error:
        raise CollectionError(f"Invalid EnRezo response: {error}") from error
    return _write_collection(
        source_name=ENREZO_SOURCE_NAME,
        raw_bytes=response.content,
        candidates=candidates,
        excluded_inactive=excluded,
        output_root=output_root,
        retrieved_at=now or datetime.now(UTC),
        retrieval_metadata={
            "requests": [{"requested_url": ENREZO_QUERY_URL, "final_url": response.final_url}]
        },
    )


def collect_drieat(
    output_root: Path = Path("data/discovery"), *, now: datetime | None = None
) -> CollectionResult:
    """Archive and normalize the DRIEAT Île-de-France WFS layer."""
    response = _request_bytes(DRIEAT_WFS_URL, accept="application/gml+xml, text/xml")
    try:
        candidates, excluded = normalize_drieat(response.content)
    except (TypeError, ValueError) as error:
        raise CollectionError(f"Invalid DRIEAT response: {error}") from error
    return _write_collection(
        source_name=DRIEAT_SOURCE_NAME,
        raw_bytes=response.content,
        candidates=candidates,
        excluded_inactive=excluded,
        output_root=output_root,
        retrieved_at=now or datetime.now(UTC),
        retrieval_metadata={
            "requests": [{"requested_url": DRIEAT_WFS_URL, "final_url": response.final_url}]
        },
        raw_suffix=".gml",
    )


def normalize_datagouv_catalog(
    query_pages: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    """Deduplicate catalog search results while retaining every matching query."""
    datasets: dict[str, dict[str, Any]] = {}
    matches: dict[str, set[str]] = {}
    for query, pages in query_pages.items():
        for page in pages:
            if not isinstance(page, dict) or not isinstance(page.get("data"), list):
                raise ValueError("data.gouv catalog page must contain a data list")
            for dataset in page.get("data", []):
                if not isinstance(dataset, dict):
                    raise ValueError("data.gouv catalog dataset must be an object")
                dataset_id = _nonempty(dataset.get("id"))
                if not dataset_id:
                    raise ValueError("data.gouv catalog result is missing a dataset ID")
                datasets[dataset_id] = dataset
                matches.setdefault(dataset_id, set()).add(query)

    normalized: list[dict[str, Any]] = []
    for dataset_id in sorted(datasets):
        dataset = datasets[dataset_id]
        organization = dataset.get("organization") or {}
        if not isinstance(organization, dict):
            raise ValueError(f"data.gouv dataset {dataset_id} has invalid organization metadata")
        source_resources = dataset.get("resources") or []
        if not isinstance(source_resources, list) or any(
            not isinstance(resource, dict) for resource in source_resources
        ):
            raise ValueError(f"data.gouv dataset {dataset_id} has invalid resources metadata")
        resources = [
            {
                "resource_id": resource.get("id"),
                "title": resource.get("title"),
                "format": resource.get("format"),
                "url": resource.get("url"),
                "last_modified": resource.get("last_modified"),
                "checksum": resource.get("checksum"),
            }
            for resource in source_resources
        ]
        normalized.append(
            {
                "dataset_id": dataset_id,
                "title": dataset.get("title"),
                "page": dataset.get("page"),
                "last_update": dataset.get("last_update"),
                "frequency": dataset.get("frequency"),
                "license": dataset.get("license"),
                "organization": {
                    "id": organization.get("id"),
                    "name": organization.get("name"),
                },
                "matched_queries": sorted(matches[dataset_id]),
                "resources": resources,
            }
        )
    return normalized


def _collect_datagouv_query(term: str) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    pages: list[dict[str, Any]] = []
    retrievals: list[dict[str, str]] = []
    page_number = 1
    while True:
        parameters = {
            "q": term,
            "page": page_number,
            "page_size": DATAGOUV_PAGE_SIZE,
        }
        requested_url = f"{DATAGOUV_DATASET_SEARCH_URL}?{urlencode(parameters)}"
        response = _request_json(requested_url)
        try:
            payload = json.loads(response.content)
        except json.JSONDecodeError as error:
            raise CollectionError(
                f"Invalid data.gouv catalog response for {term!r}: {error}"
            ) from error
        if not isinstance(payload.get("data"), list):
            raise CollectionError(f"Invalid data.gouv catalog page for {term!r}")
        pages.append(payload)
        retrievals.append({"requested_url": requested_url, "final_url": response.final_url})
        try:
            total = int(payload.get("total", len(payload["data"])))
        except (TypeError, ValueError) as error:
            raise CollectionError(f"Invalid data.gouv result count for {term!r}") from error
        if total < 0:
            raise CollectionError(f"Invalid data.gouv result count for {term!r}")
        total_pages = max(1, math.ceil(total / DATAGOUV_PAGE_SIZE))
        if total_pages > MAX_DATAGOUV_PAGES_PER_QUERY:
            raise CollectionError(
                f"data.gouv query {term!r} exceeds the {MAX_DATAGOUV_PAGES_PER_QUERY} page limit"
            )
        if page_number >= total_pages:
            return pages, retrievals
        page_number += 1


def collect_datagouv_catalog(
    output_root: Path = Path("data/discovery"),
    *,
    search_terms: tuple[str, ...] = DEFAULT_DATAGOUV_SEARCH_TERMS,
    previous_manifest_path: Path | None = None,
    now: datetime | None = None,
) -> CatalogCollectionResult:
    """Archive relevant data.gouv catalog metadata without creating site candidates."""
    if not search_terms or any(not term.strip() for term in search_terms):
        raise CollectionError("data.gouv catalog monitoring requires non-empty search terms")
    retrieved_at = now or datetime.now(UTC)
    query_pages: dict[str, list[dict[str, Any]]] = {}
    retrievals: list[dict[str, str]] = []
    for term in search_terms:
        pages, term_retrievals = _collect_datagouv_query(term)
        query_pages[term] = pages
        retrievals.extend(term_retrievals)
    try:
        datasets = normalize_datagouv_catalog(query_pages)
    except (AttributeError, TypeError, ValueError) as error:
        raise CollectionError(f"Invalid data.gouv catalog metadata: {error}") from error
    current_by_id = {dataset["dataset_id"]: dataset for dataset in datasets}
    previous_by_id: dict[str, dict[str, Any]] = {}
    previous_manifest: dict[str, Any] | None = None
    if previous_manifest_path is not None:
        try:
            previous_bytes = read_regular_file(
                previous_manifest_path,
                max_bytes=100 * 1024 * 1024,
                label="previous data.gouv catalog manifest",
            )
            previous_payload = json.loads(previous_bytes)
        except (UnsafeFileError, json.JSONDecodeError) as error:
            raise CollectionError(
                f"Could not read previous data.gouv manifest {previous_manifest_path}: {error}"
            ) from error
        if previous_payload.get("source_name") != DATAGOUV_CATALOG_SOURCE_NAME or not isinstance(
            previous_payload.get("datasets"), list
        ):
            raise CollectionError("Previous data.gouv manifest is incompatible")
        try:
            previous_by_id = {
                dataset["dataset_id"]: dataset
                for dataset in previous_payload["datasets"]
                if isinstance(dataset, dict)
            }
        except KeyError as error:
            raise CollectionError("Previous data.gouv manifest is missing dataset IDs") from error
        if len(previous_by_id) != len(previous_payload["datasets"]):
            raise CollectionError("Previous data.gouv manifest contains invalid dataset records")
        previous_manifest = {
            "path": str(previous_manifest_path),
            "sha256": hashlib.sha256(previous_bytes).hexdigest(),
        }

    current_ids = set(current_by_id)
    previous_ids = set(previous_by_id)
    new_ids = sorted(current_ids - previous_ids)
    missing_ids = sorted(previous_ids - current_ids)
    changed_ids = sorted(
        dataset_id
        for dataset_id in current_ids.intersection(previous_ids)
        if current_by_id[dataset_id] != previous_by_id[dataset_id]
    )
    raw_bytes = (
        json.dumps({"queries": query_pages}, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    ).encode()
    raw_hash = hashlib.sha256(raw_bytes).hexdigest()
    stamp = retrieved_at.strftime("%Y%m%dT%H%M%SZ")
    stem = f"{DATAGOUV_CATALOG_SOURCE_NAME}-{stamp}-{raw_hash[:12]}"
    raw_path = output_root / "raw" / f"{stem}.json"
    manifest_path = output_root / "state" / f"{stem}.json"
    manifest = {
        "schema_version": 1,
        "source_name": DATAGOUV_CATALOG_SOURCE_NAME,
        "retrieved_at": retrieved_at.isoformat(),
        "raw_snapshot_path": str(raw_path),
        "raw_content_hash": raw_hash,
        "search_terms": list(search_terms),
        "retrieval_metadata": {"requests": retrievals},
        "dataset_count": len(datasets),
        "automatic_candidate_import": False,
        "previous_manifest": previous_manifest,
        "changes": {
            "new_dataset_ids": new_ids,
            "changed_dataset_ids": changed_ids,
            "missing_dataset_ids": missing_ids,
            "missing_records_are_not_deleted": True,
        },
        "datasets": datasets,
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode()
    try:
        write_new_regular_file(raw_path, raw_bytes, label="raw data.gouv catalog snapshot")
        write_new_regular_file(manifest_path, manifest_bytes, label="data.gouv catalog manifest")
    except UnsafeFileError as error:
        raise CollectionError(str(error)) from error
    return CatalogCollectionResult(
        source_name=DATAGOUV_CATALOG_SOURCE_NAME,
        raw_path=raw_path,
        manifest_path=manifest_path,
        datasets=len(datasets),
        queries=len(search_terms),
        new_datasets=len(new_ids),
        changed_datasets=len(changed_ids),
        missing_datasets=len(missing_ids),
    )
