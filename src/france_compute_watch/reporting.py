"""Aggregate Markdown reporting without double-counting resolved project values."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from france_compute_watch.models import Project, ProjectStatus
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
    announced_total = 0.0
    estimated_total = 0.0
    unknown_power: list[Project] = []
    conflicts: list[Project] = []
    under_construction: list[Project] = []
    low_confidence: list[Project] = []
    stale: list[Project] = []
    stale_threshold = now.date() - timedelta(days=90)

    for project in projects:
        announced, announced_conflict = _resolved_number(project, "announced_it_mw")
        estimated, estimated_conflict = _resolved_number(project, "estimated_it_mw")
        if announced is not None:
            announced_total += announced
        if estimated is not None:
            estimated_total += estimated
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
        if project.current_status == ProjectStatus.UNDER_CONSTRUCTION:
            under_construction.append(project)
        if project.status_confidence is None or project.status_confidence < 0.5:
            low_confidence.append(project)
        if project.last_verified_at is None or project.last_verified_at.date() < stale_threshold:
            stale.append(project)

    def distribution_lines(counter: Counter[str]) -> list[str]:
        return [f"- {name}: {count}" for name, count in sorted(counter.items())] or ["- None"]

    def project_lines(items: list[Project]) -> list[str]:
        return [f"- {project.canonical_name} (`{project.id[:8]}`)" for project in items] or [
            "- None"
        ]

    lines = [
        "# France Compute Watch Report",
        "",
        f"Generated at: {now.isoformat()}",
        "",
        "## Portfolio summary",
        "",
        f"- Total projects: {len(projects)}",
        f"- Known resolved announced IT power: {announced_total:g} MW",
        f"- Known resolved estimated IT power: {estimated_total:g} MW",
        f"- Projects with unknown IT power: {len(unknown_power)}",
        f"- Projects with contradictory claims: {len(conflicts)}",
        "",
        "Resolved values are counted once per project. Unknown values are not included in sums. "
        "When claims conflict, the highest-scoring candidate is used and the conflict remains "
        "flagged.",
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
        "## Under construction",
        "",
        *project_lines(under_construction),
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
