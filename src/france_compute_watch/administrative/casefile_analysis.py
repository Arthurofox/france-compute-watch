"""Deterministic evidence-axis analysis and review ranking for site casefiles."""

from __future__ import annotations

from typing import Any

from france_compute_watch.administrative.casefile_catalog import identity_signals


def _site_records(catalog: list[dict[str, Any]], site_id: str) -> list[dict[str, Any]]:
    return [
        record
        for record in catalog
        if any(association["site_id"] == site_id for association in record["associations"])
    ]


def _site_association(record: dict[str, Any], site_id: str) -> dict[str, Any]:
    return next(item for item in record["associations"] if item["site_id"] == site_id)


def _axis(
    axis: str,
    signal: str,
    rationale: str,
    evidence_refs: list[str],
    limitations: list[str],
    contradictions: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "axis": axis,
        "signal": signal,
        "rationale": rationale,
        "evidence_refs": sorted(set(evidence_refs)),
        "limitations": limitations,
        "contradictions": sorted(set(contradictions or [])),
    }


def _location_axis(
    site_id: str, carto: list[dict[str, Any]], sitadel: list[dict[str, Any]]
) -> dict[str, Any]:
    parcels = [
        record for record in carto if record["factual_payload"].get("layer") == "cadastre_parcelle"
    ]
    zones = [
        record for record in carto if record["factual_payload"].get("layer") == "gpu_zone_urba"
    ]
    exact_parcel = [
        record
        for record in sitadel
        if any(
            signal.startswith("exact cadastral parcel")
            for signal in _site_association(record, site_id)["match_signals"]
        )
    ]
    if exact_parcel:
        return _axis(
            "location",
            "strong_lead",
            "A SITADEL review match shares an exact cadastral parcel with API Carto context.",
            [record["evidence_id"] for record in [*parcels, *exact_parcel]],
            ["A permit can concern another building, phase, or wider programme on the parcel."],
        )
    if parcels or zones:
        return _axis(
            "location",
            "lead",
            "API Carto returned parcel or planning context for a source coordinate.",
            [record["evidence_id"] for record in [*parcels, *zones]],
            ["Spatial context does not establish data-center identity or operation."],
        )
    return _axis(
        "location",
        "no_signal",
        "No parcel or planning feature was retained for this proposal.",
        [],
        ["An empty result is not negative evidence and can reflect coordinate coverage."],
    )


def _existence_axis(
    priority: dict[str, Any],
    inventory: list[dict[str, Any]],
    icpe: list[dict[str, Any]],
) -> dict[str, Any]:
    site_id = priority["site_id"]
    identity_icpe = [
        record
        for record in icpe
        if identity_signals(_site_association(record, site_id)["match_signals"])
    ]
    source_families = set(priority.get("source_families", []))
    official_plus_independent = "official_operator" in source_families and bool(
        source_families.intersection({"peeringdb", "openstreetmap"})
    )
    if official_plus_independent or identity_icpe:
        signal = "strong_lead"
        rationale = (
            "Independent inventory or named regulated-installation identity signals support "
            "a focused existence review."
        )
    elif inventory:
        signal = "lead"
        rationale = "One or more discovery inventory records provide an existence lead."
    else:
        signal = "no_signal"
        rationale = "No retained source record provides an existence lead."
    return _axis(
        "existence",
        signal,
        rationale,
        [record["evidence_id"] for record in [*inventory, *identity_icpe]],
        ["Inventory and ICPE identity signals still require physical-site scope verification."],
    )


