"""Deterministic, non-mutating claim resolution."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

from france_compute_watch.models import Claim, SourceType

SOURCE_TYPE_SCORES: dict[SourceType, float] = {
    SourceType.PLANNING_DOCUMENT: 30,
    SourceType.REGULATOR_OR_GRID: 28,
    SourceType.GOVERNMENT_OPEN_DATA: 26,
    SourceType.OPERATOR_PRESS_RELEASE: 22,
    SourceType.COMPANY_DOCUMENT: 20,
    SourceType.TRADE_PRESS: 14,
    SourceType.LOCAL_PRESS: 10,
    SourceType.GENERAL_PRESS: 6,
    SourceType.SATELLITE_OBSERVATION: 5,
    SourceType.SOCIAL_MEDIA: 1,
    SourceType.OTHER: 0,
}


@dataclass(frozen=True)
class ScoredClaim:
    """A claim paired with its transparent deterministic score."""

    claim: Claim
    value: Any
    score: float


@dataclass(frozen=True)
class ResolvedValue:
    """A proposed value and all material competing candidates."""

    field_name: str
    best: ScoredClaim | None
    competing: tuple[ScoredClaim, ...]
    has_conflict: bool


def claim_value(claim: Claim) -> Any:
    """Return the most specific populated value field."""
    if claim.value_number is not None:
        return claim.value_number
    if claim.value_date is not None:
        return claim.value_date
    return claim.value_text


def _recency_component(claim: Claim, as_of: date) -> float:
    source_date = _claim_effective_date(claim)
    age_days = max(0, (as_of - source_date).days)
    return max(0.0, 10.0 * (1.0 - (age_days / 1826.0)))


def _claim_effective_date(claim: Claim) -> date:
    if claim.valid_from is not None:
        return claim.valid_from
    if claim.source_document.published_at is not None:
        return claim.source_document.published_at
    retrieved = claim.source_document.retrieved_at
    return retrieved.date() if retrieved is not None else claim.created_at.date()


def score_claim(claim: Claim, *, as_of: date | None = None) -> float:
    """Score a claim using source class, authority, primacy, confidence, recency, and precision."""
    effective_date = as_of or date.today()
    source = claim.source_document
    source_component = SOURCE_TYPE_SCORES.get(source.source_type, 0.0)
    authority_component = max(0.0, min(100.0, source.authority_score))
    primary_component = 15.0 if source.is_primary else 0.0
    confidence_component = max(0.0, min(1.0, claim.confidence)) * 20.0
    recency_component = _recency_component(claim, effective_date)
    precision_component = (
        5.0 if claim.value_number is not None or claim.value_date is not None else 0.0
    )
    return round(
        source_component
        + authority_component
        + primary_component
        + confidence_component
        + recency_component
        + precision_component,
        3,
    )


def _materially_different(left: Any, right: Any) -> bool:
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        baseline = max(abs(float(left)), abs(float(right)), 1.0)
        return abs(float(left) - float(right)) / baseline >= 0.05
    return left != right


def resolve_claims(
    claims: list[Claim], field_name: str, *, as_of: date | None = None
) -> ResolvedValue:
    """Propose a resolved value while retaining every competing claim."""
    candidates = [
        claim
        for claim in claims
        if claim.field_name == field_name and claim_value(claim) is not None
    ]
    earliest_status_date = (
        min(_claim_effective_date(claim) for claim in candidates)
        if field_name == "status" and candidates
        else None
    )
    scored = sorted(
        (
            ScoredClaim(
                claim=claim,
                value=claim_value(claim),
                score=round(
                    score_claim(claim, as_of=as_of)
                    + (
                        min(
                            50.0,
                            (_claim_effective_date(claim) - earliest_status_date).days * 0.05,
                        )
                        if earliest_status_date is not None
                        else 0.0
                    ),
                    3,
                ),
            )
            for claim in candidates
        ),
        key=lambda candidate: (candidate.score, candidate.claim.created_at),
        reverse=True,
    )
    if not scored:
        return ResolvedValue(field_name=field_name, best=None, competing=(), has_conflict=False)
    best = scored[0]
    competing = tuple(candidate for candidate in scored[1:] if candidate.value != best.value)
    has_conflict = any(
        _materially_different(best.value, candidate.value) for candidate in competing
    )
    return ResolvedValue(
        field_name=field_name,
        best=best,
        competing=competing,
        has_conflict=has_conflict,
    )
