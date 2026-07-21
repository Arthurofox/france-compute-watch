# National Public Inventory Expansion — 2026-07-21

## Outcome

The national discovery run added two public reference inventories to quarantine without creating
canonical projects or status claims:

- 432 Cerema EnRezo records;
- 127 DRIEAT Île-de-France records;
- 16 data.gouv catalog datasets found across four monitored queries.

A second live catalog poll against the initial manifest reported 0 new, 0 changed, and 0 missing
datasets, confirming the explicit-manifest differential path.

The frozen pre-import baseline contained 578 located source candidates grouped into 386 site
proposals. The public-inventory comparison classified all 559 new reference records as follows:

| Coverage class | Distance to closest baseline candidate | Source records |
|---|---:|---:|
| Building coverage | 0–50 m | 386 |
| Site coverage | >50–150 m | 35 |
| Campus proximity review | >150–500 m | 29 |
| National gap review | >500 m | 109 |
| Unlocated | No usable point | 0 |

The actionable review queue therefore contains 138 source records: the 109 national gaps plus 29
records close enough to share a campus but far enough to represent a distinct site. This is not a
count of distinct physical datacenters. EnRezo and DRIEAT can overlap one another, and every row
still requires lifecycle, scope, address, and operator review.

After quarantined import, the expanded proximity inventory contains 1,212 candidates grouped into
523 site proposals, 435 campus proposals, and 638 building proposals. The increase from 386 to 523
site proposals is a review delta, not a verified net addition of 137 operational sites.

## Review queue composition

| Source | Campus proximity | National gap | Total review records |
|---|---:|---:|---:|
| DRIEAT Île-de-France | 6 | 33 | 39 |
| Cerema EnRezo | 23 | 76 | 99 |
| **Total** | **29** | **109** | **138** |

The DRIEAT queue contains 17 records stated as `en exploitation`, 16 as `en projet`, and 6 as
`en construction`. These labels remain source-scoped and do not become canonical status claims.

The EnRezo queue contains 16 confidence-1, 74 confidence-2, 6 confidence-3, and 3 confidence-4
records. Confidence describes Cerema's geolocation precision; it is not operational confidence.

## Recommended review order

1. Review the 22 DRIEAT project or construction records first, using MRAe opinions, environmental
   assessment files, ICPE, SITADEL, cadastral parcels, and operator documents.
2. Review the 17 DRIEAT records stated as operating, prioritizing exact operator/address evidence
   and current portfolio or network corroboration.
3. Review the 16 EnRezo confidence-1 records and then the 74 confidence-2 records. Preserve the
   upstream `source` field because EnRezo consolidates sources of unequal authority.
4. Cross-cluster the 138 review records with one another before treating them as separate sites.
   Records within 50/150/500 metres may be a building, site, or campus representation of the same
   physical infrastructure.
5. Keep confidence-3 and confidence-4 records as location-resolution tasks until parcel or address
   evidence is available.

## Reproducible artifacts

- `reports/france_data_center_national_gap_queue.json` — baseline-bound review queue with input and
  raw-snapshot hashes.
- `reports/france_data_center_cluster_review_national.json` — frozen 386-site baseline.
- `reports/france_data_center_cluster_review_with_public_inventories.json` — expanded, review-only
  proximity inventory.
- `data/discovery/state/datagouv-datacenter-catalog-20260721T153836Z-38db9595e375.json` — initial
  data.gouv catalog monitoring manifest.

## Evidence boundary

Cerema EnRezo is a national consolidated discovery layer, not an exhaustive operating registry.
DRIEAT is a regional government inventory with stronger lifecycle and administrative context, but
its records still require project-level confirmation. Catalog search results, spatial proximity,
heat-potential estimates, power bands, and ICPE labels are retained as attributed evidence and
never converted automatically into canonical projects, capacities, or operating status.
