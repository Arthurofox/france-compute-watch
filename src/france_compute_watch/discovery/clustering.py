"""Conservative campus-aware proximity clustering for discovery review."""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from itertools import combinations
from typing import Any

from france_compute_watch.discovery.matching import candidate_pair_score, site_code_conflict
from france_compute_watch.models import DiscoveryCandidate
from france_compute_watch.normalization import (
    normalize_municipality,
    normalize_operator_family,
    normalize_text,
)


class ClusterLevel(StrEnum):
    """Review-only proximity bands; these are not asserted physical scopes."""

    BUILDING = "building"
    SITE = "site"
    CAMPUS = "campus"


CLUSTER_RADII_M = {
    ClusterLevel.BUILDING: 50,
    ClusterLevel.SITE: 150,
    ClusterLevel.CAMPUS: 500,
}
SOURCE_FAMILIES = {
    "cerema-enrezo": "public_consolidated_inventory",
    "drieat-idf-datacenters": "government_regional_inventory",
    "official-operator-portfolios": "official_operator",
    "ovhcloud-manual-evidence": "manual_operator_evidence",
    "openstreetmap": "openstreetmap",
    "peeringdb": "peeringdb",
}
CURRENT_OFFICIAL_STATUSES = {
    "official_product_location",
    "official_product_location_current",
    "officially_listed",
    "officially_operated",
}
CURRENT_OFFICIAL_MAX_AGE = timedelta(days=180)


@dataclass(frozen=True)
class ClusterUnit:
    """One deterministic group at a proximity level."""

    id: str
    level: ClusterLevel
    radius_m: int
    candidate_ids: tuple[str, ...]
    child_ids: tuple[str, ...]
    parent_id: str | None = None


def _candidate_key(candidate: DiscoveryCandidate) -> tuple[str, str]:
    return candidate.source_name, candidate.source_external_id


def _stable_candidate_ref(candidate: DiscoveryCandidate) -> str:
    return f"{candidate.source_name}:{candidate.source_external_id}"


def _cluster_id(
    level: ClusterLevel,
    candidate_ids: tuple[str, ...],
    candidates_by_id: dict[str, DiscoveryCandidate],
) -> str:
    refs = sorted(_stable_candidate_ref(candidates_by_id[item]) for item in candidate_ids)
    digest = hashlib.sha256("|".join(refs).encode()).hexdigest()[:12]
    return f"{level.value}-{digest}"


def _distance_m(left: DiscoveryCandidate, right: DiscoveryCandidate) -> float | None:
    if None in (left.latitude, left.longitude, right.latitude, right.longitude):
        return None
    lat1, lon1, lat2, lon2 = map(
        math.radians,
        (left.latitude, left.longitude, right.latitude, right.longitude),
    )
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    value = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    )
    return 6_371_000 * 2 * math.atan2(math.sqrt(value), math.sqrt(1 - value))


def _unit_distance_m(
    left: tuple[str, ...],
    right: tuple[str, ...],
    candidates_by_id: dict[str, DiscoveryCandidate],
) -> float | None:
    distances: list[float] = []
    for left_id in left:
        for right_id in right:
            distance = _distance_m(candidates_by_id[left_id], candidates_by_id[right_id])
            if distance is None:
                return None
            distances.append(distance)
    return max(distances, default=None)


def _group_units(
    units: list[ClusterUnit],
    *,
    level: ClusterLevel,
    candidates_by_id: dict[str, DiscoveryCandidate],
) -> list[ClusterUnit]:
    """Apply deterministic complete-link grouping so proximity chains cannot bridge sites."""
    radius_m = CLUSTER_RADII_M[level]
    grouped: list[list[ClusterUnit]] = []
    for unit in sorted(
        units,
        key=lambda item: min(_candidate_key(candidates_by_id[cid]) for cid in item.candidate_ids),
    ):
        choices: list[tuple[float, int]] = []
        for index, group in enumerate(grouped):
            existing_ids = tuple(cid for member in group for cid in member.candidate_ids)
            maximum_distance = _unit_distance_m(
                unit.candidate_ids,
                existing_ids,
                candidates_by_id,
            )
            if maximum_distance is not None and maximum_distance <= radius_m:
                choices.append((maximum_distance, index))
        if choices:
            _, selected = min(choices)
            grouped[selected].append(unit)
        else:
            grouped.append([unit])

    clusters: list[ClusterUnit] = []
    for group in grouped:
        candidate_ids = tuple(
            sorted(
                (cid for unit in group for cid in unit.candidate_ids),
                key=lambda cid: _candidate_key(candidates_by_id[cid]),
            )
        )
        child_ids = tuple(sorted(unit.id for unit in group))
        clusters.append(
            ClusterUnit(
                id=_cluster_id(level, candidate_ids, candidates_by_id),
                level=level,
                radius_m=radius_m,
                candidate_ids=candidate_ids,
                child_ids=child_ids,
            )
        )
    return clusters