def _lifecycle_axes(sitadel: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    lifecycle = [record["factual_payload"] for record in sitadel]
    has_authorization = any(item.get("authorization_date") for item in lifecycle)
    has_doc = any(item.get("work_start_date") for item in lifecycle)
    has_daact = any(item.get("completion_date") for item in lifecycle)
    refs = [record["evidence_id"] for record in sitadel]
    construction = _axis(
        "construction",
        "strong_lead" if has_doc else "lead" if has_authorization else "no_signal",
        (
            "A SITADEL DOC supplies a work-start review lead."
            if has_doc
            else "A SITADEL authorization supplies a permitted-project review lead."
            if has_authorization
            else "No SITADEL authorization or DOC was retained."
        ),
        refs if has_authorization or has_doc else [],
        ["DOC reporting can lag and does not prove the scope is the data-center building."],
    )
    completion = _axis(
        "completion",
        "strong_lead" if has_daact else "no_signal",
        (
            "A SITADEL DAACT supplies an administrative-completion review lead."
            if has_daact
            else "No SITADEL DAACT was retained."
        ),
        refs if has_daact else [],
        ["A DAACT does not prove commissioning or commercial operation."],
    )
    return construction, completion


def _operation_axis(priority: dict[str, Any], inventory: list[dict[str, Any]]) -> dict[str, Any]:
    conflicts = list(priority.get("conflicts", []))
    upstream_status = (priority.get("status_assessment") or {}).get("status", "unknown")
    return _axis(
        "operation",
        "conflicted"
        if conflicts
        else "lead"
        if upstream_status == "operational_probable"
        else "no_signal",
        (
            "Upstream source records contain an unresolved status conflict."
            if conflicts
            else "Operator and public inventories provide an operational lead only."
            if upstream_status == "operational_probable"
            else "No direct operational evidence was retained."
        ),
        [record["evidence_id"] for record in inventory]
        if upstream_status == "operational_probable" or conflicts
        else [],
        [
            "ICPE, authorization, DOC, DAACT, PeeringDB, and OSM do not independently prove "
            "commercial operation."
        ],
        conflicts,
    )


def _evidence_axes(priority: dict[str, Any], records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped = {
        kind: [record for record in records if record["source_kind"] == kind]
        for kind in ("discovery_inventory", "carto", "icpe", "sitadel")
    }
    construction, completion = _lifecycle_axes(grouped["sitadel"])
    return [
        _location_axis(priority["site_id"], grouped["carto"], grouped["sitadel"]),
        _existence_axis(priority, grouped["discovery_inventory"], grouped["icpe"]),
        construction,
        completion,
        _operation_axis(priority, grouped["discovery_inventory"]),
    ]


def _review_priority(
    priority: dict[str, Any],
    records: list[dict[str, Any]],
    shared_refs: list[str],
    parcel_ids: list[str],
) -> tuple[int, list[str]]:
    reasons: list[str] = []
    score = (int(priority["priority_score"]) * 40 + 50) // 100
    if parcel_ids:
        score += 5
        reasons.append("cadastral context available")
    sitadel = [record for record in records if record["source_kind"] == "sitadel"]
    if sitadel:
        score += 15
        reasons.append("SITADEL review match")
    if any(record["factual_payload"].get("work_start_date") for record in sitadel):
        score += 10
        reasons.append("SITADEL DOC review lead")
    if any(record["factual_payload"].get("completion_date") for record in sitadel):
        score += 10
        reasons.append("SITADEL DAACT review lead")
    identity_icpe = any(
        record["source_kind"] == "icpe"
        and identity_signals(_site_association(record, priority["site_id"])["match_signals"])
        for record in records
    )
    if identity_icpe:
        score += 10
        reasons.append("ICPE identity signal")
    if shared_refs:
        score += 10
        reasons.append("administrative record shared across site proposals")
    if priority.get("conflicts"):
        score += 10
        reasons.append("explicit upstream contradiction")
    return min(score, 100), reasons


def _carto_context(records: list[dict[str, Any]]) -> tuple[list[str], list[str], list[str]]:
    carto = [record for record in records if record["source_kind"] == "carto"]
    parcel_ids = sorted(
        {
            str(record["factual_payload"]["properties"].get("idu"))
            for record in carto
            if record["factual_payload"].get("layer") == "cadastre_parcelle"
            and record["factual_payload"]["properties"].get("idu")
        }
    )
    commune_codes = sorted(
        {
            str(record["factual_payload"]["properties"].get("code_insee"))
            for record in carto
            if record["factual_payload"].get("layer") == "cadastre_parcelle"
            and record["factual_payload"]["properties"].get("code_insee")
        }
    )
    gpu_zones = sorted(
        {
            str(value)
            for record in carto
            if record["factual_payload"].get("layer") == "gpu_zone_urba"
            for value in (
                record["factual_payload"]["properties"].get("libelle"),
                record["factual_payload"]["properties"].get("libelong"),
                record["factual_payload"]["properties"].get("typezone"),
            )
            if value
        }
    )
    return parcel_ids, commune_codes, gpu_zones


def build_site_casefiles(
    priorities: list[dict[str, Any]],
    catalog: list[dict[str, Any]],
    shared: list[dict[str, Any]],
    carto_errors: dict[str, list[str]],
) -> list[dict[str, Any]]:
    """Build and deterministically rank one casefile per selected site proposal."""
    shared_by_site: dict[str, list[str]] = {}
    shared_conflicts: dict[str, list[str]] = {}
    for overlap in shared:
        for site_id in overlap["site_ids"]:
            shared_by_site.setdefault(site_id, []).append(overlap["evidence_id"])
            if overlap["overlap_type"] == "cross_campus_identity_conflict":
                shared_conflicts.setdefault(site_id, []).append(
                    f"{overlap['source_kind']} record {overlap['record_key']} is linked to "
                    "multiple campuses"
                )
    casefiles: list[dict[str, Any]] = []
    for priority in priorities:
        site_id = priority["site_id"]
        records = _site_records(catalog, site_id)
        parcel_ids, commune_codes, gpu_zones = _carto_context(records)
        shared_refs = sorted(set(shared_by_site.get(site_id, [])))
        review_score, review_reasons = _review_priority(priority, records, shared_refs, parcel_ids)
        evidence = priority.get("evidence", [])
        gaps = list(priority.get("research_gaps", []))
        if not parcel_ids:
            gaps.append("cadastral parcel review context missing")
        if not any(record["source_kind"] == "sitadel" for record in records):
            gaps.append("no SITADEL review match")
        if shared_refs:
            gaps.append("shared administrative record scope unresolved")
        if carto_errors.get(site_id):
            gaps.append("one or more API Carto requests failed")
        if "direct operational proof missing" not in gaps:
            gaps.append("direct operational proof missing")
        status = priority.get("status_assessment") or {}
        contradictions = [
            *priority.get("conflicts", []),
            *shared_conflicts.get(site_id, []),
        ]
        casefiles.append(
            {
                "site_id": site_id,
                "campus_id": priority.get("campus_id"),
                "discovery_priority_score": priority["priority_score"],
                "review_priority_score": review_score,
                "review_priority_reasons": review_reasons,
                "candidate_names": sorted(
                    {str(item["name"]) for item in evidence if item.get("name")}
                ),
                "operators": sorted(
                    {str(item["operator"]) for item in evidence if item.get("operator")}
                ),
                "source_families": sorted(set(priority.get("source_families", []))),
                "source_urls": sorted(
                    {str(item["source_url"]) for item in evidence if item.get("source_url")}
                ),
                "upstream_status_assessment": status.get("status", "unknown"),
                "upstream_status_rationale": status.get("rationale", ""),
                "contradictions": sorted(set(contradictions)),
                "research_gaps": sorted(set(gaps)),
                "parcel_ids": parcel_ids,
                "commune_codes": commune_codes,
                "gpu_zones": gpu_zones,
                "carto_query_errors": sorted(set(carto_errors.get(site_id, []))),
                "evidence_refs": sorted(record["evidence_id"] for record in records),
                "shared_record_refs": shared_refs,
                "evidence_axes": _evidence_axes(priority, records),
                "automatic_merge": False,
                "status_claims_created": 0,
            }
        )
    return sorted(
        casefiles,
        key=lambda item: (
            -item["review_priority_score"],
            -item["discovery_priority_score"],
            item["site_id"],
        ),
    )
