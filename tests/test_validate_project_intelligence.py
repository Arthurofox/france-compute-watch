from __future__ import annotations

import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
SCHEMA_PATH = ROOT / "research" / "schemas" / "project_intelligence.schema.json"
SCRIPT_PATH = ROOT / "research" / "validate_project_intelligence.py"

MODULE_SPEC = importlib.util.spec_from_file_location("validate_project_intelligence", SCRIPT_PATH)
assert MODULE_SPEC is not None and MODULE_SPEC.loader is not None
VALIDATOR_MODULE = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(VALIDATOR_MODULE)
validate_documents = VALIDATOR_MODULE.validate_documents

PROJECT_ONE = "00000000-0000-4000-8000-000000000001"
PROJECT_TWO = "00000000-0000-4000-8000-000000000002"


def load_schema() -> dict[str, object]:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def source(source_id: str = "src-1") -> dict[str, object]:
    return {
        "source_id": source_id,
        "url": f"https://example.invalid/{source_id}",
        "publisher": "Fictional Compute Operator",
        "title": "Fictional project evidence",
        "source_type": "company_document",
        "published_at": "2026-07-01",
        "retrieved_at": "2026-07-28",
        "is_primary": True,
        "scope_note": "Fictional phase-specific evidence.",
    }


def cohort_project(project_id: str, name: str) -> dict[str, object]:
    return {
        "id": project_id,
        "canonical_name": name,
        "scope_type": "new_campus",
        "current_status": "planning",
        "operator_name": "Fictional Compute Operator",
        "municipality": "Example-sur-Test",
        "power_claim_coverage": {},
    }


def cohort() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "project_count": 2,
        "projects": [
            cohort_project(PROJECT_ONE, "Fictional Compute Campus One"),
            cohort_project(PROJECT_TWO, "Fictional Compute Campus Two"),
        ],
    }


def project(project_id: str = PROJECT_ONE, name: str = "Fictional Compute Campus One") -> dict:
    return {
        "project_id": project_id,
        "canonical_name": name,
        "scope_type": "new_campus",
        "current_status": "planning",
        "power_findings": [
            {
                "metric": "it_power_mw",
                "evidence_level": "declared",
                "value_mw": 12.0,
                "low_mw": None,
                "high_mw": None,
                "scope": "phase",
                "method": "Direct fictional IT-load statement.",
                "assumptions": [],
                "confidence": 0.9,
                "source_ids": ["src-1"],
            }
        ],
        "compute_findings": [
            {
                "component": "cooling",
                "value": {
                    "assertion_type": "capability",
                    "description": "Liquid-cooling capability",
                    "vendor": None,
                    "model": None,
                    "quantity": None,
                    "unit": None,
                },
                "evidence_level": "confirmed",
                "confidence": 0.85,
                "rationale": "The fictional design directly states the capability.",
                "source_ids": ["src-1"],
            }
        ],
        "workload_findings": [
            {
                "value": "colocation",
                "evidence_level": "confirmed",
                "confidence": 0.9,
                "rationale": "The fictional operator directly markets colocation.",
                "source_ids": ["src-1"],
            }
        ],
        "sources": [source()],
        "gaps": [
            {
                "topic": "hardware deployment",
                "description": "No project-specific accelerator deployment was found.",
                "negative_searches": ["Searched fictional operator and partner material."],
                "as_of_date": "2026-07-28",
                "next_trigger": "Named hardware deployment announcement.",
            }
        ],
    }


def batch(*projects: dict, batch_id: str = "fictional-batch") -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "batch_id": batch_id,
        "research_cutoff": "2026-07-28",
        "projects": list(projects),
    }


def errors_for(*batches: dict[str, object]) -> list[str]:
    named_batches = [(f"batch-{index}.json", item) for index, item in enumerate(batches, 1)]
    return validate_documents(load_schema(), cohort(), named_batches)


def test_accepts_one_valid_batch_covering_a_cohort_subset() -> None:
    assert errors_for(batch(project())) == []


def test_cli_accepts_multiple_batches_with_exact_cohort_union(tmp_path: Path) -> None:
    cohort_path = tmp_path / "cohort.json"
    first_path = tmp_path / "first.json"
    second_path = tmp_path / "second.json"
    cohort_path.write_text(json.dumps(cohort()), encoding="utf-8")
    first_path.write_text(json.dumps(batch(project(), batch_id="first")), encoding="utf-8")
    second_path.write_text(
        json.dumps(
            batch(
                project(PROJECT_TWO, "Fictional Compute Campus Two"),
                batch_id="second",
            )
        ),
        encoding="utf-8",
    )

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT_PATH),
            "--cohort",
            str(cohort_path),
            str(first_path),
            str(second_path),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "Validated 2 batches and 2 unique projects" in result.stdout
    assert result.stderr == ""