def _build_hierarchy(
    candidates: list[DiscoveryCandidate],
) -> tuple[list[ClusterUnit], list[ClusterUnit], list[ClusterUnit]]:
    candidates_by_id = {candidate.id: candidate for candidate in candidates}
    singletons = [
        ClusterUnit(
            id=candidate.id,
            level=ClusterLevel.BUILDING,
            radius_m=0,
            candidate_ids=(candidate.id,),
            child_ids=(),
        )
        for candidate in candidates
    ]
    buildings = _group_units(
        singletons,
        level=ClusterLevel.BUILDING,
        candidates_by_id=candidates_by_id,
    )
    sites = _group_units(
        buildings,
        level=ClusterLevel.SITE,
        candidates_by_id=candidates_by_id,
    )
    campuses = _group_units(
        sites,
        level=ClusterLevel.CAMPUS,
        candidates_by_id=candidates_by_id,
    )

    site_parent = {child_id: campus.id for campus in campuses for child_id in campus.child_ids}
    building_parent = {child_id: site.id for site in sites for child_id in site.child_ids}
    sites = [replace(site, parent_id=site_parent[site.id]) for site in sites]
    buildings = [
        replace(building, parent_id=building_parent[building.id]) for building in buildings
    ]
    return buildings, sites, campuses


def _source_family(candidate: DiscoveryCandidate) -> str:
    return SOURCE_FAMILIES.get(candidate.source_name, candidate.source_name)


def _centroid(candidates: list[DiscoveryCandidate]) -> tuple[float | None, float | None]:
    geocoded = [
        candidate
        for candidate in candidates
        if candidate.latitude is not None and candidate.longitude is not None
    ]
    if not geocoded:
        return None, None
    return (
        sum(candidate.latitude for candidate in geocoded if candidate.latitude is not None)
        / len(geocoded),
        sum(candidate.longitude for candidate in geocoded if candidate.longitude is not None)
        / len(geocoded),
    )


def _maximum_distance(candidates: list[DiscoveryCandidate]) -> float | None:
    distances = [
        distance
        for left, right in combinations(candidates, 2)
        if (distance := _distance_m(left, right)) is not None
    ]
    return max(distances, default=0.0 if candidates else None)


def _candidate_record(candidate: DiscoveryCandidate) -> dict[str, Any]:
    project = candidate.possible_match_project
    return {
        "id": candidate.id,
        "name": candidate.raw_name,
        "operator": candidate.raw_operator,
        "address": candidate.raw_address,
        "city": candidate.raw_city,
        "postal_code": candidate.postal_code,
        "latitude": candidate.latitude,
        "longitude": candidate.longitude,
        "source_name": candidate.source_name,
        "source_family": _source_family(candidate),
        "source_external_id": candidate.source_external_id,
        "source_url": candidate.source_url,
        "source_record_status": candidate.source_record_status,
        "last_seen_at": candidate.last_seen_at.isoformat(),
        "review_status": candidate.review_status.value,
        "possible_match_project": (
            {
                "id": project.id,
                "name": project.canonical_name,
                "status": project.current_status.value,
                "score": candidate.dedupe_score,
            }
            if project
            else None
        ),
    }


def _is_current_official(candidate: DiscoveryCandidate, *, as_of: datetime) -> bool:
    observed_at = candidate.source_updated_at or candidate.last_seen_at
    if observed_at.tzinfo is None:
        observed_at = observed_at.replace(tzinfo=UTC)
    return bool(
        _source_family(candidate) == "official_operator"
        and candidate.source_record_status in CURRENT_OFFICIAL_STATUSES
        and as_of - CURRENT_OFFICIAL_MAX_AGE <= observed_at <= as_of
    )


def _status_assessment(evidence: list[DiscoveryCandidate], *, as_of: datetime) -> dict[str, str]:
    source_families = {_source_family(candidate) for candidate in evidence}
    independent = source_families.intersection({"openstreetmap", "peeringdb"})
    current_official = any(_is_current_official(candidate, as_of=as_of) for candidate in evidence)
    if current_official and independent:
        return {
            "status": "operational_probable",
            "rationale": (
                "Current operator portfolio presence is accompanied by an independent public "
                "inventory signal; administrative or other operational proof is still missing."
            ),
        }
    return {
        "status": "unknown",
        "rationale": (
            "Candidate inventory records alone do not establish current physical operation."
        ),
    }


