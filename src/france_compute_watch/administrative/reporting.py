"""Human-review reporting for quarantined administrative enrichment."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from france_compute_watch.administrative.schemas import (
    AdministrativeManifest,
    IcpeManifest,
    SitadelManifest,
)


class AdministrativeReportError(ValueError):
    """Raised when an administrative manifest cannot be reported safely."""


def _read_json(path: Path) -> tuple[dict[str, Any], bytes]:
    try:
        raw = path.read_bytes()
        value = json.loads(raw)
    except OSError as error:
        raise AdministrativeReportError(f"Could not read {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise AdministrativeReportError(f"Invalid JSON in {path}: {error}") from error
    if not isinstance(value, dict):
        raise AdministrativeReportError(f"Expected a JSON object in {path}")
    return value, raw


def _feature_labels(cluster: dict[str, Any], layer: str, keys: tuple[str, ...]) -> list[str]:
    values: set[str] = set()
    for query in cluster["queries"]:
        if query["layer"] != layer:
            continue
        for feature in query["features"]:
            properties = feature["properties"]
            label = next((properties.get(key) for key in keys if properties.get(key)), None)
            if label is None:
                label = feature.get("feature_id")
            if label is not None:
                values.add(str(label))
    return sorted(values)


def _cluster_names(priority: dict[str, Any]) -> list[str]:
    names: list[str] = []
    for evidence in priority.get("evidence", []):
        name = evidence.get("name")
        if name and name not in names:
            names.append(name)
    return names


def write_administrative_report(manifest_path: Path, output_path: Path) -> None:
    """Write a compact Markdown review report and verify the input inventory hash."""
    manifest_data, _ = _read_json(manifest_path)
    try:
        manifest = AdministrativeManifest.model_validate(manifest_data)
    except ValidationError as error:
        raise AdministrativeReportError(f"Invalid administrative manifest: {error}") from error

    inventory_path = Path(manifest.cluster_inventory_path)
    inventory, inventory_raw = _read_json(inventory_path)
    actual_hash = hashlib.sha256(inventory_raw).hexdigest()
    if actual_hash != manifest.cluster_inventory_hash:
        raise AdministrativeReportError(
            "Cluster inventory content changed after collection; refusing to mix snapshots"
        )
    priorities = {item["site_id"]: item for item in inventory.get("priority_sites", [])}

    layer_queries: dict[str, int] = {}
    layer_features: dict[str, int] = {}
    layer_clusters: dict[str, set[str]] = {}
    unique_parcels: set[str] = set()
    unique_zones: set[str] = set()
    for cluster in manifest_data["clusters"]:
        for query in cluster["queries"]:
            layer = query["layer"]
            layer_queries[layer] = layer_queries.get(layer, 0) + 1
            layer_features[layer] = layer_features.get(layer, 0) + query["feature_count"]
            if query["feature_count"]:
                layer_clusters.setdefault(layer, set()).add(cluster["site_id"])
        unique_parcels.update(_feature_labels(cluster, "cadastre_parcelle", ("idu", "numero")))
        unique_zones.update(
            _feature_labels(cluster, "gpu_zone_urba", ("libelle", "libelong", "typezone"))
        )

    lines = [
        "# API Carto Administrative Enrichment Review",
        "",
        f"Run: `{manifest.run_id}`  ",
        f"Retrieved: `{manifest.retrieved_at.isoformat()}`  ",
        f"Cluster inventory SHA-256: `{manifest.cluster_inventory_hash}`",
        "",
        "This report contains review context only. It created no canonical project, claim, or "
        "operational-status decision.",
        "",
        "## Coverage",
        "",
        f"- Priority site proposals processed: {manifest.cluster_count}",
        f"- Requests: {manifest.query_count} ({manifest.successful_query_count} successful, "
        f"{manifest.failed_query_count} failed)",
        f"- Returned features: {manifest.feature_count}",
        f"- Distinct cadastral parcel identifiers: {len(unique_parcels)}",
        f"- Distinct GPU zone labels: {len(unique_zones)}",
    ]
    for layer in manifest.requested_layers:
        lines.append(
            f"- `{layer}`: {layer_queries.get(layer, 0)} requests, "
            f"{layer_features.get(layer, 0)} features, "
            f"{len(layer_clusters.get(layer, set()))} site proposals with a hit"
        )

    lines.extend(
        [
            "",
            "## Priority review table",
            "",
            "| Score | Site proposal | Source names | Parcels | GPU zones | Review result |",
            "| ---: | --- | --- | --- | --- | --- |",
        ]
    )
    for cluster in manifest_data["clusters"]:
        priority = priorities.get(cluster["site_id"], {})
        names = _cluster_names(priority)
        parcels = _feature_labels(cluster, "cadastre_parcelle", ("idu", "numero"))
        zones = _feature_labels(cluster, "gpu_zone_urba", ("libelle", "libelong", "typezone"))
        errors = sum(bool(query["error"]) for query in cluster["queries"])
        if cluster["skipped_reason"]:
            result = cluster["skipped_reason"]
        elif errors:
            result = f"{errors} request error(s); retry required"
        elif not parcels and not zones:
            result = "No parcel or zone returned; coordinate review required"
        elif not parcels:
            result = "GPU context found; no parcel returned"
        elif not zones:
            result = "Parcel found; no published GPU zone returned"
        else:
            result = "Parcel and GPU context found; identity review required"
        safe_names = ", ".join(names[:3]).replace("|", "/") or "—"
        safe_parcels = ", ".join(parcels).replace("|", "/") or "—"
        safe_zones = ", ".join(zones).replace("|", "/") or "—"
        lines.append(
            f"| {cluster['priority_score']} | `{cluster['site_id']}` | {safe_names} | "
            f"{safe_parcels} | {safe_zones} | {result} |"
        )

    lines.extend(
        [
            "",
            "## Interpretation boundary",
            "",
            "A parcel match establishes only that the queried source coordinate intersects that "
            "cadastral geometry. A GPU hit establishes published planning context at that point. "
            "Neither proves data-center identity, construction, completion, or operation. Empty "
            "results can reflect coordinate error, publication coverage, or a point falling "
            "outside the expected geometry and are not negative evidence.",
            "",
            f"Raw request-level provenance is retained in `{manifest_path}`.",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_icpe_report(manifest_path: Path, output_path: Path) -> None:
    """Write an ICPE review report without transferring regulated-installation status."""
    manifest_data, _ = _read_json(manifest_path)
    try:
        manifest = IcpeManifest.model_validate(manifest_data)
    except ValidationError as error:
        raise AdministrativeReportError(f"Invalid ICPE manifest: {error}") from error
    inventory_path = Path(manifest.cluster_inventory_path)
    inventory, inventory_raw = _read_json(inventory_path)
    actual_hash = hashlib.sha256(inventory_raw).hexdigest()
    if actual_hash != manifest.cluster_inventory_hash:
        raise AdministrativeReportError(
            "Cluster inventory content changed after collection; refusing to mix snapshots"
        )
    priorities = {item["site_id"]: item for item in inventory.get("priority_sites", [])}
    strong_identity_matches = 0
    proximity_only_matches = 0
    for cluster in manifest_data["clusters"]:
        for record in cluster["records"]:
            if any(
                signal.startswith(("operator family", "name similarity", "address matches"))
                for signal in record["match_signals"]
            ):
                strong_identity_matches += 1
            else:
                proximity_only_matches += 1

    lines = [
        "# Géorisques ICPE Administrative Enrichment Review",
        "",
        f"Run: `{manifest.run_id}`  ",
        f"Retrieved: `{manifest.retrieved_at.isoformat()}`  ",
        f"Raw CSV SHA-256: `{manifest.raw_content_hash}`  ",
        f"Cluster inventory SHA-256: `{manifest.cluster_inventory_hash}`",
        "",
        "This report contains candidate links to named regulated installations. An ICPE regime, "
        "inspection, or cessation state applies only to that installation and was not converted "
        "into a data-center operational-status claim.",
        "",
        "## Coverage",
        "",
        f"- ICPE rows read: {manifest.row_count}",
        f"- Geocoded ICPE rows: {manifest.geocoded_row_count}",
        f"- Priority site proposals processed: {manifest.cluster_count}",
        f"- Site proposals with review matches: {manifest.matched_cluster_count}",
        f"- Review matches at score >= {manifest.match_threshold}: {manifest.match_count}",
        f"- Matches with an operator/name/address identity signal: {strong_identity_matches}",
        f"- Proximity-only matches: {proximity_only_matches}",
        f"- Maximum search distance: {manifest.maximum_distance_m:g} m",
        "",
        "## Matched site proposals",
        "",
        "| Priority | Site proposal | Candidate source names | ICPE review records | "
        "Decision boundary |",
        "| ---: | --- | --- | --- | --- |",
    ]
    for cluster in manifest_data["clusters"]:
        if not cluster["records"]:
            continue
        priority = priorities.get(cluster["site_id"], {})
        names = ", ".join(_cluster_names(priority)[:3]).replace("|", "/") or "—"
        records: list[str] = []
        has_identity = False
        for record in cluster["records"]:
            identity = any(
                signal.startswith(("operator family", "name similarity", "address matches"))
                for signal in record["match_signals"]
            )
            has_identity = has_identity or identity
            safe_name = record["name"].replace("|", "/")
            label = (
                f"[{safe_name}]({record['source_url']}) — score {record['match_score']}, "
                f"{record['distance_m']:g} m, {record['regime'] or 'regime unknown'}, "
                f"AIOT {record['code_aiot']}"
            )
            records.append(label)
        boundary = (
            "Identity signal plus proximity; verify scope and installation details"
            if has_identity
            else "Proximity only; do not associate without additional identity evidence"
        )
        lines.append(
            f"| {cluster['priority_score']} | `{cluster['site_id']}` | {names} | "
            f"{'<br>'.join(records)} | {boundary} |"
        )

    lines.extend(
        [
            "",
            "## Interpretation boundary",
            "",
            "Nearby unrelated ICPE installations are expected in dense industrial areas. A score "
            "of 50 can arise from very close proximity alone and remains a review lead. Operator, "
            "name, address, parcel, and detailed ICPE headings must be checked before asserting "
            "identity. Even a confirmed identity does not make the data center operational: the "
            "ICPE record describes regulated equipment or activities and its own administrative "
            "state.",
            "",
            f"Raw record-level provenance is retained in `{manifest_path}`.",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_sitadel_report(manifest_path: Path, output_path: Path) -> None:
    """Write a SITADEL match report without promoting lifecycle events to claims."""
    manifest_data, _ = _read_json(manifest_path)
    try:
        manifest = SitadelManifest.model_validate(manifest_data)
    except ValidationError as error:
        raise AdministrativeReportError(f"Invalid SITADEL manifest: {error}") from error
    inventory_path = Path(manifest.cluster_inventory_path)
    inventory, inventory_raw = _read_json(inventory_path)
    if hashlib.sha256(inventory_raw).hexdigest() != manifest.cluster_inventory_hash:
        raise AdministrativeReportError(
            "Cluster inventory content changed after collection; refusing to mix snapshots"
        )
    carto_path = Path(manifest.carto_manifest_path)
    _, carto_raw = _read_json(carto_path)
    if hashlib.sha256(carto_raw).hexdigest() != manifest.carto_manifest_hash:
        raise AdministrativeReportError(
            "API Carto manifest changed after collection; refusing to mix snapshots"
        )
    priorities = {item["site_id"]: item for item in inventory.get("priority_sites", [])}
    parcel_matches = 0
    identity_address_matches = 0
    for cluster in manifest_data["clusters"]:
        for record in cluster["records"]:
            if any(
                signal.startswith("exact cadastral parcel") for signal in record["match_signals"]
            ):
                parcel_matches += 1
            elif (
                any(
                    signal.startswith(("applicant operator", "applicant/name"))
                    for signal in record["match_signals"]
                )
                and "terrain address matches" in record["match_signals"]
            ):
                identity_address_matches += 1

    lines = [
        "# SITADEL Administrative Enrichment Review",
        "",
        f"Run: `{manifest.run_id}`  ",
        f"Dido millésime: `{manifest.millesime}`  ",
        f"Retrieved: `{manifest.retrieved_at.isoformat()}`  ",
        f"Filtered CSV SHA-256: `{manifest.raw_filtered_csv_hash}`  ",
        f"Cluster inventory SHA-256: `{manifest.cluster_inventory_hash}`",
        "",
        "This report contains candidate links to planning authorizations. Authorization, DOC, "
        "and DAACT dates were retained as separate administrative events and were not converted "
        "into construction, completion, or operational-status claims.",
        "",
        "## Coverage",
        "",
        f"- Rows in published datafile: {manifest.source_row_count}",
        f"- Commune-filtered rows archived: {manifest.filtered_row_count}",
        f"- Cadastral commune codes queried: {len(manifest.filtered_commune_codes)}",
        f"- Priority site proposals processed: {manifest.cluster_count}",
        f"- Site proposals with review matches: {manifest.matched_cluster_count}",
        f"- Review matches at score >= {manifest.match_threshold}: {manifest.match_count}",
        f"- Matches with an exact cadastral parcel: {parcel_matches}",
        f"- Non-parcel matches with applicant and address identity: {identity_address_matches}",
        "",
        "## Matched site proposals",
        "",
        "| Priority | Site proposal | Candidate source names | SITADEL records | "
        "Decision boundary |",
        "| ---: | --- | --- | --- | --- |",
    ]
    for cluster in manifest_data["clusters"]:
        if not cluster["records"]:
            continue
        priority = priorities.get(cluster["site_id"], {})
        names = ", ".join(_cluster_names(priority)[:3]).replace("|", "/") or "—"
        records: list[str] = []
        for record in cluster["records"]:
            applicant = (record["applicant_name"] or "applicant unknown").replace("|", "/")
            events = (
                ", ".join(
                    label
                    for label, value in (
                        (
                            f"authorized {record['authorization_date']}",
                            record["authorization_date"],
                        ),
                        (f"DOC {record['work_start_date']}", record["work_start_date"]),
                        (f"DAACT {record['completion_date']}", record["completion_date"]),
                    )
                    if value
                )
                or "no dated lifecycle event"
            )
            records.append(
                f"[{record['permit_type']} {record['permit_number']}]({record['source_url']}) — "
                f"score {record['match_score']}, {applicant}, {events}"
            )
        lines.append(
            f"| {cluster['priority_score']} | `{cluster['site_id']}` | {names} | "
            f"{'<br>'.join(records)} | Verify permit scope and applicant before claim promotion |"
        )

    lines.extend(
        [
            "",
            "## Interpretation boundary",
            "",
            "An exact parcel links a planning authorization to the cadastral context returned "
            "for a source coordinate, but the authorization can concern another building, a "
            "multi-building programme, or an adjacent phase. Applicant and address matches also "
            "require manual scope review. A DOC can be reported late; a DAACT supports an "
            "administrative completion event but does not prove commissioning or commercial "
            "operation. Missing events are not negative evidence.",
            "",
            f"Raw record-level provenance is retained in `{manifest_path}`.",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
