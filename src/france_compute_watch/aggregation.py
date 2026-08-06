"""Scope-aware portfolio aggregation over canonical project relationships."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from france_compute_watch.models import CapacityRollupPolicy, Project, ProjectRelationship
from france_compute_watch.resolution import resolve_claims


@dataclass(frozen=True)
class CapacityAggregate:
    """One conservative aggregate and the projects excluded from it."""

    total_mw: float
    counted_project_ids: frozenset[str]
    excluded_project_ids: dict[str, tuple[str, ...]]


def _relationships(projects: list[Project], as_of: date) -> list[ProjectRelationship]:
    by_id: dict[str, ProjectRelationship] = {}
    for project in projects:
        for relationship in project.child_relationships:
            if relationship.valid_from is not None and relationship.valid_from > as_of:
                continue
            if relationship.valid_until is not None and relationship.valid_until < as_of:
                continue
            by_id[relationship.id] = relationship
    return list(by_id.values())


def _descendants(
    start_id: str,
    adjacency: dict[str, set[str]],
) -> set[str]:
    found: set[str] = set()
    frontier = list(adjacency.get(start_id, ()))
    while frontier:
        current = frontier.pop()
        if current in found:
            continue
        found.add(current)
        frontier.extend(adjacency.get(current, ()))
    return found


def aggregate_capacity(
    projects: list[Project], field_name: str, *, as_of: date | None = None
) -> CapacityAggregate:
    """Aggregate one MW field without counting explicitly overlapping scopes twice."""
    effective_date = as_of or date.today()
    values: dict[str, float] = {}
    for project in projects:
        resolved = resolve_claims(project.claims, field_name)
        if resolved.best is not None:
            values[project.id] = float(resolved.best.value)

    excluded: dict[str, set[str]] = {}
    active_relationships = _relationships(projects, effective_date)
    scope_graph: dict[str, set[str]] = {}
    parent_policy_edges: list[tuple[str, str]] = []
    children_policy_edges: list[tuple[str, str]] = []
    for relationship in active_relationships:
        policy = relationship.capacity_rollup_policy
        if policy != CapacityRollupPolicy.INDEPENDENT_CAPACITY:
            scope_graph.setdefault(relationship.parent_project_id, set()).add(
                relationship.child_project_id
            )
        if policy == CapacityRollupPolicy.COUNT_PARENT_EXCLUDE_CHILD:
            parent_policy_edges.append(
                (relationship.parent_project_id, relationship.child_project_id)
            )
        elif policy == CapacityRollupPolicy.COUNT_CHILDREN_EXCLUDE_PARENT:
            children_policy_edges.append(
                (relationship.parent_project_id, relationship.child_project_id)
            )
        elif policy == CapacityRollupPolicy.EXCLUDE_FROM_PORTFOLIO_UNTIL_REVIEW:
            for project_id in (relationship.parent_project_id, relationship.child_project_id):
                if project_id in values:
                    excluded.setdefault(project_id, set()).add(
                        f"unresolved relationship {relationship.id}"
                    )

    for parent_id, child_id in parent_policy_edges:
        if parent_id not in values:
            continue
        represented_ids = {child_id, *_descendants(child_id, scope_graph)}
        for represented_id in represented_ids:
            if represented_id in values:
                excluded.setdefault(represented_id, set()).add(
                    f"capacity included in ancestor {parent_id}"
                )

    for parent_id, child_id in children_policy_edges:
        represented_ids = {child_id, *_descendants(child_id, scope_graph)}
        if parent_id in values and any(project_id in values for project_id in represented_ids):
            excluded.setdefault(parent_id, set()).add("capacity represented by child scopes")

    counted_ids = frozenset(project_id for project_id in values if project_id not in excluded)
    return CapacityAggregate(
        total_mw=sum(values[project_id] for project_id in counted_ids),
        counted_project_ids=counted_ids,
        excluded_project_ids={
            project_id: tuple(sorted(reasons)) for project_id, reasons in excluded.items()
        },
    )