def _review_link_type(
    left: DiscoveryCandidate,
    right: DiscoveryCandidate,
    *,
    same_site: bool,
) -> tuple[str, bool]:
    """Classify a scored pair and decide whether it may augment site evidence."""
    match = candidate_pair_score(left, right)
    if same_site:
        return "same_site_proximity", True
    left_postal_codes = _postal_codes(left)
    right_postal_codes = _postal_codes(right)
    if (
        left_postal_codes
        and right_postal_codes
        and left_postal_codes.isdisjoint(right_postal_codes)
    ):
        if match.site_code_match:
            return "facility_code_identity_with_postal_conflict", True
        return "postal_code_conflict", False
    if site_code_conflict(
        left.raw_name,
        left.raw_operator,
        right.raw_name,
        right.raw_operator,
    ):
        return "facility_code_conflict", False
    left_municipality = normalize_municipality(left.raw_city)
    right_municipality = normalize_municipality(right.raw_city)
    if left_municipality and right_municipality and left_municipality != right_municipality:
        return "municipality_conflict", False
    exact_name = bool(
        normalize_text(left.raw_name)
        and normalize_text(left.raw_name) == normalize_text(right.raw_name)
    )
    strong_identity = bool(
        match.site_code_match
        or exact_name
        or (match.name_similarity >= 0.92 and match.address_or_postal_match)
    )
    if match.distance_m is not None and match.distance_m > CLUSTER_RADII_M[ClusterLevel.CAMPUS]:
        return "coordinate_conflict", False
    if strong_identity:
        return "semantic_identity_review", True
    if match.distance_m is not None:
        return "campus_proximity_only", False
    return "weak_semantic_review", False


def _postal_codes(candidate: DiscoveryCandidate) -> set[str]:
    values = " ".join(value for value in (candidate.postal_code, candidate.raw_address) if value)
    return {
        match.upper() for match in re.findall(r"\b(?:0[1-9]|[1-8]\d|9[0-5]|2[ABab])\d{3}\b", values)
    }


def _priority(
    *,
    source_families: set[str],
    project_ids: set[str],
    pair_scores: list[float],
    conflicts: list[str],
    evidence_count: int,
) -> tuple[int, list[str]]:
    score = 0
    reasons: list[str] = []
    public_families = {"official_operator", "openstreetmap", "peeringdb"}
    if public_families.issubset(source_families):
        score += 35
        reasons.append("official operator, PeeringDB, and OSM coverage")
    elif "official_operator" in source_families and source_families.intersection(
        {"openstreetmap", "peeringdb"}
    ):
        score += 25
        reasons.append("official operator plus an independent inventory")
    if any(value >= 75 for value in pair_scores):
        score += 20
        reasons.append("at least one candidate pair scores 75 or above")
    elif any(value >= 45 for value in pair_scores):
        score += 10
        reasons.append("at least one candidate pair needs identity review")
    if project_ids:
        score += 20
        reasons.append("linked to an existing evidence-backed project")
    if conflicts:
        score += 15
        reasons.append("conflicting or scope-sensitive identity signals")
    evidence_bonus = min(10, evidence_count * 2)
    score += evidence_bonus
    if evidence_bonus:
        reasons.append(f"{evidence_count} source records available for review")
    return min(score, 100), reasons


def _serialize_cluster(
    cluster: ClusterUnit,
    candidates_by_id: dict[str, DiscoveryCandidate],
) -> dict[str, Any]:
    members = [candidates_by_id[item] for item in cluster.candidate_ids]
    latitude, longitude = _centroid(members)
    return {
        "id": cluster.id,
        "level": cluster.level.value,
        "radius_m": cluster.radius_m,
        "parent_id": cluster.parent_id,
        "child_ids": list(cluster.child_ids),
        "candidate_ids": list(cluster.candidate_ids),
        "candidate_count": len(members),
        "centroid": {"latitude": latitude, "longitude": longitude},
        "maximum_member_distance_m": round(_maximum_distance(members) or 0.0, 1),
        "source_families": sorted({_source_family(candidate) for candidate in members}),
        "requires_human_review": True,
    }