def test_main_reports_validation_errors_without_writing_files(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cohort_path = tmp_path / "cohort.json"
    batch_path = tmp_path / "invalid.json"
    cohort_path.write_text(json.dumps(cohort()), encoding="utf-8")
    invalid = batch(project())
    invalid["projects"][0]["canonical_name"] = "Drifted fictional name"
    batch_path.write_text(json.dumps(invalid), encoding="utf-8")

    result = VALIDATOR_MODULE.main(["--cohort", str(cohort_path), str(batch_path)])

    captured = capsys.readouterr()
    assert result == 1
    assert "Validation failed" in captured.err
    assert "does not match cohort canonical_name" in captured.err


def test_main_reports_json_load_errors(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    duplicate_key_path = tmp_path / "duplicate-key.json"
    duplicate_key_path.write_text('{"projects": [], "projects": []}', encoding="utf-8")

    result = VALIDATOR_MODULE.main(["--cohort", str(duplicate_key_path), str(duplicate_key_path)])

    captured = capsys.readouterr()
    assert result == 1
    assert "duplicate JSON key 'projects'" in captured.err


def test_main_reports_success_for_one_valid_subset(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cohort_path = tmp_path / "cohort.json"
    batch_path = tmp_path / "valid.json"
    cohort_path.write_text(json.dumps(cohort()), encoding="utf-8")
    batch_path.write_text(json.dumps(batch(project())), encoding="utf-8")

    result = VALIDATOR_MODULE.main(["--cohort", str(cohort_path), str(batch_path)])

    captured = capsys.readouterr()
    assert result == 0
    assert "Validated 1 batches and 1 unique projects" in captured.out
    assert captured.err == ""


@pytest.mark.parametrize(
    ("mutation", "expected"),
    [
        (lambda item: item.update(extra="forbidden"), "unexpected key 'extra'"),
        (lambda item: item.pop("research_cutoff"), "missing required key 'research_cutoff'"),
        (lambda item: item.update(schema_version="2.0"), "schema_version must equal '1.0'"),
        (lambda item: item.update(research_cutoff="2026-02-30"), "valid ISO date"),
    ],
)
def test_rejects_invalid_batch_contract(mutation, expected: str) -> None:
    item = batch(project())
    mutation(item)

    assert any(expected in error for error in errors_for(item))


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("project_id", "not-a-uuid", "valid UUID"),
        ("scope_type", "programme", "scope_type must be one of"),
        ("current_status", "operational", "current_status must be one of"),
    ],
)
def test_rejects_invalid_project_types_and_enums(field: str, value: str, expected: str) -> None:
    candidate = project()
    candidate[field] = value

    assert any(expected in error for error in errors_for(batch(candidate)))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("canonical_name", "Changed fictional name"),
        ("scope_type", "expansion"),
        ("current_status", "permitted"),
    ],
)
def test_rejects_identity_scope_or_status_drift_from_cohort(field: str, value: str) -> None:
    candidate = project()
    candidate[field] = value

    assert any(f"does not match cohort {field}" in error for error in errors_for(batch(candidate)))


def test_rejects_unknown_project_duplicate_ids_and_inexact_multi_batch_union() -> None:
    duplicate = batch(project(), copy.deepcopy(project()))
    duplicate_errors = errors_for(duplicate)
    assert any("duplicate project_id" in error for error in duplicate_errors)

    first = batch(project(), batch_id="first")
    repeated = batch(project(), batch_id="second")
    union_errors = errors_for(first, repeated)
    assert any("appears in multiple batches" in error for error in union_errors)
    assert any("multi-batch union is missing cohort project" in error for error in union_errors)

    outsider = project("00000000-0000-4000-8000-000000000099", "Fictional Outsider")
    assert any("is not present in the cohort" in error for error in errors_for(batch(outsider)))


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"confidence": 1.1}, "confidence must be between 0 and 1"),
        ({"value_mw": True}, "value_mw must be a number or null"),
        ({"low_mw": 20.0, "high_mw": 10.0}, "low_mw must not exceed high_mw"),
        (
            {"evidence_level": "declared", "value_mw": None},
            "declared power finding requires numeric value_mw or complete low_mw/high_mw bounds",
        ),
        (
            {"evidence_level": "estimated", "value_mw": None, "low_mw": None},
            "estimated power finding requires numeric low_mw and high_mw",
        ),
        (
            {"evidence_level": "inferred", "value_mw": 12.0},
            "inferred power finding must not contain numeric values",
        ),
    ],
)
def test_rejects_invalid_power_numbers_confidence_and_bounds(change: dict, expected: str) -> None:
    candidate = project()
    candidate["power_findings"][0].update(change)

    assert any(expected in error for error in errors_for(batch(candidate)))


