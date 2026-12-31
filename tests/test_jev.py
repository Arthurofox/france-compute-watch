"""Offline contract tests for shadow-only TypeSafe Jev candidate triage."""

from __future__ import annotations

import json
from copy import deepcopy
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from typer.testing import CliRunner

from france_compute_watch.cli import app
from france_compute_watch.database import create_database_engine, initialize_database
from france_compute_watch.discovery.jev import (
    DEFAULT_JEV_MODEL,
    JevClient,
    JevError,
    prepare_triage_batch,
    triage_candidates,
    write_audit_json,
)
from france_compute_watch.models import CandidateReviewStatus, Claim, DiscoveryCandidate, Project

runner = CliRunner()
FIXED_NOW = datetime(2026, 9, 30, 12, 0, tzinfo=UTC)


def _candidate(
    *, candidate_id: str, name: str, status: CandidateReviewStatus = CandidateReviewStatus.NEW
) -> DiscoveryCandidate:
    return DiscoveryCandidate(
        id=candidate_id,
        raw_name=name,
        raw_operator="Fictional Compute",
        raw_address="1 Example Avenue",
        raw_city="Example-sur-Seine",
        postal_code="75000",
        latitude=48.85,
        longitude=2.35,
        source_name="fictional-registry",
        source_external_id=candidate_id,
        source_url=f"https://example.invalid/candidates/{candidate_id}",
        source_record_status="listed",
        review_status=status,
    )


def _valid_response() -> dict[str, object]:
    return {
        "model": DEFAULT_JEV_MODEL,
        "answers": {
            "record_kind": {
                "type": "choice",
                "choice": "physical_compute_site",
                "confidence": 0.81,
                "probabilities": {
                    "physical_compute_site": 0.84,
                    "programme_or_announcement": 0.05,
                    "other": 0.03,
                    "insufficient_evidence": 0.08,
                },
            },
            "has_lifecycle_evidence": {"type": "noul", "noul": 0.73},
        },
        "usage": {"input_tokens": 211, "output_tokens": 31},
    }


def test_prepare_triage_batch_selects_status_and_limit_with_atomic_questions(
    db_session: Session,
) -> None:
    db_session.add_all(
        (
            _candidate(candidate_id="new-b", name="Example Beta"),
            _candidate(candidate_id="new-a", name="Example Alpha"),
            _candidate(
                candidate_id="research-a",
                name="Example Research Lead",
                status=CandidateReviewStatus.NEEDS_RESEARCH,
            ),
        )
    )
    db_session.commit()

    batch = prepare_triage_batch(
        db_session, status=CandidateReviewStatus.NEW, limit=1, generated_at=FIXED_NOW
    )

    assert batch["schema_version"] == 1
    assert batch["mode"] == "shadow"
    assert batch["canonical_mutations"] is False
    assert batch["model"] == "jev-1.13.0"
    assert batch["review_status"] == "new"
    assert batch["generated_at"] == "2026-09-30T12:00:00+00:00"
    assert len(batch["candidates"]) == 1
    item = batch["candidates"][0]
    assert item["candidate_id"] == "new-a"
    assert item["state"] == {
        "name": "Example Alpha",
        "operator": "Fictional Compute",
        "address": "1 Example Avenue",
        "city": "Example-sur-Seine",
        "postal_code": "75000",
        "latitude": 48.85,
        "longitude": 2.35,
        "source_name": "fictional-registry",
        "source_record_status": "listed",
    }
    questions = item["questions"]
    assert set(questions) == {"record_kind", "has_lifecycle_evidence"}
    assert questions["record_kind"]["type"] == "choice"
    assert set(questions["record_kind"]["criteria"]) == {
        "physical_compute_site",
        "programme_or_announcement",
        "other",
        "insufficient_evidence",
    }
    assert questions["has_lifecycle_evidence"]["type"] == "noul"
    assert "criteria" in questions["has_lifecycle_evidence"]


