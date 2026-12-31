"""Offline tests for recurring quarantine monitoring and portfolio friction reporting."""

from __future__ import annotations

import json
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from typer.testing import CliRunner

from france_compute_watch.cli import app
from france_compute_watch.database import create_database_engine, initialize_database, session_scope
from france_compute_watch.discovery.monitor import (
    MonitorError,
    MonitorFetchResponse,
    assess_registry_health,
    build_monitor_digest_markdown,
    extract_webpage_digest,
    load_previous_monitor_state,
    parse_rss_feed,
    run_source_monitor,
    write_monitor_digest,
    write_monitor_manifest,
)
from france_compute_watch.importers.csv_importer import import_projects_csv
from france_compute_watch.reporting import build_markdown_report, build_portfolio_summary
from france_compute_watch.repositories import load_all_projects_with_evidence
from france_compute_watch.source_registry import (
    CollectionMethod,
    DiscoveryCadence,
    DiscoverySource,
    load_source_registry,
)

runner = CliRunner()


def _write_fictional_registry(path: Path) -> Path:
    path.write_text(
        """
version: 1
updated_at: 2026-12-01
scope: Fictional monitor test registry.
sources:
  - id: fictional-prefecture
    name: Fictional Prefecture Decisions
    publisher: Prefecture of Fictionalia
    source_type: planning_document
    authority_score: 95
    is_primary: true
    collection_method: webpage
    url: https://prefecture.example.test/decisions
    cadence: weekly
    priority: 5
    enabled: true
    languages: [fr]
    search_terms: [datacenter, permis]
    watch_for: [permit_event, status_change]
    review_after: 2027-01-10
    notes: Replace annual page in January.
  - id: fictional-news-rss
    name: Fictional Compute RSS
    publisher: Fictional Press
    source_type: general_press
    authority_score: 40
    is_primary: false
    collection_method: rss
    url: https://news.example.test/rss.xml
    cadence: daily
    priority: 4
    enabled: true
    languages: [en]
    search_terms: [compute]
    watch_for: [new_project]
  - id: fictional-overdue
    name: Fictional Overdue Index
    publisher: Fictional Agency
    source_type: planning_document
    authority_score: 90
    is_primary: true
    collection_method: webpage
    url: https://agency.example.test/2025
    cadence: monthly
    priority: 3
    enabled: false
    languages: [fr]
    watch_for: [permit_event]
    review_after: 2026-11-01
""".strip()
        + "\n",
        encoding="utf-8",
    )
    return path


def test_assess_registry_health_flags_overdue_and_due_soon(tmp_path: Path) -> None:
    registry = load_source_registry(_write_fictional_registry(tmp_path / "registry.yaml"))
    health = assess_registry_health(registry, as_of=date(2026, 12, 31), warn_days=30)

    assert health["total_sources"] == 3
    assert health["enabled_sources"] == 2
    assert health["disabled_sources"] == 1
    assert [item["id"] for item in health["overdue_review"]] == ["fictional-overdue"]
    assert [item["id"] for item in health["due_soon_review"]] == ["fictional-prefecture"]
    assert health["due_soon_review"][0]["days_remaining"] == 10


def test_parse_rss_feed_rejects_doctype_and_deduplicates() -> None:
    unsafe_xml = b'<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe "bad">]><rss/>'
    with pytest.raises(MonitorError, match="DOCTYPE or ENTITY"):
        parse_rss_feed(unsafe_xml, source_url="https://news.example.test/rss.xml")

    rss_xml = b"""<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0"><channel><title>Fictional Feed</title>
      <item>
        <title>Fictional Campus Permit Filed</title>
        <link>https://news.example.test/story-1</link>
        <guid>story-1</guid>
        <pubDate>Tue, 29 Dec 2026 08:00:00 GMT</pubDate>
      </item>
      <item>
        <title>Duplicate Story</title>
        <link>https://news.example.test/story-1</link>
        <guid>story-1</guid>
      </item>
    </channel></rss>
    """
    items = parse_rss_feed(rss_xml, source_url="https://news.example.test/rss.xml")
    assert len(items) == 1
    assert items[0]["title"] == "Fictional Campus Permit Filed"
    assert items[0]["link"] == "https://news.example.test/story-1"


