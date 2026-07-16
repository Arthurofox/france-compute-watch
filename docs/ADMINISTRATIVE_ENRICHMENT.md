# Administrative Enrichment

Administrative enrichment adds reviewable spatial and authorization context to the campus-aware
candidate inventory. It remains isolated from canonical projects and claims until an analyst has
verified identity, scope, and evidentiary meaning.

## Source access strategy

The three initial source families have different access patterns and must not be treated as one
generic API.

### API Carto and Géoportail de l'Urbanisme

The IGN API Carto modules accept point or surface GeoJSON in WGS84 and return GeoJSON feature
collections. The first automated pass uses:

- `cadastre_parcelle`: the cadastral parcel intersecting each source coordinate;
- `gpu_zone_urba`: the published urban-planning zone intersecting that coordinate.

Optional review layers are `gpu_prescription_surf`, `gpu_info_surf`, and
`gpu_assiette_sup_s`. Documentation:

- <https://apicarto.ign.fr/api/doc/cadastre>
- <https://apicarto.ign.fr/api/doc/gpu>
- <https://www.geoportail-urbanisme.gouv.fr/services/?subcategory=services_api>

Run the core pass with:

```bash
uv run fcw admin collect-carto \
  --inventory reports/france_data_center_cluster_review.json \
  --output-root data/administrative \
  --layers cadastre_parcelle,gpu_zone_urba \
  --limit 50
```

The collector queries each distinct geocoded member coordinate, not the cluster centroid. Duplicate
coordinates share one request and retain all contributing candidate IDs. Responses are archived
before parsing. A request failure is recorded beside successful requests in the same manifest.
The upstream priority queue places geocoded proposals first; ungeocoded source records remain
review links on their geocoded anchors rather than consuming a spatial-query slot.

### SITADEL

The SDES publishes detailed building and planning authorizations since 2013 through the Dido
catalogue. The dataset moved to Sitadel3 in March 2026 and is updated monthly. It contains permits
for non-residential premises, planning permits, demolition permits, and lifecycle events such as
authorizations, openings of works, and completions. DOC and DAACT reporting can be delayed, so a
missing or recent event is not negative evidence.

SITADEL is a bulk/API dataset, not a point-query service equivalent to API Carto. The collector
reads the current metadata for the named non-residential-authorization resource, pins its Dido
millésime, validates the selected columns, and requests a CSV filtered to the cadastral commune
codes from the API Carto manifest:

```bash
uv run fcw admin collect-sitadel \
  --inventory reports/france_data_center_cluster_review.json \
  --carto-manifest data/administrative/inbox/api-carto-TIMESTAMP.json \
  --output-root data/administrative \
  --limit 50
```

The raw metadata and entire commune-filtered CSV are archived before matching, so rejected
same-commune rows remain inspectable. A commune is a download filter and adds no match score. The
default threshold of 45 accepts an exact cadastral parcel (60 points), or sufficiently strong
applicant/address evidence. Postal-code agreement contributes only 5 points. Official references:

- <https://www.statistiques.developpement-durable.gouv.fr/donnees-des-permis-de-construire-et-autres-autorisations-durbanisme>
- <https://www.statistiques.developpement-durable.gouv.fr/la-base-de-donnees-sitadel-methodologie>

### Géorisques / ICPE

The public installations-industrielles dataset covers ICPE installations subject to authorization
or registration, including operating and ceased installations, and is updated daily. Public CSV
and GIS downloads are suitable for a reproducible bulk snapshot. Géorisques API v2 adds geographic
filters but requires a user token; v1 remains accessible without one.

The implementation uses a versioned bulk CSV snapshot followed by local distance, municipality,
operator, and address matching. Run it with:

```bash
uv run fcw admin collect-icpe \
  --inventory reports/france_data_center_cluster_review.json \
  --output-root data/administrative \
  --limit 50
```

An optional v2 adapter can be added when a token is explicitly configured. An ICPE hit is evidence
about the named regulated installation, not automatic proof that the colocated data center is
operational. Official references:

- <https://www.georisques.gouv.fr/donnees/bases-de-donnees/installations-industrielles>
- <https://www.georisques.gouv.fr/inscription>

## Evidence boundary

Administrative records are reviewed separately for `location`, `existence`,
`construction_status`, and `operational_status`. A cadastral parcel or urban-planning zone provides
location context. A permit authorization may support `planned` or `permitted` only after identity
and scope review. A DOC can support construction progress but may be reported late. A DAACT can
support completion but does not alone prove commercial operation. An ICPE operating status applies
to the regulated installation named in the record and must not be silently transferred to another
entity on the same campus.

The API Carto JSON Schema is
[`research/schemas/administrative_enrichment.schema.json`](../research/schemas/administrative_enrichment.schema.json).
API Carto, ICPE, and SITADEL manifests are also validated by the strict Pydantic models in
`src/france_compute_watch/administrative/schemas.py` before they are written.

## Unified site casefiles

The final quarantine step joins explicit, coherent snapshots into one review dossier per site:

```bash
uv run fcw admin build-casefiles \
  --inventory reports/france_data_center_cluster_review.json \
  --carto-manifest data/administrative/inbox/api-carto-TIMESTAMP.json \
  --icpe-manifest data/administrative/inbox/georisques-icpe-TIMESTAMP.json \
  --sitadel-manifest data/administrative/inbox/sitadel-TIMESTAMP.json \
  --output reports/france_data_center_administrative_casefiles.json
```

The builder verifies the four input hashes, the SITADEL-to-Carto link, every raw snapshot hash,
aggregate counts, unique site IDs, and identical ordered site coverage. It reparses API Carto
GeoJSON and the ICPE/SITADEL CSV files, then reproduces every retained record, distance, score, and
match signal from the raw data and hashed inventory context. Referenced snapshots must be regular,
non-symlink files inside the administrative quarantine and no larger than 512 MiB. Its central
evidence catalogue minimizes repeated data and retains source-manifest and raw-snapshot provenance
for each record. Applicant SIRET and terrain addresses remain in the ignored raw SITADEL quarantine
and are not copied into the casefile report.

Casefiles expose separate location, existence, construction, completion, and operation review
axes. Permits and AIOTs associated with multiple proposals are listed separately as same-campus
scope overlaps, cross-campus proximity overlaps, cross-campus identity conflicts, or unknown-campus
scope overlaps. Report generation rechecks raw snapshots and rebuilds the casefiles before
rendering, so modified derived content is rejected. Shared records are never merge instructions,
and no axis label is a canonical project status.