def test_prepare_triage_batch_bounds_untrusted_candidate_text(db_session: Session) -> None:
    candidate = _candidate(candidate_id="new-a", name="Example Alpha")
    candidate.raw_address = "A" * 5_000
    db_session.add(candidate)
    db_session.commit()

    batch = prepare_triage_batch(
        db_session, status=CandidateReviewStatus.NEW, limit=1, generated_at=FIXED_NOW
    )

    state = batch["candidates"][0]["state"]
    assert len(state["address"]) < 1_000
    assert state["address"].endswith("[truncated]")


def test_client_reads_key_and_sends_pinned_bounded_authenticated_request(monkeypatch) -> None:
    calls: list[tuple[str, dict[str, object]]] = []

    def fake_request_bytes(url: str, **kwargs: object) -> bytes:
        calls.append((url, kwargs))
        return json.dumps(_valid_response()).encode()

    monkeypatch.setenv("TYPESAFE_API_KEY", "fictional-test-key")
    monkeypatch.setattr("france_compute_watch.discovery.jev.request_bytes", fake_request_bytes)
    result = JevClient.from_environment().evaluate(
        state={"name": "Example Alpha"},
        questions={
            "record_kind": {
                "type": "choice",
                "instructions": "Classify this record.",
                "criteria": {
                    "physical_compute_site": "A physical compute site.",
                    "programme_or_announcement": "A programme or announcement only.",
                    "other": "Not a compute-infrastructure record.",
                    "insufficient_evidence": "The record is too sparse to decide.",
                },
            },
            "has_lifecycle_evidence": {
                "type": "noul",
                "instructions": "Does the record contain lifecycle evidence?",
            },
        },
    )

    assert result == _valid_response()
    url, kwargs = calls[0]
    assert url == "https://api.typesafe.ai/v1/systemone"
    assert kwargs["allowed_hosts"] == {"api.typesafe.ai"}
    assert kwargs["headers"] == {"Authorization": "Bearer fictional-test-key"}
    assert kwargs["timeout"] <= 30
    assert kwargs["max_bytes"] <= 1_000_000
    assert kwargs["attempts"] <= 3
    payload = json.loads(kwargs["data"])
    assert payload["model"] == "jev-1.13.0"


def test_client_rejects_missing_key_and_malformed_or_unpinned_response(monkeypatch) -> None:
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)
    with pytest.raises(JevError, match="TYPESAFE_API_KEY"):
        JevClient.from_environment()

    questions = {
        "record_kind": {
            "type": "choice",
            "instructions": "Classify.",
            "criteria": {
                "physical_compute_site": None,
                "programme_or_announcement": None,
                "other": None,
                "insufficient_evidence": None,
            },
        },
        "has_lifecycle_evidence": {"type": "noul", "instructions": "Evidence?"},
    }
    malformed_responses = []
    missing_answer = _valid_response()
    del missing_answer["answers"]["has_lifecycle_evidence"]
    malformed_responses.append(missing_answer)
    invalid_probability = _valid_response()
    invalid_probability["answers"]["has_lifecycle_evidence"]["noul"] = 1.01
    malformed_responses.append(invalid_probability)
    wrong_model = _valid_response()
    wrong_model["model"] = "jev-latest"
    malformed_responses.append(wrong_model)
    incomplete_distribution = _valid_response()
    del incomplete_distribution["answers"]["record_kind"]["probabilities"]["other"]
    malformed_responses.append(incomplete_distribution)

    monkeypatch.setenv("TYPESAFE_API_KEY", "fictional-test-placeholder")
    for response in malformed_responses:
        monkeypatch.setattr(
            "france_compute_watch.discovery.jev.request_bytes",
            lambda *_args, _response=response, **_kwargs: json.dumps(_response).encode(),
        )
        with pytest.raises(JevError, match="response"):
            JevClient.from_environment().evaluate(
                state={"name": "Example Alpha"}, questions=questions
            )


