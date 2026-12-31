"""Static editorial dashboard generator for France Compute Watch (Kroalist edition)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from france_compute_watch.lifecycle import communication_stage
from france_compute_watch.models import Project
from france_compute_watch.reporting import build_portfolio_summary
from france_compute_watch.repositories import resolved_project_record
from france_compute_watch.resolution import resolve_claims

SUBSTACK_ESSAY_URL = "https://europeanaicomputewatch.substack.com/p/europes-ai-infrastructure-gap"
GITHUB_REPO_URL = "https://github.com/Arthurofox/france-compute-watch"
DASHBOARD_DATA_SCHEMA_VERSION = 1
DASHBOARD_TEMPLATE_PATH = Path(__file__).parent / "templates" / "dashboard.html"


def _safe_json_for_script(payload: dict[str, Any]) -> str:
    """Serialize JSON safely for embedding inside an HTML script tag."""
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return (
        raw.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def _extract_project_provenance(project: Project) -> dict[str, Any]:
    """Serialize one project's resolved metrics, conflicts, relationships, and sources."""
    record = resolved_project_record(project)
    claim_fields = sorted({claim.field_name for claim in project.claims})
    conflicts: list[dict[str, Any]] = []
    for field_name in claim_fields:
        resolved = resolve_claims(project.claims, field_name)
        if not resolved.has_conflict or resolved.best is None:
            continue
        conflicts.append(
            {
                "field": field_name,
                "selected": str(resolved.best.value),
                "competing": [
                    {
                        "value": str(item.value),
                        "publisher": item.claim.source_document.publisher
                        if item.claim.source_document
                        else "Unknown",
                        "published_at": item.claim.source_document.published_at.isoformat()
                        if item.claim.source_document and item.claim.source_document.published_at
                        else None,
                    }
                    for item in resolved.competing[:5]
                ],
            }
        )

    sources_by_id: dict[str, dict[str, Any]] = {}
    for claim in project.claims:
        source = claim.source_document
        if source is None:
            continue
        existing = sources_by_id.get(source.id)
        if existing is None:
            sources_by_id[source.id] = {
                "publisher": source.publisher,
                "title": source.title,
                "url": source.url,
                "source_type": source.source_type.value,
                "published_at": source.published_at.isoformat() if source.published_at else None,
                "is_primary": bool(source.is_primary),
                "authority_score": source.authority_score,
                "excerpt": claim.quoted_evidence,
            }
        elif not existing.get("excerpt") and claim.quoted_evidence:
            existing["excerpt"] = claim.quoted_evidence

    sources = sorted(
        sources_by_id.values(),
        key=lambda item: (
            not item["is_primary"],
            -(item["authority_score"] or 0),
            item["published_at"] or "",
        ),
    )

    relationships: list[dict[str, str]] = []
    for rel in project.parent_relationships:
        if rel.parent is not None:
            relationships.append(
                {
                    "direction": "parent",
                    "name": rel.parent.canonical_name,
                    "type": rel.relationship_type.value,
                    "policy": rel.capacity_rollup_policy.value,
                }
            )
    for rel in project.child_relationships:
        if rel.child is not None:
            relationships.append(
                {
                    "direction": "child",
                    "name": rel.child.canonical_name,
                    "type": rel.relationship_type.value,
                    "policy": rel.capacity_rollup_policy.value,
                }
            )

    notes_resolved = resolve_claims(project.claims, "notes")
    latest_note = str(notes_resolved.best.value) if notes_resolved.best is not None else None

    return {
        "id": project.id[:8],
        "canonical_name": record["canonical_name"],
        "operator_name": record["operator_name"],
        "owner_name": record["owner_name"],
        "developer_name": record["developer_name"],
        "region": record["region"] or "Unspecified / National",
        "department": record["department"],
        "municipality": record["municipality"],
        "scope_type": record["scope_type"],
        "stage": communication_stage(project.current_status).value,
        "status": record["current_status"],
        "announced_it_mw": record["announced_it_mw"],
        "announced_total_mw": record["announced_total_mw"],
        "estimated_it_mw": record["estimated_it_mw"],
        "has_conflict": bool(record["has_conflict"]),
        "last_verified_at": record["last_verified_at"],
        "claims_count": len(project.claims),
        "primary_sources_count": sum(1 for item in sources if item["is_primary"]),
        "sources_count": len(sources),
        "note": latest_note,
        "conflicts": conflicts,
        "relationships": relationships,
        "sources": sources[:10],
    }


def build_dashboard_payload(
    projects: list[Project], *, generated_at: datetime | None = None
) -> dict[str, Any]:
    """Assemble the deterministic payload consumed by the static editorial dashboard."""
    now = generated_at or datetime.now(UTC)
    summary = build_portfolio_summary(projects, generated_at=now)
    project_rows = [_extract_project_provenance(project) for project in projects]
    project_rows.sort(
        key=lambda row: (
            -(row["announced_it_mw"] or 0.0),
            -(row["announced_total_mw"] or 0.0),
            row["canonical_name"],
        )
    )
    return {
        "schema_version": DASHBOARD_DATA_SCHEMA_VERSION,
        "generated_at": now.isoformat(),
        "links": {
            "essay": SUBSTACK_ESSAY_URL,
            "repository": GITHUB_REPO_URL,
        },
        "summary": summary,
        "projects": project_rows,
    }


def render_dashboard_html(payload: dict[str, Any]) -> str:
    """Render a self-contained, minimal editorial HTML dashboard matching Kroalist's aesthetic."""
    template = DASHBOARD_TEMPLATE_PATH.read_text(encoding="utf-8")
    totals = payload["summary"]["totals"]
    replacements = {
        "__GENERATED_DAY__": str(payload["generated_at"])[:10],
        "__TOTAL_PROJECTS__": str(totals["projects"]),
        "__TOTAL_CLAIMS__": f"{totals['claims']:,}",
        "__PRIMARY_SOURCES__": str(totals["primary_sources"]),
        "__TOTAL_SOURCES__": str(totals["sources"]),
        "__ESSAY_URL__": payload["links"]["essay"],
        "__REPO_URL__": payload["links"]["repository"],
        "__EMBEDDED_JSON__": _safe_json_for_script(payload),
    }
    rendered = template
    for marker, value in replacements.items():
        rendered = rendered.replace(marker, value, 1)
    return rendered


def write_dashboard_html(
    projects: list[Project],
    output: Path,
    *,
    generated_at: datetime | None = None,
) -> dict[str, Any]:
    """Generate and write the static self-contained editorial dashboard HTML."""
    payload = build_dashboard_payload(projects, generated_at=generated_at)
    html_output = render_dashboard_html(payload)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html_output, encoding="utf-8")
    return payload
