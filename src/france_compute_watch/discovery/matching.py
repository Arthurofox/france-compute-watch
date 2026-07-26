"""Transparent, review-only matching for source candidates and canonical projects."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from sqlalchemy import select
from sqlalchemy.orm import Session

from france_compute_watch.models import CandidateReviewStatus, DiscoveryCandidate, Project
from france_compute_watch.normalization import (
    normalize_municipality,
    normalize_operator_family,
    normalize_text,
)


@dataclass(frozen=True)
class SiteMatchScore:
    """Explainable score following the discovery review rubric."""

    score: float
    distance_m: float | None
    operator_match: bool
    name_similarity: float
    site_code_match: bool
    address_or_postal_match: bool
    explanation: str


@dataclass(frozen=True)
class CandidatePair:
    """A non-destructive possible match between two source records."""

    left: DiscoveryCandidate
    right: DiscoveryCandidate
    match: SiteMatchScore
    conflicts: tuple[str, ...]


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


def _postal_code(value: str | None) -> str | None:
    if not value:
        return None
    match = re.search(r"\b(?:0[1-9]|[1-8]\d|9[0-5]|2[ABab])\d{3}\b", value)
    return match.group(0).upper() if match else None


def _site_codes(value: str) -> set[str]:
    """Extract operator-style facility codes without mistaking bare postal numbers."""
    normalized = value.upper()
    direct_matches = re.findall(
        r"\b([A-Z]{2,5})[-_\s]?(\d{1,3})([A-Z]?)\b",
        normalized,
    )
    direct_codes = {f"{prefix}{int(number)}{suffix}" for prefix, number, suffix in direct_matches}
    slash_matches = re.findall(
        r"\b([A-Z]{2,5})[-_\s]?(\d{1,3}[A-Z]?(?:\s*/\s*\d{1,3}[A-Z]?)+)\b",
        normalized,
    )
    slash_codes = {
        f"{prefix}{int(number)}{suffix}"
        for prefix, sequence in slash_matches
        for token in re.split(r"\s*/\s*", sequence)
        for number, suffix in [re.fullmatch(r"(\d{1,3})([A-Z]?)", token).groups()]
    }
    range_matches = re.findall(
        r"\b([A-Z]{2,5})[-_\s]?(\d{1,3})([A-Z]?)\s*[-–]\s*"
        r"(?:([A-Z]{2,5})[-_\s]?)?(\d{1,3})([A-Z]?)\b",
        normalized,
    )
    range_codes = {
        f"{prefix}{number}{start_suffix}"
        for prefix, start, start_suffix, end_prefix, end, end_suffix in range_matches
        if (not end_prefix or end_prefix == prefix)
        and start_suffix == end_suffix
        and 0 <= int(end) - int(start) <= 50
        for number in range(int(start), int(end) + 1)
    }
    return direct_codes | slash_codes | range_codes


def site_code_conflict(
    left_name: str,
    left_operator: str | None,
    right_name: str,
    right_operator: str | None,
) -> bool:
    """Return whether both names expose disjoint, non-operator facility codes."""
    operator_codes = _site_codes(left_operator or "").union(_site_codes(right_operator or ""))
    left_codes = _site_codes(left_name).difference(operator_codes)
    right_codes = _site_codes(right_name).difference(operator_codes)
    return bool(left_codes and right_codes and left_codes.isdisjoint(right_codes))


def site_match_score(
    *,
    left_name: str,
    left_operator: str | None,
    left_address: str | None,
    left_postal_code: str | None,
    left_latitude: float | None,
    left_longitude: float | None,
    right_name: str,
    right_operator: str | None,
    right_address: str | None,
    right_postal_code: str | None,
    right_latitude: float | None,
    right_longitude: float | None,
) -> SiteMatchScore:
    """Score one possible site match without merging either record."""
    distance = _distance_m(
        left_latitude,
        left_longitude,
        right_latitude,
        right_longitude,
    )
    geo_match = distance is not None and distance < 150
    left_company = normalize_operator_family(left_operator)
    right_company = normalize_operator_family(right_operator)
    operator_match = bool(left_company and left_company == right_company)
    if not operator_match and not right_company and left_company:
        operator_match = f" {left_company} " in f" {normalize_text(right_name)} "
    if not operator_match and not left_company and right_company:
        operator_match = f" {right_company} " in f" {normalize_text(left_name)} "
    name_similarity = SequenceMatcher(
        None, normalize_text(left_name), normalize_text(right_name)
    ).ratio()
    shared_site_codes = _site_codes(left_name).intersection(_site_codes(right_name))
    operator_codes = _site_codes(left_operator or "").union(_site_codes(right_operator or ""))
    site_code_match = bool(shared_site_codes.difference(operator_codes))
    name_signal = name_similarity >= 0.85 or site_code_match

    normalized_left_address = normalize_text(left_address)
    normalized_right_address = normalize_text(right_address)
    address_match = bool(
        normalized_left_address
        and normalized_right_address
        and normalized_left_address == normalized_right_address
    )
    left_postal = _postal_code(left_postal_code) or _postal_code(left_address)
    right_postal = _postal_code(right_postal_code) or _postal_code(right_address)
    postal_match = bool(left_postal and left_postal == right_postal)
    address_or_postal_match = address_match or postal_match

    score = float(
        (40 if geo_match else 0)
        + (25 if operator_match else 0)
        + (20 if name_signal else 0)
        + (15 if address_or_postal_match else 0)
    )
    distance_label = f"{distance:.0f} m" if distance is not None else "unknown"
    operator_label = "matches" if operator_match else "differs/missing"
    name_label = (
        "site code matches" if site_code_match else f"name similarity {name_similarity:.0%}"
    )
    explanation = (
        f"distance {distance_label}; operator {operator_label}; "
        f"{name_label}; address/postal "
        f"{'matches' if address_or_postal_match else 'differs/missing'}"
    )
    return SiteMatchScore(
        score=score,
        distance_m=distance,
        operator_match=operator_match,
        name_similarity=name_similarity,
        site_code_match=site_code_match,
        address_or_postal_match=address_or_postal_match,
        explanation=explanation,
    )


def candidate_pair_score(left: DiscoveryCandidate, right: DiscoveryCandidate) -> SiteMatchScore:
    return site_match_score(
        left_name=left.raw_name,
        left_operator=left.raw_operator,
        left_address=left.raw_address,
        left_postal_code=left.postal_code,
        left_latitude=left.latitude,
        left_longitude=left.longitude,
        right_name=right.raw_name,
        right_operator=right.raw_operator,
        right_address=right.raw_address,
        right_postal_code=right.postal_code,
        right_latitude=right.latitude,
        right_longitude=right.longitude,
    )


def candidate_project_score(candidate: DiscoveryCandidate, project: Project) -> SiteMatchScore:
    return site_match_score(
        left_name=candidate.raw_name,
        left_operator=candidate.raw_operator,
        left_address=candidate.raw_address,
        left_postal_code=candidate.postal_code,
        left_latitude=candidate.latitude,
        left_longitude=candidate.longitude,
        right_name=project.canonical_name,
        right_operator=project.operator_name,
        right_address=project.address,
        right_postal_code=None,
        right_latitude=project.latitude,
        right_longitude=project.longitude,
    )


def _candidate_project_has_postal_conflict(
    candidate: DiscoveryCandidate,
    project: Project,
    match: SiteMatchScore,
) -> bool:
    """Reject incompatible postal evidence unless close coordinates override it."""
    candidate_postal = _postal_code(candidate.postal_code) or _postal_code(candidate.raw_address)
    project_postal = _postal_code(project.address)
    postal_conflict = bool(
        candidate_postal and project_postal and candidate_postal != project_postal
    )
    has_close_coordinates = match.distance_m is not None and match.distance_m < 150
    return postal_conflict and not has_close_coordinates and not match.site_code_match


def _candidate_project_has_site_code_conflict(
    candidate: DiscoveryCandidate,
    project: Project,
) -> bool:
    return site_code_conflict(
        candidate.raw_name,
        candidate.raw_operator,
        project.canonical_name,
        project.operator_name,
    )


def refresh_project_matches(session: Session) -> int:
    """Store project hints for new candidates without changing analyst decisions."""
    candidates = list(
        session.scalars(
            select(DiscoveryCandidate).where(
                DiscoveryCandidate.review_status == CandidateReviewStatus.NEW
            )
        ).all()
    )
    projects = list(session.scalars(select(Project)).all())
    matched = 0
    for candidate in candidates:
        project_scores = (
            (candidate_project_score(candidate, project), project) for project in projects
        )
        scored = sorted(
            (
                (match, project)
                for match, project in project_scores
                if not _candidate_project_has_postal_conflict(candidate, project, match)
                and not _candidate_project_has_site_code_conflict(candidate, project)
            ),
            key=lambda item: (-item[0].score, item[1].canonical_name),
        )
        best = scored[0] if scored else None
        if best and best[0].score >= 45:
            candidate.dedupe_score = best[0].score
            candidate.possible_match_project_id = best[1].id
            matched += 1
        else:
            candidate.dedupe_score = None
            candidate.possible_match_project_id = None
    session.flush()
    return matched


def _candidate_pair_conflicts(
    left: DiscoveryCandidate,
    right: DiscoveryCandidate,
    match: SiteMatchScore,
) -> tuple[str, ...]:
    conflicts: list[str] = []
    left_postal = _postal_code(left.postal_code) or _postal_code(left.raw_address)
    right_postal = _postal_code(right.postal_code) or _postal_code(right.raw_address)
    if left_postal and right_postal and left_postal != right_postal:
        conflicts.append("postal_code_conflict")
    if site_code_conflict(
        left.raw_name,
        left.raw_operator,
        right.raw_name,
        right.raw_operator,
    ):
        conflicts.append("facility_code_conflict")
    left_municipality = normalize_municipality(left.raw_city)
    right_municipality = normalize_municipality(right.raw_city)
    if left_municipality and right_municipality and left_municipality != right_municipality:
        conflicts.append("municipality_conflict")
    if match.distance_m is not None and match.distance_m > 500:
        conflicts.append("coordinate_conflict")
    return tuple(conflicts)


def candidate_pairs(
    session: Session, *, threshold: float = 45, cross_source_only: bool = True
) -> list[CandidatePair]:
    """Return deterministic candidate pairs at or above a review threshold."""
    candidates = list(
        session.scalars(
            select(DiscoveryCandidate).order_by(
                DiscoveryCandidate.source_name,
                DiscoveryCandidate.source_external_id,
            )
        ).all()
    )
    pairs: list[CandidatePair] = []
    for index, left in enumerate(candidates):
        for right in candidates[index + 1 :]:
            if cross_source_only and left.source_name == right.source_name:
                continue
            match = candidate_pair_score(left, right)
            if match.score >= threshold:
                pairs.append(
                    CandidatePair(
                        left=left,
                        right=right,
                        match=match,
                        conflicts=_candidate_pair_conflicts(left, right, match),
                    )
                )
    return sorted(
        pairs,
        key=lambda pair: (
            -pair.match.score,
            pair.left.source_name,
            pair.left.source_external_id,
            pair.right.source_name,
            pair.right.source_external_id,
        ),
    )
