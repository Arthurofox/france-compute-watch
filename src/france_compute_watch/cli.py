"""Command-line interface for France Compute Watch."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from france_compute_watch.config import get_database_path
from france_compute_watch.database import create_database_engine, initialize_database, session_scope
from france_compute_watch.importers.csv_importer import (
    CsvImportError,
    ImportSummary,
    import_projects_csv,
)
from france_compute_watch.models import Project
from france_compute_watch.reporting import write_markdown_report
from france_compute_watch.repositories import (
    AmbiguousProjectIdError,
    ProjectNotFoundError,
    get_project_by_id,
    list_projects,
    load_all_projects_with_evidence,
    resolved_project_record,
)
from france_compute_watch.resolution import resolve_claims
from france_compute_watch.source_registry import (
    DEFAULT_SOURCE_REGISTRY_PATH,
    SourceRegistryError,
    load_source_registry,
)

app = typer.Typer(
    name="fcw",
    help="Manage the local France Compute Watch evidence database.",
    no_args_is_help=True,
)
console = Console()
error_console = Console(stderr=True)
sources_app = typer.Typer(help="Validate and inspect discovery sources.", no_args_is_help=True)
app.add_typer(sources_app, name="sources")


def _engine_with_schema():
    engine = create_database_engine()
    initialize_database(engine)
    return engine


def _display_import_summary(summary: ImportSummary) -> None:
    table = Table(title="Import summary")
    table.add_column("Metric")
    table.add_column("Count", justify="right")
    values = (
        ("Rows read", summary.rows_read),
        ("Projects created", summary.projects_created),
        ("Projects found", summary.projects_found),
        ("Sources created", summary.sources_created),
        ("Aliases created", summary.aliases_created),
        ("Claims created", summary.claims_created),
        ("Exact duplicates ignored", summary.duplicates_ignored),
        ("Invalid rows", summary.invalid_rows),
        ("Potential duplicates", len(summary.potential_duplicates)),
        ("Status updates", len(summary.status_updates)),
    )
    for label, value in values:
        table.add_row(label, str(value))
    console.print(table)
    if summary.dry_run:
        console.print("Dry run complete; no changes were saved.")
    for error in summary.errors:
        error_console.print(f"Row {error.row_number}: {error.message}")
    for duplicate in summary.potential_duplicates:
        console.print(
            f"Potential duplicate: {duplicate.imported_name!r} and "
            f"{duplicate.existing_name!r} ({duplicate.existing_id[:8]}, "
            f"score {duplicate.score:.0%}) — {duplicate.explanation}"
        )
    for update in summary.status_updates:
        console.print(
            f"Status updated: {update.project_name!r} ({update.project_id[:8]}) "
            f"{update.previous_status} → {update.resolved_status}"
        )


def _load_source_registry_or_exit(path: Path):
    try:
        return load_source_registry(path)
    except SourceRegistryError as error:
        error_console.print(str(error))
        raise typer.Exit(code=1) from error


@sources_app.command("validate")
def validate_sources(
    path: Annotated[Path, typer.Argument(help="Path to the source registry YAML file.")] = (
        DEFAULT_SOURCE_REGISTRY_PATH
    ),
) -> None:
    """Validate source registry structure and scheduling metadata."""
    registry = _load_source_registry_or_exit(path)
    enabled = sum(source.enabled for source in registry.sources)
    console.print(
        f"Source registry is valid: {len(registry.sources)} sources, {enabled} enabled, "
        f"version {registry.version}."
    )


@sources_app.command("list")
def list_sources(
    path: Annotated[Path, typer.Option(help="Path to the source registry YAML file.")] = (
        DEFAULT_SOURCE_REGISTRY_PATH
    ),
    enabled_only: Annotated[
        bool, typer.Option("--enabled-only", help="Show only enabled sources.")
    ] = False,
    source_type: Annotated[str | None, typer.Option(help="Filter by an exact source type.")] = None,
    output_format: Annotated[
        str, typer.Option("--format", help="Output format: table or json.")
    ] = "table",
) -> None:
    """List discovery sources in stable scheduling order."""
    registry = _load_source_registry_or_exit(path)
    normalized_format = output_format.casefold()
    if normalized_format not in {"table", "json"}:
        error_console.print("Source output format must be 'table' or 'json'.")
        raise typer.Exit(code=2)

    selected_type = None
    if source_type:
        from france_compute_watch.models import SourceType

        try:
            selected_type = SourceType(source_type)
        except ValueError as error:
            error_console.print(f"Unknown source type: {source_type}")
            raise typer.Exit(code=2) from error

    sources = registry.selected_sources(enabled_only=enabled_only, source_type=selected_type)
    if normalized_format == "json":
        console.print_json(
            data={
                "version": registry.version,
                "updated_at": registry.updated_at.isoformat(),
                "sources": [source.model_dump(mode="json") for source in sources],
            }
        )
        return

    table = Table(title="Discovery sources")
    table.add_column("Priority", justify="right")
    table.add_column("ID")
    table.add_column("Publisher")
    table.add_column("Type")
    table.add_column("Method")
    table.add_column("Cadence")
    table.add_column("Enabled")
    for source in sources:
        table.add_row(
            str(source.priority),
            source.id,
            source.publisher,
            source.source_type.value,
            source.collection_method.value,
            source.cadence.value,
            "Yes" if source.enabled else "No",
        )
    console.print(table)


@app.command()
def init() -> None:
    """Create local directories and initialize the SQLite schema."""
    for directory in (
        "data/config",
        "data/inbox",
        "data/raw",
        "data/processed",
        "data/discovery/inbox",
        "data/discovery/raw",
        "data/discovery/state",
        "reports",
    ):
        Path(directory).mkdir(parents=True, exist_ok=True)
    engine = create_database_engine()
    initialize_database(engine)
    console.print(f"Database initialized at {get_database_path().resolve()}")


@app.command("import-projects")
def import_projects(
    path: Annotated[Path, typer.Argument(help="Path to an evidence-bearing CSV file.")],
    dry_run: Annotated[bool, typer.Option("--dry-run", help="Validate without saving.")] = False,
    strict: Annotated[
        bool, typer.Option("--strict", help="Abort the complete import on any invalid row.")
    ] = False,
) -> None:
    """Import project, source, and claim records from CSV."""
    engine = _engine_with_schema()
    try:
        with session_scope(engine) as session:
            summary = import_projects_csv(session, path, dry_run=dry_run, strict=strict)
    except CsvImportError as error:
        if error.summary:
            _display_import_summary(error.summary)
        error_console.print(f"Import failed: {error}")
        raise typer.Exit(code=1) from error
    _display_import_summary(summary)


@app.command("list-projects")
def list_projects_command(
    status: Annotated[str | None, typer.Option(help="Filter by exact project status.")] = None,
    operator: Annotated[str | None, typer.Option(help="Filter by operator name.")] = None,
    municipality: Annotated[str | None, typer.Option(help="Filter by municipality.")] = None,
    limit: Annotated[int, typer.Option(min=1, max=10000)] = 100,
) -> None:
    """List projects and their resolved IT power."""
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        projects = list_projects(
            session,
            status=status,
            operator=operator,
            municipality=municipality,
            limit=limit,
        )
        table = Table(title="Projects", padding=(0, 0))
        table.add_column("ID", width=8, no_wrap=True)
        table.add_column("Name", min_width=14, overflow="fold")
        table.add_column("Operator", min_width=8, overflow="fold")
        table.add_column("Municipality", min_width=8, overflow="fold")
        table.add_column("Status", min_width=8, overflow="fold")
        table.add_column("IT MW", min_width=5, overflow="fold")
        table.add_column("Verified", min_width=8, overflow="fold")
        table.add_column("Conflict", width=8, no_wrap=True)
        for project in projects:
            announced = resolve_claims(project.claims, "announced_it_mw")
            estimated = resolve_claims(project.claims, "estimated_it_mw")
            selected = announced if announced.best else estimated
            power = str(selected.best.value) if selected.best else "Unknown"
            if selected is estimated and estimated.best:
                power = f"{power} estimated"
            has_any_conflict = any(
                resolve_claims(project.claims, field_name).has_conflict
                for field_name in {claim.field_name for claim in project.claims}
            )
            table.add_row(
                project.id[:8],
                project.canonical_name,
                project.operator_name or "—",
                project.municipality or "—",
                project.current_status.value,
                power,
                project.last_verified_at.date().isoformat()
                if project.last_verified_at
                else "Never",
                "Yes" if has_any_conflict else "No",
            )
        console.print(table)


def _project_or_exit(session, identifier: str) -> Project:
    try:
        return get_project_by_id(session, identifier)
    except ProjectNotFoundError as error:
        error_console.print(f"No project matches {identifier!r}.")
        raise typer.Exit(code=1) from error
    except AmbiguousProjectIdError as error:
        error_console.print(f"Project identifier {identifier!r} is ambiguous.")
        raise typer.Exit(code=1) from error


@app.command()
def show(
    project_id: Annotated[str, typer.Argument(help="Full project ID or unique prefix.")],
) -> None:
    """Show a project, its resolved values, competing claims, and provenance."""
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        project = _project_or_exit(session, project_id)
        console.print(
            Panel(
                "\n".join(
                    (
                        f"ID: {project.id}",
                        f"Operator: {project.operator_name or 'Unknown'}",
                        f"Owner: {project.owner_name or 'Unknown'}",
                        f"Municipality: {project.municipality or 'Unknown'}",
                        f"Scope: {project.scope_type.value}",
                        f"Status: {project.current_status.value}",
                        f"Last verified: {project.last_verified_at or 'Never'}",
                    )
                ),
                title=project.canonical_name,
            )
        )
        if project.aliases:
            console.print("Aliases: " + ", ".join(alias.alias for alias in project.aliases))

        claims_table = Table(title="Resolved claims and competing evidence")
        for heading in ("Field", "Selected value", "Score", "Conflict", "Competing values"):
            claims_table.add_column(heading)
        for field_name in sorted({claim.field_name for claim in project.claims}):
            resolved = resolve_claims(project.claims, field_name)
            if not resolved.best:
                continue
            competing = ", ".join(str(item.value) for item in resolved.competing) or "—"
            claims_table.add_row(
                field_name,
                str(resolved.best.value),
                f"{resolved.best.score:.1f}",
                "Yes" if resolved.has_conflict else "No",
                competing,
            )
        console.print(claims_table)

        evidence_table = Table(title="Claim evidence", padding=(0, 0))
        evidence_table.add_column("Field", overflow="fold")
        evidence_table.add_column("Value", overflow="fold")
        evidence_table.add_column("Source", overflow="fold")
        evidence_table.add_column("Confidence")
        evidence_table.add_column("Quoted evidence", min_width=16, overflow="fold")
        for claim in sorted(project.claims, key=lambda item: (item.field_name, item.created_at)):
            resolved = resolve_claims([claim], claim.field_name)
            value = resolved.best.value if resolved.best else "—"
            evidence_table.add_row(
                claim.field_name,
                str(value),
                claim.source_document.title,
                f"{claim.confidence:.0%}",
                claim.quoted_evidence or "—",
            )
        console.print(evidence_table)

        sources_table = Table(title="Sources")
        sources_table.add_column("ID")
        sources_table.add_column("Publisher", min_width=12, overflow="fold")
        sources_table.add_column("Title", min_width=18, overflow="fold")
        sources_table.add_column("Published")
        sources_table.add_column("Primary")
        sources_table.add_column("URL", overflow="fold")
        sources = {claim.source_document.id: claim.source_document for claim in project.claims}
        for source in sources.values():
            sources_table.add_row(
                source.id[:8],
                source.publisher,
                source.title,
                source.published_at.isoformat() if source.published_at else "Unknown",
                "Yes" if source.is_primary else "No",
                source.url or "—",
            )
        console.print(sources_table)

        observations_table = Table(title="Observations")
        for heading in ("Date", "Type", "Status", "Progress", "Description"):
            observations_table.add_column(heading)
        for observation in project.observations:
            observations_table.add_row(
                observation.observed_at.isoformat(),
                observation.observation_type.value,
                observation.observed_status or "—",
                f"{observation.progress_percent:g}%"
                if observation.progress_percent is not None
                else "—",
                observation.description,
            )
        console.print(observations_table)


@app.command("export")
def export_projects(
    output_format: Annotated[
        str, typer.Option("--format", help="Export format: csv or json.")
    ] = "json",
    output: Annotated[Path, typer.Option("--output", help="Destination file.")] = Path(
        "reports/france_compute_watch.json"
    ),
) -> None:
    """Export projects with resolved values and explicit conflict flags."""
    normalized_format = output_format.casefold()
    if normalized_format not in {"csv", "json"}:
        error_console.print("Export format must be 'csv' or 'json'.")
        raise typer.Exit(code=2)
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        records = [
            resolved_project_record(project) for project in load_all_projects_with_evidence(session)
        ]
    output.parent.mkdir(parents=True, exist_ok=True)
    if normalized_format == "json":
        output.write_text(
            json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
    else:
        fieldnames = list(resolved_project_record_keys())
        with output.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(records)
    console.print(f"Exported {len(records)} projects to {output.resolve()}")


def resolved_project_record_keys() -> tuple[str, ...]:
    """Return stable CSV export columns."""
    return (
        "id",
        "canonical_name",
        "country",
        "region",
        "department",
        "municipality",
        "address",
        "latitude",
        "longitude",
        "operator_name",
        "owner_name",
        "developer_name",
        "scope_type",
        "current_status",
        "last_verified_at",
        "announced_it_mw",
        "announced_total_mw",
        "estimated_it_mw",
        "announced_it_mw_conflict",
        "announced_total_mw_conflict",
        "estimated_it_mw_conflict",
        "has_conflict",
    )


@app.command()
def report(
    output: Annotated[Path, typer.Option("--output", help="Markdown report destination.")] = Path(
        "reports/france_compute_watch.md"
    ),
) -> None:
    """Generate a Markdown portfolio report."""
    engine = _engine_with_schema()
    with session_scope(engine) as session:
        projects = list(load_all_projects_with_evidence(session))
        write_markdown_report(projects, output)
    console.print(f"Report written to {output.resolve()}")


if __name__ == "__main__":
    app()
