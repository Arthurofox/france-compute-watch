#!/usr/bin/env python3
"""Validate project-intelligence research batches without third-party dependencies."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

SCHEMA_PATH = Path(__file__).parent / "schemas" / "project_intelligence.schema.json"


class DuplicateKeyError(ValueError):
    """Raised when a JSON object repeats a key."""


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateKeyError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _load_json(path: Path) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_reject_duplicate_keys)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, DuplicateKeyError) as error:
        raise ValueError(f"could not load {path}: {error}") from error
    if not isinstance(raw, dict):
        raise ValueError(f"could not load {path}: top-level JSON value must be an object")
    return raw


def _is_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
    )


def _is_date(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


class _Validator:
    def __init__(self, schema: dict[str, Any]) -> None:
        self.schema = schema
        self.definitions = schema.get("$defs", {})
        self.errors: list[str] = []

    def error(self, path: str, message: str) -> None:
        self.errors.append(f"{path}: {message}")

    def contract(
        self, value: object, path: str, definition_name: str | None = None
    ) -> dict[str, Any] | None:
        definition = self.schema if definition_name is None else self.definitions[definition_name]
        if not isinstance(value, dict):
            self.error(path, "must be an object")
            return None
        required = set(definition["required"])
        allowed = set(definition["properties"])
        for key in sorted(required - set(value)):
            self.error(path, f"missing required key {key!r}")
        for key in sorted(set(value) - allowed):
            self.error(path, f"unexpected key {key!r}")
        return value

    def nonempty_string(self, value: object, path: str) -> bool:
        if not isinstance(value, str) or not value:
            self.error(path, "must be a non-empty string")
            return False
        return True

    def enum(self, value: object, path: str, choices: list[str], label: str) -> bool:
        if value not in choices:
            self.error(path, f"{label} must be one of {choices}")
            return False
        return True

    def confidence(self, value: object, path: str) -> None:
        if not _is_number(value) or not 0 <= float(value) <= 1:
            self.error(path, "confidence must be between 0 and 1")

    def optional_number(self, value: object, path: str) -> bool:
        if value is None:
            return True
        if not _is_number(value):
            self.error(path, f"{path.rsplit('.', 1)[-1]} must be a number or null")
            return False
        if float(value) < 0:
            self.error(path, f"{path.rsplit('.', 1)[-1]} must be non-negative")
            return False
        return True

    def source_ids(self, value: object, path: str, *, non_unknown: bool) -> list[str]:
        if not isinstance(value, list):
            self.error(path, "source_ids must be an array")
            return []
        result: list[str] = []
        pattern = re.compile(self.definitions["source_id"]["pattern"])
        for index, item in enumerate(value):
            item_path = f"{path}[{index}]"
            if not isinstance(item, str) or not pattern.fullmatch(item):
                self.error(item_path, "invalid source_id format")
                continue
            if item in result:
                self.error(item_path, f"duplicate source_id {item!r}")
                continue
            result.append(item)
        if non_unknown and not result:
            self.error(path, "non-unknown finding requires at least one source_id")
        return result

    def validate_batch(self, batch: object, label: str) -> list[dict[str, Any]]:
        path = label
        item = self.contract(batch, path)
        if item is None:
            return []
        if item.get("schema_version") != "1.0":
            self.error(f"{path}.schema_version", "schema_version must equal '1.0'")
        self.nonempty_string(item.get("batch_id"), f"{path}.batch_id")
        if not _is_date(item.get("research_cutoff")):
            self.error(f"{path}.research_cutoff", "must be a valid ISO date")
        projects = item.get("projects")
        if not isinstance(projects, list) or not projects:
            self.error(f"{path}.projects", "must contain at least one project")
            return []
        valid_projects: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        for index, project in enumerate(projects):
            project_path = f"{path}.projects[{index}]"
            validated = self.validate_project(project, project_path)
            if validated is None:
                continue
            project_id = validated.get("project_id")
            if isinstance(project_id, str):
                if project_id in seen_ids:
                    self.error(project_path, f"duplicate project_id {project_id!r} in batch")
                seen_ids.add(project_id)
            valid_projects.append(validated)
        return valid_projects

    def validate_project(self, project: object, path: str) -> dict[str, Any] | None:
        item = self.contract(project, path, "project")
        if item is None:
            return None
        self.validate_uuid(item.get("project_id"), f"{path}.project_id")
        self.nonempty_string(item.get("canonical_name"), f"{path}.canonical_name")
        self.enum_from_definition(item, "scope_type", path, "project", "scope_type")
        self.enum_from_definition(item, "current_status", path, "project", "current_status")

        sources = self.validate_array(item.get("sources"), f"{path}.sources", self.validate_source)
        source_ids: set[str] = set()
        for index, source in enumerate(sources):
            source_id = source.get("source_id")
            if not isinstance(source_id, str):
                continue
            if source_id in source_ids:
                self.error(
                    f"{path}.sources[{index}].source_id",
                    f"duplicate source_id {source_id!r}",
                )
            source_ids.add(source_id)

        powers = self.validate_array(
            item.get("power_findings"), f"{path}.power_findings", self.validate_power
        )
        computes = self.validate_array(
            item.get("compute_findings"), f"{path}.compute_findings", self.validate_compute
        )
        workloads = self.validate_array(
            item.get("workload_findings"),
            f"{path}.workload_findings",
            self.validate_workload,
        )
        self.validate_array(item.get("gaps"), f"{path}.gaps", self.validate_gap)

        for collection_name, findings in (
            ("power_findings", powers),
            ("compute_findings", computes),
            ("workload_findings", workloads),
        ):
            for index, finding in enumerate(findings):
                for source_id in finding.get("source_ids", []):
                    if source_id not in source_ids:
                        self.error(
                            f"{path}.{collection_name}[{index}].source_ids",
                            f"references undefined source_id {source_id!r}",
                        )

        self.validate_grid_estimates(powers, computes, path)
        self.validate_ai_workloads(computes, workloads, path)
        return item

    def validate_array(
        self,
        value: object,
        path: str,
        callback: Callable[[object, str], dict[str, Any] | None],
    ) -> list[dict[str, Any]]:
        if not isinstance(value, list):
            self.error(path, "must be an array")
            return []
        result: list[dict[str, Any]] = []
        for index, entry in enumerate(value):
            validated = callback(entry, f"{path}[{index}]")
            if validated is not None:
                result.append(validated)
        return result

    def enum_from_definition(
        self,
        item: dict[str, Any],
        field: str,
        path: str,
        definition_name: str,
        label: str,
    ) -> None:
        choices = self.definitions[definition_name]["properties"][field]["enum"]
        self.enum(item.get(field), f"{path}.{field}", choices, label)

    def validate_uuid(self, value: object, path: str) -> None:
        pattern = re.compile(self.definitions["project"]["properties"]["project_id"]["pattern"])
        if not isinstance(value, str) or not pattern.fullmatch(value):
            self.error(path, "must be a valid UUID")

    def validate_power(self, finding: object, path: str) -> dict[str, Any] | None:
        item = self.contract(finding, path, "power_finding")
        if item is None:
            return None
        self.enum_from_definition(item, "metric", path, "power_finding", "metric")
        evidence = item.get("evidence_level")
        self.enum_from_definition(item, "evidence_level", path, "power_finding", "evidence_level")
        self.enum_from_definition(item, "scope", path, "power_finding", "scope")
        self.nonempty_string(item.get("method"), f"{path}.method")
        self.confidence(item.get("confidence"), f"{path}.confidence")
        self.unknown_confidence(evidence, item.get("confidence"), f"{path}.confidence")
        self.string_array(item.get("assumptions"), f"{path}.assumptions")
        self.source_ids(
            item.get("source_ids"), f"{path}.source_ids", non_unknown=evidence != "unknown"
        )

        numeric_fields = ("value_mw", "low_mw", "high_mw")
        for field in numeric_fields:
            self.optional_number(item.get(field), f"{path}.{field}")
        low = item.get("low_mw")
        high = item.get("high_mw")
        value = item.get("value_mw")
        if _is_number(low) and _is_number(high) and float(low) > float(high):
            self.error(path, "low_mw must not exceed high_mw")
        if (
            _is_number(value)
            and _is_number(low)
            and _is_number(high)
            and not float(low) <= float(value) <= float(high)
        ):
            self.error(path, "value_mw must lie within low_mw and high_mw")

        if evidence == "declared":
            has_point = _is_number(value) and low is None and high is None
            has_range = value is None and _is_number(low) and _is_number(high)
            if not has_point and not has_range:
                self.error(
                    path,
                    "declared power finding requires numeric value_mw or complete "
                    "low_mw/high_mw bounds",
                )
        elif evidence == "estimated":
            if not _is_number(low) or not _is_number(high):
                self.error(path, "estimated power finding requires numeric low_mw and high_mw")
        elif evidence == "inferred":
            if any(item.get(field) is not None for field in numeric_fields):
                self.error(path, "inferred power finding must not contain numeric values")
        elif evidence == "unknown" and any(item.get(field) is not None for field in numeric_fields):
            self.error(path, "unknown power finding must not contain numeric values")
        return item

    def validate_compute(self, finding: object, path: str) -> dict[str, Any] | None:
        item = self.contract(finding, path, "compute_finding")
        if item is None:
            return None
        self.enum_from_definition(item, "component", path, "compute_finding", "component")
        evidence = item.get("evidence_level")
        self.enum_from_definition(item, "evidence_level", path, "compute_finding", "evidence_level")
        self.confidence(item.get("confidence"), f"{path}.confidence")
        self.unknown_confidence(evidence, item.get("confidence"), f"{path}.confidence")
        self.nonempty_string(item.get("rationale"), f"{path}.rationale")
        self.source_ids(
            item.get("source_ids"), f"{path}.source_ids", non_unknown=evidence != "unknown"
        )
        self.validate_compute_value(item.get("value"), f"{path}.value")
        return item

    def validate_compute_value(self, value: object, path: str) -> None:
        item = self.contract(value, path, "compute_value")
        if item is None:
            return
        self.enum_from_definition(item, "assertion_type", path, "compute_value", "assertion_type")
        self.nonempty_string(item.get("description"), f"{path}.description")
        for field in ("vendor", "model", "unit"):
            candidate = item.get(field)
            if candidate is not None:
                self.nonempty_string(candidate, f"{path}.{field}")
        quantity = item.get("quantity")
        if quantity is not None and (not _is_number(quantity) or float(quantity) < 0):
            self.error(f"{path}.quantity", "must be a non-negative number or null")

    def validate_workload(self, finding: object, path: str) -> dict[str, Any] | None:
        item = self.contract(finding, path, "workload_finding")
        if item is None:
            return None
        self.enum_from_definition(item, "value", path, "workload_finding", "workload value")
        evidence = item.get("evidence_level")
        self.enum_from_definition(
            item, "evidence_level", path, "workload_finding", "evidence_level"
        )
        self.confidence(item.get("confidence"), f"{path}.confidence")
        self.unknown_confidence(evidence, item.get("confidence"), f"{path}.confidence")
        self.nonempty_string(item.get("rationale"), f"{path}.rationale")
        self.source_ids(
            item.get("source_ids"), f"{path}.source_ids", non_unknown=evidence != "unknown"
        )
        return item

    def unknown_confidence(self, evidence: object, confidence: object, path: str) -> None:
        if evidence == "unknown" and _is_number(confidence) and float(confidence) > 0.19:
            self.error(path, "unknown finding confidence must not exceed 0.19")

    def validate_source(self, source: object, path: str) -> dict[str, Any] | None:
        item = self.contract(source, path, "source")
        if item is None:
            return None
        source_id = item.get("source_id")
        pattern = re.compile(self.definitions["source_id"]["pattern"])
        if not isinstance(source_id, str) or not pattern.fullmatch(source_id):
            self.error(f"{path}.source_id", "invalid source_id format")
        self.validate_url(item.get("url"), f"{path}.url")
        for field in ("publisher", "title", "source_type", "scope_note"):
            self.nonempty_string(item.get(field), f"{path}.{field}")
        published_at = item.get("published_at")
        if published_at is not None and not _is_date(published_at):
            self.error(f"{path}.published_at", "must be a valid ISO date or null")
        if not _is_date(item.get("retrieved_at")):
            self.error(f"{path}.retrieved_at", "must be a valid ISO date")
        if not isinstance(item.get("is_primary"), bool):
            self.error(f"{path}.is_primary", "must be a boolean")
        return item

    def validate_url(self, value: object, path: str) -> None:
        if not isinstance(value, str):
            self.error(path, "must be an HTTP(S) URL")
            return
        parsed = urlsplit(value)
        has_whitespace = any(character.isspace() for character in value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc or has_whitespace:
            self.error(path, "must be an HTTP(S) URL")

    def validate_gap(self, gap: object, path: str) -> dict[str, Any] | None:
        item = self.contract(gap, path, "gap")
        if item is None:
            return None
        for field in ("topic", "description", "next_trigger"):
            self.nonempty_string(item.get(field), f"{path}.{field}")
        searches = item.get("negative_searches")
        if not isinstance(searches, list) or not searches:
            self.error(
                f"{path}.negative_searches",
                "negative_searches must contain at least one item",
            )
        else:
            for index, search in enumerate(searches):
                self.nonempty_string(search, f"{path}.negative_searches[{index}]")
        if not _is_date(item.get("as_of_date")):
            self.error(f"{path}.as_of_date", "must be a valid ISO date")
        return item

    def string_array(self, value: object, path: str) -> None:
        if not isinstance(value, list):
            self.error(path, "must be an array of strings")
            return
        for index, item in enumerate(value):
            self.nonempty_string(item, f"{path}[{index}]")

    def validate_grid_estimates(
        self, powers: list[dict[str, Any]], computes: list[dict[str, Any]], path: str
    ) -> None:
        typed_input_sources = {
            source_id
            for finding in powers
            if finding.get("metric") in {"it_power_mw", "facility_power_mw"}
            and finding.get("evidence_level") != "unknown"
            for source_id in finding.get("source_ids", [])
        }
        typed_input_sources.update(
            source_id
            for finding in computes
            if finding.get("component") in {"cpu", "gpu", "tpu", "fpga", "asic", "rack_density_kw"}
            and finding.get("evidence_level") != "unknown"
            for source_id in finding.get("source_ids", [])
        )
        for index, finding in enumerate(powers):
            if (
                finding.get("metric") != "estimated_it_power_mw"
                or finding.get("evidence_level") != "estimated"
            ):
                continue
            estimate_sources = set(finding.get("source_ids", []))
            if estimate_sources and not estimate_sources & typed_input_sources:
                self.error(
                    f"{path}.power_findings[{index}]",
                    "estimated_it_power_mw lacks a source-linked typed input from a "
                    "non-unknown facility/IT/rack/hardware finding",
                )

    def validate_ai_workloads(
        self,
        computes: list[dict[str, Any]],
        workloads: list[dict[str, Any]],
        path: str,
    ) -> None:
        positive_compute = [
            finding for finding in computes if finding.get("evidence_level") != "unknown"
        ]
        deployment_sources = {
            source_id
            for finding in positive_compute
            if isinstance(finding.get("value"), dict)
            and finding["value"].get("assertion_type") == "deployment"
            for source_id in finding.get("source_ids", [])
        }
        for index, finding in enumerate(workloads):
            if finding.get("value") not in {"ai_training", "ai_inference"}:
                continue
            if finding.get("evidence_level") != "confirmed":
                continue
            workload_sources = set(finding.get("source_ids", []))
            if positive_compute and not workload_sources & deployment_sources:
                self.error(
                    f"{path}.workload_findings[{index}]",
                    "confirmed AI workload requires source-linked compute deployment evidence "
                    "when positive compute findings exist",
                )


def _cohort_index(cohort: object, errors: list[str]) -> dict[str, dict[str, Any]]:
    if not isinstance(cohort, dict):
        errors.append("cohort: must be an object")
        return {}
    projects = cohort.get("projects")
    if not isinstance(projects, list):
        errors.append("cohort.projects: must be an array")
        return {}
    index: dict[str, dict[str, Any]] = {}
    for position, project in enumerate(projects):
        path = f"cohort.projects[{position}]"
        if not isinstance(project, dict):
            errors.append(f"{path}: must be an object")
            continue
        project_id = project.get("id")
        if not isinstance(project_id, str):
            errors.append(f"{path}.id: must be a string")
            continue
        if project_id in index:
            errors.append(f"{path}.id: duplicate cohort project ID {project_id!r}")
        index[project_id] = project
    count = cohort.get("project_count")
    if count is not None and count != len(projects):
        errors.append("cohort.project_count: does not match projects array length")
    return index


def validate_documents(
    schema: dict[str, Any],
    cohort: dict[str, Any],
    batches: list[tuple[str, dict[str, Any]]],
) -> list[str]:
    """Return every contract, cohort, and cross-batch validation error."""
    validator = _Validator(schema)
    cohort_by_id = _cohort_index(cohort, validator.errors)
    occurrences: dict[str, str] = {}
    union: set[str] = set()
    seen_batch_ids: set[str] = set()

    for label, batch in batches:
        batch_id = batch.get("batch_id") if isinstance(batch, dict) else None
        if isinstance(batch_id, str):
            if batch_id in seen_batch_ids:
                validator.error(label, f"duplicate batch_id {batch_id!r}")
            seen_batch_ids.add(batch_id)
        projects = validator.validate_batch(batch, label)
        for project in projects:
            project_id = project.get("project_id")
            if not isinstance(project_id, str):
                continue
            cohort_project = cohort_by_id.get(project_id)
            if cohort_project is None:
                validator.error(
                    f"{label}.project[{project_id}]", "project_id is not present in the cohort"
                )
                continue
            for field in ("canonical_name", "scope_type", "current_status"):
                if project.get(field) != cohort_project.get(field):
                    validator.error(
                        f"{label}.project[{project_id}].{field}",
                        f"does not match cohort {field}",
                    )
            if project_id in occurrences and occurrences[project_id] != label:
                previous_label = occurrences[project_id]
                validator.error(
                    f"{label}.project[{project_id}]",
                    f"project_id appears in multiple batches ({previous_label} and {label})",
                )
            occurrences.setdefault(project_id, label)
            union.add(project_id)

    if len(batches) > 1:
        for project_id in sorted(set(cohort_by_id) - union):
            validator.error(
                "batches", f"multi-batch union is missing cohort project {project_id!r}"
            )
        for project_id in sorted(union - set(cohort_by_id)):
            validator.error(
                "batches", f"multi-batch union contains unexpected project {project_id!r}"
            )
    return validator.errors


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate offline project-intelligence batches against a frozen cohort."
    )
    parser.add_argument("--cohort", required=True, type=Path, help="Frozen cohort JSON path.")
    parser.add_argument("batches", nargs="+", type=Path, help="One or more batch JSON paths.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        schema = _load_json(SCHEMA_PATH)
        cohort = _load_json(args.cohort)
        batches = [(str(path), _load_json(path)) for path in args.batches]
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1

    errors = validate_documents(schema, cohort, batches)
    if errors:
        print(f"Validation failed with {len(errors)} error(s):", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    project_ids = {
        project["project_id"]
        for _, batch in batches
        for project in batch["projects"]
        if isinstance(project, dict) and isinstance(project.get("project_id"), str)
    }
    print(f"Validated {len(batches)} batches and {len(project_ids)} unique projects.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
