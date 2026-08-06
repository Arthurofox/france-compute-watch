"""Tests for robust, repeatable, and transactional CSV imports."""

from dataclasses import FrozenInstanceError
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from france_compute_watch.importers.csv_importer import (
    CsvImportError,
    ProjectFieldUpdate,
    import_projects_csv,
)
from france_compute_watch.models import (
    Claim,
    Project,
    ProjectAlias,
    ProjectStatus,
    SourceDocument,
    SourceType,
)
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


def test_new_evidence_refreshes_last_verified_but_exact_retry_does_not(
    db_session: Session, fictional_csv_path: Path, tmp_path: Path
) -> None:
    import_projects_csv(db_session, fictional_csv_path)
    project = db_session.scalar(select(Project))
    assert project is not None
    project.last_verified_at = datetime(2020, 1, 1, tzinfo=UTC)
    db_session.flush()
    followup_path = tmp_path / "followup.csv"
    followup_path.write_text(
        "canonical_name,operator_name,municipality,status,source_publisher,source_title,"
        "source_url,source_type,source_published_at,quoted_evidence\n"
        "Example Compute Campus Alpha,Example Compute SAS,Example-sur-Seine,permitted,"
        "Fictional Authority,"
        "Later decision,https://example.invalid/later-decision,planning_document,2026-08-01,"
        "The fictional project received its permit.\n",
        encoding="utf-8",
    )

    update = import_projects_csv(db_session, followup_path)
    refreshed_at = project.last_verified_at
    retry = import_projects_csv(db_session, followup_path)

    assert update.claims_created > 0
    assert refreshed_at is not None
    assert refreshed_at.replace(tzinfo=UTC) > datetime(2020, 1, 1, tzinfo=UTC)
    assert retry.claims_created == 0
    assert project.last_verified_at == refreshed_at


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


def test_import_materializes_stronger_navigational_claims_and_preserves_history(
    db_session: Session, tmp_path: Path
) -> None:
    path = tmp_path / "resolved-location.csv"
    path.write_text(
        "canonical_name,operator_name,municipality,claimed_municipality,address,latitude,"
        "longitude,source_publisher,source_title,source_url,source_type,source_published_at,"
        "is_primary,authority_score,claim_confidence\n"
        "Example Campus Theta,Fictional Compute,Old Exampleville,Old Exampleville,"
        "1 Legacy Lane,48.1,2.1,Fictional Local News,Early location,"
        "https://example.invalid/theta-early,local_press,2024-01-01,false,40,0.5\n"
        "Example Campus Theta,Fictional Compute,Old Exampleville,New Exampleville,"
        "99 Verified Avenue,48.9,2.9,Fictional Planning Office,Approved location,"
        "https://example.invalid/theta-approved,planning_document,2025-06-01,true,95,0.95\n",
        encoding="utf-8",
    )

    summary = import_projects_csv(db_session, path)
    project = db_session.scalar(select(Project))

    assert project is not None
    assert project.canonical_name == "Example Campus Theta"
    assert project.municipality == "New Exampleville"
    assert project.address == "99 Verified Avenue"
    assert project.latitude == pytest.approx(48.9)
    assert project.longitude == pytest.approx(2.9)
    assert {
        update.field_name: (update.previous_value, update.resolved_value)
        for update in summary.field_updates
    } == {
        "municipality": ("Old Exampleville", "New Exampleville"),
        "address": ("1 Legacy Lane", "99 Verified Avenue"),
        "latitude": (48.1, 48.9),
        "longitude": (2.1, 2.9),
    }
    assert {claim.value_text for claim in project.claims if claim.field_name == "address"} == {
        "1 Legacy Lane",
        "99 Verified Avenue",
    }
    assert {claim.value_text for claim in project.claims if claim.field_name == "municipality"} == {
        "Old Exampleville",
        "New Exampleville",
    }
    assert {claim.value_number for claim in project.claims if claim.field_name == "latitude"} == {
        48.1,
        48.9,
    }

    with pytest.raises(FrozenInstanceError):
        summary.field_updates[0].resolved_value = "Mutated"  # type: ignore[misc]


