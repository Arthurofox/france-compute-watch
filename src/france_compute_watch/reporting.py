"""Aggregate Markdown and portfolio-summary reporting without double-counting."""

from __future__ import annotations

import json
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from france_compute_watch.aggregation import aggregate_capacity
from france_compute_watch.lifecycle import CommunicationStage, communication_stage
from france_compute_watch.models import Project, ProjectStatus
from france_compute_watch.resolution import resolve_claims

PORTFOLIO_SUMMARY_SCHEMA_VERSION = 1


def _resolved_number(project: Project, field_name: str) -> tuple[float | None, bool]:
    resolved = resolve_claims(project.claims, field_name)
    if resolved.best is None:
        return None, False
    return float(resolved.best.value), resolved.has_conflict


def _share_percent(part: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return round((part / total) * 100.0, 1)


def build_portfolio_summary(
    projects: list[Project], *, generated_at: datetime | None = None
) -> dict[str, Any]:
    """Build a deterministic, scope-aware portfolio and pipeline-friction summary."""
    now = generated_at or datetime.now(UTC)
    as_of = now.date()
    stale_threshold = as_of - timedelta(days=90)

    announced_it = aggregate_capacity(projects, "announced_it_mw", as_of=as_of)
    announced_total = aggregate_capacity(projects, "announced_total_mw", as_of=as_of)
    estimated_it = aggregate_capacity(projects, "estimated_it_mw", as_of=as_of)

    status_counts: Counter[str] = Counter()
    operator_counts: Counter[str] = Counter()
    stage_projects: dict[CommunicationStage, list[Project]] = {
        stage: [] for stage in CommunicationStage
    }
    region_projects: dict[str, list[Project]] = {}

    unknown_power_count = 0
    conflict_count = 0
    stale_count = 0
    low_confidence_count = 0
    total_claims = 0
    distinct_sources: dict[str, bool] = {}

    for project in projects:
        status_counts[project.current_status.value] += 1
        operator_counts[project.operator_name or "Unknown"] += 1
        stage_projects[communication_stage(project.current_status)].append(project)
        region_name = project.region or "Unspecified / National"
        region_projects.setdefault(region_name, []).append(project)

        announced, announced_conflict = _resolved_number(project, "announced_it_mw")
        estimated, estimated_conflict = _resolved_number(project, "estimated_it_mw")
        if announced is None and estimated is None:
            unknown_power_count += 1
        claim_fields = {claim.field_name for claim in project.claims}
        if (
            announced_conflict
            or estimated_conflict
            or any(
                resolve_claims(project.claims, field_name).has_conflict
                for field_name in claim_fields
            )
        ):
            conflict_count += 1
        if project.status_confidence is None or project.status_confidence < 0.5:
            low_confidence_count += 1
        if project.last_verified_at is None or project.last_verified_at.date() < stale_threshold:
            stale_count += 1
        total_claims += len(project.claims)
        for claim in project.claims:
            if claim.source_document is not None:
                distinct_sources[claim.source_document.id] = bool(claim.source_document.is_primary)

    pipeline_by_stage: dict[str, dict[str, Any]] = {}
    for stage in CommunicationStage:
        members = stage_projects[stage]
        stage_it = aggregate_capacity(members, "announced_it_mw", as_of=as_of)
        stage_total = aggregate_capacity(members, "announced_total_mw", as_of=as_of)
        pipeline_by_stage[stage.value] = {
            "project_count": len(members),
            "share_percent": _share_percent(len(members), len(projects)),
            "scope_aware_announced_it_mw": round(stage_it.total_mw, 3),
            "scope_aware_announced_total_mw": round(stage_total.total_mw, 3),
        }

    pipeline_by_status: dict[str, dict[str, Any]] = {}
    for status in ProjectStatus:
        members = [project for project in projects if project.current_status is status]
        if not members:
            continue
        status_it = aggregate_capacity(members, "announced_it_mw", as_of=as_of)
        status_total = aggregate_capacity(members, "announced_total_mw", as_of=as_of)
        pipeline_by_status[status.value] = {
            "project_count": len(members),
            "share_percent": _share_percent(len(members), len(projects)),
            "scope_aware_announced_it_mw": round(status_it.total_mw, 3),
            "scope_aware_announced_total_mw": round(status_total.total_mw, 3),
        }

    pre_construction = len(stage_projects[CommunicationStage.PROJECT])
    active_construction = len(stage_projects[CommunicationStage.UNDER_CONSTRUCTION])
    inactive = len(stage_projects[CommunicationStage.INACTIVE])
    non_existing_tracked = pre_construction + active_construction + inactive

    regions: list[dict[str, Any]] = []
    for region_name, members in sorted(
        region_projects.items(), key=lambda item: (-len(item[1]), item[0])
    ):
        region_it = aggregate_capacity(members, "announced_it_mw", as_of=as_of)
        region_total = aggregate_capacity(members, "announced_total_mw", as_of=as_of)
        stage_counter = Counter(communication_stage(project.current_status) for project in members)
        regions.append(
            {
                "region": region_name,
                "project_count": len(members),
                "existing_count": stage_counter[CommunicationStage.EXISTING],
                "under_construction_count": stage_counter[CommunicationStage.UNDER_CONSTRUCTION],
                "pipeline_project_count": stage_counter[CommunicationStage.PROJECT],
                "inactive_count": stage_counter[CommunicationStage.INACTIVE],
                "scope_aware_announced_it_mw": round(region_it.total_mw, 3),
                "scope_aware_announced_total_mw": round(region_total.total_mw, 3),
            }
        )

    return {
        "schema_version": PORTFOLIO_SUMMARY_SCHEMA_VERSION,
        "generated_at": now.isoformat(),
        "totals": {
            "projects": len(projects),
            "claims": total_claims,
            "sources": len(distinct_sources),
            "primary_sources": sum(1 for is_primary in distinct_sources.values() if is_primary),
            "projects_with_unknown_it_power": unknown_power_count,
            "projects_with_conflicts": conflict_count,
            "projects_low_confidence": low_confidence_count,
            "projects_stale_over_90_days": stale_count,
        },
        "scope_aware_capacity": {
            "announced_it_mw": round(announced_it.total_mw, 3),
            "announced_it_excluded_projects": len(announced_it.excluded_project_ids),
            "announced_total_mw": round(announced_total.total_mw, 3),
            "announced_total_excluded_projects": len(announced_total.excluded_project_ids),
            "estimated_it_mw": round(estimated_it.total_mw, 3),
            "estimated_it_excluded_projects": len(estimated_it.excluded_project_ids),
            "note": (
                "IT load and total electrical capacity are tracked separately and never converted "
                "into one another. Unknown capacities are never treated as zero."
            ),
        },
        "regulatory_friction": {
            "existing_operational_projects": len(stage_projects[CommunicationStage.EXISTING]),
            "active_construction_projects": active_construction,
            "pre_construction_pipeline_projects": pre_construction,
            "inactive_paused_or_cancelled_projects": inactive,
            "pre_construction_share_of_non_existing_percent": _share_percent(
                pre_construction, non_existing_tracked
            ),
            "attrition_share_of_non_existing_percent": _share_percent(
                inactive, non_existing_tracked
            ),
        },
        "pipeline_by_stage": pipeline_by_stage,
        "pipeline_by_status": pipeline_by_status,
        "regional_distribution": regions,
        "operator_counts": dict(sorted(operator_counts.items())),
    }


def build_markdown_report(projects: list[Project], *, generated_at: datetime | None = None) -> str:
    """Build a deterministic project portfolio report from resolved values."""
    now = generated_at or datetime.now(UTC)
    summary = build_portfolio_summary(projects, generated_at=now)
    status_counts = Counter(project.current_status.value for project in projects)
    operator_counts = Counter(project.operator_name or "Unknown" for project in projects)
    announced_aggregate = aggregate_capacity(projects, "announced_it_mw", as_of=now.date())
    announced_total_aggregate = aggregate_capacity(projects, "announced_total_mw", as_of=now.date())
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

    friction = summary["regulatory_friction"]
    regional_rows = [
        "| Region | Total | Existing | Under construction | Pipeline | Inactive | "
        "Announced IT MW | Announced Total MW |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        *[
            f"| {row['region']} | {row['project_count']} | {row['existing_count']} | "
            f"{row['under_construction_count']} | {row['pipeline_project_count']} | "
            f"{row['inactive_count']} | {row['scope_aware_announced_it_mw']:g} | "
            f"{row['scope_aware_announced_total_mw']:g} |"
            for row in summary["regional_distribution"]
        ],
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
        "- Known scope-aware announced total electrical power: "
        f"{announced_total_aggregate.total_mw:g} MW",
        f"- Known scope-aware estimated IT power: {estimated_aggregate.total_mw:g} MW",
        "- "
        f"{len(announced_aggregate.excluded_project_ids)} projects excluded from announced IT "
        "aggregation",
        "- "
        f"{len(announced_total_aggregate.excluded_project_ids)} projects excluded from announced "
        "total electrical aggregation",
        "- "
        f"{len(estimated_aggregate.excluded_project_ids)} projects excluded from estimated IT "
        "aggregation",
        f"- Projects with unknown IT power: {len(unknown_power)}",
        f"- Projects with contradictory claims: {len(conflicts)}",
        "",
        "Resolved values are aggregated according to source-backed project relationships and their "
        "explicit rollup policies. Unknown values and scopes awaiting relationship review are not "
        "included. IT load and total electrical capacity are never converted into one another. "
        "When claims conflict, the highest-scoring candidate is used and the conflict remains "
        "flagged.",
        "",
        "## Pipeline conversion and regulatory friction",
        "",
        "- Pre-construction pipeline (`announced`, `planning`, `permitted`, `site_preparation`): "
        f"{friction['pre_construction_pipeline_projects']} projects "
        f"({friction['pre_construction_share_of_non_existing_percent']}% of non-existing "
        "tracked entries)",
        "- Active construction (`under_construction`, `commissioning`): "
        f"{friction['active_construction_projects']} projects",
        f"- Paused or cancelled entries: {friction['inactive_paused_or_cancelled_projects']} "
        f"projects ({friction['attrition_share_of_non_existing_percent']}% of non-existing "
        "tracked entries)",
        "",
        "## Regional distribution",
        "",
        *regional_rows,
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


def write_portfolio_summary_json(
    projects: list[Project],
    output: Path,
    *,
    generated_at: datetime | None = None,
) -> dict[str, Any]:
    """Write a deterministic portfolio-summary JSON snapshot for external consumers."""
    summary = build_portfolio_summary(projects, generated_at=generated_at)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return summary


def report_date() -> date:
    """Expose the current report date for callers that need a date-only value."""
    return date.today()