def build_cluster_inventory(
    candidates: list[DiscoveryCandidate], *, now: datetime | None = None
) -> dict[str, Any]:
    """Build a review-only Campus -> Site -> Building inventory with provenance."""
    generated_at = now or datetime.now(UTC)
    if generated_at.tzinfo is None:
        generated_at = generated_at.replace(tzinfo=UTC)
    ordered = sorted(candidates, key=_candidate_key)
    candidates_by_id = {candidate.id: candidate for candidate in ordered}
    located = [
        candidate
        for candidate in ordered
        if candidate.latitude is not None and candidate.longitude is not None
    ]
    unlocated = [
        candidate
        for candidate in ordered
        if candidate.latitude is None or candidate.longitude is None
    ]
    buildings, sites, campuses = _build_hierarchy(located)
    site_by_candidate = {
        candidate_id: site.id for site in sites for candidate_id in site.candidate_ids
    }

    pair_records: list[dict[str, Any]] = []
    linked_by_site: dict[str, set[str]] = {site.id: set() for site in sites}
    pair_scores_by_site: dict[str, list[float]] = {site.id: [] for site in sites}
    operator_family_by_id = {
        candidate.id: normalize_operator_family(candidate.raw_operator) for candidate in ordered
    }
    for left, right in combinations(ordered, 2):
        if left.source_name == right.source_name:
            continue
        distance = _distance_m(left, right)
        geo_signal = distance is not None and distance < CLUSTER_RADII_M[ClusterLevel.SITE]
        left_operator = operator_family_by_id[left.id]
        operator_signal = bool(left_operator and left_operator == operator_family_by_id[right.id])
        match = candidate_pair_score(left, right)
        if not geo_signal and not operator_signal and not match.operator_match:
            # A source may omit its operator field while retaining it in the facility name.
            # That derived identity signal is review-only and never merges either record.
            continue
        if match.score < 45:
            continue
        left_site = site_by_candidate.get(left.id)
        right_site = site_by_candidate.get(right.id)
        same_site = left_site is not None and left_site == right_site
        link_type, augments_evidence = _review_link_type(
            left,
            right,
            same_site=same_site,
        )
        pair_records.append(
            {
                "left_candidate_id": left.id,
                "right_candidate_id": right.id,
                "left_site_id": left_site,
                "right_site_id": right_site,
                "same_site_proposal": same_site,
                "link_type": link_type,
                "score": match.score,
                "distance_m": round(match.distance_m, 1) if match.distance_m is not None else None,
                "explanation": match.explanation,
            }
        )
        if augments_evidence:
            if left_site is not None:
                pair_scores_by_site[left_site].append(match.score)
            if right_site is not None:
                pair_scores_by_site[right_site].append(match.score)
        if left_site is not None and right_site is None and augments_evidence:
            linked_by_site[left_site].add(right.id)
        elif right_site is not None and left_site is None and augments_evidence:
            linked_by_site[right_site].add(left.id)
        elif (
            left_site is not None
            and right_site is not None
            and left_site != right_site
            and augments_evidence
        ):
            linked_by_site[left_site].add(right.id)
            linked_by_site[right_site].add(left.id)

    priority_sites: list[dict[str, Any]] = []
    for site in sites:
        site_members = [candidates_by_id[item] for item in site.candidate_ids]
        geocoded_member_count = sum(
            candidate.latitude is not None and candidate.longitude is not None
            for candidate in site_members
        )
        evidence_ids = set(site.candidate_ids).union(linked_by_site[site.id])
        evidence = [candidates_by_id[item] for item in evidence_ids]
        source_families = {_source_family(candidate) for candidate in evidence}
        operator_families = {
            family
            for candidate in evidence
            if (family := normalize_operator_family(candidate.raw_operator))
        }
        postal_codes = set().union(*(_postal_codes(candidate) for candidate in evidence))
        project_ids = {
            candidate.possible_match_project_id
            for candidate in evidence
            if candidate.possible_match_project_id
        }
        project_statuses = {
            candidate.possible_match_project.current_status.value
            for candidate in evidence
            if candidate.possible_match_project
        }
        conflicts: list[str] = []
        if len(operator_families) > 1:
            conflicts.append("multiple operator families: " + ", ".join(sorted(operator_families)))
        if len(postal_codes) > 1:
            conflicts.append("multiple postal codes: " + ", ".join(sorted(postal_codes)))
        assessment = _status_assessment(evidence, as_of=generated_at)
        non_operational = project_statuses.difference({"operational", "unknown"})
        if assessment["status"] == "operational_probable" and non_operational:
            conflicts.append(
                "inventory suggests probable operation while linked project status is: "
                + ", ".join(sorted(non_operational))
            )
        score, reasons = _priority(
            source_families=source_families,
            project_ids=project_ids,
            pair_scores=pair_scores_by_site[site.id],
            conflicts=conflicts,
            evidence_count=len(evidence),
        )
        gaps = ["cadastral parcel references not collected"]
        if any(candidate.latitude is None or candidate.longitude is None for candidate in evidence):
            gaps.append("one or more source records lack coordinates")
        if not any(_is_current_official(candidate, as_of=generated_at) for candidate in evidence):
            gaps.append("no current official operator portfolio record")
        if len(source_families) < 2:
            gaps.append("single source family only")
        if not project_ids:
            gaps.append("no existing canonical project match")
        priority_sites.append(
            {
                "site_id": site.id,
                "campus_id": site.parent_id,
                "building_ids": list(site.child_ids),
                "priority_score": score,
                "priority_eligible": geocoded_member_count > 0,
                "geocoded_member_count": geocoded_member_count,
                "priority_reasons": reasons,
                "status_assessment": assessment,
                "conflicts": conflicts,
                "research_gaps": gaps,
                "source_families": sorted(source_families),
                "member_candidate_ids": list(site.candidate_ids),
                "review_linked_candidate_ids": sorted(linked_by_site[site.id]),
                "evidence": [
                    _candidate_record(candidate)
                    for candidate in sorted(evidence, key=_candidate_key)
                ],
            }
        )

    priority_sites.sort(
        key=lambda item: (
            not item["priority_eligible"],
            -item["priority_score"],
            item["site_id"],
        )
    )
    geocoded = sum(
        candidate.latitude is not None and candidate.longitude is not None for candidate in ordered
    )
    triple_source_site_count = sum(
        {"official_operator", "openstreetmap", "peeringdb"}.issubset(set(item["source_families"]))
        for item in priority_sites
    )
    linked_sites_by_candidate: dict[str, list[str]] = {candidate.id: [] for candidate in unlocated}
    for site_id, linked_candidate_ids in linked_by_site.items():
        for candidate_id in linked_candidate_ids:
            if candidate_id in linked_sites_by_candidate:
                linked_sites_by_candidate[candidate_id].append(site_id)
    return {
        "schema_version": 1,
        "generated_at": generated_at.isoformat(),
        "method": {
            "type": "complete_link_proximity_proposals",
            "radii_m": {level.value: radius for level, radius in CLUSTER_RADII_M.items()},
            "automatic_merge": False,
            "note": (
                "Building, site, and campus labels are review bands, not verified physical "
                "entity assertions. Cross-cluster semantic links remain explicit review links."
            ),
        },
        "summary": {
            "candidate_count": len(ordered),
            "geocoded_candidate_count": geocoded,
            "ungeocoded_candidate_count": len(ordered) - geocoded,
            "unlocated_lead_count": len(unlocated),
            "building_proposal_count": len(buildings),
            "site_proposal_count": len(sites),
            "campus_proposal_count": len(campuses),
            "review_pair_count": len(pair_records),
            "high_score_pair_count": sum(pair["score"] >= 75 for pair in pair_records),
            "existing_project_match_count": sum(
                candidate.possible_match_project_id is not None for candidate in ordered
            ),
            "triple_source_site_proposal_count": triple_source_site_count,
            "operational_probable_site_proposal_count": sum(
                item["status_assessment"]["status"] == "operational_probable"
                for item in priority_sites
            ),
        },
        "candidates": [_candidate_record(candidate) for candidate in ordered],
        "campuses": [
            _serialize_cluster(cluster, candidates_by_id)
            for cluster in sorted(campuses, key=lambda item: item.id)
        ],
        "sites": [
            _serialize_cluster(cluster, candidates_by_id)
            for cluster in sorted(sites, key=lambda item: item.id)
        ],
        "buildings": [
            _serialize_cluster(cluster, candidates_by_id)
            for cluster in sorted(buildings, key=lambda item: item.id)
        ],
        "review_pairs": sorted(
            pair_records,
            key=lambda item: (
                -item["score"],
                item["left_candidate_id"],
                item["right_candidate_id"],
            ),
        ),
        "unlocated_leads": [
            {
                "candidate": _candidate_record(candidate),
                "linked_site_ids": sorted(linked_sites_by_candidate[candidate.id]),
                "requires_human_review": True,
            }
            for candidate in unlocated
        ],
        "priority_sites": priority_sites,
    }