def test_shadow_triage_preserves_probabilities_and_does_not_mutate_database(
    db_session: Session,
) -> None:
    candidate = _candidate(candidate_id="new-a", name="Example Alpha")
    db_session.add_all(
        (candidate, Project(canonical_name="Existing Example Campus", operator_name="Fictional"))
    )
    db_session.commit()
    before = deepcopy(
        (
            candidate.review_status,
            candidate.possible_match_project_id,
            candidate.dedupe_score,
            candidate.review_notes,
        )
    )
    project_count = db_session.scalar(select(func.count()).select_from(Project))
    claim_count = db_session.scalar(select(func.count()).select_from(Claim))

    class FakeClient:
        model = DEFAULT_JEV_MODEL

        def evaluate(self, *, state, questions):
            return _valid_response()

    audit = triage_candidates(
        db_session,
        client=FakeClient(),
        status=CandidateReviewStatus.NEW,
        limit=10,
        generated_at=FIXED_NOW,
    )

    db_session.expire_all()
    persisted = db_session.get(DiscoveryCandidate, "new-a")
    assert persisted is not None
    assert (
        persisted.review_status,
        persisted.possible_match_project_id,
        persisted.dedupe_score,
        persisted.review_notes,
    ) == before
    assert db_session.scalar(select(func.count()).select_from(Project)) == project_count
    assert db_session.scalar(select(func.count()).select_from(Claim)) == claim_count
    assert audit["candidates"][0]["response"] == _valid_response()


def test_audit_writer_refuses_to_overwrite_existing_file(tmp_path: Path) -> None:
    output = tmp_path / "triage" / "audit.json"
    audit = {
        "schema_version": 1,
        "mode": "shadow",
        "canonical_mutations": False,
        "model": DEFAULT_JEV_MODEL,
        "generated_at": FIXED_NOW.isoformat(),
        "review_status": "new",
        "candidates": [],
    }
    write_audit_json(output, audit)
    assert json.loads(output.read_text()) == audit
    assert output.read_bytes().endswith(b"\n")
    with pytest.raises(JevError, match="already exists"):
        write_audit_json(output, audit)


def test_cli_prepare_only_needs_no_key_or_network_and_keeps_candidate_unchanged(
    tmp_path: Path, monkeypatch
) -> None:
    database_path = tmp_path / "watch.db"
    output_path = tmp_path / "jev" / "prepared.json"
    monkeypatch.setenv("FCW_DB_PATH", str(database_path))
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)
    engine = create_database_engine(database_path)
    initialize_database(engine)
    with Session(engine) as session:
        session.add(_candidate(candidate_id="new-a", name="Example Alpha"))
        session.commit()
    engine.dispose()
    monkeypatch.setattr(
        "france_compute_watch.discovery.jev.request_bytes",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("prepare-only must not call network")
        ),
    )

    result = runner.invoke(
        app,
        [
            "triage-candidates",
            "--prepare-only",
            "--status",
            "new",
            "--limit",
            "1",
            "--as-of",
            "2026-09-30T12:00:00+00:00",
            "--output",
            str(output_path),
        ],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(output_path.read_text())
    assert payload["mode"] == "shadow"
    assert payload["canonical_mutations"] is False
    assert "response" not in payload["candidates"][0]
    assert "No canonical" in result.output


def test_cli_refuses_existing_output_before_live_network(tmp_path: Path, monkeypatch) -> None:
    database_path = tmp_path / "watch.db"
    output_path = tmp_path / "existing.json"
    output_path.write_text("{}", encoding="utf-8")
    monkeypatch.setenv("FCW_DB_PATH", str(database_path))
    monkeypatch.setenv("TYPESAFE_API_KEY", "fictional-test-key")
    engine = create_database_engine(database_path)
    initialize_database(engine)
    with Session(engine) as session:
        session.add(_candidate(candidate_id="new-a", name="Example Alpha"))
        session.commit()
    engine.dispose()
    monkeypatch.setattr(
        "france_compute_watch.discovery.jev.request_bytes",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError("existing output must fail before live network")
        ),
    )

    result = runner.invoke(
        app,
        [
            "triage-candidates",
            "--status",
            "new",
            "--limit",
            "1",
            "--output",
            str(output_path),
        ],
    )

    assert result.exit_code == 1
    assert "already exists" in result.output
