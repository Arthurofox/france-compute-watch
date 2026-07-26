"""Hash-bound, all-or-nothing application of candidate review decisions."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from france_compute_watch.models import CandidateReviewStatus, DiscoveryCandidate, Project
from france_compute_watch.normalization import candidate_deduplication_key
from france_compute_watch.safe_io import UnsafeFileError, read_regular_file

MAX_REVIEW_MANIFEST_BYTES = 5 * 1024 * 1024
MAX_SOURCE_REPORT_BYTES = 25 * 1024 * 1024
ReviewTargetStatus = Literal["validated", "probable_duplicate", "needs_research", "rejected"]


class CandidateReviewDecisionError(ValueError):
    """Raised when a review manifest cannot be safely or consistently applied."""


class ProjectReviewKey(BaseModel):
    """Stable canonical-project identity used across database rebuilds."""

    model_config = ConfigDict(extra="forbid")

    canonical_name: str = Field(min_length=1, max_length=300)
    operator_name: str | None = None
    municipality: str | None = None

    @field_validator("canonical_name")
    @classmethod
    def canonical_name_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("canonical_name must not be blank")
        return value


class CandidateReviewDecision(BaseModel):
    """One explicit analyst decision for one stable source record."""

    model_config = ConfigDict(extra="forbid")

    candidate_id: str | None = Field(default=None, max_length=36)
    source_name: str = Field(min_length=1, max_length=100)
    source_external_id: str = Field(min_length=1, max_length=200)
    disposition: str = Field(min_length=1, max_length=200)
    review_status: ReviewTargetStatus
    possible_match_project_id: str | None = Field(max_length=36)
    possible_match_project: ProjectReviewKey | None = None
    review_notes: str = Field(min_length=1, max_length=20_000)

    @field_validator(
        "candidate_id",
        "source_name",
        "source_external_id",
        "disposition",
        "possible_match_project_id",
        "review_notes",
    )
    @classmethod
    def strings_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("value must not be blank")
        return value

    @model_validator(mode="after")
    def target_matches_status(self) -> CandidateReviewDecision:
        has_target = bool(self.possible_match_project_id or self.possible_match_project)
        if self.disposition in {"link_duplicate", "link_existing"} and (
            self.review_status != "probable_duplicate"
        ):
            raise ValueError(f"{self.disposition} requires probable_duplicate review_status")
        if self.review_status == "probable_duplicate" and not has_target:
            raise ValueError("probable_duplicate requires a canonical project target")
        if self.review_status in {"needs_research", "rejected"} and has_target:
            raise ValueError(f"{self.review_status} must not name a project target")
        return self


class CandidateReviewManifest(BaseModel):
    """Versioned review-decision envelope bound to its source report bytes."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1]
    source_report_path: Path
    source_report_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    decisions: list[CandidateReviewDecision] = Field(min_length=1)

    @field_validator("source_report_path")
    @classmethod
    def source_report_path_must_name_a_file(cls, value: Path) -> Path:
        if not str(value).strip() or value == Path("."):
            raise ValueError("source_report_path must not be blank")
        return value


@dataclass(frozen=True)
class CandidateReviewSummary:
    """Counts returned after validating and applying one decision manifest."""

    decisions_read: int
    candidates_updated: int
    candidates_unchanged: int
    dry_run: bool = False


@dataclass(frozen=True)
class _ResolvedDecision:
    decision: CandidateReviewDecision
    candidate: DiscoveryCandidate
    project_id: str | None


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise CandidateReviewDecisionError(
                f"Review manifest contains duplicate JSON key: {key}"
            )
        result[key] = value
    return result


def _load_manifest(path: Path) -> CandidateReviewManifest:
    try:
        content = read_regular_file(
            path,
            max_bytes=MAX_REVIEW_MANIFEST_BYTES,
            label="candidate review manifest",
        )
        raw = json.loads(content, object_pairs_hook=_reject_duplicate_keys)
        return CandidateReviewManifest.model_validate(raw)
    except CandidateReviewDecisionError:
        raise
    except (OSError, UnsafeFileError) as error:
        raise CandidateReviewDecisionError(
            f"Could not read review manifest {path}: {error}"
        ) from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise CandidateReviewDecisionError(
            f"Invalid review manifest JSON in {path}: {error}"
        ) from error
    except ValidationError as error:
        raise CandidateReviewDecisionError(f"Invalid review manifest {path}: {error}") from error


def _verify_report(manifest: CandidateReviewManifest) -> None:
    try:
        report = read_regular_file(
            manifest.source_report_path,
            max_bytes=MAX_SOURCE_REPORT_BYTES,
            label="candidate review source report",
        )
    except (OSError, UnsafeFileError) as error:
        raise CandidateReviewDecisionError(
            f"Could not read bound source report {manifest.source_report_path}: {error}"
        ) from error
    observed_hash = hashlib.sha256(report).hexdigest()
    if observed_hash != manifest.source_report_sha256:
        raise CandidateReviewDecisionError("Bound source report hash does not match the manifest")


