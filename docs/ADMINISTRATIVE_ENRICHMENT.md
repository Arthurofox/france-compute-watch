# Administrative Enrichment

Administrative enrichment adds reviewable spatial and authorization context to the campus-aware
candidate inventory. It remains isolated from canonical projects and claims until an analyst has
verified identity, scope, and evidentiary meaning.

## Source access strategy

The three initial source families have different access patterns and must not be treated as one
generic API.

### Whole-inventory RNB and cadastre pass

The all-candidate pass is separate from the priority-site casefile workflow. It consumes the
complete, content-hashed cluster inventory and gives every candidate an explicit disposition:

- candidates with coordinates share deduplicated seven-decimal point queries to the RNB closest-
  building endpoint and API Carto cadastre;
- candidates without coordinates but with a street address share RNB address queries, for which
  the RNB invokes BAN geocoding and returns its score and interoperability key;
- candidates with neither coordinates nor a street address remain explicit skipped records.

Run the current national inventory with:

```bash
uv run fcw admin enrich-candidates \
  --inventory reports/france_data_center_cluster_review_with_public_inventories.json \
  --output-root data/administrative

uv run fcw admin report-candidate-enrichment \
  data/administrative/inbox/candidate-enrichment-TIMESTAMP.json \
  --output reports/CANDIDATE_ENRICHMENT_REVIEW.md
```

The default 0.2-second interval remains below the RNB's published maximum of 20 requests per
second. The manifest is checkpointed every 25 requests. If a process stops or a public endpoint
fails, rerun only unfinished or failed requests with:

```bash
uv run fcw admin enrich-candidates \
  --inventory reports/france_data_center_cluster_review_with_public_inventories.json \
  --resume-manifest data/administrative/inbox/candidate-enrichment-TIMESTAMP.json
```

Successful raw responses are hashed and verified before a resume skips them. RNB response shapes
are retained in raw quarantine; the manifest stores stable building IDs, distances, addresses,
external IDs, points, and geometry hashes. Multiple buildings and parcels remain multiple review
possibilities. An RNB building status describes the building, not data-center operation. BAN score
describes address-geocoding quality, not facility identity. The pass never replaces discovery
coordinates, selects a canonical building, merges candidates, or creates a claim.

Official references:

- <https://rnb-fr.gitbook.io/documentation/api-et-outils/api-batiments/rechercher-un-batiment>
- <https://rnb-fr.gitbook.io/documentation/guides/faire-et-refaire-un-rapprochement-avec-le-rnb>
- <https://apicarto.ign.fr/api/doc/cadastre>

### Residual candidate pass

`refine-candidate-gaps` consumes a completed whole-inventory manifest and covers exactly the
candidates for which that pass retained no RNB result. Both the frozen inventory and parent
manifest are SHA-256 bound and the parent raw snapshots are reparsed before any new request.

The second pass uses four bounded strategies:

- a cleaned address is searched through the official Géoplateforme geocoder; only a `housenumber`
  point above the configured score and with a compatible postcode may drive an RNB BAN-key lookup
  and one cadastral query;
- an empty BAN-key lookup may trigger one closest-building fallback at the parent pass radius;
- a located gap uses its parent cadastral parcel for an RNB plot lookup, then one 150-metre fallback
  only when the parcel returns no building;
- an unlocated alias with exactly one existing semantic site link may retain the RNB IDs of located
  site members as site context. This never selects a building or coordinate for the alias.

Street and locality centroids are preserved as suggestions but never used downstream. Run and
report the pass with:

```bash
uv run fcw admin refine-candidate-gaps \
  --inventory reports/france_data_center_cluster_review_with_public_inventories.json \
  --base-manifest data/administrative/inbox/candidate-enrichment-TIMESTAMP.json \
  --output-root data/administrative

uv run fcw admin report-residual-enrichment \
  data/administrative/inbox/residual-enrichment-TIMESTAMP.json \
  --output reports/RESIDUAL_CANDIDATE_ENRICHMENT_REVIEW.md
```

The Géoplateforme source is the current official geocoder rather than the deprecated historical
`api-adresse.data.gouv.fr` endpoint. Each new response is immutable and content-hashed. A precise
BAN point, parcel, nearby building, or semantic-site context remains a review suggestion and never
updates the discovery candidate or canonical database.

Official references:

- <https://cartes.gouv.fr/aide/fr/guides-utilisateur/utiliser-les-services-de-la-geoplateforme/geocodage/>
- <https://adresse.data.gouv.fr/outils/api-doc/adresse>
- <https://rnb-fr.gitbook.io/documentation/api-et-outils/api-batiments/rechercher-un-batiment>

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

Administrative collectors accept only explicitly allowlisted HTTPS hosts, validate every redirect
before following it, bound response sizes, and cap retry delays. Evidence files are created once
and never overwritten. The configured output root must nevertheless be a trusted, pre-created
directory that is not writable by untrusted users: the local file checks reject symlinks and
collisions, but they are not a sandbox for a hostile shared filesystem.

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
API Carto, RNB/cadastre candidate enrichment, residual enrichment, ICPE, and SITADEL manifests are
also validated by the strict Pydantic models in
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
