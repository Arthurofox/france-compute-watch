"""Aggregate Markdown reporting without double-counting resolved project values."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from france_compute_watch.aggregation import aggregate_capacity
from france_compute_watch.lifecycle import CommunicationStage, communication_stage
from france_compute_watch.models import Project
from france_compute_watch.resolution import resolve_claims


def _resolved_number(project: Project, field_name: str) -> tuple[float | None, bool]:
    resolved = resolve_claims(project.claims, field_name)
    if resolved.best is None:
        return None, False
    return float(resolved.best.value), resolved.has_conflict


def build_markdown_report(projects: list[Project], *, generated_at: datetime | None = None) -> str:
    """Build a deterministic project portfolio report from resolved values."""
    now = generated_at or datetime.now(UTC)
    status_counts = Counter(project.current_status.value for project in projects)
    operator_counts = Counter(project.operator_name or "Unknown" for project in projects)
    announced_aggregate = aggregate_capacity(projects, "announced_it_mw", as_of=now.date())
    estimated_aggregate = aggregate_capacity(projects, "estimated_it_mw", as_of=now.date())
    unknown_power: list[Project] = []
    conflicts: list[Project] = []
    projects_by_stage: dict[CommunicationStage, list[Project]] = {
        stage: [] for stage in CommunicationStage
    }
    low_confidence: list[Project] = []
    stale: list[Project] = []
    stale_threshold = now.date() - timedelta(days=90)

    for project in projects:
        announced, announced_conflict = _resolved_number(project, "announced_it_mw")
        estimated, estimated_conflict = _resolved_number(project, "estimated_it_mw")
        if announced is None and estimated is None:
            unknown_power.append(project)
        claim_fields = {claim.field_name for claim in project.claims}
        if (
            announced_conflict
            or estimated_conflict
            or any(
                resolve_claims(project.claims, field_name).has_conflict
                for field_name in claim_fields
            )
        ):
            conflicts.append(project)
        projects_by_stage[communication_stage(project.current_status)].append(project)
        if project.status_confidence is None or project.status_confidence < 0.5:
            low_confidence.append(project)
        if project.last_verified_at is None or project.last_verified_at.date() < stale_threshold:
            stale.append(project)

    def distribution_lines(counter: Counter[str]) -> list[str]:
        return [f"- {name}: {count}" for name, count in sorted(counter.items())] or ["- None"]

    def project_lines(items: list[Project], *, include_status: bool = False) -> list[str]:
        if not items:
            return ["- None"]
        return [
            f"- {project.canonical_name} (`{project.id[:8]}`)"
            + (f" — `{project.current_status.value}`" if include_status else "")
            for project in items
        ]

    lines = [
        "# France Compute Watch Report",
        "",
        f"Generated at: {now.isoformat()}",
        "",
        "## Portfolio summary",
        "",
        f"- Total projects: {len(projects)}",
        f"- Known scope-aware announced IT power: {announced_aggregate.total_mw:g} MW",
        f"- Known scope-aware estimated IT power: {estimated_aggregate.total_mw:g} MW",
        "- "
        f"{len(announced_aggregate.excluded_project_ids)} projects excluded from announced IT "
        "aggregation",
        "- "
        f"{len(estimated_aggregate.excluded_project_ids)} projects excluded from estimated IT "
        "aggregation",
        f"- Projects with unknown IT power: {len(unknown_power)}",
        f"- Projects with contradictory claims: {len(conflicts)}",
        "",
        "Resolved values are aggregated according to source-backed project relationships and their "
        "explicit rollup policies. Unknown values and scopes awaiting relationship review are not "
        "included. When claims conflict, the highest-scoring candidate is used and the conflict "
        "remains flagged.",
        "",
        "## Communication categories",
        "",
        f"- Existing data centers: {len(projects_by_stage[CommunicationStage.EXISTING])}",
        "- Data centers under construction: "
        f"{len(projects_by_stage[CommunicationStage.UNDER_CONSTRUCTION])}",
        f"- Data center projects: {len(projects_by_stage[CommunicationStage.PROJECT])}",
        f"- Inactive entries: {len(projects_by_stage[CommunicationStage.INACTIVE])}",
        f"- Uncertain entries: {len(projects_by_stage[CommunicationStage.UNCERTAIN])}",
        "",
        "These categories are conservative communication labels. `operational` means existing; "
        "only `under_construction` and `commissioning` are grouped as under construction; "
        "`announced`, `planning`, `permitted`, and `site_preparation` remain projects. The exact "
        "evidence-backed status is shown for every entry below.",
        "",
        "## Status distribution",
        "",
        *distribution_lines(status_counts),
        "",
        "## Operator distribution",
        "",
        *distribution_lines(operator_counts),
        "",
        "## Projects with unknown IT power",
        "",
        *project_lines(unknown_power),
        "",
        "## Projects with contradictory claims",
        "",
        *project_lines(conflicts),
        "",
        "## Not verified in more than 90 days",
        "",
        *project_lines(stale),
        "",
        "## Existing data centers",
        "",
        *project_lines(projects_by_stage[CommunicationStage.EXISTING], include_status=True),
        "",
        "## Data centers under construction",
        "",
        *project_lines(
            projects_by_stage[CommunicationStage.UNDER_CONSTRUCTION], include_status=True
        ),
        "",
        "## Data center projects",
        "",
        *project_lines(projects_by_stage[CommunicationStage.PROJECT], include_status=True),
        "",
        "## Inactive entries",
        "",
        *project_lines(projects_by_stage[CommunicationStage.INACTIVE], include_status=True),
        "",
        "## Uncertain entries",
        "",
        *project_lines(projects_by_stage[CommunicationStage.UNCERTAIN], include_status=True),
        "",
        "## Low-confidence projects",
        "",
        *project_lines(low_confidence),
        "",
    ]
    return "\n".join(lines)


def write_markdown_report(projects: list[Project], output: Path) -> None:
    """Write a Markdown report, creating its parent directory."""
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_markdown_report(projects), encoding="utf-8")


def report_date() -> date:
    """Expose the current report date for callers that need a date-only value."""
    return date.today()