def _validate_unique_decisions(decisions: list[CandidateReviewDecision]) -> None:
    source_keys: set[tuple[str, str]] = set()
    candidate_ids: set[str] = set()
    for decision in decisions:
        source_key = decision.source_name, decision.source_external_id
        if source_key in source_keys:
            raise CandidateReviewDecisionError(
                "Duplicate decision for candidate source identity "
                f"{decision.source_name}:{decision.source_external_id}"
            )
        source_keys.add(source_key)
        if decision.candidate_id is not None:
            if decision.candidate_id in candidate_ids:
                raise CandidateReviewDecisionError(
                    f"Duplicate decision candidate_id: {decision.candidate_id}"
                )
            candidate_ids.add(decision.candidate_id)


def _resolve_candidate(session: Session, decision: CandidateReviewDecision) -> DiscoveryCandidate:
    candidate = session.scalar(
        select(DiscoveryCandidate).where(
            DiscoveryCandidate.source_name == decision.source_name,
            DiscoveryCandidate.source_external_id == decision.source_external_id,
        )
    )
    if candidate is None:
        raise CandidateReviewDecisionError(
            "Candidate does not exist for source identity "
            f"{decision.source_name}:{decision.source_external_id}"
        )
    if decision.candidate_id is not None and decision.candidate_id != candidate.id:
        raise CandidateReviewDecisionError(
            f"Decision candidate_id does not match the stable candidate identity for {candidate.id}"
        )
    return candidate


def _project_from_id(session: Session, project_id: str | None) -> Project | None:
    if project_id is None:
        return None
    project = session.get(Project, project_id)
    if project is None:
        raise CandidateReviewDecisionError(f"Project does not exist: {project_id}")
    return project


def _project_from_key(session: Session, key: ProjectReviewKey | None) -> Project | None:
    if key is None:
        return None
    target = candidate_deduplication_key(
        key.operator_name,
        key.municipality,
        key.canonical_name,
    )
    matches = [
        project
        for project in session.scalars(select(Project)).all()
        if candidate_deduplication_key(
            project.operator_name,
            project.municipality,
            project.canonical_name,
        )
        == target
    ]
    if not matches:
        raise CandidateReviewDecisionError(
            "Project does not exist for stable key "
            f"{key.canonical_name!r}/{key.operator_name!r}/{key.municipality!r}"
        )
    if len(matches) > 1:
        raise CandidateReviewDecisionError(
            "Project stable key is ambiguous: "
            f"{key.canonical_name!r}/{key.operator_name!r}/{key.municipality!r}"
        )
    return matches[0]


def _resolve_project_id(session: Session, decision: CandidateReviewDecision) -> str | None:
    project_by_id = _project_from_id(session, decision.possible_match_project_id)
    project_by_key = _project_from_key(session, decision.possible_match_project)
    if (
        project_by_id is not None
        and project_by_key is not None
        and project_by_id.id != project_by_key.id
    ):
        raise CandidateReviewDecisionError(
            "possible_match_project_id and possible_match_project stable key disagree"
        )
    project = project_by_key or project_by_id
    return project.id if project is not None else None


def _resolve_decisions(
    session: Session, decisions: list[CandidateReviewDecision]
) -> list[_ResolvedDecision]:
    resolved: list[_ResolvedDecision] = []
    for decision in decisions:
        resolved.append(
            _ResolvedDecision(
                decision=decision,
                candidate=_resolve_candidate(session, decision),
                project_id=_resolve_project_id(session, decision),
            )
        )
    return resolved


def apply_candidate_reviews(
    session: Session, manifest_path: Path, *, dry_run: bool = False
) -> CandidateReviewSummary:
    """Apply exact queue fields without creating, deleting, or promoting evidence records."""
    manifest = _load_manifest(manifest_path)
    _verify_report(manifest)
    _validate_unique_decisions(manifest.decisions)
    resolved = _resolve_decisions(session, manifest.decisions)

    updated = 0
    unchanged = 0
    transaction = session.begin_nested()
    try:
        for item in resolved:
            decision = item.decision
            candidate = item.candidate
            target_status = CandidateReviewStatus(decision.review_status)
            if (
                candidate.review_status == target_status
                and candidate.possible_match_project_id == item.project_id
                and candidate.review_notes == decision.review_notes
            ):
                unchanged += 1
                continue
            candidate.review_status = target_status
            candidate.possible_match_project_id = item.project_id
            candidate.review_notes = decision.review_notes
            updated += 1
        session.flush()
        if dry_run:
            transaction.rollback()
        else:
            transaction.commit()
    except Exception:
        transaction.rollback()
        raise

    return CandidateReviewSummary(
        decisions_read=len(resolved),
        candidates_updated=updated,
        candidates_unchanged=unchanged,
        dry_run=dry_run,
    )
