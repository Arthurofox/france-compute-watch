"""Human-review reporting for quarantined administrative enrichment."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from france_compute_watch.administrative.candidate_enrichment import (
    MAX_INVENTORY_BYTES,
    MAX_MANIFEST_BYTES,
    CandidateEnrichmentError,
    validate_candidate_enrichment_manifest_plan,
    verify_candidate_enrichment_query,
)
from france_compute_watch.administrative.residual_enrichment import (
    ResidualEnrichmentError,
    verify_residual_enrichment_query,
)
from france_compute_watch.administrative.residual_validation import (
    validate_residual_enrichment_manifest_plan,
)
from france_compute_watch.administrative.schemas import (
    AdministrativeManifest,
    CandidateEnrichmentManifest,
    IcpeManifest,
    ResidualEnrichmentManifest,
    SitadelManifest,
)
from france_compute_watch.safe_io import UnsafeFileError, read_regular_file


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


def write_candidate_enrichment_report(manifest_path: Path, output_path: Path) -> None:
    """Write a verified Markdown review of whole-inventory RNB and parcel results."""
    try:
        manifest_raw = read_regular_file(
            manifest_path,
            max_bytes=MAX_MANIFEST_BYTES,
            label="candidate enrichment manifest",
        )
        manifest = CandidateEnrichmentManifest.model_validate_json(manifest_raw)
    except (UnsafeFileError, ValidationError) as error:
        raise AdministrativeReportError(
            f"Invalid candidate enrichment manifest: {error}"
        ) from error

    inventory_path = Path(manifest.inventory_path)
    try:
        inventory_raw = read_regular_file(
            inventory_path,
            max_bytes=MAX_INVENTORY_BYTES,
            label="candidate inventory",
        )
        inventory = json.loads(inventory_raw)
    except (UnsafeFileError, json.JSONDecodeError) as error:
        raise AdministrativeReportError(str(error)) from error
    if not isinstance(inventory, dict):
        raise AdministrativeReportError("Candidate inventory must be a JSON object")
    if hashlib.sha256(inventory_raw).hexdigest() != manifest.inventory_hash:
        raise AdministrativeReportError(
            "Candidate inventory content changed after enrichment; refusing to mix snapshots"
        )
    try:
        validate_candidate_enrichment_manifest_plan(
            manifest,
            manifest_path,
            inventory_path,
            inventory,
            inventory_raw,
            manifest_path.parent.parent,
        )
    except CandidateEnrichmentError as error:
        raise AdministrativeReportError(str(error)) from error
    candidates = {
        item.get("id"): item
        for item in inventory.get("candidates", [])
        if isinstance(item, dict) and item.get("id")
    }

    distinct_rnb_ids: set[str] = set()
    distinct_parcel_ids: set[str] = set()
    ambiguous_rnb_groups = 0
    empty_rnb_groups = 0
    empty_parcel_groups = 0
    coordinate_inside_rnb = 0
    coordinate_nearest_bands: Counter[str] = Counter()
    address_statuses: Counter[str] = Counter()
    rnb_outcomes: dict[str, str] = {}
    error_rows: list[tuple[str, str, str]] = []
    for group in manifest.query_groups:
        for query in group.queries:
            if query.status == "error":
                error_rows.append(
                    (group.query_group_id, query.service, query.error or "unknown error")
                )
                if query.service.startswith("rnb_"):
                    rnb_outcomes[group.query_group_id] = "request error"
                continue
            if query.status != "success":
                if query.service.startswith("rnb_"):
                    rnb_outcomes[group.query_group_id] = "request pending"
                continue
            try:
                verify_candidate_enrichment_query(query.model_dump(mode="json"))
            except CandidateEnrichmentError as error:
                raise AdministrativeReportError(str(error)) from error
            if query.service.startswith("rnb_"):
                if query.result_count:
                    rnb_outcomes[group.query_group_id] = "matched"
                elif group.method == "address":
                    rnb_outcomes[group.query_group_id] = str(
                        query.metadata.get("status") or "no address-linked building"
                    )
                else:
                    rnb_outcomes[group.query_group_id] = (
                        f"no building within {manifest.rnb_radius_m} m"
                    )
                distinct_rnb_ids.update(
                    str(result["rnb_id"])
                    for result in query.results
                    if result.get("rnb_id")
                )
                ambiguous_rnb_groups += query.result_count > 1
                empty_rnb_groups += query.status == "success" and query.result_count == 0
                if group.method == "coordinates" and query.status == "success":
                    distances = sorted(
                        float(result["distance_m"])
                        for result in query.results
                        if result.get("distance_m") is not None
                    )
                    if not distances:
                        coordinate_nearest_bands["no building"] += 1
                    elif distances[0] == 0:
                        coordinate_nearest_bands["point inside building"] += 1
                        coordinate_inside_rnb += sum(distance == 0 for distance in distances) == 1
                    elif distances[0] <= 10:
                        coordinate_nearest_bands["nearest <= 10 m"] += 1
                    elif distances[0] <= 25:
                        coordinate_nearest_bands["nearest <= 25 m"] += 1
                    else:
                        coordinate_nearest_bands["nearest <= 50 m"] += 1
                elif group.method == "address" and query.status == "success":
                    address_statuses[str(query.metadata.get("status") or "unspecified")] += 1
            elif query.service == "cadastre_parcelle":
                for result in query.results:
                    properties = result.get("properties") or {}
                    identifier = properties.get("idu") or result.get("feature_id")
                    if identifier:
                        distinct_parcel_ids.add(str(identifier))
                empty_parcel_groups += query.status == "success" and query.result_count == 0

    skipped_bindings = [
        binding for binding in manifest.candidate_bindings if binding.method == "skipped"
    ]
    unresolved_bindings = [
        binding
        for binding in manifest.candidate_bindings
        if binding.method != "skipped"
        and rnb_outcomes.get(binding.query_group_id or "") != "matched"
    ]
    lines = [
        "# Whole-Inventory Candidate Enrichment Review",
        "",
        f"Run: `{manifest.run_id}`  ",
        f"Retrieved: `{manifest.retrieved_at.isoformat()}`  ",
        f"Completed: `{manifest.completed_at.isoformat() if manifest.completed_at else 'no'}`  ",
        f"Candidate inventory SHA-256: `{manifest.inventory_hash}`",
        "",
        "No candidate coordinate or canonical claim was changed. RNB building status, BAN "
        "geocoding quality, and parcel intersection remain separate review signals.",
        "",
        "## Coverage",
        "",
        f"- Candidates represented: {manifest.candidate_count}",
        f"- Located candidates: {manifest.located_candidate_count}",
        f"- Address-query candidates: {manifest.address_candidate_count}",
        f"- Explicitly skipped candidates: {manifest.skipped_candidate_count}",
        f"- Deduplicated query groups: {manifest.query_group_count}",
        f"- Requests: {manifest.request_count} ({manifest.successful_request_count} successful, "
        f"{manifest.failed_request_count} failed)",
        f"- Candidates with at least one RNB result: {manifest.rnb_match_candidate_count}",
        f"- Candidates with at least one parcel result: {manifest.parcel_match_candidate_count}",
        f"- Distinct RNB IDs returned: {len(distinct_rnb_ids)}",
        f"- Distinct cadastral parcel IDs returned: {len(distinct_parcel_ids)}",
        f"- RNB query groups with multiple possible buildings: {ambiguous_rnb_groups}",
        f"- Successful RNB query groups with no building: {empty_rnb_groups}",
        f"- Successful parcel query groups with no parcel: {empty_parcel_groups}",
        f"- Coordinate groups whose point falls inside one RNB building: "
        f"{coordinate_inside_rnb}",
        f"- Coordinate nearest-building bands: "
        f"{coordinate_nearest_bands['point inside building']} inside, "
        f"{coordinate_nearest_bands['nearest <= 10 m']} within 10 m, "
        f"{coordinate_nearest_bands['nearest <= 25 m']} within 25 m, "
        f"{coordinate_nearest_bands['nearest <= 50 m']} within 50 m, "
        f"{coordinate_nearest_bands['no building']} with no RNB result",
        f"- Address-query RNB statuses: {address_statuses.get('ok', 0)} ok, "
        f"{address_statuses.get('geocoding_no_result', 0)} no geocoding result, "
        f"{address_statuses.get('geocoding_score_is_too_low', 0)} below score threshold",
        "",
        "## Explicitly unqueryable candidates",
        "",
    ]
    if not skipped_bindings:
        lines.append("None.")
    else:
        lines.extend(
            [
                "| Candidate | Source | Reason |",
                "| --- | --- | --- |",
            ]
        )
        for binding in skipped_bindings:
            candidate = candidates.get(binding.candidate_id, {})
            name = str(candidate.get("name") or binding.candidate_id).replace("|", "/")
            source = str(binding.source_name or "unknown").replace("|", "/")
            reason = str(binding.skipped_reason or "unknown").replace("|", "/")
            lines.append(f"| {name} | {source} | {reason} |")

    lines.extend(["", "## Candidates without an RNB building result", ""])
    if not unresolved_bindings:
        lines.append("None.")
    else:
        lines.extend(
            [
                "| Candidate | Source | Query method | Outcome |",
                "| --- | --- | --- | --- |",
            ]
        )
        for binding in unresolved_bindings:
            candidate = candidates.get(binding.candidate_id, {})
            name = str(candidate.get("name") or binding.candidate_id).replace("|", "/")
            source = str(binding.source_name or "unknown").replace("|", "/")
            outcome = rnb_outcomes.get(binding.query_group_id or "", "unknown")
            lines.append(
                f"| {name} | {source} | {binding.method} | {outcome.replace('|', '/')} |"
            )

    lines.extend(["", "## Request failures", ""])
    if not error_rows:
        lines.append("None.")
    else:
        lines.extend(["| Query group | Service | Error |", "| --- | --- | --- |"])
        for group_id, service, error in error_rows:
            lines.append(
                f"| `{group_id}` | `{service}` | {error.replace('|', '/')} |"
            )
    lines.extend(
        [
            "",
            "## Interpretation boundary",
            "",
            "A result inside the configured RNB radius can be a neighbouring or campus building. "
            "An address can legitimately map to several buildings, and an RNB address link can be "
            "incomplete. A cadastral match is geometric context, not proof of ownership or fiscal "
            "association. Empty results are not negative evidence. Every identity or lifecycle "
            "decision still requires source and scope review.",
            "",
            f"Request-level evidence is retained in `{manifest_path}`.",
        ]
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_residual_enrichment_report(manifest_path: Path, output_path: Path) -> None:
    """Write a verified report for the complete second-pass gap queue."""
    try:
        manifest_raw = read_regular_file(
            manifest_path,
            max_bytes=MAX_MANIFEST_BYTES,
            label="residual enrichment manifest",
        )
        manifest = ResidualEnrichmentManifest.model_validate_json(manifest_raw)
        inventory_raw = read_regular_file(
            Path(manifest.inventory_path),
            max_bytes=MAX_INVENTORY_BYTES,
            label="candidate inventory",
        )
        base_raw = read_regular_file(
            Path(manifest.base_manifest_path),
            max_bytes=MAX_MANIFEST_BYTES,
            label="base candidate enrichment manifest",
        )
    except (OSError, UnsafeFileError, ValidationError) as error:
        raise AdministrativeReportError(f"Invalid residual enrichment input: {error}") from error
    if hashlib.sha256(inventory_raw).hexdigest() != manifest.inventory_hash:
        raise AdministrativeReportError("Candidate inventory changed after residual enrichment")
    if hashlib.sha256(base_raw).hexdigest() != manifest.base_manifest_hash:
        raise AdministrativeReportError(
            "The base enrichment manifest changed after residual enrichment"
        )
    try:
        inventory = json.loads(inventory_raw)
        base = CandidateEnrichmentManifest.model_validate_json(base_raw)
        if not isinstance(inventory, dict):
            raise ValueError("candidate inventory must be a JSON object")
        validate_candidate_enrichment_manifest_plan(
            base,
            Path(manifest.base_manifest_path),
            Path(manifest.inventory_path),
            inventory,
            inventory_raw,
            Path(manifest.base_manifest_path).parent.parent,
        )
        for group in base.query_groups:
            for query in group.queries:
                verify_candidate_enrichment_query(query.model_dump(mode="json"))
        validate_residual_enrichment_manifest_plan(
            manifest,
            manifest_path,
            inventory,
            base,
            manifest_path.parent.parent,
        )
        for query in manifest.queries:
            verify_residual_enrichment_query(query.model_dump(mode="json"))
    except (
        json.JSONDecodeError,
        ValidationError,
        ValueError,
        CandidateEnrichmentError,
        ResidualEnrichmentError,
    ) as error:
        raise AdministrativeReportError(str(error)) from error

    candidates = {
        item.get("id"): item
        for item in inventory.get("candidates", [])
        if isinstance(item, dict) and item.get("id")
    }
    strategy_counts = Counter(item.strategy for item in manifest.candidates)
    lines = [
        "# Residual Candidate Enrichment Review",
        "",
        f"Run: `{manifest.run_id}`  ",
        f"Retrieved: `{manifest.retrieved_at.isoformat()}`  ",
        f"Frozen inventory SHA-256: `{manifest.inventory_hash}`  ",
        f"Base enrichment SHA-256: `{manifest.base_manifest_hash}`",
        "",
        "This is review-only evidence. No candidate coordinate or canonical claim was changed, "
        "and no automatic merge or status decision was made.",
        "",
        "## Coverage and outcomes",
        "",
        f"- Base-pass unresolved candidates covered: {manifest.unresolved_candidate_count}",
        f"- Recovered with a direct RNB suggestion: {manifest.recovered_rnb_candidate_count}",
        f"- Reused RNB evidence through one existing semantic site link: "
        f"{manifest.reused_site_candidate_count}",
        f"- Still requiring manual review: {manifest.manual_review_candidate_count}",
        f"- Precise BAN housenumber suggestions retained: "
        f"{manifest.precise_geocode_candidate_count}",
        f"- Requests: {manifest.request_count} ({manifest.successful_request_count} successful, "
        f"{manifest.failed_request_count} failed)",
        f"- Located gap recovery records: {strategy_counts['located_gap_recovery']}",
        f"- Clean-address geocoding records: {strategy_counts['clean_address_geocoding']}",
        f"- Semantic-site reuse records: {strategy_counts['semantic_site_reuse']}",
        "",
        "## Recovered or reusable evidence",
        "",
        "| Candidate | Strategy | RNB IDs | Parcel IDs | Interpretation |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in manifest.candidates:
        if item.outcome == "manual_required":
            continue
        name = str(candidates.get(item.candidate_id, {}).get("name") or item.candidate_name)
        lines.append(
            f"| {name.replace('|', '/')} | `{item.strategy}` | "
            f"{', '.join(item.rnb_ids).replace('|', '/') or '—'} | "
            f"{', '.join(item.parcel_ids).replace('|', '/') or '—'} | "
            f"{item.reason.replace('|', '/')} |"
        )
    lines.extend(
        [
            "",
            "## Manual review queue",
            "",
            "| Candidate | Base method | Best geocoder suggestion | Reason |",
            "| --- | --- | --- | --- |",
        ]
    )
    for item in manifest.candidates:
        if item.outcome != "manual_required":
            continue
        name = str(candidates.get(item.candidate_id, {}).get("name") or item.candidate_name)
        suggestion = item.geocoder_suggestions[0] if item.geocoder_suggestions else {}
        suggestion_label = suggestion.get("label") or "—"
        if suggestion.get("score") is not None:
            suggestion_label = (
                f"{suggestion_label} ({suggestion['score']:.3f}, "
                f"{suggestion.get('type')})"
            )
        lines.append(
            f"| {name.replace('|', '/')} | `{item.base_method}` | "
            f"{str(suggestion_label).replace('|', '/')} | {item.reason.replace('|', '/')} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation boundary",
            "",
            "A precise BAN result is only a coordinate suggestion derived from an address. An RNB "
            "result identifies a building returned by a public lookup, not proof that the building "
            "is a data center. Semantic-site reuse shows that another candidate already assigned "
            "to "
            "the same review site has building evidence; it does not select a building for the "
            "unlocated alias. Every result remains quarantined for human identity review.",
            "",
            f"Request-level provenance is retained in `{manifest_path}`.",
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