def test_import_materializes_every_supported_summary_field_but_not_canonical_name(
    db_session: Session, tmp_path: Path
) -> None:
    path = tmp_path / "all-summary-fields.csv"
    path.write_text(
        "canonical_name,operator_name,owner_name,developer_name,country,region,department,"
        "municipality,address,latitude,longitude,scope_type,source_publisher,source_title,"
        "source_url,source_type,source_published_at,is_primary,authority_score,claim_confidence\n"
        "Example Campus Mu,Fictional Operator Two,Fictional Owner One,"
        "Fictional Developer One,France,Old Fiction Region,Old Fiction Department,"
        "Stable Exampleville,1 Initial Road,44.1,4.1,new_campus,Fictional Local News,"
        "Early summary,https://example.invalid/mu-early,local_press,2024-01-01,false,40,0.5\n"
        "Example Campus Mu,Fictional Operator Two,Fictional Owner Two,"
        "Fictional Developer Two,Fictionland,New Fiction Region,New Fiction Department,"
        "Stable Exampleville,2 Resolved Road,44.8,4.8,expansion,Fictional Planning Office,"
        "Verified summary,https://example.invalid/mu-verified,planning_document,2025-06-01,"
        "true,95,0.95\n",
        encoding="utf-8",
    )

    summary = import_projects_csv(db_session, path)
    project = db_session.scalar(select(Project))

    assert project is not None
    assert project.canonical_name == "Example Campus Mu"
    assert project.operator_name == "Fictional Operator Two"
    assert project.owner_name == "Fictional Owner Two"
    assert project.developer_name == "Fictional Developer Two"
    assert project.country == "Fictionland"
    assert project.region == "New Fiction Region"
    assert project.department == "New Fiction Department"
    assert project.municipality == "Stable Exampleville"
    assert project.address == "2 Resolved Road"
    assert project.latitude == pytest.approx(44.8)
    assert project.longitude == pytest.approx(4.8)
    assert project.scope_type.value == "expansion"
    assert {update.field_name for update in summary.field_updates} == {
        "owner_name",
        "developer_name",
        "country",
        "region",
        "department",
        "address",
        "latitude",
        "longitude",
        "scope_type",
    }
    assert "canonical_name" not in {update.field_name for update in summary.field_updates}

    project.operator_name = "Fictional Operator One"
    db_session.flush()
    repair_summary = import_projects_csv(db_session, path)

    assert project.operator_name == "Fictional Operator Two"
    assert [update.field_name for update in repair_summary.field_updates] == ["operator_name"]
    assert repair_summary.field_updates[0].previous_value == "Fictional Operator One"
    assert repair_summary.field_updates[0].resolved_value == "Fictional Operator Two"


def test_import_does_not_merge_a_project_when_only_one_identity_dimension_matches(
    db_session: Session, tmp_path: Path
) -> None:
    path = tmp_path / "distinct-identities.csv"
    path.write_text(
        "canonical_name,operator_name,municipality,address,source_publisher,source_title,"
        "source_url,source_type,source_published_at,authority_score,claim_confidence\n"
        "Example Campus Nu,Fictional Operator Alpha,Shared Exampleville,1 Alpha Road,"
        "Fictional Registry,Alpha facility,https://example.invalid/nu-alpha,"
        "government_open_data,2025-01-01,90,0.9\n"
        "Example Campus Nu,Fictional Operator Beta,Shared Exampleville,2 Beta Road,"
        "Fictional Registry,Beta facility,https://example.invalid/nu-beta,"
        "government_open_data,2025-01-02,90,0.9\n",
        encoding="utf-8",
    )

    summary = import_projects_csv(db_session, path)
    projects = list(db_session.scalars(select(Project).order_by(Project.operator_name)))

    assert summary.projects_created == 2
    assert len(projects) == 2
    assert [(project.operator_name, project.address) for project in projects] == [
        ("Fictional Operator Alpha", "1 Alpha Road"),
        ("Fictional Operator Beta", "2 Beta Road"),
    ]


