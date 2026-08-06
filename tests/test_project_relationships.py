"""Offline tests for provenance-bearing canonical project relationships."""

from __future__ import annotations

import csv
import json
from datetime import date

import pytest
from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session
from typer.testing import CliRunner

from france_compute_watch.aggregation import aggregate_capacity
from france_compute_watch.cli import _spreadsheet_safe_record, app
from france_compute_watch.database import create_database_engine, initialize_database
from france_compute_watch.importers.relationship_importer import (
    RelationshipImportError,
    _optional,
    import_relationships_csv,
)
from france_compute_watch.models import (
    CapacityRollupPolicy,
    Claim,
    Project,
    ProjectRelationship,
    ProjectRelationshipType,
    SourceDocument,
    SourceType,
)
from france_compute_watch.reporting import build_markdown_report
from france_compute_watch.repositories import (
    ProjectNotFoundError,
    ProjectRelationshipCycleError,
    ProjectRelationshipError,
    SourceDocumentNotFoundError,
    add_project_relationship,
    get_project_by_id,
    get_source_document_by_id,
)

runner = CliRunner()


def _source() -> SourceDocument:
    return SourceDocument(
        publisher="Fictional Planning Authority",
        title="Fictional scope decision",
        url="https://example.invalid/scope-decision",
        source_type=SourceType.PLANNING_DOCUMENT,
        published_at=date(2026, 8, 1),
        is_primary=True,
        authority_score=95,
        content_hash="a" * 64,
    )


def _project(name: str) -> Project:
    return Project(canonical_name=name, municipality="Example-sur-Seine")


def _it_claim(project: Project, source: SourceDocument, value: float) -> Claim:
    return Claim(
        project=project,
        source_document=source,
        field_name="announced_it_mw",
        value_number=value,
        unit="MW",
        confidence=0.9,
    )


def test_initialize_database_adds_relationship_table_to_existing_schema(db_session) -> None:
    assert "project_relationships" in inspect(db_session.bind).get_table_names()


def test_relationship_is_provenance_bearing_idempotent_and_eager_loaded(db_session) -> None:
    parent = _project("Fictional Programme")
    child = _project("Fictional Campus")
    source = _source()
    db_session.add_all((parent, child, source))
    db_session.flush()

    relationship, created = add_project_relationship(
        db_session,
        parent=parent,
        child=child,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=source,
        quoted_evidence="The programme includes the fictional campus.",
        confidence=0.95,
    )
    duplicate, duplicate_created = add_project_relationship(
        db_session,
        parent=parent,
        child=child,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=source,
        quoted_evidence="The programme includes the fictional campus.",
        confidence=0.95,
    )
    db_session.commit()

    loaded_parent = get_project_by_id(db_session, parent.id)
    loaded_child = get_project_by_id(db_session, child.id)
    assert created is True
    assert duplicate_created is False
    assert duplicate.id == relationship.id
    assert loaded_parent.child_relationships[0].child.canonical_name == child.canonical_name
    assert loaded_child.parent_relationships[0].parent.canonical_name == parent.canonical_name
    assert loaded_parent.child_relationships[0].source_document.title == source.title


def test_relationship_rejects_self_links_conflicting_duplicates_and_cycles(db_session) -> None:
    programme = _project("Fictional Programme")
    campus = _project("Fictional Campus")
    phase = _project("Fictional Phase")
    source = _source()
    db_session.add_all((programme, campus, phase, source))
    db_session.flush()

    with pytest.raises(ProjectRelationshipError, match="itself"):
        add_project_relationship(
            db_session,
            parent=programme,
            child=programme,
            relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
            capacity_rollup_policy=CapacityRollupPolicy.EXCLUDE_FROM_PORTFOLIO_UNTIL_REVIEW,
            source_document=source,
        )

    add_project_relationship(
        db_session,
        parent=programme,
        child=campus,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=source,
    )
    add_project_relationship(
        db_session,
        parent=campus,
        child=phase,
        relationship_type=ProjectRelationshipType.CAMPUS_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=source,
    )

    with pytest.raises(ProjectRelationshipError, match="immutable"):
        add_project_relationship(
            db_session,
            parent=programme,
            child=campus,
            relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
            capacity_rollup_policy=CapacityRollupPolicy.INDEPENDENT_CAPACITY,
            source_document=source,
        )
    with pytest.raises(ProjectRelationshipCycleError, match="cycle"):
        add_project_relationship(
            db_session,
            parent=phase,
            child=programme,
            relationship_type=ProjectRelationshipType.PHASE_CONTAINS,
            capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
            source_document=source,
        )


