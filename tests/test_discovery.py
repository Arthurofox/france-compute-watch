"""Offline tests for public-inventory normalization and candidate quarantine."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from typer.testing import CliRunner

from france_compute_watch.cli import app
from france_compute_watch.discovery.candidate_importer import (
    CandidateImportError,
    import_candidates,
)
from france_compute_watch.discovery.clustering import build_cluster_inventory
from france_compute_watch.discovery.collectors import (
    DATA4_FRANCE_URL,
    DIGITAL_REALTY_PARIS_URL,
    EQUINIX_PARIS_URL,
    SCALEWAY_AVAILABILITY_URL,
    TELEHOUSE_MARSEILLE_URL,
    TELEHOUSE_PARIS_URL,
    CollectionError,
    _request_bytes,
    normalize_official_operator_pages,
    normalize_osm,
    normalize_peeringdb,
)
from france_compute_watch.discovery.matching import (
    candidate_pair_score,
    candidate_pairs,
    refresh_project_matches,
    site_code_conflict,
    site_match_score,
)
from france_compute_watch.discovery.ovh import (
    OvhEvidenceError,
    collect_ovh_evidence_pack,
    normalize_ovh_evidence_pack,
)
from france_compute_watch.models import (
    CandidateReviewStatus,
    CandidateSnapshot,
    DiscoveryCandidate,
    Project,
)

runner = CliRunner()


class _FakeHttpResponse:
    def __init__(self, content: bytes, *, final_url: str, content_length: int | None = None):
        from io import BytesIO

        self._stream = BytesIO(content)
        self._final_url = final_url
        self.headers = {}
        if content_length is not None:
            self.headers["Content-Length"] = str(content_length)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def geturl(self) -> str:
        return self._final_url

    def read(self, size: int = -1) -> bytes:
        return self._stream.read(size)


def _ovh_pack() -> dict:
    return {
        "schema_version": 1,
        "publisher": "OVHcloud",
        "compiled_at": "2026-07-16T18:00:00Z",
        "sources": [
            {
                "id": "current-product-availability",
                "title": "Public Cloud product availability",
                "url": "https://www.ovhcloud.com/fr/public-cloud/regions-availability/",
                "source_date": "2026-07-16",
                "locator": "France availability table and GRA code footnote",
            },
            {
                "id": "historical-registration-document",
                "title": "Universal Registration Document 2023",
                "url": (
                    "https://corporate.ovhcloud.com/sites/default/files/2024-01/"
                    "2023-11-20-ovh-groupe-urd-fy23-vdef.pdf"
                ),
                "source_date": "2023-11-20",
                "locator": "Page 68, Roubaix datacenters paragraph",
            },
        ],
        "facilities": [
            {
                "code": "GRA11",
                "city": "Gravelines",
                "evidence_scope": "service_location_code",
                "source_record_status": "official_product_location_current",
                "status_as_of": "2026-07-16",
                "source_ids": ["current-product-availability"],
                "notes": "A current product location is not by itself an operational claim.",
            },
            {
                "code": "RBX1",
                "city": "Roubaix",
                "evidence_scope": "datacenter_code",
                "source_record_status": "official_datacenter_historical",
                "status_as_of": "2023-11-20",
                "source_ids": ["historical-registration-document"],
                "notes": "Historical evidence requires a current status check.",
            },
        ],
    }


def _candidate_file(path: Path, *, operator: str = "Fictional Compute") -> Path:
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "source_name": "fictional-directory",
                "retrieved_at": "2026-07-16T12:00:00Z",
                "raw_snapshot_path": "data/discovery/raw/fictional.json",
                "excluded_inactive": 0,
                "candidates": [
                    {
                        "raw_name": "Example Active Data Center",
                        "raw_operator": operator,
                        "raw_address": "1 Example Avenue",
                        "raw_city": "Example-sur-Seine",
                        "postal_code": "75000",
                        "latitude": 48.85,
                        "longitude": 2.35,
                        "source_name": "fictional-directory",
                        "source_external_id": "example-1",
                        "source_url": "https://example.invalid/facility/example-1",
                        "source_record_status": "active_candidate",
                        "source_updated_at": "2026-07-15T10:00:00Z",
                        "raw_payload": {"id": "example-1", "operator": operator},
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return path


def test_candidate_import_is_idempotent_and_preserves_changed_snapshots(
    db_session: Session, tmp_path: Path
) -> None:
    path = _candidate_file(tmp_path / "candidates.json")

    first = import_candidates(db_session, path)
    second = import_candidates(db_session, path)
    _candidate_file(path, operator="Fictional Compute Europe")
    third = import_candidates(db_session, path)

    assert first.candidates_created == 1
    assert first.snapshots_created == 1
    assert second.candidates_updated == 1
    assert second.snapshots_unchanged == 1
    assert third.snapshots_created == 1
    assert db_session.scalar(select(func.count()).select_from(DiscoveryCandidate)) == 1
    assert db_session.scalar(select(func.count()).select_from(CandidateSnapshot)) == 2
    candidate = db_session.scalar(select(DiscoveryCandidate))
    assert candidate is not None
    assert candidate.raw_operator == "Fictional Compute Europe"

    older_envelope = json.loads(path.read_text(encoding="utf-8"))
    older_envelope["retrieved_at"] = "2026-07-15T12:00:00Z"
    path.write_text(json.dumps(older_envelope), encoding="utf-8")
    with pytest.raises(CandidateImportError, match="older than stored state"):
        import_candidates(db_session, path)


def test_network_reader_rejects_oversized_bodies_and_unsafe_redirects(monkeypatch) -> None:
    monkeypatch.setattr(
        "france_compute_watch.discovery.collectors.urlopen",
        lambda *_args, **_kwargs: _FakeHttpResponse(
            b"too large",
            final_url="https://www.peeringdb.com/api/fac",
            content_length=10,
        ),
    )
    with pytest.raises(CollectionError, match="byte limit"):
        _request_bytes("https://www.peeringdb.com/api/fac", max_bytes=5)

    monkeypatch.setattr(
        "france_compute_watch.discovery.collectors.urlopen",
        lambda *_args, **_kwargs: _FakeHttpResponse(
            b"{}",
            final_url="https://example.invalid/redirect",
        ),
    )
    with pytest.raises(CollectionError, match="Unsafe redirect"):
        _request_bytes("https://www.peeringdb.com/api/fac")


def test_public_source_normalizers_keep_provenance_and_exclude_inactive_records() -> None:
    peeringdb, peeringdb_excluded = normalize_peeringdb(
        {
            "data": [
                {
                    "id": 1,
                    "name": "Example Facility Alpha",
                    "org_name": "Fictional Operator",
                    "status": "ok",
                    "country": "FR",
                    "updated": "2026-07-10T00:00:00Z",
                    "address1": "1 Example Road",
                    "address2": "",
                    "city": "Exampleville",
                    "zipcode": "75000",
                    "latitude": 48.85,
                    "longitude": 2.35,
                },
                {"id": 2, "name": "Deleted Example", "status": "deleted", "country": "FR"},
            ]
        }
    )
    osm, osm_excluded = normalize_osm(
        {
            "elements": [
                {
                    "type": "node",
                    "id": 10,
                    "lat": 48.85,
                    "lon": 2.35,
                    "timestamp": "2026-07-10T00:00:00Z",
                    "tags": {
                        "telecom": "data_center",
                        "name": "Example Facility Alpha",
                        "operator": "Fictional Operator",
                    },
                },
                {
                    "type": "way",
                    "id": 11,
                    "center": {"lat": 48.8, "lon": 2.3},
                    "tags": {"building": "data_center", "disused": "yes"},
                },
            ]
        }
    )

    assert peeringdb_excluded == 1
    assert peeringdb[0]["source_external_id"] == "1"
    assert peeringdb[0]["raw_payload"]["org_name"] == "Fictional Operator"
    assert osm_excluded == 1
    assert osm[0]["source_external_id"] == "node/10"
    assert osm[0]["source_url"].endswith("/node/10")


def test_candidate_matching_uses_geo_operator_name_and_postal_signals(
    db_session: Session,
) -> None:
    left = DiscoveryCandidate(
        raw_name="Example Facility Alpha",
        raw_operator="Fictional Operator SAS",
        raw_address="1 Example Road",
        raw_city="Exampleville",
        postal_code="75000",
        latitude=48.85,
        longitude=2.35,
        source_name="fictional-a",
        source_external_id="1",
        source_url="https://example.invalid/a/1",
    )
    right = DiscoveryCandidate(
        raw_name="Example Facility Alpha",
        raw_operator="Fictional Operator",
        raw_address=None,
        raw_city="Exampleville",
        postal_code="75000",
        latitude=48.8501,
        longitude=2.3501,
        source_name="fictional-b",
        source_external_id="2",
        source_url="https://example.invalid/b/2",
    )
    db_session.add_all((left, right))
    db_session.flush()

    match = candidate_pair_score(left, right)

    assert match.score == 100
    assert match.distance_m is not None and match.distance_m < 150
    assert match.operator_match is True


def test_official_operator_normalizers_extract_only_source_listed_records() -> None:
    pages = {
        EQUINIX_PARIS_URL: (
            '<a href="/fr/fr/data-centers/example/pa4"><h3 class="heading">PA4</h3></a>'
        ),
        DIGITAL_REALTY_PARIS_URL: (
            '<a href="/fr/data-centers/emea/paris/par13">'
            '<span class="title">Paris PAR13</span>'
            '<span class="sub-title">14 Example Road, 91940 Example, France</span></a>'
        ),
        DATA4_FRANCE_URL: (
            '<span class="address-line-1">PAR01 : 3, Example Road</span> - '
            '<span class="address-line-2">91620</span> '
            '<span itemprop="addressLocality">Nozay, France</span>'
        ),
        SCALEWAY_AVAILABILITY_URL: "<table><th>DC1</th><th>DC2</th><th>AMS1</th></table>",
        TELEHOUSE_PARIS_URL: (
            "<p>Telehouse Paris Jeûneurs opened first.</p>"
            "<h3>Telehouse Voltaire (TH2)</h3>"
            "<h3>Telehouse Magny-Les-Hameaux (TH3)</h3>"
        ),
        TELEHOUSE_MARSEILLE_URL: "<h3>THM1 Marseille</h3>",
    }

    candidates, excluded = normalize_official_operator_pages(pages)
    identities = {candidate["source_external_id"] for candidate in candidates}

    assert excluded == 0
    assert identities.issuperset(
        {
            "equinix:pa4",
            "digital-realty:par13",
            "data4:par01",
            "scaleway:dc1",
            "scaleway:dc2",
            "telehouse:th2-voltaire",
            "telehouse:th3-magny-les-hameaux",
            "telehouse:thm1-marseille",
        }
    )
    assert len([identity for identity in identities if identity.startswith("telehouse:")]) == 4


def test_matching_recognizes_shared_operator_site_code() -> None:
    match = site_match_score(
        left_name="Equinix PA9x",
        left_operator="Equinix",
        left_address=None,
        left_postal_code=None,
        left_latitude=None,
        left_longitude=None,
        right_name="Paris IBX facility PA9X",
        right_operator="Equinix SAS",
        right_address=None,
        right_postal_code=None,
        right_latitude=None,
        right_longitude=None,
    )

    assert match.site_code_match is True
    assert match.score == 45


def test_matching_does_not_treat_numbered_operator_brand_as_site_code() -> None:
    match = site_match_score(
        left_name="DATA4 PAR01",
        left_operator="DATA4",
        left_address=None,
        left_postal_code=None,
        left_latitude=None,
        left_longitude=None,
        right_name="DATA4 Marcoussis",
        right_operator="DATA4",
        right_address=None,
        right_postal_code=None,
        right_latitude=None,
        right_longitude=None,
    )

    assert match.site_code_match is False
    assert match.score == 25


def test_matching_normalizes_leading_zeroes_in_site_codes() -> None:
    match = site_match_score(
        left_name="DATA4 PAR01",
        left_operator="DATA4",
        left_address=None,
        left_postal_code=None,
        left_latitude=None,
        left_longitude=None,
        right_name="DATA4 Paris Marcoussis PAR1",
        right_operator="DATA4",
        right_address=None,
        right_postal_code=None,
        right_latitude=None,
        right_longitude=None,
    )

    assert match.site_code_match is True
    assert match.score == 45


@pytest.mark.parametrize("included_code", ["MRS1", "MRS2", "MRS3", "MRS4"])
def test_matching_expands_slash_listed_facility_codes(included_code: str) -> None:
    match = site_match_score(
        left_name="Digital Realty Marseille MRS1/2/3/4",
        left_operator="Digital Realty",
        left_address=None,
        left_postal_code=None,
        left_latitude=None,
        left_longitude=None,
        right_name=f"Digital Realty {included_code}",
        right_operator="Digital Realty",
        right_address=None,
        right_postal_code=None,
        right_latitude=None,
        right_longitude=None,
    )

    assert match.site_code_match is True
    assert (
        site_code_conflict(
            "Digital Realty Marseille MRS1/2/3/4",
            "Digital Realty",
            f"Digital Realty {included_code}",
            "Digital Realty",
        )
        is False
    )


def test_matching_expands_compact_facility_code_ranges() -> None:
    match = site_match_score(
        left_name="Fictional Marseille MRS1-4",
        left_operator="Fictional Compute",
        left_address=None,
        left_postal_code=None,
        left_latitude=None,
        left_longitude=None,
        right_name="Fictional Marseille MRS3",
        right_operator="Fictional Compute",
        right_address=None,
        right_postal_code=None,
        right_latitude=None,
        right_longitude=None,
    )

    assert match.site_code_match is True


@pytest.mark.parametrize("included_code", ["PA8X", "PA9X", "PA10X", "PA11X", "PA12X"])
def test_matching_expands_repeated_prefix_facility_code_ranges(included_code: str) -> None:
    match = site_match_score(
        left_name="Equinix PA8X-PA12X",
        left_operator="Equinix",
        left_address=None,
        left_postal_code=None,
        left_latitude=None,
        left_longitude=None,
        right_name=f"Equinix {included_code}",
        right_operator="Equinix",
        right_address=None,
        right_postal_code=None,
        right_latitude=None,
        right_longitude=None,
    )

    assert match.site_code_match is True
    assert (
        site_code_conflict(
            "Equinix PA8X-PA12X",
            "Equinix",
            f"Equinix {included_code}",
            "Equinix",
        )
        is False
    )


def test_matching_reconciles_historical_operator_families() -> None:
    match = site_match_score(
        left_name="Example PAR1",
        left_operator="Interxion France SAS",
        left_address=None,
        left_postal_code=None,
        left_latitude=None,
        left_longitude=None,
        right_name="Example PAR1",
        right_operator="Digital Realty",
        right_address=None,
        right_postal_code=None,
        right_latitude=None,
        right_longitude=None,
    )

    assert match.operator_match is True
    assert match.score == 45


def test_project_matching_rejects_conflicting_postal_codes(db_session: Session) -> None:
    project = Project(
        canonical_name="Digital Realty MRS5",
        operator_name="Digital Realty",
        municipality="Marseille",
        address="Enceinte Portuaire, Porte 4, 13015 Marseille",
    )
    candidate = DiscoveryCandidate(
        raw_name="Digital Realty PAR5",
        raw_operator="Digital Realty",
        raw_address="11-13 Avenue des Arts et Metiers, 93200 Saint-Denis",
        raw_city="Paris",
        postal_code="93200",
        source_name="official-operator-portfolios",
        source_external_id="digital-realty:par5",
        source_url="https://example.invalid/par5",
    )
    db_session.add_all((project, candidate))
    db_session.flush()

    matched = refresh_project_matches(db_session)

    assert matched == 0
    assert candidate.possible_match_project_id is None
    assert candidate.dedupe_score is None


def test_project_matching_allows_shared_facility_code_despite_postal_conflict(
    db_session: Session,
) -> None:
    project = Project(
        canonical_name="Digital Realty PAR1",
        operator_name="Digital Realty",
        address="1 Fictional Avenue, 93534 Saint-Denis Cedex",
    )
    candidate = DiscoveryCandidate(
        raw_name="Digital Realty Paris PAR1",
        raw_operator="Digital Realty",
        raw_address="1 Fictional Avenue, 93300 Aubervilliers",
        postal_code="93300",
        source_name="peeringdb",
        source_external_id="par1",
        source_url="https://example.invalid/par1",
    )
    db_session.add_all((project, candidate))
    db_session.flush()

    matched = refresh_project_matches(db_session)

    assert matched == 1
    assert candidate.possible_match_project_id == project.id
    assert candidate.dedupe_score == 45


def test_project_matching_rejects_conflicting_facility_codes(db_session: Session) -> None:
    project = Project(
        canonical_name="Digital Realty MRS5",
        operator_name="Digital Realty",
        municipality="Marseille",
    )
    candidate = DiscoveryCandidate(
        raw_name="Digital Realty MRS1",
        raw_operator="Digital Realty",
        raw_city="Marseille",
        latitude=43.311,
        longitude=5.374,
        source_name="openstreetmap",
        source_external_id="way/mrs1",
        source_url="https://example.invalid/mrs1",
    )
    db_session.add_all((project, candidate))
    db_session.flush()

    matched = refresh_project_matches(db_session)

    assert matched == 0
    assert candidate.possible_match_project_id is None
    assert candidate.dedupe_score is None


def test_project_matching_preserves_validated_manual_match(db_session: Session) -> None:
    manual_project = Project(
        canonical_name="Fictional Compute Manual Campus",
        operator_name="Fictional Compute",
    )
    automatic_project = Project(
        canonical_name="Fictional Compute PAR1",
        operator_name="Fictional Compute",
    )
    candidate = DiscoveryCandidate(
        raw_name="Fictional Compute PAR1",
        raw_operator="Fictional Compute",
        source_name="fictional-registry",
        source_external_id="validated-par1",
        source_url="https://example.invalid/validated-par1",
        review_status=CandidateReviewStatus.VALIDATED,
        possible_match_project=manual_project,
        dedupe_score=91,
        review_notes="Analyst verified the manual target from primary evidence.",
    )
    db_session.add_all((manual_project, automatic_project, candidate))
    db_session.flush()

    matched = refresh_project_matches(db_session)

    assert matched == 0
    assert candidate.review_status == CandidateReviewStatus.VALIDATED
    assert candidate.possible_match_project_id == manual_project.id
    assert candidate.dedupe_score == 91
    assert candidate.review_notes == "Analyst verified the manual target from primary evidence."


def test_project_matching_preserves_rejected_manual_decision(db_session: Session) -> None:
    project = Project(
        canonical_name="Fictional Compute PAR2",
        operator_name="Fictional Compute",
    )
    candidate = DiscoveryCandidate(
        raw_name="Fictional Compute PAR2",
        raw_operator="Fictional Compute",
        source_name="fictional-registry",
        source_external_id="rejected-par2",
        source_url="https://example.invalid/rejected-par2",
        review_status=CandidateReviewStatus.REJECTED,
        review_notes="Analyst rejected this non-physical product code.",
    )
    db_session.add_all((project, candidate))
    db_session.flush()

    matched = refresh_project_matches(db_session)

    assert matched == 0
    assert candidate.review_status == CandidateReviewStatus.REJECTED
    assert candidate.possible_match_project_id is None
    assert candidate.dedupe_score is None
    assert candidate.review_notes == "Analyst rejected this non-physical product code."


def test_cluster_inventory_preserves_postal_conflict_as_review_link(
    db_session: Session,
) -> None:
    left = DiscoveryCandidate(
        raw_name="Fictional Marseille Primary",
        raw_operator="Fictional Compute",
        raw_city="Saint-Denis",
        postal_code="93200",
        latitude=48.914,
        longitude=2.362,
        source_name="fictional-a",
        source_external_id="primary",
        source_url="https://example.invalid/par5",
    )
    right = DiscoveryCandidate(
        raw_name="Fictional Marseille Primary",
        raw_operator="Fictional Compute",
        raw_city="Saint-Denis",
        postal_code="13015",
        source_name="fictional-b",
        source_external_id="conflicting-primary",
        source_url="https://example.invalid/conflicting-par5",
    )
    db_session.add_all((left, right))
    db_session.flush()

    inventory = build_cluster_inventory([left, right])
    pairs = candidate_pairs(db_session)

    assert inventory["review_pairs"][0]["link_type"] == "postal_code_conflict"
    assert inventory["unlocated_leads"][0]["linked_site_ids"] == []
    assert pairs[0].conflicts == ("postal_code_conflict",)


def test_cluster_inventory_allows_facility_identity_with_postal_conflict(
    db_session: Session,
) -> None:
    located = DiscoveryCandidate(
        raw_name="Digital Realty PAR1",
        raw_operator="Digital Realty",
        raw_city="Saint-Denis",
        postal_code="93534",
        latitude=48.92,
        longitude=2.36,
        source_name="fictional-a",
        source_external_id="par1",
        source_url="https://example.invalid/par1",
    )
    unlocated = DiscoveryCandidate(
        raw_name="Digital Realty Paris PAR1",
        raw_operator="Digital Realty",
        raw_city="Aubervilliers",
        postal_code="93300",
        source_name="fictional-b",
        source_external_id="par1",
        source_url="https://example.invalid/alternate-par1",
    )
    db_session.add_all((located, unlocated))
    db_session.flush()

    inventory = build_cluster_inventory([located, unlocated])

    assert (
        inventory["review_pairs"][0]["link_type"] == "facility_code_identity_with_postal_conflict"
    )
    assert inventory["unlocated_leads"][0]["linked_site_ids"] == [inventory["sites"][0]["id"]]


def test_cluster_inventory_preserves_facility_code_conflict_as_review_link(
    db_session: Session,
) -> None:
    left = DiscoveryCandidate(
        raw_name="Fictional Compute MRS1",
        raw_operator="Fictional Compute",
        raw_city="Marseille",
        latitude=43.311,
        longitude=5.374,
        source_name="fictional-a",
        source_external_id="mrs1",
        source_url="https://example.invalid/mrs1",
    )
    right = DiscoveryCandidate(
        raw_name="Fictional Compute MRS5",
        raw_operator="Fictional Compute",
        raw_city="Marseille",
        source_name="fictional-b",
        source_external_id="mrs5",
        source_url="https://example.invalid/mrs5",
    )
    db_session.add_all((left, right))
    db_session.flush()

    inventory = build_cluster_inventory([left, right])

    assert inventory["review_pairs"][0]["link_type"] == "facility_code_conflict"
    assert inventory["unlocated_leads"][0]["linked_site_ids"] == []


def test_cluster_inventory_builds_nested_review_bands_without_semantic_merge(
    db_session: Session,
) -> None:
    candidates = [
        DiscoveryCandidate(
            raw_name="Example Campus PAR1",
            raw_operator="Interxion",
            raw_address="1 Example Road",
            raw_city="Exampleville",
            postal_code="75000",
            latitude=48.85,
            longitude=2.35,
            source_name="official-operator-portfolios",
            source_external_id="official-1",
            source_url="https://example.invalid/official/1",
            source_record_status="officially_operated",
        ),
        DiscoveryCandidate(
            raw_name="Example Campus PAR1",
            raw_operator="Digital Realty",
            raw_address="1 Example Road",
            raw_city="Exampleville",
            postal_code="75000",
            latitude=48.8501,
            longitude=2.3501,
            source_name="peeringdb",
            source_external_id="peer-1",
            source_url="https://example.invalid/peering/1",
        ),
        DiscoveryCandidate(
            raw_name="Example Campus outline",
            raw_operator="Digital Realty",
            raw_address=None,
            raw_city="Exampleville",
            postal_code="75000",
            latitude=48.851,
            longitude=2.35,
            source_name="openstreetmap",
            source_external_id="way/1",
            source_url="https://example.invalid/osm/1",
        ),
        DiscoveryCandidate(
            raw_name="Example Campus PAR1",
            raw_operator="Digital Realty",
            raw_address=None,
            raw_city="Exampleville",
            postal_code=None,
            latitude=None,
            longitude=None,
            source_name="fictional-directory",
            source_external_id="directory-1",
            source_url="https://example.invalid/directory/1",
        ),
    ]
    db_session.add_all(candidates)
    db_session.flush()

    inventory = build_cluster_inventory(candidates)

    assert inventory["summary"]["candidate_count"] == 4
    assert inventory["summary"]["building_proposal_count"] == 2
    assert inventory["summary"]["site_proposal_count"] == 1
    assert inventory["summary"]["campus_proposal_count"] == 1
    assert inventory["summary"]["unlocated_lead_count"] == 1
    assert inventory["unlocated_leads"][0]["candidate"]["id"] == candidates[3].id
    priority = inventory["priority_sites"][0]
    assert priority["status_assessment"]["status"] == "operational_probable"
    assert set(priority["source_families"]).issuperset(
        {"official_operator", "openstreetmap", "peeringdb"}
    )
    assert candidates[3].id in priority["review_linked_candidate_ids"]
    assert candidates[3].id not in priority["member_candidate_ids"]
    assert priority["priority_score"] >= 55


def test_complete_link_site_groups_do_not_bridge_a_proximity_chain(
    db_session: Session,
) -> None:
    candidates = [
        DiscoveryCandidate(
            raw_name=f"Fictional Building {index}",
            raw_operator="Fictional Operator",
            latitude=48.85 + offset,
            longitude=2.35,
            source_name=f"fictional-{index}",
            source_external_id=str(index),
            source_url=f"https://example.invalid/{index}",
        )
        for index, offset in enumerate((0.0, 0.0009, 0.0018), start=1)
    ]
    db_session.add_all(candidates)
    db_session.flush()

    inventory = build_cluster_inventory(candidates)

    assert inventory["summary"]["site_proposal_count"] == 2
    assert inventory["summary"]["campus_proposal_count"] == 1
    assert max(site["candidate_count"] for site in inventory["sites"]) == 2


def test_ovh_evidence_pack_normalizes_current_and_historical_codes() -> None:
    candidates = normalize_ovh_evidence_pack(_ovh_pack())

    assert [candidate["source_external_id"] for candidate in candidates] == ["gra11", "rbx1"]
    assert all(candidate["source_name"] == "ovhcloud-manual-evidence" for candidate in candidates)
    assert candidates[0]["source_record_status"] == "official_product_location_current"
    assert candidates[1]["raw_payload"]["evidence_scope"] == "datacenter_code"
    assert candidates[1]["raw_payload"]["evidence_boundary"].startswith(
        "This record is a source-scoped facility lead"
    )


def test_ovh_evidence_pack_rejects_unknown_sources_and_non_ovh_urls() -> None:
    unknown_source = _ovh_pack()
    unknown_source["facilities"][0]["source_ids"] = ["missing-source"]
    with pytest.raises(OvhEvidenceError, match="unknown source"):
        normalize_ovh_evidence_pack(unknown_source)

    wrong_host = _ovh_pack()
    wrong_host["sources"][0]["url"] = "https://example.invalid/ovh"
    with pytest.raises(OvhEvidenceError, match="official OVHcloud host"):
        normalize_ovh_evidence_pack(wrong_host)

    mismatched_date = _ovh_pack()
    mismatched_date["facilities"][0]["status_as_of"] = "2026-07-15"
    with pytest.raises(OvhEvidenceError, match="must match its newest source date"):
        normalize_ovh_evidence_pack(mismatched_date)

    corroborated = _ovh_pack()
    corroborated["sources"].append(
        {
            "id": "older-corroboration",
            "title": "Older corroborating source",
            "url": "https://corporate.ovhcloud.com/example.pdf",
            "source_date": "2026-07-15",
            "locator": "Page 1",
        }
    )
    corroborated["facilities"][0]["source_ids"].insert(0, "older-corroboration")
    corroborated_candidates = normalize_ovh_evidence_pack(corroborated)
    assert (
        corroborated_candidates[0]["source_url"]
        == "https://www.ovhcloud.com/fr/public-cloud/regions-availability/"
    )


def test_ovh_evidence_collection_archives_pack_and_cli_runs_offline(tmp_path: Path) -> None:
    pack_path = tmp_path / "ovh-evidence.json"
    pack_path.write_text(json.dumps(_ovh_pack()), encoding="utf-8")
    output_root = tmp_path / "discovery"

    result = collect_ovh_evidence_pack(
        pack_path,
        output_root,
        now=datetime(2026, 7, 16, 18, 30, tzinfo=UTC),
    )

    assert result.candidates == 2
    assert result.raw_path.read_bytes() == pack_path.read_bytes()
    envelope = json.loads(result.candidate_path.read_text(encoding="utf-8"))
    assert envelope["source_name"] == "ovhcloud-manual-evidence"
    assert envelope["raw_content_hash"]
    assert len(envelope["candidates"]) == 2

    cli_root = tmp_path / "cli-discovery"
    cli_result = runner.invoke(
        app,
        [
            "discover",
            "ovh",
            "--evidence-pack",
            str(pack_path),
            "--output-root",
            str(cli_root),
        ],
    )
    assert cli_result.exit_code == 0, cli_result.output
    assert "2 candidates" in cli_result.output
    assert "No OVHcloud website was scraped" in cli_result.output


def test_ovh_evidence_collection_rejects_duplicate_json_keys(tmp_path: Path) -> None:
    pack_path = tmp_path / "duplicate.json"
    encoded = json.dumps(_ovh_pack()).replace(
        '"schema_version": 1,',
        '"schema_version": 1, "schema_version": 1,',
        1,
    )
    pack_path.write_text(encoded, encoding="utf-8")

    with pytest.raises(OvhEvidenceError, match="duplicate JSON key"):
        collect_ovh_evidence_pack(pack_path, tmp_path / "output")


def test_candidate_import_rejects_a_tampered_raw_snapshot(
    db_session: Session, tmp_path: Path
) -> None:
    pack_path = tmp_path / "ovh-evidence.json"
    pack_path.write_text(json.dumps(_ovh_pack()), encoding="utf-8")
    result = collect_ovh_evidence_pack(
        pack_path,
        tmp_path / "discovery",
        now=datetime(2026, 7, 16, 18, 30, tzinfo=UTC),
    )
    result.raw_path.write_bytes(b"tampered")

    with pytest.raises(CandidateImportError, match="hash does not match"):
        import_candidates(db_session, result.candidate_path)


def test_candidate_import_rejects_rows_not_derived_from_the_raw_snapshot(
    db_session: Session, tmp_path: Path
) -> None:
    pack_path = tmp_path / "ovh-evidence.json"
    pack_path.write_text(json.dumps(_ovh_pack()), encoding="utf-8")
    result = collect_ovh_evidence_pack(
        pack_path,
        tmp_path / "discovery",
        now=datetime(2026, 7, 16, 18, 30, tzinfo=UTC),
    )
    envelope = json.loads(result.candidate_path.read_text(encoding="utf-8"))
    envelope["candidates"][0]["raw_city"] = "Paris"
    result.candidate_path.write_text(json.dumps(envelope), encoding="utf-8")

    with pytest.raises(CandidateImportError, match="do not match deterministic normalization"):
        import_candidates(db_session, result.candidate_path)


def test_candidate_import_rejects_hash_downgrade_and_duplicate_keys(
    db_session: Session, tmp_path: Path
) -> None:
    pack_path = tmp_path / "ovh-evidence.json"
    pack_path.write_text(json.dumps(_ovh_pack()), encoding="utf-8")
    result = collect_ovh_evidence_pack(
        pack_path,
        tmp_path / "discovery",
        now=datetime(2026, 7, 16, 18, 30, tzinfo=UTC),
    )
    envelope = json.loads(result.candidate_path.read_text(encoding="utf-8"))
    del envelope["raw_content_hash"]
    result.candidate_path.write_text(json.dumps(envelope), encoding="utf-8")
    with pytest.raises(CandidateImportError, match="requires raw_content_hash"):
        import_candidates(db_session, result.candidate_path)

    duplicate_path = _candidate_file(tmp_path / "duplicate-candidate.json")
    encoded = duplicate_path.read_text(encoding="utf-8").replace(
        '"schema_version": 1,',
        '"schema_version": 1, "schema_version": 1,',
        1,
    )
    duplicate_path.write_text(encoded, encoding="utf-8")
    with pytest.raises(CandidateImportError, match="duplicate JSON key"):
        import_candidates(db_session, duplicate_path)


def test_evidence_collection_refuses_to_overwrite_an_existing_artifact(tmp_path: Path) -> None:
    pack_path = tmp_path / "ovh-evidence.json"
    pack_path.write_text(json.dumps(_ovh_pack()), encoding="utf-8")
    now = datetime(2026, 7, 16, 18, 30, tzinfo=UTC)
    collect_ovh_evidence_pack(pack_path, tmp_path / "discovery", now=now)

    with pytest.raises(OvhEvidenceError, match="Could not create raw discovery snapshot"):
        collect_ovh_evidence_pack(pack_path, tmp_path / "discovery", now=now)


def test_cluster_links_official_code_when_operator_is_only_present_in_other_name(
    db_session: Session,
) -> None:
    official = DiscoveryCandidate(
        raw_name="OVHcloud RBX1",
        raw_operator="OVHcloud",
        raw_city="Roubaix",
        latitude=None,
        longitude=None,
        source_name="ovhcloud-manual-evidence",
        source_external_id="rbx1",
        source_url="https://corporate.ovhcloud.com/example.pdf",
    )
    osm = DiscoveryCandidate(
        raw_name="OVHcloud Roubaix - RBX1",
        raw_operator=None,
        raw_city="Roubaix",
        latitude=50.6927,
        longitude=3.2001,
        source_name="openstreetmap",
        source_external_id="way/1",
        source_url="https://www.openstreetmap.org/way/1",
    )
    db_session.add_all((official, osm))
    db_session.flush()

    match = candidate_pair_score(official, osm)
    inventory = build_cluster_inventory([official, osm])
    geocoded_priority = next(
        item for item in inventory["priority_sites"] if item["priority_eligible"]
    )

    assert match.operator_match is True
    assert match.site_code_match is True
    assert match.score == 45
    assert official.id in geocoded_priority["review_linked_candidate_ids"]
    assert geocoded_priority["source_families"] == [
        "manual_operator_evidence",
        "openstreetmap",
    ]
    assert geocoded_priority["status_assessment"]["status"] == "unknown"
    assert inventory["summary"]["site_proposal_count"] == 1
    assert inventory["summary"]["unlocated_lead_count"] == 1


def test_matching_normalizes_hyphenated_ovh_facility_codes() -> None:
    match = site_match_score(
        left_name="OVHcloud SBG5",
        left_operator="OVHcloud",
        left_address=None,
        left_postal_code=None,
        left_latitude=None,
        left_longitude=None,
        right_name="OVHcloud Strasbourg - SBG-5",
        right_operator="OVHcloud",
        right_address=None,
        right_postal_code=None,
        right_latitude=48.5865,
        right_longitude=7.7975,
    )

    assert match.site_code_match is True
    assert match.score == 45


def test_unlocated_official_lead_does_not_create_a_physical_site(
    db_session: Session,
) -> None:
    lead = DiscoveryCandidate(
        raw_name="OVHcloud GRA11",
        raw_operator="OVHcloud",
        raw_city="Gravelines",
        source_name="ovhcloud-manual-evidence",
        source_external_id="gra11",
        source_url="https://www.ovhcloud.com/fr/public-cloud/regions-availability/",
        source_record_status="official_product_location_current",
    )
    db_session.add(lead)
    db_session.flush()

    inventory = build_cluster_inventory([lead])

    assert inventory["summary"]["site_proposal_count"] == 0
    assert inventory["summary"]["campus_proposal_count"] == 0
    assert inventory["summary"]["unlocated_lead_count"] == 1
    assert inventory["priority_sites"] == []


def test_city_conflict_blocks_an_ovh_code_identity_link(db_session: Session) -> None:
    official = DiscoveryCandidate(
        raw_name="OVHcloud GRA11",
        raw_operator="OVHcloud",
        raw_city="Gravelines",
        source_name="ovhcloud-manual-evidence",
        source_external_id="gra11",
        source_url="https://www.ovhcloud.com/fr/public-cloud/regions-availability/",
        source_record_status="official_product_location_current",
        source_updated_at=datetime(2026, 7, 16, tzinfo=UTC),
    )
    conflicting = DiscoveryCandidate(
        raw_name="OVHcloud GRA11",
        raw_operator="OVHcloud",
        raw_city="Paris",
        latitude=48.85,
        longitude=2.35,
        source_name="openstreetmap",
        source_external_id="way/conflict",
        source_url="https://www.openstreetmap.org/way/1",
    )
    db_session.add_all((official, conflicting))
    db_session.flush()

    inventory = build_cluster_inventory(
        [official, conflicting], now=datetime(2026, 7, 16, 19, tzinfo=UTC)
    )

    priority = inventory["priority_sites"][0]
    assert priority["source_families"] == ["openstreetmap"]
    assert priority["status_assessment"]["status"] == "unknown"
    assert inventory["unlocated_leads"][0]["linked_site_ids"] == []
    assert inventory["review_pairs"][0]["link_type"] == "municipality_conflict"


def test_stale_current_operator_evidence_does_not_promote_status(
    db_session: Session,
) -> None:
    official = DiscoveryCandidate(
        raw_name="OVHcloud SBG5",
        raw_operator="OVHcloud",
        raw_city="Strasbourg",
        source_name="official-operator-portfolios",
        source_external_id="sbg5",
        source_url="https://www.ovhcloud.com/fr/public-cloud/regions-availability/",
        source_record_status="official_product_location_current",
        source_updated_at=datetime(2024, 1, 1, tzinfo=UTC),
    )
    osm = DiscoveryCandidate(
        raw_name="OVHcloud Strasbourg - SBG-5",
        raw_operator="OVHcloud",
        raw_city="Strasbourg",
        latitude=48.5865,
        longitude=7.7975,
        source_name="openstreetmap",
        source_external_id="way/sbg5",
        source_url="https://www.openstreetmap.org/way/2",
    )
    db_session.add_all((official, osm))
    db_session.flush()

    inventory = build_cluster_inventory([official, osm], now=datetime(2026, 7, 16, 19, tzinfo=UTC))
    priority = inventory["priority_sites"][0]

    assert priority["status_assessment"]["status"] == "unknown"
    assert "no current official operator portfolio record" in priority["research_gaps"]


def test_cluster_inventory_is_deterministic_with_an_explicit_timestamp(
    db_session: Session,
) -> None:
    candidate = DiscoveryCandidate(
        raw_name="Fictional deterministic facility",
        raw_operator="Fictional Operator",
        latitude=48.85,
        longitude=2.35,
        source_name="openstreetmap",
        source_external_id="way/deterministic",
        source_url="https://www.openstreetmap.org/way/3",
    )
    db_session.add(candidate)
    db_session.flush()
    now = datetime(2026, 7, 16, 19, tzinfo=UTC)

    first = build_cluster_inventory([candidate], now=now)
    second = build_cluster_inventory([candidate], now=now)

    assert first == second
    assert first["generated_at"] == "2026-07-16T19:00:00+00:00"
