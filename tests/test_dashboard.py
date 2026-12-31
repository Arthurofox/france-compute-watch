"""Offline tests for the static editorial dashboard generator."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from typer.testing import CliRunner

from france_compute_watch.cli import app
from france_compute_watch.dashboard import (
    build_dashboard_payload,
    render_dashboard_html,
    write_dashboard_html,
)
from france_compute_watch.database import create_database_engine, initialize_database, session_scope
from france_compute_watch.importers.csv_importer import import_projects_csv
from france_compute_watch.repositories import load_all_projects_with_evidence

runner = CliRunner()


def test_dashboard_payload_escapes_script_tags_and_builds_via_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    csv_path = tmp_path / "fictional_dashboard.csv"
    headers = (
        "canonical_name,operator_name,country,region,department,municipality,scope_type,"
        "status,announced_it_mw,announced_total_mw,source_publisher,source_title,source_url,"
        "source_type,source_published_at,is_primary,authority_score,quoted_evidence,"
        "claim_confidence"
    )
    row_one = (
        '"Fictional Delta Campus","Delta Op","France","Île-de-France","Essonne","Delta-sur-Orge",'
        '"new_campus","permitted",120,180,"Fictional Prefecture","Permit </script> Notice",'
        '"https://prefecture.example.test/delta","planning_document","2026-10-15",true,98,'
        '"Granted permit for 120 MW IT and 180 MW total electrical.",0.98'
    )
    row_two = (
        '"Fictional Echo Site","Echo Op","France","Hauts-de-France","Somme","Echo-la-Plaine",'
        '"new_campus","operational",45,,"Echo Operator","Echo Launch",'
        '"https://echo.example.test/launch","operator_press_release","2026-06-01",true,92,'
        '"Echo 45 MW IT operational.",0.95'
    )
    csv_path.write_text("\n".join([headers, row_one, row_two]) + "\n", encoding="utf-8")

    db_path = tmp_path / "watch.db"
    monkeypatch.setenv("FCW_DB_PATH", str(db_path))
    engine = create_database_engine(db_path)
    initialize_database(engine)
    with session_scope(engine) as session:
        import_projects_csv(session, csv_path, strict=True)
    with session_scope(engine) as session:
        projects = list(load_all_projects_with_evidence(session))
        payload = build_dashboard_payload(
            projects, generated_at=datetime(2026, 12, 31, 17, 0, tzinfo=UTC)
        )
        html_doc = render_dashboard_html(payload)

    assert payload["summary"]["totals"]["projects"] == 2
    assert len(payload["projects"]) == 2
    assert payload["projects"][0]["canonical_name"] == "Fictional Delta Campus"
    assert "</script> Notice" not in html_doc
    assert "\\u003c/script\\u003e Notice" in html_doc
    assert "France Compute Watch" in html_doc
    assert "prefers-reduced-motion" in html_doc

    out_path = tmp_path / "dashboard" / "index.html"
    cli_res = runner.invoke(app, ["build-dashboard", "--output", str(out_path)])
    assert cli_res.exit_code == 0, cli_res.output
    assert out_path.exists()
    written_html = out_path.read_text(encoding="utf-8")
    assert "Fictional Delta Campus" in written_html

    direct_out = tmp_path / "direct.html"
    with session_scope(engine) as session:
        write_dashboard_html(
            list(load_all_projects_with_evidence(session)),
            direct_out,
            generated_at=datetime(2026, 12, 31, 17, 0, tzinfo=UTC),
        )
    assert direct_out.exists()