def test_historical_matching_does_not_invent_cross_source_identity_pairs(
    db_session: Session, tmp_path: Path
) -> None:
    project = Project(
        canonical_name="Example Campus Xi",
        operator_name="Fictional Current Operator",
        municipality="Current Exampleville",
    )
    old_source = SourceDocument(
        publisher="Fictional Registry",
        title="Old identity",
        source_type=SourceType.GOVERNMENT_OPEN_DATA,
        published_at=date(2024, 1, 1),
        retrieved_at=datetime.now(UTC),
        authority_score=90,
        content_hash="a" * 64,
    )
    new_source = SourceDocument(
        publisher="Fictional Registry",
        title="New identity",
        source_type=SourceType.GOVERNMENT_OPEN_DATA,
        published_at=date(2025, 1, 1),
        retrieved_at=datetime.now(UTC),
        authority_score=90,
        content_hash="b" * 64,
    )
    db_session.add_all((project, old_source, new_source))
    db_session.flush()
    db_session.add_all(
        (
            Claim(
                project_id=project.id,
                source_document_id=old_source.id,
                field_name="operator_name",
                value_text="Fictional Operator Alpha",
                confidence=0.9,
            ),
            Claim(
                project_id=project.id,
                source_document_id=old_source.id,
                field_name="municipality",
                value_text="Old Exampleville",
                confidence=0.9,
            ),
            Claim(
                project_id=project.id,
                source_document_id=new_source.id,
                field_name="operator_name",
                value_text="Fictional Operator Beta",
                confidence=0.9,
            ),
            Claim(
                project_id=project.id,
                source_document_id=new_source.id,
                field_name="municipality",
                value_text="New Exampleville",
                confidence=0.9,
            ),
        )
    )
    db_session.flush()
    path = tmp_path / "synthetic-identity.csv"
    path.write_text(
        "canonical_name,operator_name,municipality,address,source_publisher,source_title,"
        "source_url\n"
        "Example Campus Xi,Fictional Operator Alpha,New Exampleville,9 Separate Road,"
        "Fictional Registry,Synthetic pair,https://example.invalid/xi-synthetic\n",
        encoding="utf-8",
    )

    summary = import_projects_csv(db_session, path)

    assert summary.projects_found == 0
    assert summary.projects_created == 1
    assert table_count(db_session, Project) == 2


def test_historical_matching_sees_claims_added_earlier_in_the_same_csv(
    db_session: Session, tmp_path: Path
) -> None:
    initial_path = tmp_path / "initial-identities.csv"
    initial_path.write_text(
        "canonical_name,operator_name,municipality,claimed_municipality,source_publisher,"
        "source_title,source_url,source_type,source_published_at,authority_score,"
        "claim_confidence\n"
        "Example Campus Omicron,Fictional Compute,Old Exampleville,Old Exampleville,"
        "Fictional Local News,Old identity,https://example.invalid/omicron-old,local_press,"
        "2024-01-01,40,0.5\n"
        "Example Campus Omicron,Fictional Compute,Old Exampleville,Current Exampleville,"
        "Fictional Planning Office,Current identity,https://example.invalid/omicron-current,"
        "planning_document,2025-01-01,90,0.9\n",
        encoding="utf-8",
    )
    followup_path = tmp_path / "followup-identities.csv"
    followup_path.write_text(
        "canonical_name,operator_name,municipality,claimed_municipality,source_publisher,"
        "source_title,source_url,source_type,source_published_at,authority_score,"
        "claim_confidence\n"
        "Example Campus Omicron,Fictional Compute,Old Exampleville,Middle Exampleville,"
        "Fictional Planning Office,Middle identity,https://example.invalid/omicron-middle,"
        "planning_document,2025-06-01,95,0.95\n"
        "Example Campus Omicron,Fictional Compute,Middle Exampleville,Latest Exampleville,"
        "Fictional Planning Office,Latest identity,https://example.invalid/omicron-latest,"
        "planning_document,2026-01-01,100,1.0\n",
        encoding="utf-8",
    )

    import_projects_csv(db_session, initial_path)
    summary = import_projects_csv(db_session, followup_path)
    project = db_session.scalar(select(Project))

    assert summary.projects_found == 2
    assert summary.projects_created == 0
    assert table_count(db_session, Project) == 1
    assert project is not None
    assert project.municipality == "Latest Exampleville"


def test_rerun_uses_claimed_municipality_after_navigation_value_changes(
    db_session: Session, tmp_path: Path
) -> None:
    path = tmp_path / "multi-municipality.csv"
    path.write_text(
        "canonical_name,operator_name,municipality,claimed_municipality,source_publisher,"
        "source_title,source_url,source_type,source_published_at,authority_score,"
        "claim_confidence\n"
        "Example Campus Sigma,Fictional Compute,Old Fictionville,"
        "Old Fictionville; New Fictionville,Fictional Planning Office,Verified scope,"
        "https://example.invalid/sigma,planning_document,2026-01-01,100,1.0\n",
        encoding="utf-8",
    )

    first = import_projects_csv(db_session, path)
    rerun = import_projects_csv(db_session, path)
    project = db_session.scalar(select(Project))

    assert first.projects_created == 1
    assert project is not None
    assert project.municipality == "Old Fictionville; New Fictionville"
    assert rerun.projects_created == 0
    assert rerun.projects_found == 1
    assert rerun.field_updates == []
    assert table_count(db_session, Project) == 1


