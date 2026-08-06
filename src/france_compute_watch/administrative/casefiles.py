"""Deterministic consolidation of quarantined administrative evidence by site proposal."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from france_compute_watch.administrative.casefile_analysis import build_site_casefiles
from france_compute_watch.administrative.casefile_catalog import (
    build_evidence_catalog,
    shared_administrative_records,
)
from france_compute_watch.administrative.casefile_errors import CasefileBuildError
from france_compute_watch.administrative.casefile_io import (
    UnsafeCasefileInput,
    read_regular_bytes,
)
from france_compute_watch.administrative.casefile_schemas import CasefileManifest
from france_compute_watch.administrative.schemas import (
    AdministrativeManifest,
    IcpeManifest,
    SitadelManifest,
)

MAX_MANIFEST_BYTES = 100 * 1024 * 1024


@dataclass(frozen=True)
class CasefileBuildResult:
    """Path and counts produced by one casefile build."""

    manifest_path: Path
    casefiles: int
    evidence_records: int
    shared_records: int


def _read_json(path: Path, label: str) -> tuple[dict[str, Any], str]:
    try:
        _, raw = read_regular_bytes(path, label, MAX_MANIFEST_BYTES)
        value = json.loads(raw)
    except UnsafeCasefileInput as error:
        raise CasefileBuildError(str(error)) from error
    except json.JSONDecodeError as error:
        raise CasefileBuildError(f"Invalid {label} JSON {path}: {error}") from error
    if not isinstance(value, dict):
        raise CasefileBuildError(f"{label.capitalize()} must be a JSON object")
    return value, hashlib.sha256(raw).hexdigest()


def _validate_model(model_type, value: dict[str, Any], label: str):
    try:
        return model_type.model_validate(value)
    except ValidationError as error:
        raise CasefileBuildError(f"Invalid {label}: {error}") from error


def _cluster_identity(cluster: Any) -> tuple[str, str | None, int]:
    return cluster.site_id, cluster.campus_id, cluster.priority_score


def _validate_unique_site_ids(clusters: list[Any], label: str) -> None:
    site_ids = [cluster.site_id for cluster in clusters]
    if len(site_ids) != len(set(site_ids)):
        raise CasefileBuildError(f"{label} contains duplicate site IDs")


def _validate_aggregate_invariants(
    carto: AdministrativeManifest,
    icpe: IcpeManifest,
    sitadel: SitadelManifest,
) -> None:
    for label, clusters in (
        ("API Carto manifest", carto.clusters),
        ("ICPE manifest", icpe.clusters),
        ("SITADEL manifest", sitadel.clusters),
    ):
        _validate_unique_site_ids(clusters, label)
    carto_queries = [query for cluster in carto.clusters for query in cluster.queries]
    if any(
        query.feature_count != len(query.features)
        or (query.error is None and (query.raw_snapshot_path is None or query.content_hash is None))
        or (
            query.error is not None
            and (
                query.feature_count != 0
                or bool(query.features)
                or (
                    any(
                        value is not None
                        for value in (
                            query.retrieved_at,
                            query.raw_snapshot_path,
                            query.content_hash,
                        )
                    )
                    and not all(
                        value is not None
                        for value in (
                            query.retrieved_at,
                            query.raw_snapshot_path,
                            query.content_hash,
                        )
                    )
                )
            )
        )
        for query in carto_queries
    ):
        raise CasefileBuildError("API Carto query-level provenance is inconsistent")
    if (
        carto.cluster_count != len(carto.clusters)
        or carto.query_count != len(carto_queries)
        or carto.successful_query_count != sum(query.error is None for query in carto_queries)
        or carto.failed_query_count != sum(query.error is not None for query in carto_queries)
        or carto.feature_count != sum(query.feature_count for query in carto_queries)
    ):
        raise CasefileBuildError("API Carto manifest aggregate counts are inconsistent")
    if (
        icpe.cluster_count != len(icpe.clusters)
        or icpe.match_count != sum(len(cluster.records) for cluster in icpe.clusters)
        or icpe.matched_cluster_count != sum(bool(cluster.records) for cluster in icpe.clusters)
    ):
        raise CasefileBuildError("ICPE manifest aggregate counts are inconsistent")
    if (
        sitadel.cluster_count != len(sitadel.clusters)
        or sitadel.match_count != sum(len(cluster.records) for cluster in sitadel.clusters)
        or sitadel.matched_cluster_count
        != sum(bool(cluster.records) for cluster in sitadel.clusters)
    ):
        raise CasefileBuildError("SITADEL manifest aggregate counts are inconsistent")


def _validate_coherent_sites(
    inventory: dict[str, Any],
    carto: AdministrativeManifest,
    icpe: IcpeManifest,
    sitadel: SitadelManifest,
) -> list[dict[str, Any]]:
    priorities = inventory.get("priority_sites")
    if not isinstance(priorities, list):
        raise CasefileBuildError("Cluster inventory must contain priority_sites")
    carto_identities = [_cluster_identity(cluster) for cluster in carto.clusters]
    if [_cluster_identity(cluster) for cluster in icpe.clusters] != carto_identities:
        raise CasefileBuildError("ICPE and API Carto site coverage or identity fields differ")
    if [_cluster_identity(cluster) for cluster in sitadel.clusters] != carto_identities:
        raise CasefileBuildError("SITADEL and API Carto site coverage or identity fields differ")
    expected = [
        (item.get("site_id"), item.get("campus_id"), item.get("priority_score"))
        for item in priorities[: len(carto_identities)]
    ]
    if expected != carto_identities or len(priorities) < len(carto_identities):
        raise CasefileBuildError(
            "Administrative site coverage does not match the hashed inventory priority queue"
        )
    return priorities[: len(carto_identities)]


def _carto_errors(carto: AdministrativeManifest) -> dict[str, list[str]]:
    return {
        cluster.site_id: sorted(
            {
                f"{query.layer}: {query.error}"
                for query in cluster.queries
                if query.error is not None
            }
        )
        for cluster in carto.clusters
    }


def _input_snapshots(
    inventory_path: Path,
    inventory_hash: str,
    carto_path: Path,
    carto_hash: str,
    carto: AdministrativeManifest,
    icpe_path: Path,
    icpe_hash: str,
    icpe: IcpeManifest,
    sitadel_path: Path,
    sitadel_hash: str,
    sitadel: SitadelManifest,
) -> list[dict[str, Any]]:
    return [
        {
            "kind": "inventory",
            "path": str(inventory_path),
            "content_hash": inventory_hash,
            "run_id": None,
            "source_name": "campus-aware-cluster-inventory",
            "retrieved_at": None,
        },
        {
            "kind": "carto",
            "path": str(carto_path),
            "content_hash": carto_hash,
            "run_id": carto.run_id,
            "source_name": carto.source_name,
            "retrieved_at": carto.retrieved_at,
        },
        {
            "kind": "icpe",
            "path": str(icpe_path),
            "content_hash": icpe_hash,
            "run_id": icpe.run_id,
            "source_name": icpe.source_name,
            "retrieved_at": icpe.retrieved_at,
        },
        {
            "kind": "sitadel",
            "path": str(sitadel_path),
            "content_hash": sitadel_hash,
            "run_id": sitadel.run_id,
            "source_name": sitadel.source_name,
            "retrieved_at": sitadel.retrieved_at,
        },
    ]


def build_casefiles(
    inventory_path: Path,
    carto_manifest_path: Path,
    icpe_manifest_path: Path,
    sitadel_manifest_path: Path,
    output_path: Path,
    *,
    now: datetime | None = None,
) -> CasefileBuildResult:
    """Join coherent administrative snapshots without creating claims or merging sites."""
    inventory, inventory_hash = _read_json(inventory_path, "cluster inventory")
    carto_data, carto_hash = _read_json(carto_manifest_path, "API Carto manifest")
    icpe_data, icpe_hash = _read_json(icpe_manifest_path, "ICPE manifest")
    sitadel_data, sitadel_hash = _read_json(sitadel_manifest_path, "SITADEL manifest")
    carto = _validate_model(AdministrativeManifest, carto_data, "API Carto manifest")
    icpe = _validate_model(IcpeManifest, icpe_data, "ICPE manifest")
    sitadel = _validate_model(SitadelManifest, sitadel_data, "SITADEL manifest")
    for label, manifest_hash in (
        ("API Carto", carto.cluster_inventory_hash),
        ("ICPE", icpe.cluster_inventory_hash),
        ("SITADEL", sitadel.cluster_inventory_hash),
    ):
        if manifest_hash != inventory_hash:
            raise CasefileBuildError(f"{label} cluster inventory hash mismatch")
    if sitadel.carto_manifest_hash != carto_hash:
        raise CasefileBuildError("SITADEL API Carto manifest hash mismatch")
    _validate_aggregate_invariants(carto, icpe, sitadel)
    priorities = _validate_coherent_sites(inventory, carto, icpe, sitadel)
    catalog = build_evidence_catalog(
        inventory,
        priorities,
        inventory_path,
        inventory_hash,
        carto,
        carto_manifest_path,
        carto_hash,
        icpe,
        icpe_manifest_path,
        icpe_hash,
        sitadel,
        sitadel_manifest_path,
        sitadel_hash,
    )
    shared = shared_administrative_records(catalog)
    casefiles = build_site_casefiles(priorities, catalog, shared, _carto_errors(carto))
    generated_at = now or datetime.now(UTC)
    run_seed = ":".join((inventory_hash, carto_hash, icpe_hash, sitadel_hash))
    run_id = f"casefiles-{hashlib.sha256(run_seed.encode()).hexdigest()[:16]}"
    inputs = _input_snapshots(
        inventory_path,
        inventory_hash,
        carto_manifest_path,
        carto_hash,
        carto,
        icpe_manifest_path,
        icpe_hash,
        icpe,
        sitadel_manifest_path,
        sitadel_hash,
        sitadel,
    )
    review_queue = [
        {
            "rank": rank,
            "site_id": casefile["site_id"],
            "review_priority_score": casefile["review_priority_score"],
            "reasons": casefile["review_priority_reasons"],
        }
        for rank, casefile in enumerate(casefiles, start=1)
    ]
    manifest_data = {
        "schema_version": 1,
        "run_id": run_id,
        "generated_at": generated_at.isoformat(),
        "inputs": inputs,
        "casefile_count": len(casefiles),
        "evidence_record_count": len(catalog),
        "shared_record_count": len(shared),
        "automatic_merge": False,
        "status_claims_created": 0,
        "evidence_catalog": catalog,
        "shared_records": shared,
        "review_queue": review_queue,
        "casefiles": casefiles,
    }
    try:
        manifest = CasefileManifest.model_validate(manifest_data)
    except ValidationError as error:
        raise CasefileBuildError(f"Invalid casefile manifest: {error}") from error
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(manifest.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return CasefileBuildResult(
        manifest_path=output_path,
        casefiles=len(casefiles),
        evidence_records=len(catalog),
        shared_records=len(shared),
    )


def write_casefile_report(manifest_path: Path, output_path: Path) -> None:
    """Lazily import report generation to keep rebuild verification cycle-free."""
    from france_compute_watch.administrative.casefile_reporting import (
        write_casefile_report as render_report,
    )

    render_report(manifest_path, output_path)


__all__ = [
    "CasefileBuildError",
    "CasefileBuildResult",
    "build_casefiles",
    "write_casefile_report",
]