def test_relationship_keeps_later_source_assertions_as_history(db_session) -> None:
    parent = _project("Historical Programme")
    child = _project("Historical Campus")
    first_source = _source()
    later_source = SourceDocument(
        publisher="Fictional Planning Authority",
        title="Later fictional scope decision",
        url="https://example.invalid/later-scope-decision",
        source_type=SourceType.PLANNING_DOCUMENT,
        published_at=date(2027, 1, 1),
        is_primary=True,
        authority_score=95,
        content_hash="b" * 64,
    )
    db_session.add_all((parent, child, first_source, later_source))
    db_session.flush()

    add_project_relationship(
        db_session,
        parent=parent,
        child=child,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=first_source,
        valid_until=date(2026, 12, 31),
    )
    add_project_relationship(
        db_session,
        parent=parent,
        child=child,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_CHILDREN_EXCLUDE_PARENT,
        source_document=later_source,
        valid_from=date(2027, 1, 1),
    )
    db_session.commit()

    assertions = db_session.scalars(select(ProjectRelationship)).all()
    assert len(assertions) == 2
    assert {assertion.source_document_id for assertion in assertions} == {
        first_source.id,
        later_source.id,
    }


def test_cycle_check_allows_non_overlapping_historical_reverse(db_session) -> None:
    first = _project("Historical A")
    second = _project("Historical B")
    first_source = _source()
    later_source = SourceDocument(
        publisher="Fictional Planning Authority",
        title="Reverse scope decision",
        url="https://example.invalid/reverse-scope-decision",
        source_type=SourceType.PLANNING_DOCUMENT,
        published_at=date(2027, 1, 1),
        is_primary=True,
        authority_score=95,
        content_hash="b" * 64,
    )
    db_session.add_all((first, second, first_source, later_source))
    db_session.flush()
    add_project_relationship(
        db_session,
        parent=first,
        child=second,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=first_source,
        valid_until=date(2026, 12, 31),
    )

    relationship, created = add_project_relationship(
        db_session,
        parent=second,
        child=first,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=later_source,
        valid_from=date(2027, 1, 1),
    )

    assert created is True
    assert relationship.parent is second


def test_uuid_prefix_lookup_rejects_wildcard_identifiers(db_session) -> None:
    db_session.add_all((_project("Fictional Campus"), _source()))
    db_session.flush()

    with pytest.raises(ProjectNotFoundError):
        get_project_by_id(db_session, "%")
    with pytest.raises(SourceDocumentNotFoundError):
        get_source_document_by_id(db_session, "____")


def test_capacity_aggregation_handles_nested_overlap_and_unresolved_edges(db_session) -> None:
    programme = _project("Fictional Programme")
    campus = _project("Fictional Campus")
    phase = _project("Fictional Phase")
    independent = _project("Independent Campus")
    uncertain_parent = _project("Uncertain Programme")
    uncertain_child = _project("Uncertain Campus")
    source = _source()
    db_session.add_all(
        (
            programme,
            campus,
            phase,
            independent,
            uncertain_parent,
            uncertain_child,
            source,
        )
    )
    db_session.flush()
    db_session.add_all(
        (
            _it_claim(programme, source, 100),
            _it_claim(campus, source, 60),
            _it_claim(phase, source, 20),
            _it_claim(independent, source, 15),
            _it_claim(uncertain_parent, source, 40),
            _it_claim(uncertain_child, source, 10),
        )
    )
    add_project_relationship(
        db_session,
        parent=programme,
        child=campus,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=source,
    )
    add_project_relationship(
        db_session,
        parent=campus,
        child=phase,
        relationship_type=ProjectRelationshipType.CAMPUS_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=source,
    )
    add_project_relationship(
        db_session,
        parent=uncertain_parent,
        child=uncertain_child,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.EXCLUDE_FROM_PORTFOLIO_UNTIL_REVIEW,
        source_document=source,
    )
    db_session.commit()
    projects = [programme, campus, phase, independent, uncertain_parent, uncertain_child]

    aggregate = aggregate_capacity(projects, "announced_it_mw")
    report = build_markdown_report(projects)

    assert aggregate.total_mw == 115
    assert aggregate.counted_project_ids == frozenset({programme.id, independent.id})
    assert set(aggregate.excluded_project_ids) == {
        campus.id,
        phase.id,
        uncertain_parent.id,
        uncertain_child.id,
    }
    assert "Known scope-aware announced IT power: 115 MW" in report
    assert "4 projects excluded from announced IT aggregation" in report