def test_weaker_evidence_cannot_displace_materialized_fields_and_rerun_is_idempotent(
    db_session: Session, tmp_path: Path
) -> None:
    strong_path = tmp_path / "strong-location.csv"
    strong_path.write_text(
        "canonical_name,operator_name,municipality,claimed_municipality,address,latitude,"
        "longitude,source_publisher,source_title,source_url,source_type,source_published_at,"
        "is_primary,authority_score,claim_confidence\n"
        "Example Campus Iota,Fictional Compute,Old Fictionville,Old Fictionville,"
        "1 Legacy Lane,47.1,1.1,Fictional Local News,Early location,"
        "https://example.invalid/iota-early,local_press,2024-01-01,false,40,0.5\n"
        "Example Campus Iota,Fictional Compute,Old Fictionville,Verified Fictionville,"
        "20 Evidence Road,47.8,1.8,Fictional Planning Office,Approved location,"
        "https://example.invalid/iota-approved,planning_document,2025-06-01,true,95,0.95\n",
        encoding="utf-8",
    )
    weak_path = tmp_path / "weak-location.csv"
    weak_path.write_text(
        "canonical_name,operator_name,municipality,claimed_municipality,address,latitude,"
        "longitude,source_publisher,source_title,source_url,source_type,source_published_at,"
        "is_primary,authority_score,claim_confidence\n"
        "Example Campus Iota,Fictional Compute,Verified Fictionville,Unverified Fictionville,"
        "404 Rumour Street,46.0,0.2,Fictional Social Feed,Unverified location,"
        "https://example.invalid/iota-rumour,social_media,2026-01-01,false,5,0.2\n",
        encoding="utf-8",
    )

    import_projects_csv(db_session, strong_path)
    weak_summary = import_projects_csv(db_session, weak_path)
    project = db_session.scalar(select(Project))
    claim_count = table_count(db_session, Claim)

    assert project is not None
    assert weak_summary.field_updates == []
    assert project.municipality == "Verified Fictionville"
    assert project.address == "20 Evidence Road"
    assert project.latitude == pytest.approx(47.8)
    assert project.longitude == pytest.approx(1.8)
    assert "404 Rumour Street" in {
        claim.value_text for claim in project.claims if claim.field_name == "address"
    }

    rerun = import_projects_csv(db_session, strong_path)
    assert rerun.projects_created == 0
    assert rerun.field_updates == []
    assert table_count(db_session, Project) == 1
    assert table_count(db_session, Claim) == claim_count


def test_dry_run_rolls_back_materialized_field_updates_and_claims(
    db_session: Session, tmp_path: Path
) -> None:
    initial_path = tmp_path / "initial-location.csv"
    initial_path.write_text(
        "canonical_name,operator_name,municipality,address,latitude,longitude,"
        "source_publisher,source_title,source_url,source_type,source_published_at,"
        "is_primary,authority_score,claim_confidence\n"
        "Example Campus Kappa,Fictional Compute,Stable Fictionville,10 Stable Road,"
        "45.1,3.1,Fictional Planning Office,Initial verified location,"
        "https://example.invalid/kappa-initial,planning_document,2025-01-01,true,90,0.9\n",
        encoding="utf-8",
    )
    dry_path = tmp_path / "dry-location.csv"
    dry_path.write_text(
        "canonical_name,operator_name,municipality,claimed_municipality,address,latitude,"
        "longitude,source_publisher,source_title,source_url,source_type,source_published_at,"
        "is_primary,authority_score,claim_confidence\n"
        "Example Campus Kappa,Fictional Compute,Stable Fictionville,Dry Run Town,"
        "11 Temporary Road,45.9,3.9,Fictional Planning Authority,Dry-run location,"
        "https://example.invalid/kappa-dry,planning_document,2026-01-01,true,100,1.0\n",
        encoding="utf-8",
    )

    import_projects_csv(db_session, initial_path)
    db_session.commit()
    claim_count = table_count(db_session, Claim)

    summary = import_projects_csv(db_session, dry_path, dry_run=True)
    assert {update.field_name for update in summary.field_updates} == {
        "municipality",
        "address",
        "latitude",
        "longitude",
    }

    db_session.expire_all()
    project = db_session.scalar(select(Project))
    assert project is not None
    assert project.municipality == "Stable Fictionville"
    assert project.address == "10 Stable Road"
    assert project.latitude == pytest.approx(45.1)
    assert project.longitude == pytest.approx(3.1)
    assert table_count(db_session, Claim) == claim_count


def test_project_field_update_is_an_immutable_audit_record() -> None:
    update = ProjectFieldUpdate(
        project_id="fictional-project-id",
        project_name="Example Campus Lambda",
        field_name="address",
        previous_value="1 Before Road",
        resolved_value="2 After Road",
    )

    with pytest.raises(FrozenInstanceError):
        update.previous_value = "Mutated"  # type: ignore[misc]