def test_accepts_a_directly_declared_power_range_without_mutating_input() -> None:
    candidate = project()
    finding = candidate["power_findings"][0]
    finding.update(value_mw=None, low_mw=48.0, high_mw=96.0)
    original = copy.deepcopy(candidate)

    assert errors_for(batch(candidate)) == []
    assert candidate == original


@pytest.mark.parametrize("collection", ["power_findings", "compute_findings", "workload_findings"])
def test_rejects_high_confidence_unknown_findings(collection: str) -> None:
    candidate = project()
    finding = candidate[collection][0]
    finding["evidence_level"] = "unknown"
    finding["confidence"] = 0.2
    finding["source_ids"] = []
    if collection == "power_findings":
        finding.update(value_mw=None, low_mw=None, high_mw=None)
    if collection == "workload_findings":
        finding["value"] = "unknown"

    errors = errors_for(batch(candidate))

    assert any("unknown finding confidence must not exceed 0.19" in error for error in errors)


def test_rejects_missing_duplicate_and_unknown_source_references() -> None:
    candidate = project()
    candidate["power_findings"][0]["source_ids"] = []
    errors = errors_for(batch(candidate))
    assert any("non-unknown finding requires at least one source_id" in error for error in errors)

    candidate = project()
    candidate["power_findings"][0]["source_ids"] = ["src-missing"]
    errors = errors_for(batch(candidate))
    assert any("references undefined source_id 'src-missing'" in error for error in errors)

    candidate = project()
    candidate["sources"].append(copy.deepcopy(candidate["sources"][0]))
    assert any("duplicate source_id 'src-1'" in error for error in errors_for(batch(candidate)))


@pytest.mark.parametrize(
    ("field", "value", "expected"),
    [
        ("url", "ftp://example.invalid/source", "HTTP(S) URL"),
        ("published_at", "2026-13-01", "valid ISO date or null"),
        ("retrieved_at", "yesterday", "valid ISO date"),
        ("source_id", "bad source id", "source_id format"),
    ],
)
def test_rejects_invalid_source_values(field: str, value: object, expected: str) -> None:
    candidate = project()
    candidate["sources"][0][field] = value

    assert any(expected in error for error in errors_for(batch(candidate)))


def test_rejects_invalid_compute_value_and_unsourced_confirmed_compute() -> None:
    candidate = project()
    candidate["compute_findings"][0]["value"]["assertion_type"] = "installed"
    assert any("assertion_type must be one of" in error for error in errors_for(batch(candidate)))

    candidate = project()
    candidate["compute_findings"][0]["value"]["extra"] = "forbidden"
    assert any("unexpected key 'extra'" in error for error in errors_for(batch(candidate)))

    candidate = project()
    candidate["compute_findings"][0]["source_ids"] = []
    errors = errors_for(batch(candidate))
    assert any("non-unknown finding requires at least one source_id" in error for error in errors)


def test_rejects_invalid_workload_and_gap_shapes() -> None:
    candidate = project()
    candidate["workload_findings"][0]["value"] = "rendering"
    assert any("workload value must be one of" in error for error in errors_for(batch(candidate)))

    candidate = project()
    candidate["gaps"][0]["negative_searches"] = []
    errors = errors_for(batch(candidate))
    assert any("negative_searches must contain at least one item" in error for error in errors)


def test_rejects_grid_only_estimated_it_power() -> None:
    candidate = project()
    candidate["power_findings"] = [
        {
            "metric": "grid_connection_mw",
            "evidence_level": "declared",
            "value_mw": 100.0,
            "low_mw": None,
            "high_mw": None,
            "scope": "campus",
            "method": "Direct fictional grid connection request.",
            "assumptions": [],
            "confidence": 0.9,
            "source_ids": ["src-1"],
        },
        {
            "metric": "estimated_it_power_mw",
            "evidence_level": "estimated",
            "value_mw": None,
            "low_mw": 70.0,
            "high_mw": 80.0,
            "scope": "campus",
            "method": "Converted the requested grid connection directly to IT power.",
            "assumptions": ["Fictional grid utilization assumption."],
            "confidence": 0.5,
            "source_ids": ["src-1"],
        },
    ]

    errors = errors_for(batch(candidate))
    assert any(
        "estimated_it_power_mw lacks a source-linked typed input" in error for error in errors
    )


def test_rejects_grid_to_it_estimate_with_an_unrelated_extra_source() -> None:
    candidate = project()
    candidate["sources"].append(source("src-unrelated"))
    candidate["power_findings"] = [
        {
            "metric": "grid_connection_mw",
            "evidence_level": "declared",
            "value_mw": 100.0,
            "low_mw": None,
            "high_mw": None,
            "scope": "campus",
            "method": "Direct fictional grid connection request.",
            "assumptions": [],
            "confidence": 0.9,
            "source_ids": ["src-1"],
        },
        {
            "metric": "estimated_it_power_mw",
            "evidence_level": "estimated",
            "value_mw": None,
            "low_mw": 70.0,
            "high_mw": 80.0,
            "scope": "campus",
            "method": "Converted the requested grid connection directly to IT power.",
            "assumptions": ["Fictional grid utilization assumption."],
            "confidence": 0.5,
            "source_ids": ["src-1", "src-unrelated"],
        },
    ]

    errors = errors_for(batch(candidate))

    assert any(
        "estimated_it_power_mw lacks a source-linked typed input" in error for error in errors
    )