def test_children_rollup_excludes_parent_when_child_capacity_is_authoritative(db_session) -> None:
    campus = _project("Fictional Campus")
    building_a = _project("Fictional Building A")
    building_b = _project("Fictional Building B")
    source = _source()
    db_session.add_all((campus, building_a, building_b, source))
    db_session.flush()
    db_session.add_all(
        (
            _it_claim(campus, source, 70),
            _it_claim(building_a, source, 30),
            _it_claim(building_b, source, 40),
        )
    )
    for building in (building_a, building_b):
        add_project_relationship(
            db_session,
            parent=campus,
            child=building,
            relationship_type=ProjectRelationshipType.CAMPUS_CONTAINS,
            capacity_rollup_policy=CapacityRollupPolicy.COUNT_CHILDREN_EXCLUDE_PARENT,
            source_document=source,
        )
    db_session.commit()

    aggregate = aggregate_capacity([campus, building_a, building_b], "announced_it_mw")

    assert aggregate.total_mw == 70
    assert aggregate.counted_project_ids == frozenset({building_a.id, building_b.id})
    assert set(aggregate.excluded_project_ids) == {campus.id}


def test_capacity_aggregation_ignores_relationships_outside_the_as_of_date(db_session) -> None:
    expired_parent = _project("Expired Parent")
    expired_child = _project("Expired Child")
    future_parent = _project("Future Parent")
    future_child = _project("Future Child")
    source = _source()
    projects = [expired_parent, expired_child, future_parent, future_child]
    db_session.add_all((*projects, source))
    db_session.flush()
    db_session.add_all(
        (
            _it_claim(expired_parent, source, 100),
            _it_claim(expired_child, source, 60),
            _it_claim(future_parent, source, 50),
            _it_claim(future_child, source, 20),
        )
    )
    add_project_relationship(
        db_session,
        parent=expired_parent,
        child=expired_child,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=source,
        valid_until=date(2025, 12, 31),
    )
    add_project_relationship(
        db_session,
        parent=future_parent,
        child=future_child,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=source,
        valid_from=date(2027, 1, 1),
    )
    db_session.commit()

    aggregate = aggregate_capacity(projects, "announced_it_mw", as_of=date(2026, 8, 6))

    assert aggregate.total_mw == 230
    assert aggregate.counted_project_ids == frozenset(project.id for project in projects)


def test_mixed_rollup_policies_do_not_double_count_nested_descendants(db_session) -> None:
    programme = _project("Mixed Programme")
    campus = _project("Mixed Campus")
    building = _project("Mixed Building")
    source = _source()
    db_session.add_all((programme, campus, building, source))
    db_session.flush()
    db_session.add_all(
        (
            _it_claim(programme, source, 100),
            _it_claim(campus, source, 60),
            _it_claim(building, source, 40),
        )
    )
    add_project_relationship(
        db_session,
        parent=programme,
        child=campus,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=source,
    )
    add_project_relationship(
        db_session,
        parent=campus,
        child=building,
        relationship_type=ProjectRelationshipType.CAMPUS_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_CHILDREN_EXCLUDE_PARENT,
        source_document=source,
    )
    db_session.commit()

    aggregate = aggregate_capacity([programme, campus, building], "announced_it_mw")

    assert aggregate.total_mw == 100
    assert aggregate.counted_project_ids == frozenset({programme.id})


