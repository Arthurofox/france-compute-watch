import json
from pathlib import Path

SCHEMA_PATH = (
    Path(__file__).parents[1] / "research" / "schemas" / "project_intelligence.schema.json"
)


def load_schema() -> dict[str, object]:
    with SCHEMA_PATH.open(encoding="utf-8") as schema_file:
        return json.load(schema_file)


def test_project_intelligence_schema_uses_draft_2020_12() -> None:
    schema = load_schema()

    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert schema["required"] == ["schema_version", "batch_id", "research_cutoff", "projects"]
    assert schema["properties"]["schema_version"] == {"const": "1.0"}
    assert schema["properties"]["research_cutoff"]["format"] == "date"


def test_project_contract_requires_identity_findings_sources_and_gaps() -> None:
    project = load_schema()["$defs"]["project"]

    assert project["additionalProperties"] is False
    assert set(project["required"]) == {
        "project_id",
        "canonical_name",
        "scope_type",
        "current_status",
        "power_findings",
        "compute_findings",
        "workload_findings",
        "sources",
        "gaps",
    }
    assert project["properties"]["project_id"]["format"] == "uuid"
    assert project["properties"]["scope_type"]["enum"] == [
        "new_campus",
        "new_building",
        "expansion",
        "retrofit",
        "unknown",
    ]
    assert project["properties"]["current_status"]["enum"] == [
        "announced",
        "planning",
        "permitted",
        "site_preparation",
        "under_construction",
        "commissioning",
    ]


def test_finding_enums_match_the_research_methodology() -> None:
    definitions = load_schema()["$defs"]

    assert definitions["power_finding"]["properties"]["metric"]["enum"] == [
        "it_power_mw",
        "facility_power_mw",
        "grid_connection_mw",
        "estimated_it_power_mw",
    ]
    assert definitions["power_finding"]["properties"]["evidence_level"]["enum"] == [
        "declared",
        "estimated",
        "inferred",
        "unknown",
    ]
    assert definitions["compute_finding"]["properties"]["component"]["enum"] == [
        "cpu",
        "gpu",
        "tpu",
        "fpga",
        "asic",
        "rack_density_kw",
        "cooling",
        "platform",
    ]
    assert definitions["compute_value"]["properties"]["assertion_type"]["enum"] == [
        "capability",
        "deployment",
    ]
    assert definitions["compute_finding"]["properties"]["evidence_level"]["enum"] == [
        "confirmed",
        "inferred",
        "unknown",
    ]
    assert definitions["power_finding"]["allOf"][0]["then"]["properties"]["confidence"] == {
        "maximum": 0.19
    }
    assert definitions["compute_finding"]["then"]["properties"]["confidence"] == {"maximum": 0.19}
    assert definitions["workload_finding"]["then"]["properties"]["confidence"] == {"maximum": 0.19}


def test_workload_taxonomy_and_source_gap_shapes_are_frozen() -> None:
    definitions = load_schema()["$defs"]

    assert definitions["workload_finding"]["properties"]["value"]["enum"] == [
        "ai_training",
        "ai_inference",
        "hpc_scientific",
        "cloud_general_purpose",
        "sovereign_cloud",
        "colocation",
        "enterprise_private",
        "financial_services",
        "storage_backup_disaster_recovery",
        "content_delivery_network",
        "telecom_edge",
        "cryptocurrency_mining",
        "mixed",
        "unknown",
    ]
    assert set(definitions["source"]["required"]) == {
        "source_id",
        "url",
        "publisher",
        "title",
        "source_type",
        "published_at",
        "retrieved_at",
        "is_primary",
        "scope_note",
    }
    assert set(definitions["gap"]["required"]) == {
        "topic",
        "description",
        "negative_searches",
        "as_of_date",
        "next_trigger",
    }
    assert definitions["source"]["additionalProperties"] is False
    assert definitions["gap"]["additionalProperties"] is False
