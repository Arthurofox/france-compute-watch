"""Offline tests for the discovery source registry."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from france_compute_watch.cli import app
from france_compute_watch.models import SourceType
from france_compute_watch.source_registry import SourceRegistryError, load_source_registry

runner = CliRunner()


def test_repository_source_registry_is_valid_and_actionable() -> None:
    registry = load_source_registry(Path("data/config/source_registry.yaml"))

    assert registry.version == 4
    assert len(registry.sources) >= 35
    assert all(source.watch_for for source in registry.sources)
    assert all(source.url.startswith("https://") for source in registry.sources)
    assert any(source.source_type is SourceType.PLANNING_DOCUMENT for source in registry.sources)
    assert any(source.source_type is SourceType.REGULATOR_OR_GRID for source in registry.sources)
    assert any(
        source.source_type is SourceType.OPERATOR_PRESS_RELEASE for source in registry.sources
    )
    assert any(source.source_type is SourceType.TRADE_PRESS for source in registry.sources)
    assert {source.id for source in registry.sources}.issuperset(
        {
            "peeringdb-france-facilities",
            "openstreetmap-france-data-centers",
            "cerema-enrezo-datacenters",
            "drieat-idf-datacenters",
            "datagouv-datacenter-catalog",
            "fouju-prefecture-decisions",
            "bosquel-cndp-consultation",
            "ozans-cndp-consultation",
            "dunkerque-port-ami",
            "haut-rhin-microsoft-decision",
        }
    )


def test_registry_rejects_duplicate_source_ids(tmp_path: Path) -> None:
    registry_path = tmp_path / "sources.yaml"
    registry_path.write_text(
        """
version: 1
updated_at: 2026-07-15
scope: Test registry
sources:
  - &source
    id: duplicate-source
    name: First source
    publisher: Example Authority
    source_type: planning_document
    authority_score: 90
    is_primary: true
    collection_method: webpage
    url: https://example.test/first
    cadence: weekly
    priority: 5
    enabled: true
    languages: [en]
    watch_for: [new_project]
  - <<: *source
    name: Second source
    url: https://example.test/second
""".strip()
        + "\n",
        encoding="utf-8",
    )

    with pytest.raises(SourceRegistryError, match="duplicate source ids"):
        load_source_registry(registry_path)


def test_source_registry_cli_validation_and_json_listing() -> None:
    validate_result = runner.invoke(app, ["sources", "validate"])
    assert validate_result.exit_code == 0, validate_result.output
    assert "Source registry is valid" in validate_result.output

    list_result = runner.invoke(
        app,
        ["sources", "list", "--enabled-only", "--format", "json"],
    )
    assert list_result.exit_code == 0, list_result.output
    assert '"sources"' in list_result.output
    assert '"mrae-ile-de-france-2026"' in list_result.output


def test_discovery_candidate_schema_is_valid_json() -> None:
    schema_path = Path("research/schemas/discovery_candidate.schema.json")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))

    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["type"] == "array"
    assert schema["items"]["additionalProperties"] is False