def test_accepts_it_estimate_sharing_a_source_with_declared_facility_input() -> None:
    candidate = project()
    candidate["power_findings"] = [
        {
            "metric": "facility_power_mw",
            "evidence_level": "declared",
            "value_mw": 120.0,
            "low_mw": None,
            "high_mw": None,
            "scope": "campus",
            "method": "Direct fictional facility input.",
            "assumptions": [],
            "confidence": 0.9,
            "source_ids": ["src-1"],
        },
        {
            "metric": "estimated_it_power_mw",
            "evidence_level": "estimated",
            "value_mw": None,
            "low_mw": 80.0,
            "high_mw": 92.3,
            "scope": "campus",
            "method": "Facility input divided by fictional site-specific PUE bounds.",
            "assumptions": ["The facility input and PUE describe the same campus design."],
            "confidence": 0.6,
            "source_ids": ["src-1"],
        },
    ]

    assert errors_for(batch(candidate)) == []


def test_accepts_unknown_it_power_that_cites_grid_evidence_as_a_boundary() -> None:
    candidate = project()
    candidate["power_findings"] = [
        {
            "metric": "grid_connection_mw",
            "evidence_level": "declared",
            "value_mw": 100.0,
            "low_mw": None,
            "high_mw": None,
            "scope": "campus",
            "method": "Direct fictional grid connection request.",
            "assumptions": [],
            "confidence": 0.9,
            "source_ids": ["src-1"],
        },
        {
            "metric": "estimated_it_power_mw",
            "evidence_level": "unknown",
            "value_mw": None,
            "low_mw": None,
            "high_mw": None,
            "scope": "campus",
            "method": "Grid evidence cannot support an IT estimate.",
            "assumptions": [],
            "confidence": 0.0,
            "source_ids": ["src-1"],
        },
    ]

    assert errors_for(batch(candidate)) == []


def test_rejects_confirmed_ai_workload_supported_only_by_capability() -> None:
    candidate = project()
    candidate["workload_findings"] = [
        {
            "value": "ai_training",
            "evidence_level": "confirmed",
            "confidence": 0.9,
            "rationale": "Incorrectly promoted from cooling capability.",
            "source_ids": ["src-1"],
        }
    ]

    errors = errors_for(batch(candidate))
    assert any(
        "confirmed AI workload requires source-linked compute deployment evidence" in error
        for error in errors
    )


def test_rejects_confirmed_ai_workload_with_capability_and_unrelated_extra_source() -> None:
    candidate = project()
    candidate["sources"].append(source("src-tenant"))
    candidate["workload_findings"] = [
        {
            "value": "ai_training",
            "evidence_level": "confirmed",
            "confidence": 0.9,
            "rationale": "A fictional tenant directly names the training deployment.",
            "source_ids": ["src-tenant"],
        }
    ]

    errors = errors_for(batch(candidate))

    assert any(
        "confirmed AI workload requires source-linked compute deployment evidence" in error
        for error in errors
    )


def test_accepts_confirmed_ai_workload_with_no_positive_compute_and_direct_source() -> None:
    candidate = project()
    candidate["sources"].append(source("src-tenant"))
    candidate["compute_findings"][0].update(evidence_level="unknown", confidence=0.0, source_ids=[])
    candidate["workload_findings"] = [
        {
            "value": "ai_training",
            "evidence_level": "confirmed",
            "confidence": 0.9,
            "rationale": "A fictional tenant directly names the training deployment.",
            "source_ids": ["src-tenant"],
        }
    ]

    assert errors_for(batch(candidate)) == []


def test_accepts_confirmed_ai_workload_sharing_a_deployment_source() -> None:
    candidate = project()
    compute = candidate["compute_findings"][0]
    compute["component"] = "gpu"
    compute["value"].update(
        assertion_type="deployment",
        description="Fictional accelerator deployment",
        vendor="Fictional Hardware",
        model="Fictional Accelerator One",
        quantity=1000,
        unit="accelerators",
    )
    candidate["workload_findings"] = [
        {
            "value": "ai_training",
            "evidence_level": "confirmed",
            "confidence": 0.9,
            "rationale": "The same fictional source names deployment and training.",
            "source_ids": ["src-1"],
        }
    ]

    assert errors_for(batch(candidate)) == []
