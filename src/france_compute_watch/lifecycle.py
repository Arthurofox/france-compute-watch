"""Public-facing lifecycle categories derived from evidence-backed project status."""

from __future__ import annotations

from enum import StrEnum

from france_compute_watch.models import ProjectStatus


class CommunicationStage(StrEnum):
    """Coarse lifecycle categories used in lists, exports, and reports."""

    EXISTING = "existing"
    UNDER_CONSTRUCTION = "under_construction"
    PROJECT = "project"
    INACTIVE = "inactive"
    UNCERTAIN = "uncertain"

    @property
    def display_name(self) -> str:
        """Return a concise human-readable label."""
        return {
            CommunicationStage.EXISTING: "Existing",
            CommunicationStage.UNDER_CONSTRUCTION: "Under construction",
            CommunicationStage.PROJECT: "Project",
            CommunicationStage.INACTIVE: "Inactive",
            CommunicationStage.UNCERTAIN: "Uncertain",
        }[self]


def communication_stage(status: ProjectStatus) -> CommunicationStage:
    """Map an exact project status to a conservative communication category."""
    if status == ProjectStatus.OPERATIONAL:
        return CommunicationStage.EXISTING
    if status in {ProjectStatus.UNDER_CONSTRUCTION, ProjectStatus.COMMISSIONING}:
        return CommunicationStage.UNDER_CONSTRUCTION
    if status in {
        ProjectStatus.ANNOUNCED,
        ProjectStatus.PLANNING,
        ProjectStatus.PERMITTED,
        ProjectStatus.SITE_PREPARATION,
    }:
        return CommunicationStage.PROJECT
    if status in {ProjectStatus.PAUSED, ProjectStatus.CANCELLED}:
        return CommunicationStage.INACTIVE
    return CommunicationStage.UNCERTAIN
