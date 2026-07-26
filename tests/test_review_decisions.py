"""Offline tests for hash-bound batch candidate review decisions."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from typer.testing import CliRunner

from france_compute_watch.cli import app
from france_compute_watch.database import create_database_engine, initialize_database
from france_compute_watch.discovery.review_decisions import (
    CandidateReviewDecisionError,
    apply_candidate_reviews,
)
from france_compute_watch.models import (
    CandidateSnapshot,
    Claim,
    DiscoveryCandidate,
    Project,
    SourceDocument,
)


def _seed_review_records(
    session: Session,
) -> tuple[DiscoveryCandidate, DiscoveryCandidate, Project]:
    project = Project(id="00000000-0000-0000-0000-000000000001", canonical_name="Example Campus")
    first = DiscoveryCandidate(
        id="00000000-0000-0000-0000-000000000011",
        raw_name="Example Candidate One",
        source_name="fictional-registry",
        source_external_id="candidate-one",
        source_url="https://example.invalid/candidates/one",
    )
    second = DiscoveryCandidate(
        id="00000000-0000-0000-0000-000000000012",
        raw_name="Example Candidate Two",
        source_name="fictional-registry",
        source_external_id="candidate-two",
        source_url="https://example.invalid/candidates/two",
    )
    session.add_all((project, first, second))
    session.commit()
    return first, second, project


def _write_manifest(
    tmp_path: Path,
    decisions: list[dict[str, object]],
    *,
    report_content: bytes = b"# Fictional candidate review\n",
) -> tuple[Path, Path]:
    report_path = tmp_path / "review.md"
    report_path.write_bytes(report_content)
    manifest_path = tmp_path / "decisions.json"
    manifest_path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "source_report_path": str(report_path),
                "source_report_sha256": hashlib.sha256(report_content).hexdigest(),
                "decisions": decisions,
            }
        ),
        encoding="utf-8",
    )
    return manifest_path, report_path


def _decision(
    candidate: DiscoveryCandidate,
    *,
    review_status: str = "validated",
    possible_match_project_id: str | None = None,
    possible_match_project: dict[str, str | None] | None = None,
) -> dict[str, object]:
    return {
        "candidate_id": None,
        "source_name": candidate.source_name,
        "source_external_id": candidate.source_external_id,
        "disposition": "confirmed review outcome",
        "review_status": review_status,
        "possible_match_project_id": possible_match_project_id,
        "possible_match_project": possible_match_project,
        "review_notes": "Reviewed against the fictional source report.",
    }


def _table_counts(session: Session) -> tuple[int, int, int, int, int]:
    return (
        session.scalar(select(func.count()).select_from(Project)) or 0,
        session.scalar(select(func.count()).select_from(SourceDocument)) or 0,
        session.scalar(select(func.count()).select_from(Claim)) or 0,
        session.scalar(select(func.count()).select_from(DiscoveryCandidate)) or 0,
        session.scalar(select(func.count()).select_from(CandidateSnapshot)) or 0,
    )


def test_apply_candidate_reviews_is_exact_idempotent_and_noncanonical(
    db_session: Session, tmp_path: Path
) -> None:
    first, second, project = _seed_review_records(db_session)
    before_counts = _table_counts(db_session)
    manifest_path, _ = _write_manifest(
        tmp_path,
        [
            _decision(first),
            _decision(
                second,
                review_status="probable_duplicate",
                possible_match_project={
                    "canonical_name": project.canonical_name,
                    "operator_name": project.operator_name,
                    "municipality": project.municipality,
                },
            ),
        ],
    )

    initial = apply_candidate_reviews(db_session, manifest_path)
    repeated = apply_candidate_reviews(db_session, manifest_path)

    db_session.refresh(first)
    db_session.refresh(second)
    assert initial.decisions_read == 2
    assert initial.candidates_updated == 2
    assert initial.candidates_unchanged == 0
    assert repeated.candidates_updated == 0
    assert repeated.candidates_unchanged == 2
    assert first.review_status.value == "validated"
    assert first.possible_match_project_id is None
    assert first.review_notes == "Reviewed against the fictional source report."
    assert second.review_status.value == "probable_duplicate"
    assert second.possible_match_project_id == project.id
    assert _table_counts(db_session) == before_counts


def test_apply_candidate_reviews_dry_run_rolls_back_only_review_changes(
    db_session: Session, tmp_path: Path
) -> None:
    first, _, _ = _seed_review_records(db_session)
    manifest_path, _ = _write_manifest(tmp_path, [_decision(first)])

    summary = apply_candidate_reviews(db_session, manifest_path, dry_run=True)

    db_session.refresh(first)
    assert summary.dry_run is True
    assert summary.candidates_updated == 1
    assert first.review_status.value == "new"
    assert first.review_notes is None


def test_apply_candidate_reviews_rejects_tampered_bound_report(
    db_session: Session, tmp_path: Path
) -> None:
    first, _, _ = _seed_review_records(db_session)
    manifest_path, report_path = _write_manifest(tmp_path, [_decision(first)])
    report_path.write_text("tampered", encoding="utf-8")

    with pytest.raises(CandidateReviewDecisionError, match="hash"):
        apply_candidate_reviews(db_session, manifest_path)


def test_apply_candidate_reviews_rejects_duplicate_candidate_decisions(
    db_session: Session, tmp_path: Path
) -> None:
    first, _, _ = _seed_review_records(db_session)
    manifest_path, _ = _write_manifest(tmp_path, [_decision(first), _decision(first)])

    with pytest.raises(CandidateReviewDecisionError, match="Duplicate decision"):
        apply_candidate_reviews(db_session, manifest_path)


def test_apply_candidate_reviews_rejects_missing_candidate_without_partial_update(
    db_session: Session, tmp_path: Path
) -> None:
    first, _, _ = _seed_review_records(db_session)
    missing = _decision(first)
    missing["candidate_id"] = None
    missing["source_external_id"] = "missing-source-record"
    manifest_path, _ = _write_manifest(tmp_path, [_decision(first), missing])

    with pytest.raises(CandidateReviewDecisionError, match="Candidate does not exist"):
        apply_candidate_reviews(db_session, manifest_path)

    db_session.refresh(first)
    assert first.review_status.value == "new"


def test_apply_candidate_reviews_rejects_wrong_source_identity(
    db_session: Session, tmp_path: Path
) -> None:
    first, _, _ = _seed_review_records(db_session)
    wrong_identity = _decision(first)
    wrong_identity["source_external_id"] = "different-source-record"
    manifest_path, _ = _write_manifest(tmp_path, [wrong_identity])

    with pytest.raises(CandidateReviewDecisionError, match="identity"):
        apply_candidate_reviews(db_session, manifest_path)


def test_apply_candidate_reviews_rejects_wrong_optional_candidate_id(
    db_session: Session, tmp_path: Path
) -> None:
    first, _, _ = _seed_review_records(db_session)
    wrong_id = _decision(first)
    wrong_id["candidate_id"] = "00000000-0000-0000-0000-000000000099"
    manifest_path, _ = _write_manifest(tmp_path, [wrong_id])

    with pytest.raises(CandidateReviewDecisionError, match="candidate_id"):
        apply_candidate_reviews(db_session, manifest_path)


def test_apply_candidate_reviews_rejects_missing_duplicate_project_target(
    db_session: Session, tmp_path: Path
) -> None:
    first, _, _ = _seed_review_records(db_session)
    manifest_path, _ = _write_manifest(
        tmp_path,
        [
            _decision(
                first,
                review_status="probable_duplicate",
                possible_match_project_id="00000000-0000-0000-0000-000000000099",
            )
        ],
    )

    with pytest.raises(CandidateReviewDecisionError, match="Project does not exist"):
        apply_candidate_reviews(db_session, manifest_path)


@pytest.mark.parametrize("review_status", ["needs_research", "rejected"])
def test_only_probable_duplicates_may_target_a_project(
    db_session: Session, tmp_path: Path, review_status: str
) -> None:
    first, _, project = _seed_review_records(db_session)
    manifest_path, _ = _write_manifest(
        tmp_path,
        [
            _decision(
                first,
                review_status=review_status,
                possible_match_project={
                    "canonical_name": project.canonical_name,
                    "operator_name": project.operator_name,
                    "municipality": project.municipality,
                },
            )
        ],
    )

    with pytest.raises(CandidateReviewDecisionError, match="must not name a project"):
        apply_candidate_reviews(db_session, manifest_path)


def test_validated_candidate_may_link_to_stable_canonical_project(
    db_session: Session, tmp_path: Path
) -> None:
    first, _, project = _seed_review_records(db_session)
    manifest_path, _ = _write_manifest(
        tmp_path,
        [
            _decision(
                first,
                possible_match_project={
                    "canonical_name": project.canonical_name,
                    "operator_name": project.operator_name,
                    "municipality": project.municipality,
                },
            )
        ],
    )

    apply_candidate_reviews(db_session, manifest_path)

    db_session.refresh(first)
    assert first.review_status.value == "validated"
    assert first.possible_match_project_id == project.id


def test_stable_project_key_rejects_ambiguous_normalized_matches(
    db_session: Session, tmp_path: Path
) -> None:
    first, _, project = _seed_review_records(db_session)
    db_session.add(
        Project(
            id="00000000-0000-0000-0000-000000000002",
            canonical_name="Example  Campus",
        )
    )
    db_session.commit()
    manifest_path, _ = _write_manifest(
        tmp_path,
        [
            _decision(
                first,
                review_status="probable_duplicate",
                possible_match_project={
                    "canonical_name": project.canonical_name,
                    "operator_name": project.operator_name,
                    "municipality": project.municipality,
                },
            )
        ],
    )

    with pytest.raises(CandidateReviewDecisionError, match="stable key is ambiguous"):
        apply_candidate_reviews(db_session, manifest_path)

    db_session.refresh(first)
    assert first.review_status.value == "new"


def test_explicit_link_disposition_requires_probable_duplicate_status(
    db_session: Session, tmp_path: Path
) -> None:
    first, _, project = _seed_review_records(db_session)
    decision = _decision(
        first,
        possible_match_project={
            "canonical_name": project.canonical_name,
            "operator_name": project.operator_name,
            "municipality": project.municipality,
        },
    )
    decision["disposition"] = "link_existing"
    manifest_path, _ = _write_manifest(tmp_path, [decision])

    with pytest.raises(CandidateReviewDecisionError, match="requires probable_duplicate"):
        apply_candidate_reviews(db_session, manifest_path)


def test_explicit_project_id_must_agree_with_stable_project_key(
    db_session: Session, tmp_path: Path
) -> None:
    first, _, project = _seed_review_records(db_session)
    different_project = Project(
        id="00000000-0000-0000-0000-000000000002",
        canonical_name="Different Example Campus",
    )
    db_session.add(different_project)
    db_session.commit()
    manifest_path, _ = _write_manifest(
        tmp_path,
        [
            _decision(
                first,
                review_status="probable_duplicate",
                possible_match_project_id=different_project.id,
                possible_match_project={
                    "canonical_name": project.canonical_name,
                    "operator_name": project.operator_name,
                    "municipality": project.municipality,
                },
            )
        ],
    )

    with pytest.raises(CandidateReviewDecisionError, match="disagree"):
        apply_candidate_reviews(db_session, manifest_path)


def test_apply_candidate_reviews_cli_supports_dry_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    database_path = tmp_path / "watch.db"
    monkeypatch.setenv("FCW_DB_PATH", str(database_path))
    engine = create_database_engine(database_path)
    initialize_database(engine)
    with Session(engine) as session:
        first, _, _ = _seed_review_records(session)
        manifest_path, _ = _write_manifest(tmp_path, [_decision(first)])

    result = CliRunner().invoke(
        app,
        ["apply-candidate-reviews", str(manifest_path), "--dry-run"],
    )

    assert result.exit_code == 0, result.output
    assert "Decisions read" in result.output
    assert "no changes were saved" in result.output
    with Session(engine) as session:
        candidate = session.scalar(
            select(DiscoveryCandidate).where(
                DiscoveryCandidate.source_external_id == "candidate-one"
            )
        )
        assert candidate is not None
        assert candidate.review_status.value == "new"
    engine.dispose()
