"""Tests for public-facing lifecycle communication categories."""

from datetime import UTC, datetime

import pytest

from france_compute_watch.lifecycle import CommunicationStage, communication_stage
from france_compute_watch.models import Project, ProjectStatus, ScopeType
from france_compute_watch.reporting import build_markdown_report
from france_compute_watch.repositories import resolved_project_record


@pytest.mark.parametrize(
    ("status", "expected"),
    (
        (ProjectStatus.OPERATIONAL, CommunicationStage.EXISTING),
        (ProjectStatus.UNDER_CONSTRUCTION, CommunicationStage.UNDER_CONSTRUCTION),
        (ProjectStatus.COMMISSIONING, CommunicationStage.UNDER_CONSTRUCTION),
        (ProjectStatus.ANNOUNCED, CommunicationStage.PROJECT),
        (ProjectStatus.PLANNING, CommunicationStage.PROJECT),
        (ProjectStatus.PERMITTED, CommunicationStage.PROJECT),
        (ProjectStatus.SITE_PREPARATION, CommunicationStage.PROJECT),
        (ProjectStatus.PAUSED, CommunicationStage.INACTIVE),
        (ProjectStatus.CANCELLED, CommunicationStage.INACTIVE),
        (ProjectStatus.RUMOR, CommunicationStage.UNCERTAIN),
        (ProjectStatus.UNKNOWN, CommunicationStage.UNCERTAIN),
    ),
)
def test_communication_stage_preserves_strict_status_boundaries(
    status: ProjectStatus, expected: CommunicationStage
) -> None:
    assert communication_stage(status) == expected


def test_resolved_project_record_exposes_communication_stage() -> None:
    project = Project(
        id="00000001-0000-0000-0000-000000000001",
        canonical_name="Fictional Project",
        scope_type=ScopeType.UNKNOWN,
        current_status=ProjectStatus.SITE_PREPARATION,
    )

    record = resolved_project_record(project)

    assert record["current_status"] == "site_preparation"
    assert record["communication_stage"] == "project"


def test_portfolio_report_separates_communication_categories() -> None:
    projects = [
        Project(
            id="00000001-0000-0000-0000-000000000001",
            canonical_name="Fictional Existing Facility",
            current_status=ProjectStatus.OPERATIONAL,
        ),
        Project(
            id="00000002-0000-0000-0000-000000000002",
            canonical_name="Fictional Construction",
            current_status=ProjectStatus.UNDER_CONSTRUCTION,
        ),
        Project(
            id="00000003-0000-0000-0000-000000000003",
            canonical_name="Fictional Site Preparation",
            current_status=ProjectStatus.SITE_PREPARATION,
        ),
        Project(
            id="00000004-0000-0000-0000-000000000004",
            canonical_name="Fictional Cancelled Entry",
            current_status=ProjectStatus.CANCELLED,
        ),
        Project(
            id="00000005-0000-0000-0000-000000000005",
            canonical_name="Fictional Uncertain Entry",
            current_status=ProjectStatus.UNKNOWN,
        ),
    ]

    report = build_markdown_report(
        projects,
        generated_at=datetime(2026, 7, 26, 12, tzinfo=UTC),
    )

    assert "- Existing data centers: 1" in report
    assert "- Data centers under construction: 1" in report
    assert "- Data center projects: 1" in report
    assert "- Inactive entries: 1" in report
    assert "- Uncertain entries: 1" in report
    assert "## Existing data centers" in report
    assert "Fictional Existing Facility (`00000001`) — `operational`" in report
    assert "## Data centers under construction" in report
    assert "Fictional Construction (`00000002`) — `under_construction`" in report
    assert "## Data center projects" in report
    assert "Fictional Site Preparation (`00000003`) — `site_preparation`" in report
    assert "## Inactive entries" in report
    assert "Fictional Cancelled Entry (`00000004`) — `cancelled`" in report
    assert "## Uncertain entries" in report
    assert "Fictional Uncertain Entry (`00000005`) — `unknown`" in report