def test_independent_edge_stops_ancestor_overlap_traversal(db_session) -> None:
    programme = _project("Independent Programme")
    campus = _project("Represented Campus")
    tenant = _project("Independent Tenant")
    source = _source()
    db_session.add_all((programme, campus, tenant, source))
    db_session.flush()
    db_session.add_all(
        (
            _it_claim(programme, source, 100),
            _it_claim(campus, source, 60),
            _it_claim(tenant, source, 40),
        )
    )
    add_project_relationship(
        db_session,
        parent=programme,
        child=campus,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD,
        source_document=source,
    )
    add_project_relationship(
        db_session,
        parent=campus,
        child=tenant,
        relationship_type=ProjectRelationshipType.HOSTS_TENANT_DEPLOYMENT,
        capacity_rollup_policy=CapacityRollupPolicy.INDEPENDENT_CAPACITY,
        source_document=source,
    )
    db_session.commit()

    aggregate = aggregate_capacity([programme, campus, tenant], "announced_it_mw")

    assert aggregate.total_mw == 140
    assert aggregate.counted_project_ids == frozenset({programme.id, tenant.id})


def test_independent_grandchild_does_not_trigger_children_rollup(db_session) -> None:
    programme = _project("Children Programme")
    campus = _project("Valueless Campus")
    tenant = _project("Independent Grandchild")
    source = _source()
    db_session.add_all((programme, campus, tenant, source))
    db_session.flush()
    db_session.add_all(
        (
            _it_claim(programme, source, 100),
            _it_claim(tenant, source, 40),
        )
    )
    add_project_relationship(
        db_session,
        parent=programme,
        child=campus,
        relationship_type=ProjectRelationshipType.PROGRAMME_CONTAINS,
        capacity_rollup_policy=CapacityRollupPolicy.COUNT_CHILDREN_EXCLUDE_PARENT,
        source_document=source,
    )
    add_project_relationship(
        db_session,
        parent=campus,
        child=tenant,
        relationship_type=ProjectRelationshipType.HOSTS_TENANT_DEPLOYMENT,
        capacity_rollup_policy=CapacityRollupPolicy.INDEPENDENT_CAPACITY,
        source_document=source,
    )
    db_session.commit()

    aggregate = aggregate_capacity([programme, campus, tenant], "announced_it_mw")

    assert aggregate.total_mw == 140
    assert aggregate.counted_project_ids == frozenset({programme.id, tenant.id})


def test_relationship_csv_rebuild_is_dry_run_safe_and_idempotent(db_session, tmp_path) -> None:
    parent = _project("Rebuild Programme")
    child = _project("Rebuild Campus")
    source = SourceDocument(
        publisher="Fictional Offline Archive",
        title="Offline scope decision",
        source_type=SourceType.PLANNING_DOCUMENT,
        published_at=date(2026, 8, 1),
        is_primary=True,
        authority_score=95,
        content_hash="a" * 64,
    )
    db_session.add_all((parent, child, source))
    db_session.commit()
    manifest = tmp_path / "relationships.csv"
    manifest.write_text(
        "parent_project_name,child_project_name,relationship_type,capacity_rollup_policy,"
        "source_url,source_content_hash,quoted_evidence,confidence,valid_from,valid_until,"
        "analyst_notes\n"
        "Rebuild Programme,Rebuild Campus,programme_contains,count_parent_exclude_child,"
        ",aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa,"
        "The programme contains the campus.,0.9,,,\n",
        encoding="utf-8",
    )

    dry_run = import_relationships_csv(db_session, manifest, dry_run=True, strict=True)
    assert dry_run.relationships_created == 1
    assert db_session.scalar(select(func.count()).select_from(ProjectRelationship)) == 0

    created = import_relationships_csv(db_session, manifest, strict=True)
    duplicate = import_relationships_csv(db_session, manifest, strict=True)

    assert created.relationships_created == 1
    assert duplicate.duplicates_ignored == 1
    assert db_session.scalar(select(func.count()).select_from(ProjectRelationship)) == 1


def test_relationship_import_rejects_duplicate_headers(db_session, tmp_path) -> None:
    manifest = tmp_path / "duplicate-headers.csv"
    manifest.write_text(
        "parent_project_name,child_project_name,relationship_type,capacity_rollup_policy,"
        "source_url,source_url,source_content_hash\n",
        encoding="utf-8",
    )

    with pytest.raises(RelationshipImportError, match="duplicate header"):
        import_relationships_csv(db_session, manifest, strict=True)


def test_spreadsheet_safe_relationship_csv_record_preserves_json_values() -> None:
    raw = {
        "name": '=HYPERLINK("https://example.invalid")',
        "quote": "+SUM(1,1)",
        "notes": "@danger",
        "number": 12.5,
        "empty": None,
    }

    safe = _spreadsheet_safe_record(raw)

    assert safe == {
        "name": '\'=HYPERLINK("https://example.invalid")',
        "quote": "'+SUM(1,1)",
        "notes": "'@danger",
        "number": 12.5,
        "empty": None,
    }
    assert raw["name"] == '=HYPERLINK("https://example.invalid")'