def test_extract_webpage_digest_ignores_scripts_and_extracts_regulatory_links() -> None:
    html_a = b"""
    <html><head><title>Fictional Decisions</title><script>var nonce = 1;</script></head>
    <body>
      <p>Fictional compute campus update.</p>
      <a href="/docs/arrete-2026.pdf">Arrete environnemental 2026</a>
      <a href="/about">About us</a>
      <a href="javascript:void(0)">Ignore me</a>
    </body></html>
    """
    html_b = b"""
    <html><head><title>Fictional Decisions</title><script>var nonce = 999;</script></head>
    <body>
      <p>Fictional   compute   campus   update.</p>
      <a href="/docs/arrete-2026.pdf">Arrete environnemental 2026</a>
      <a href="/about">About us</a>
      <a href="javascript:void(0)">Ignore me</a>
    </body></html>
    """
    digest_a = extract_webpage_digest(
        html_a, base_url="https://prefecture.example.test/decisions", search_terms=["datacenter"]
    )
    digest_b = extract_webpage_digest(
        html_b, base_url="https://prefecture.example.test/decisions", search_terms=["datacenter"]
    )
    assert digest_a["normalized_sha256"] == digest_b["normalized_sha256"]
    assert digest_a["page_title"] == "Fictional Decisions"
    assert digest_a["matching_links"] == [
        {
            "url": "https://prefecture.example.test/docs/arrete-2026.pdf",
            "label": "Arrete environnemental 2026",
        }
    ]


def test_run_source_monitor_tracks_baseline_changes_and_preserves_state_on_error(
    tmp_path: Path,
) -> None:
    registry = load_source_registry(_write_fictional_registry(tmp_path / "registry.yaml"))
    output_root = tmp_path / "discovery"

    page_v1 = (
        b"<html><head><title>Decisions</title></head><body>"
        b'<a href="/files/permis-1.pdf">Permis 1</a></body></html>'
    )
    page_v2 = (
        b"<html><head><title>Decisions</title></head><body>"
        b'<a href="/files/permis-1.pdf">Permis 1</a>'
        b'<a href="/files/arrete-2.pdf">Arrete 2</a></body></html>'
    )
    rss_v1 = (
        b"<rss><channel><item><title>Lead A</title><guid>lead-a</guid>"
        b"<link>https://news.example.test/a</link></item></channel></rss>"
    )
    rss_v2 = (
        b"<rss><channel>"
        b"<item><title>Lead A</title><guid>lead-a</guid><link>https://news.example.test/a</link></item>"
        b"<item><title>Lead B</title><guid>lead-b</guid><link>https://news.example.test/b</link></item>"
        b"</channel></rss>"
    )

    def fetch_run1(source: DiscoverySource) -> MonitorFetchResponse:
        if source.collection_method is CollectionMethod.RSS:
            return MonitorFetchResponse(content=rss_v1, final_url=source.url)
        return MonitorFetchResponse(content=page_v1, final_url=source.url)

    run1 = run_source_monitor(
        registry,
        output_root=output_root,
        fetcher=fetch_run1,
        generated_at=datetime(2026, 12, 30, 6, 0, tzinfo=UTC),
    )
    assert run1["canonical_mutations"] is False
    assert run1["summary"]["sources_checked"] == 2
    assert run1["summary"]["new_rss_items"] == 1
    manifest_1 = output_root / "state" / "run1.json"
    write_monitor_manifest(manifest_1, run1)

    with pytest.raises(MonitorError, match="Could not write monitor manifest"):
        write_monitor_manifest(manifest_1, run1)

    baseline = load_previous_monitor_state(manifest_1)

    def fetch_run2(source: DiscoverySource) -> MonitorFetchResponse:
        if source.collection_method is CollectionMethod.RSS:
            return MonitorFetchResponse(content=rss_v2, final_url=source.url)
        return MonitorFetchResponse(content=page_v2, final_url=source.url)

    run2 = run_source_monitor(
        registry,
        output_root=output_root,
        previous_state=baseline,
        fetcher=fetch_run2,
        generated_at=datetime(2026, 12, 31, 6, 0, tzinfo=UTC),
    )
    assert run2["summary"]["sources_changed"] == 2
    assert run2["summary"]["new_rss_items"] == 1
    assert run2["summary"]["new_matching_links"] == 1

    digest = build_monitor_digest_markdown(run2)
    assert "Arrete 2" in digest
    assert "Lead B" in digest
    assert "DUE SOON" in digest
    assert "Quarantine boundary preserved" in digest
    digest_path = output_root / "state" / "digest.md"
    write_monitor_digest(digest_path, digest)
    assert digest_path.exists()

    def fetch_failing(source: DiscoverySource) -> MonitorFetchResponse:
        raise MonitorError("simulated timeout")

    run3 = run_source_monitor(
        registry,
        output_root=output_root,
        previous_state=load_previous_monitor_state(manifest_1),
        fetcher=fetch_failing,
        generated_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC),
    )
    assert run3["summary"]["sources_failed"] == 2
    assert len(run3["errors"]) == 2
    pref_result = next(r for r in run3["results"] if r["source_id"] == "fictional-prefecture")
    assert "normalized_sha256" in pref_result


