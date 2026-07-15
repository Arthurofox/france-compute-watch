"""Tests for robust, repeatable, and transactional CSV imports."""

from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from france_compute_watch.importers.csv_importer import CsvImportError, import_projects_csv
from france_compute_watch.models import Claim, Project, ProjectAlias, ProjectStatus, SourceDocument
from france_compute_watch.resolution import resolve_claims


def table_count(session: Session, model: type[object]) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


def test_import_creates_evidence_and_is_idempotent(
    db_session: Session, fictional_csv_path: Path
) -> None:
    first = import_projects_csv(db_session, fictional_csv_path)
    assert first.rows_read == 1
    assert first.projects_created == 1
    assert first.sources_created == 1
    assert first.claims_created >= 8
    assert table_count(db_session, Project) == 1
    assert table_count(db_session, SourceDocument) == 1
    claim_count = table_count(db_session, Claim)

    second = import_projects_csv(db_session, fictional_csv_path)
    assert second.projects_found == 1
    assert second.projects_created == 0
    assert second.sources_created == 0
    assert second.claims_created == 0
    assert second.duplicates_ignored == claim_count
    assert table_count(db_session, Claim) == claim_count


def test_dry_run_rolls_back_all_changes(db_session: Session, fictional_csv_path: Path) -> None:
    summary = import_projects_csv(db_session, fictional_csv_path, dry_run=True)
    assert summary.projects_created == 1
    assert summary.dry_run is True
    assert table_count(db_session, Project) == 0
    assert table_count(db_session, Claim) == 0


def test_non_strict_import_reports_invalid_rows_and_continues(
    db_session: Session, tmp_path: Path
) -> None:
    path = tmp_path / "mixed.csv"
    path.write_text(
        "canonical_name,source_publisher,source_title,announced_it_mw\n"
        "Example Campus Gamma,Fictional Source,Fictional Title,not-a-number\n"
        "Example Campus Delta,Fictional Source,Another Title,\n",
        encoding="utf-8",
    )
    summary = import_projects_csv(db_session, path)
    assert summary.rows_read == 2
    assert summary.invalid_rows == 1
    assert summary.projects_created == 1


def test_strict_import_rejects_all_rows(db_session: Session, tmp_path: Path) -> None:
    path = tmp_path / "invalid.csv"
    path.write_text(
        "canonical_name,source_publisher,source_title,latitude\n"
        "Example Campus Epsilon,Fictional Source,Fictional Title,999\n",
        encoding="utf-8",
    )
    with pytest.raises(CsvImportError):
        import_projects_csv(db_session, path, strict=True)
    assert table_count(db_session, Project) == 0


def test_import_preserves_location_conflict_alias_and_materializes_later_status(
    db_session: Session, tmp_path: Path
) -> None:
    path = tmp_path / "status-history.csv"
    path.write_text(
        "canonical_name,municipality,status,source_publisher,source_title,source_url,"
        "source_type,source_published_at,authority_score,claim_confidence,"
        "claimed_municipality,project_aliases,alias_type\n"
        "Example Campus Zeta,Canonical Town,planning,Fictional Trade Press,Early proposal,"
        "https://example.invalid/early,trade_press,2024-01-01,60,0.8,Old Town,"
        "Example Old Town Campus,press_name\n"
        "Example Campus Zeta,Canonical Town,cancelled,Fictional Local Press,Later update,"
        "https://example.invalid/later,local_press,2025-01-01,60,0.9,,,\n",
        encoding="utf-8",
    )

    summary = import_projects_csv(db_session, path)
    project = db_session.scalar(select(Project))

    assert project is not None
    assert summary.projects_created == 1
    assert summary.aliases_created == 1
    assert len(summary.status_updates) == 1
    assert project.current_status == ProjectStatus.CANCELLED
    assert db_session.scalar(select(func.count()).select_from(ProjectAlias)) == 1
    municipality = resolve_claims(project.claims, "municipality")
    assert municipality.has_conflict is True
    assert {municipality.best.value, *(item.value for item in municipality.competing)} == {
        "Old Town",
        "Canonical Town",
    }