@pytest.mark.parametrize(
    "value",
    [
        f"{apostrophes}{marker}literal"
        for apostrophes in ("'", "''", "'''")
        for marker in ("=", "+", "-", "@")
    ],
)
def test_spreadsheet_escape_round_trips_existing_apostrophe(value: str) -> None:
    exported = _spreadsheet_safe_record({"value": value})["value"]

    assert exported == f"'{value}"
    assert _optional(str(exported)) == value


def test_cli_adds_shows_and_exports_relationships(tmp_path, monkeypatch) -> None:
    database_path = tmp_path / "watch.db"
    monkeypatch.setenv("FCW_DB_PATH", str(database_path))
    engine = create_database_engine(database_path)
    initialize_database(engine)
    with Session(engine) as session:
        parent = _project("Fictional Programme")
        child = _project("Fictional Campus")
        source = _source()
        session.add_all((parent, child, source))
        session.commit()
        parent_prefix = parent.id[:8]
        child_prefix = child.id[:8]
        source_prefix = source.id[:8]

    add_result = runner.invoke(
        app,
        [
            "add-relationship",
            parent_prefix,
            child_prefix,
            "--type",
            "programme_contains",
            "--capacity-rollup-policy",
            "count_parent_exclude_child",
            "--source-id",
            source_prefix,
            "--quoted-evidence",
            "=The programme includes the campus.",
            "--confidence",
            "0.95",
        ],
    )
    assert add_result.exit_code == 0, add_result.output
    assert "Relationship created" in add_result.output

    duplicate_result = runner.invoke(
        app,
        [
            "add-relationship",
            parent_prefix,
            child_prefix,
            "--type",
            "programme_contains",
            "--capacity-rollup-policy",
            "count_parent_exclude_child",
            "--source-id",
            source_prefix,
            "--quoted-evidence",
            "=The programme includes the campus.",
            "--confidence",
            "0.95",
        ],
    )
    assert duplicate_result.exit_code == 0, duplicate_result.output
    assert "already exists" in duplicate_result.output

    show_result = runner.invoke(app, ["show", child_prefix])
    assert show_result.exit_code == 0, show_result.output
    assert "Project relationships" in show_result.output
    assert "Fictional Programme" in show_result.output
    assert "programme_contains" in show_result.output

    export_path = tmp_path / "relationships.json"
    export_result = runner.invoke(
        app,
        [
            "export-relationships",
            "--format",
            "json",
            "--output",
            str(export_path),
        ],
    )
    assert export_result.exit_code == 0, export_result.output
    payload = json.loads(export_path.read_text(encoding="utf-8"))
    assert payload == [
        {
            "id": payload[0]["id"],
            "parent_project_id": payload[0]["parent_project_id"],
            "parent_project_name": "Fictional Programme",
            "child_project_id": payload[0]["child_project_id"],
            "child_project_name": "Fictional Campus",
            "relationship_type": "programme_contains",
            "capacity_rollup_policy": "count_parent_exclude_child",
            "source_document_id": payload[0]["source_document_id"],
            "source_title": "Fictional scope decision",
            "source_url": "https://example.invalid/scope-decision",
            "source_content_hash": "a" * 64,
            "quoted_evidence": "=The programme includes the campus.",
            "confidence": 0.95,
            "valid_from": None,
            "valid_until": None,
            "analyst_notes": None,
        }
    ]

    csv_path = tmp_path / "relationships.csv"
    csv_export = runner.invoke(
        app,
        ["export-relationships", "--format", "csv", "--output", str(csv_path)],
    )
    assert csv_export.exit_code == 0, csv_export.output
    with csv_path.open(encoding="utf-8", newline="") as handle:
        exported_row = next(csv.DictReader(handle))
    assert exported_row["quoted_evidence"] == "'=The programme includes the campus."
    reimport = runner.invoke(
        app,
        ["import-relationships", str(csv_path), "--dry-run", "--strict"],
    )
    assert reimport.exit_code == 0, reimport.output
    assert "duplicates: 1" in reimport.output
    engine.dispose()
