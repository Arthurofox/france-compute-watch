"""Quarantined discovery collectors and candidate ingestion."""

from france_compute_watch.discovery.collectors import (
    collect_official_operators,
    collect_osm,
    collect_peeringdb,
)
from france_compute_watch.discovery.ovh import collect_ovh_evidence_pack
from france_compute_watch.discovery.public_inventories import (
    collect_datagouv_catalog,
    collect_drieat,
    collect_enrezo,
)

__all__ = [
    "collect_datagouv_catalog",
    "collect_drieat",
    "collect_enrezo",
    "collect_official_operators",
    "collect_osm",
    "collect_ovh_evidence_pack",
    "collect_peeringdb",
]
