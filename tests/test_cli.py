"""Offline command-line smoke tests."""

import json
from pathlib import Path

from sqlalchemy.orm import Session
from typer.testing import CliRunner

from france_compute_watch.cli import app
from france_compute_watch.database import create_database_engine, initialize_database
from france_compute_watch.models import DiscoveryCandidate, Project

runner = CliRunner()


def test_interactive_rejection_clears_automatic_project_hint(tmp_path: Path, monkeypatch) -> None:
    database_path = tmp_path / "watch.db"
    monkeypatch.setenv("FCW_DB_PATH", str(database_path))
    engine = create_database_engine(database_path)
    initialize_database(engine)
    with Session(engine) as session:
        project = Project(
            canonical_name="Example Campus",
            operator_name="Fictional Compute",
            municipality="Exampleville",
        )
        candidate = DiscoveryCandidate(
            raw_name="Example Campus",
            raw_operator="Fictional Compute",
            raw_city="Exampleville",
            source_name="fictional-registry",
            source_external_id="example-campus",
            source_url="https://example.invalid/candidates/example-campus",
        )
        session.add_all((project, candidate))
        session.commit()
        candidate_id = candidate.id

    result = runner.invoke(app, ["review-candidates", "--limit", "1"], input="r\n")

    assert result.exit_code == 0, result.output
    with Session(engine) as session:
        candidate = session.get(DiscoveryCandidate, candidate_id)
        assert candidate is not None
        assert candidate.review_status.value == "rejected"
        assert candidate.possible_match_project_id is None
        assert candidate.dedupe_score is None
    engine.dispose()


def test_cli_init_import_list_show_export_and_report(
    tmp_path: Path, fictional_csv_path: Path, monkeypatch
) -> None:
    database_path = tmp_path / "state" / "watch.db"
    monkeypatch.setenv("FCW_DB_PATH", str(database_path))

    init_result = runner.invoke(app, ["init"])
    assert init_result.exit_code == 0, init_result.output
    assert database_path.exists()

    candidate_export_path = tmp_path / "exports" / "candidates.csv"
    candidate_export_result = runner.invoke(
        app,
        ["export-candidates", "--output", str(candidate_export_path)],
    )
    assert candidate_export_result.exit_code == 0, candidate_export_result.output
    assert "source_external_id" in candidate_export_path.read_text(encoding="utf-8")
    assert b"\r\n" not in candidate_export_path.read_bytes()

    cluster_export_path = tmp_path / "exports" / "clusters.json"
    cluster_result = runner.invoke(
        app,
        [
            "cluster-candidates",
            "--output",
            str(cluster_export_path),
            "--as-of",
            "2026-07-16T19:00:00Z",
        ],
    )
    assert cluster_result.exit_code == 0, cluster_result.output
    assert '"automatic_merge": false' in cluster_export_path.read_text(encoding="utf-8")
    assert '"generated_at": "2026-07-16T19:00:00+00:00"' in cluster_export_path.read_text(
        encoding="utf-8"
    )

    dry_run_result = runner.invoke(app, ["import-projects", str(fictional_csv_path), "--dry-run"])
    assert dry_run_result.exit_code == 0, dry_run_result.output
    assert "no changes were saved" in dry_run_result.output

    import_result = runner.invoke(app, ["import-projects", str(fictional_csv_path)])
    assert import_result.exit_code == 0, import_result.output
    assert "Claims created" in import_result.output

    list_result = runner.invoke(app, ["list-projects"])
    assert list_result.exit_code == 0, list_result.output
    assert "Example" in list_result.output
    assert "Stage" in list_result.output
    assert "Project" in list_result.output

    project_prefix = _extract_project_prefix(database_path)
    show_result = runner.invoke(app, ["show", project_prefix])
    assert show_result.exit_code == 0, show_result.output
    assert "Resolved claims" in show_result.output
    assert "Sources" in show_result.output

    export_path = tmp_path / "exports" / "projects.json"
    export_result = runner.invoke(app, ["export", "--format", "json", "--output", str(export_path)])
    assert export_result.exit_code == 0, export_result.output
    assert '"has_conflict": false' in export_path.read_text(encoding="utf-8")
    assert '"communication_stage": "project"' in export_path.read_text(encoding="utf-8")

    csv_export_path = tmp_path / "exports" / "projects.csv"
    csv_export_result = runner.invoke(
        app,
        ["export", "--format", "csv", "--output", str(csv_export_path)],
    )
    assert csv_export_result.exit_code == 0, csv_export_result.output
    assert b"\r\n" not in csv_export_path.read_bytes()
    csv_header = csv_export_path.read_text(encoding="utf-8").splitlines()[0].split(",")
    assert "communication_stage" in csv_header
    assert csv_header.index("communication_stage") < csv_header.index("current_status")

    report_path = tmp_path / "reports" / "portfolio.md"
    report_result = runner.invoke(app, ["report", "--output", str(report_path)])
    assert report_result.exit_code == 0, report_result.output
    report_text = report_path.read_text(encoding="utf-8")
    assert "Total projects: 1" in report_text
    assert "Data center projects: 1" in report_text


def _extract_project_prefix(database_path: Path) -> str:
    from sqlalchemy import create_engine, select
    from sqlalchemy.orm import Session

    from france_compute_watch.models import Project

    with Session(create_engine(f"sqlite:///{database_path}")) as session:
        project_id = session.scalar(select(Project.id))
    assert project_id is not None
    return project_id[:8]


def test_duplicates_json_exposes_negative_match_signals(tmp_path: Path, monkeypatch) -> None:
    database_path = tmp_path / "watch.db"
    monkeypatch.setenv("FCW_DB_PATH", str(database_path))
    engine = create_database_engine(database_path)
    initialize_database(engine)
    with Session(engine) as session:
        session.add_all(
            (
                DiscoveryCandidate(
                    raw_name="Fictional Marseille Primary",
                    raw_operator="Fictional Compute",
                    raw_city="Marseille",
                    postal_code="13015",
                    source_name="fictional-a",
                    source_external_id="primary-a",
                    source_url="https://example.invalid/a",
                ),
                DiscoveryCandidate(
                    raw_name="Fictional Marseille Primary",
                    raw_operator="Fictional Compute",
                    raw_city="Marseille",
                    postal_code="93200",
                    source_name="fictional-b",
                    source_external_id="primary-b",
                    source_url="https://example.invalid/b",
                ),
            )
        )
        session.commit()

    result = runner.invoke(app, ["duplicates", "--format", "json"])

    assert result.exit_code == 0, result.output
    payload = json.loads(result.output)
    assert payload["pairs"][0]["conflicts"] == ["postal_code_conflict"]
