"""Reproducibility validation for residual candidate enrichment manifests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from france_compute_watch.administrative.candidate_enrichment import (
    CADASTRE_ENDPOINT,
    RNB_CLOSEST_ENDPOINT,
    _rnb_closest_url,
)
from france_compute_watch.administrative.carto import _query_url
from france_compute_watch.administrative.residual_enrichment import (
    GEOCODER_ENDPOINT,
    RNB_ADDRESS_ENDPOINT,
    RNB_PLOT_ENDPOINT,
    ResidualEnrichmentError,
    _accepted_geocode,
    _address_reason,
    _geocoder_url,
    _located_reason,
    _parcel_ids,
    _rnb_address_id_url,
    _rnb_plot_url,
    _semantic_reason,
    _successful_rnb_ids,
    clean_candidate_address,
)
from france_compute_watch.administrative.schemas import (
    CandidateEnrichmentManifest,
    ResidualEnrichmentManifest,
)


def validate_residual_enrichment_manifest_plan(
    manifest: ResidualEnrichmentManifest,
    manifest_path: Path,
    inventory: dict[str, Any],
    base: CandidateEnrichmentManifest,
    output_root: Path,
) -> None:
    """Rebuild the residual query graph and candidate dispositions from frozen inputs."""
    stamp = manifest.retrieved_at.strftime("%Y%m%dT%H%M%SZ")
    expected_manifest_path = (
        output_root / "inbox" / f"residual-enrichment-{stamp}.json"
    ).absolute()
    if manifest_path.absolute() != expected_manifest_path:
        raise ResidualEnrichmentError(
            "Residual manifest path is outside its derived run directory"
        )
    expected_raw_root = (
        output_root / "raw" / "residual-enrichment" / stamp
    ).absolute()
    actual_queries: dict[tuple[str, str], Any] = {}
    for query in manifest.queries:
        key = query.service, query.request_url
        if key in actual_queries:
            raise ResidualEnrichmentError("Residual query plan contains a duplicate URL")
        actual_queries[key] = query
        if query.raw_snapshot_path is not None:
            expected_path = (expected_raw_root / f"{query.query_id}.json").absolute()
            if Path(query.raw_snapshot_path).absolute() != expected_path:
                raise ResidualEnrichmentError(
                    "Residual snapshot path is outside its derived raw directory"
                )

    groups = {group.query_group_id: group for group in base.query_groups}
    bindings = {binding.candidate_id: binding for binding in base.candidate_bindings}
    candidates = {item["id"]: item for item in inventory["candidates"]}
    unresolved_ids = {
        candidate_id
        for candidate_id, binding in bindings.items()
        if binding.method == "skipped"
        or not _successful_rnb_ids(groups.get(binding.query_group_id))
    }
    records = {item.candidate_id: item for item in manifest.candidates}
    if set(records) != unresolved_ids:
        raise ResidualEnrichmentError(
            "Residual candidates do not equal the exact parent unresolved set"
        )

    expected_query_candidates: dict[tuple[str, str], set[str]] = {}

    def expected_query(
        service: str,
        endpoint: str,
        url: str,
        candidate_ids: list[str],
    ) -> Any:
        key = service, url
        query = actual_queries.get(key)
        if query is None:
            raise ResidualEnrichmentError(
                f"Residual query plan is missing derived {service} request"
            )
        if query.endpoint != endpoint:
            raise ResidualEnrichmentError(
                f"Residual {service} endpoint disagrees with its derived request"
            )
        expected_query_candidates.setdefault(key, set()).update(candidate_ids)
        return query

    located_groups: dict[str, list[str]] = {}
    address_groups: dict[str, list[str]] = {}
    for candidate_id in sorted(unresolved_ids):
        binding = bindings[candidate_id]
        if binding.method == "coordinates" and binding.query_group_id:
            located_groups.setdefault(binding.query_group_id, []).append(candidate_id)
        elif binding.method == "address":
            cleaned = clean_candidate_address(candidates[candidate_id])
            if cleaned:
                address_groups.setdefault(cleaned.casefold(), []).append(candidate_id)

    handled: set[str] = set()
    for group_id, candidate_ids in sorted(located_groups.items()):
        group = groups[group_id]
        parcel_ids = _parcel_ids(group)
        rnb_ids: set[str] = set()
        query_ids: list[str] = []
        for parcel_id in parcel_ids:
            query = expected_query(
                "rnb_plot",
                f"{RNB_PLOT_ENDPOINT}/{{plot_id}}/",
                _rnb_plot_url(parcel_id),
                candidate_ids,
            )
            query_ids.append(query.query_id)
            rnb_ids.update(
                item["rnb_id"]
                for item in query.results
                if query.status == "success" and item.get("rnb_id")
            )
        if not rnb_ids:
            query = expected_query(
                "rnb_closest_expanded",
                RNB_CLOSEST_ENDPOINT,
                _rnb_closest_url(
                    group.latitude,
                    group.longitude,
                    manifest.expanded_rnb_radius_m,
                ),
                candidate_ids,
            )
            query_ids.append(query.query_id)
            rnb_ids.update(
                item["rnb_id"]
                for item in query.results
                if query.status == "success" and item.get("rnb_id")
            )
        for candidate_id in candidate_ids:
            record = records[candidate_id]
            expected_outcome = "recovered_rnb" if rnb_ids else "manual_required"
            if (
                record.base_method != "coordinates"
                or record.strategy != "located_gap_recovery"
                or record.outcome != expected_outcome
                or set(record.query_ids) != set(query_ids)
                or record.rnb_ids != sorted(rnb_ids)
                or record.parcel_ids != parcel_ids
                or record.cleaned_address is not None
                or record.geocoder_suggestions
                or record.suggested_ban_id is not None
                or record.reason != _located_reason(bool(rnb_ids))
            ):
                raise ResidualEnrichmentError(
                    f"Located residual disposition disagrees with evidence for {candidate_id}"
                )
            handled.add(candidate_id)

    for _, candidate_ids in sorted(address_groups.items()):
        first_id = sorted(candidate_ids)[0]
        cleaned = clean_candidate_address(candidates[first_id])
        postcodes = {
            str(candidates[candidate_id]["postal_code"]).strip()
            for candidate_id in candidate_ids
            if candidates[candidate_id].get("postal_code")
        }
        postcode = next(iter(postcodes)) if len(postcodes) == 1 else None
        geocoder = expected_query(
            "geoplateforme_address",
            GEOCODER_ENDPOINT,
            _geocoder_url(cleaned, postcode),
            candidate_ids,
        )
        suggestions = geocoder.results if geocoder.status == "success" else []
        accepted = _accepted_geocode(
            suggestions,
            postcodes,
            manifest.geocoder_minimum_score,
        )
        query_ids = [geocoder.query_id]
        rnb_ids: set[str] = set()
        parcel_ids: set[str] = set()
        if accepted is not None:
            address_query = expected_query(
                "rnb_address_id",
                RNB_ADDRESS_ENDPOINT,
                _rnb_address_id_url(accepted["id"]),
                candidate_ids,
            )
            parcel_query = expected_query(
                "cadastre_parcelle",
                CADASTRE_ENDPOINT,
                _query_url(
                    CADASTRE_ENDPOINT,
                    accepted["latitude"],
                    accepted["longitude"],
                ),
                candidate_ids,
            )
            query_ids.extend([address_query.query_id, parcel_query.query_id])
            rnb_ids.update(
                item["rnb_id"]
                for item in address_query.results
                if address_query.status == "success" and item.get("rnb_id")
            )
            parcel_ids.update(
                item["properties"]["idu"]
                for item in parcel_query.results
                if parcel_query.status == "success"
                and item.get("properties", {}).get("idu")
            )
            if not rnb_ids:
                closest = expected_query(
                    "rnb_closest_geocoded",
                    RNB_CLOSEST_ENDPOINT,
                    _rnb_closest_url(
                        accepted["latitude"],
                        accepted["longitude"],
                        base.rnb_radius_m,
                    ),
                    candidate_ids,
                )
                query_ids.append(closest.query_id)
                rnb_ids.update(
                    item["rnb_id"]
                    for item in closest.results
                    if closest.status == "success" and item.get("rnb_id")
                )
        for candidate_id in candidate_ids:
            record = records[candidate_id]
            expected_outcome = "recovered_rnb" if rnb_ids else "manual_required"
            if (
                record.base_method != "address"
                or record.strategy != "clean_address_geocoding"
                or record.outcome != expected_outcome
                or set(record.query_ids) != set(query_ids)
                or record.cleaned_address != cleaned
                or record.geocoder_suggestions != suggestions
                or record.rnb_ids != sorted(rnb_ids)
                or record.parcel_ids != sorted(parcel_ids)
                or record.suggested_ban_id
                != (accepted["id"] if accepted is not None else None)
                or record.suggested_latitude
                != (accepted["latitude"] if accepted is not None else None)
                or record.suggested_longitude
                != (accepted["longitude"] if accepted is not None else None)
                or record.reason != _address_reason(bool(rnb_ids), accepted)
            ):
                raise ResidualEnrichmentError(
                    f"Address residual disposition disagrees with evidence for {candidate_id}"
                )
            handled.add(candidate_id)

    sites = {item.get("id"): item for item in inventory.get("sites", []) if item.get("id")}
    lead_links = {
        item.get("candidate", {}).get("id"): item.get("linked_site_ids", [])
        for item in inventory.get("unlocated_leads", [])
        if isinstance(item, dict) and isinstance(item.get("candidate"), dict)
    }
    for candidate_id in sorted(unresolved_ids.difference(handled)):
        record = records[candidate_id]
        binding = bindings[candidate_id]
        linked_site_ids = lead_links.get(candidate_id, [])
        linked_site_id = linked_site_ids[0] if len(linked_site_ids) == 1 else None
        evidence_candidate_ids: list[str] = []
        rnb_ids: set[str] = set()
        if linked_site_id and linked_site_id in sites:
            for member_id in sites[linked_site_id].get("candidate_ids", []):
                member_binding = bindings.get(member_id)
                if member_binding is None:
                    continue
                member_rnb_ids = _successful_rnb_ids(
                    groups.get(member_binding.query_group_id)
                )
                if member_rnb_ids:
                    evidence_candidate_ids.append(member_id)
                    rnb_ids.update(member_rnb_ids)
        reused = bool(rnb_ids and evidence_candidate_ids)
        if (
            record.base_method != binding.method
            or record.strategy
            != ("semantic_site_reuse" if linked_site_id else "manual_review")
            or record.outcome
            != ("reused_site_evidence" if reused else "manual_required")
            or record.query_ids
            or record.linked_site_id != linked_site_id
            or record.evidence_candidate_ids != sorted(evidence_candidate_ids)
            or record.rnb_ids != sorted(rnb_ids)
            or record.parcel_ids
            or record.cleaned_address is not None
            or record.geocoder_suggestions
            or record.suggested_ban_id is not None
            or record.reason != _semantic_reason(reused)
        ):
            raise ResidualEnrichmentError(
                f"Semantic/manual disposition disagrees with evidence for {candidate_id}"
            )

    if set(actual_queries) != set(expected_query_candidates):
        raise ResidualEnrichmentError(
            "Residual query plan contains an extra or missing derived request"
        )
    for key, expected_candidate_ids in expected_query_candidates.items():
        if actual_queries[key].candidate_ids != sorted(expected_candidate_ids):
            raise ResidualEnrichmentError(
                "Residual query candidate fanout disagrees with the derived plan"
            )
