"""Validated configuration for discovery sources."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Self
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from france_compute_watch.models import SourceType

DEFAULT_SOURCE_REGISTRY_PATH = Path("data/config/source_registry.yaml")


class CollectionMethod(StrEnum):
    """Supported discovery collection strategies."""

    WEBPAGE = "webpage"
    API = "api"
    RSS = "rss"
    SEARCH_QUERY = "search_query"


class DiscoveryCadence(StrEnum):
    """Supported source polling cadences."""

    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class DiscoveryEvent(StrEnum):
    """Material changes that a discovery source may reveal."""

    NEW_PROJECT = "new_project"
    NEW_PHASE = "new_phase"
    CAPACITY_CHANGE = "capacity_change"
    STATUS_CHANGE = "status_change"
    PERMIT_EVENT = "permit_event"
    GRID_EVENT = "grid_event"
    INVESTMENT_CHANGE = "investment_change"
    LOCATION_CHANGE = "location_change"
    DELAY = "delay"
    PAUSE_OR_CANCELLATION = "pause_or_cancellation"


class DiscoverySource(BaseModel):
    """One independently schedulable discovery source."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    name: str = Field(min_length=1, max_length=200)
    publisher: str = Field(min_length=1, max_length=200)
    source_type: SourceType
    authority_score: int = Field(ge=0, le=100)
    is_primary: bool
    collection_method: CollectionMethod
    url: str
    cadence: DiscoveryCadence
    priority: int = Field(ge=1, le=5)
    enabled: bool = True
    country: str = "France"
    languages: list[str] = Field(min_length=1)
    operators: list[str] = Field(default_factory=list)
    search_terms: list[str] = Field(default_factory=list)
    watch_for: list[DiscoveryEvent] = Field(min_length=1)
    review_after: date | None = None
    notes: str | None = None

    @field_validator("name", "publisher", "country", "notes")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        """Reject text fields that contain only whitespace."""
        if value is None:
            return value
        stripped = value.strip()
        if not stripped:
            raise ValueError("must not be blank")
        return stripped

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        """Require an absolute HTTP(S) source URL."""
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("must be an absolute HTTP(S) URL")
        return value

    @field_validator("languages", "operators", "search_terms")
    @classmethod
    def reject_blank_list_items(cls, values: list[str]) -> list[str]:
        """Normalize string lists and reject blank values."""
        normalized = [value.strip() for value in values]
        if any(not value for value in normalized):
            raise ValueError("must not contain blank values")
        return normalized

    @model_validator(mode="after")
    def validate_search_configuration(self) -> Self:
        """Require explicit terms for search-query sources."""
        if self.collection_method is CollectionMethod.SEARCH_QUERY and not self.search_terms:
            raise ValueError("search_query sources require search_terms")
        return self


class SourceRegistry(BaseModel):
    """Versioned collection of discovery sources."""

    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    updated_at: date
    scope: str = Field(min_length=1)
    sources: list[DiscoverySource] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_registry(self) -> Self:
        """Reject duplicate identifiers and empty enabled registries."""
        identifiers = [source.id for source in self.sources]
        duplicates = sorted(
            identifier for identifier in set(identifiers) if identifiers.count(identifier) > 1
        )
        if duplicates:
            raise ValueError(f"duplicate source ids: {', '.join(duplicates)}")
        if not any(source.enabled for source in self.sources):
            raise ValueError("at least one source must be enabled")
        return self

    def selected_sources(
        self,
        *,
        enabled_only: bool = False,
        source_type: SourceType | None = None,
    ) -> list[DiscoverySource]:
        """Return deterministically ordered sources matching optional filters."""
        sources = (
            source
            for source in self.sources
            if (not enabled_only or source.enabled)
            and (source_type is None or source.source_type is source_type)
        )
        return sorted(sources, key=lambda source: (-source.priority, source.id))


class SourceRegistryError(ValueError):
    """Raised when a source registry cannot be read or validated."""


def load_source_registry(path: Path = DEFAULT_SOURCE_REGISTRY_PATH) -> SourceRegistry:
    """Load and validate a YAML source registry."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise SourceRegistryError(f"Could not read source registry {path}: {error}") from error
    except yaml.YAMLError as error:
        raise SourceRegistryError(f"Invalid YAML in source registry {path}: {error}") from error

    if raw is None:
        raise SourceRegistryError(f"Source registry {path} is empty")
    try:
        return SourceRegistry.model_validate(raw)
    except ValidationError as error:
        raise SourceRegistryError(f"Invalid source registry {path}:\n{error}") from error