def test_monitor_cli_health_and_dry_run(tmp_path: Path) -> None:
    registry_path = _write_fictional_registry(tmp_path / "registry.yaml")
    health_res = runner.invoke(
        app,
        [
            "monitor",
            "registry-health",
            "--registry",
            str(registry_path),
            "--as-of",
            "2026-12-31",
            "--format",
            "json",
        ],
    )
    assert health_res.exit_code == 0, health_res.output
    health_payload = json.loads(health_res.output)
    assert health_payload["enabled_sources"] == 2
    assert len(health_payload["overdue_review"]) == 1

    manifest_out = tmp_path / "state" / "dry-run.json"
    digest_out = tmp_path / "state" / "dry-run.md"
    dry_res = runner.invoke(
        app,
        [
            "monitor",
            "run",
            "--registry",
            str(registry_path),
            "--cadence",
            DiscoveryCadence.WEEKLY.value,
            "--dry-run",
            "--as-of",
            "2026-12-31T06:00:00Z",
            "--output",
            str(manifest_out),
            "--digest-output",
            str(digest_out),
        ],
    )
    assert dry_res.exit_code == 0, dry_res.output
    assert manifest_out.exists()
    assert digest_out.exists()
    manifest = json.loads(manifest_out.read_text(encoding="utf-8"))
    assert manifest["dry_run"] is True
    assert manifest["summary"]["sources_selected"] == 1
    assert manifest["summary"]["sources_checked"] == 0


def test_portfolio_summary_and_export_summary_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    csv_path = tmp_path / "fictional_portfolio.csv"
    csv_headers = (
        "canonical_name,operator_name,country,region,department,municipality,scope_type,"
        "status,announced_it_mw,announced_total_mw,source_publisher,source_title,source_url,"
        "source_type,source_published_at,is_primary,authority_score,quoted_evidence,"
        "claim_confidence"
    )
    row_alpha = (
        '"Fictional Alpha","Alpha Op","France","Île-de-France","Essonne","Alpha-sur-Orge",'
        '"new_campus","operational",40,,"Alpha Op","Alpha Launch",'
        '"https://alpha.example.test/launch","operator_press_release","2026-06-01",true,90,'
        '"Alpha 40 MW IT operational.",0.95'
    )
    row_beta = (
        '"Fictional Beta","Beta Op","France","Hauts-de-France","Somme","Beta-la-Plaine",'
        '"new_campus","planning",,200,"Beta Op","Beta Plan",'
        '"https://beta.example.test/plan","company_document","2026-11-01",true,90,'
        '"Beta 200 MW total electrical planned.",0.9'
    )
    row_gamma = (
        '"Fictional Gamma","Gamma Op","France","Nouvelle-Aquitaine","Gironde","Gamma-Lac",'
        '"new_campus","cancelled",120,,"Gamma Gazette","Gamma Cancelled",'
        '"https://gamma.example.test/cancel","trade_press","2026-09-15",false,70,'
        '"Gamma project cancelled.",0.85'
    )
    csv_path.write_text(
        "\n".join([csv_headers, row_alpha, row_beta, row_gamma]) + "\n", encoding="utf-8"
    )
    db_path = tmp_path / "watch.db"
    monkeypatch.setenv("FCW_DB_PATH", str(db_path))
    engine = create_database_engine(db_path)
    initialize_database(engine)
    with session_scope(engine) as session:
        import_projects_csv(session, csv_path, strict=True)
    with session_scope(engine) as session:
        projects = list(load_all_projects_with_evidence(session))
        summary = build_portfolio_summary(
            projects, generated_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC)
        )
        report_md = build_markdown_report(
            projects, generated_at=datetime(2026, 12, 31, 12, 0, tzinfo=UTC)
        )

    assert summary["totals"]["projects"] == 3
    assert summary["scope_aware_capacity"]["announced_it_mw"] == 160.0
    assert summary["scope_aware_capacity"]["announced_total_mw"] == 200.0
    assert summary["regulatory_friction"]["pre_construction_pipeline_projects"] == 1
    assert summary["regulatory_friction"]["inactive_paused_or_cancelled_projects"] == 1
    assert summary["regulatory_friction"]["attrition_share_of_non_existing_percent"] == 50.0
    assert "## Pipeline conversion and regulatory friction" in report_md
    assert "## Regional distribution" in report_md

    summary_out = tmp_path / "portfolio_summary.json"
    cli_res = runner.invoke(app, ["export-summary", "--output", str(summary_out)])
    assert cli_res.exit_code == 0, cli_res.output
    written = json.loads(summary_out.read_text(encoding="utf-8"))
    assert written["totals"]["projects"] == 3
    assert written["scope_aware_capacity"]["announced_total_mw"] == 200.0
