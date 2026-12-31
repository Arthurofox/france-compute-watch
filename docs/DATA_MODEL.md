# Data Model

## Relationships

```mermaid
erDiagram
    PROJECT ||--o{ PROJECT_ALIAS : has
    PROJECT ||--o{ CLAIM : receives
    SOURCE_DOCUMENT ||--o{ CLAIM : supports
    PROJECT ||--o{ OBSERVATION : receives
    SOURCE_DOCUMENT o|--o{ OBSERVATION : supports
    PROJECT ||--o{ PROJECT_RELATIONSHIP : parent
    PROJECT ||--o{ PROJECT_RELATIONSHIP : child
    SOURCE_DOCUMENT ||--o{ PROJECT_RELATIONSHIP : supports
    CLAIM o|--o{ CLAIM : supersedes
    PROJECT o|--o{ DISCOVERY_CANDIDATE : possible_match
    DISCOVERY_CANDIDATE ||--o{ CANDIDATE_SNAPSHOT : preserves
```

`Project` stores the current navigational summary of a campus, building, expansion, retrofit, or
phase. `ProjectAlias` stores alternate names and may link to the source document that used the
alias. `SourceDocument` stores provenance, source class,
publication and retrieval dates, primacy, authority, a normalized URL, and a stable identity hash.
URLs and hashes are unique when represented in the database.

`Claim` is the central immutable assertion. It belongs to one project and one source, identifies a
field, and stores a text, number, or date value. Confidence is constrained to 0 through 1. A new
claim may point to a superseded claim, but supersession does not delete history. Exact duplicate
claims are ignored by the importer; contradictory claims are retained.

`Observation` prepares the database for manual, official, photographic, planning, grid, or future
satellite updates. Progress is optional and constrained to 0 through 100. Confidence is constrained
to 0 through 1.

`ProjectRelationship` is a source-backed directed assertion between two canonical project scopes.
It stores the parent and child, one relationship type, one capacity rollup policy, the supporting
source, optional quoted evidence, confidence, validity dates, and analyst notes. The supported
relationship types are `programme_contains`, `campus_contains`, `phase_contains`, and
`hosts_tenant_deployment`.

Every relationship requires a `SourceDocument`; scope links cannot be created as unattributed
editorial metadata. A project cannot relate to itself, confidence must remain between 0 and 1, and
the validity end cannot precede the start. The tuple
`(parent, child, relationship_type, source_document)` is unique. An exact retry is idempotent, while
a retry that changes an assertion from the same source is rejected instead of overwriting it. A
later source may add a new dated assertion for the same edge, preserving relationship history. If
active assertions disagree, aggregation applies every active policy conservatively rather than
silently selecting one. Repository and CLI writes reject graph cycles; the database independently
enforces the row-level constraints. Relationship foreign keys do not cascade-delete projects or
sources.

Capacity aggregation is field-specific and uses one explicit policy per edge:

- `independent_capacity` counts both endpoints when each has a value for the aggregated field;
- `count_parent_exclude_child` retains a parent value and excludes descendants represented by it;
- `count_children_exclude_parent` excludes a parent when at least one child supplies that field;
- `exclude_from_portfolio_until_review` excludes both valued endpoints until an editor resolves
  the overlap.

A parent-exclusion policy does not discard a child's IT value merely because the parent has only a
different concept such as total electrical power. Unknown values are never converted to zero.
Exports retain the relationship provenance and policy so downstream users can reproduce the
portfolio treatment. Aggregation evaluates `valid_from` and `valid_until` against the report date;
future and expired assertions do not affect that report. The relationship CSV is rebuildable from
exact project names and the source content hash; a normalized source URL, when present, acts as an
additional identity check. Spreadsheet-like leading characters are neutralized on CSV export and
reversibly restored by the relationship importer.

Satellite collection does not create an `Observation` row. A schema-v1 quarantine manifest records
the source name and retrieval time, raw snapshot path and SHA-256, an explicit
`canonical_status_changed: false` marker, the provenance-bearing AOI and its hash, dataset and
license metadata, the bounded query, and normalized scene records. Scene records retain acquisition
time, catalog item URL, scene cloud cover, optional preview path and SHA-256, download status,
human-review status, and an empty physical interpretation. Reviewed reports must promote a
versionable evidence packet with the selected URLs and hashes because raw satellite quarantine is
ignored by Git. Neither artifact is a canonical claim or lifecycle decision.

`DiscoveryCandidate` is a source-specific inventory lead and is never canonical evidence by
itself. The pair `(source_name, source_external_id)` is unique. Current source fields are refreshed
on later runs, while every distinct raw payload is retained as an immutable `CandidateSnapshot`
identified by a SHA-256 hash. Collector envelopes may also carry `raw_content_hash`, which the
importer verifies against a bounded regular-file read before changing the database. Review states
are `new`, `probable_duplicate`, `needs_research`,
`validated`, and `rejected`. Validation changes only the queue state; it does not create a project.

Batch review manifests provide a reproducible way to set `review_status`,
`possible_match_project_id`, and `review_notes`. A schema-v1 manifest is SHA-256-bound to the exact
source report bytes and identifies candidates primarily by the stable
`(source_name, source_external_id)` pair. `candidate_id` is an optional audit binding because UUIDs
can change when a database is rebuilt. Canonical targets can likewise use the normalized stable key
`(canonical_name, operator_name, municipality)`; an optional project UUID must resolve to the same
project when both forms are present. `probable_duplicate` requires a target, `validated` may carry a
confirmed target, and `needs_research` and `rejected` cannot carry one. Applying a manifest updates
only those three review fields. The explicit `link_duplicate` and `link_existing` dispositions must
use `probable_duplicate`. The command never creates or deletes projects, sources, claims,
candidates, or snapshots and is not canonical promotion.

A stable project key must resolve to exactly one normalized canonical project. Missing and
ambiguous keys both reject the entire batch; list order is never used to choose between duplicates.

Automated match refreshes are hints for `new` candidates only. They must not overwrite the status
or canonical target recorded by a finalized batch or interactive manual decision. Interactive
rejection also clears any earlier automatic target and score.

Jev candidate triage is stored only as an immutable schema-v1 JSON audit outside the database. The
artifact declares `mode: shadow` and `canonical_mutations: false`, identifies candidates by UUID
and stable source pair, hashes the exact state and questions, and preserves the pinned model's full
typed response and token usage. It creates no database row and cannot update candidate review
fields. The model receives only the compact current candidate view with bounded text fields, not
raw source snapshots.
Neither a Jev answer nor its probability is evidence, claim confidence, or a resolution score.

Collector-managed EnRezo and DRIEAT candidates use separate evidence families:

- `public_consolidated_inventory` for Cerema EnRezo, whose upstream source and geolocation
  confidence remain embedded in the immutable candidate payload;
- `government_regional_inventory` for the DRIEAT Île-de-France layer, whose lifecycle, power band,
  and ICPE fields remain source-scoped review evidence.

Neither family satisfies the independent-inventory condition used for `operational_probable`, and
neither creates a canonical status claim. The only current independent public-inventory families
for that assessment remain PeeringDB and OpenStreetMap, paired with sufficiently recent official
operator evidence.

SQLite stores UUIDs as 36-character strings. Enumerations are validated string columns. Foreign
keys are enabled for every application connection.

## Deterministic resolution

Resolution is read-only and runs independently for each field. The exact score is:

```text
score = source_type_component
      + authority_score
      + primary_source_bonus
      + claim_confidence_component
      + recency_component
      + precision_component
```

- `source_type_component`: planning document 30; regulator or grid 28; government open data 26;
  operator press release 22; company document 20; trade press 14; local press 10; general press 6;
  satellite observation 5; social media 1; other 0.
- `authority_score`: the source's validated 0–100 score.
- `primary_source_bonus`: 15 when the source is primary, otherwise 0.
- `claim_confidence_component`: claim confidence multiplied by 20.
- `recency_component`: 10 for a current source, decreasing linearly to 0 after 1,826 days. The
  publication date is used first, then retrieval date, then claim creation date.
- `precision_component`: 5 for a structured numeric or date value, otherwise 0.

Status claims receive an additional temporal component because they describe project evolution:
0.05 points per day after the earliest competing status claim, capped at 50 points. `valid_from`
is used first, then source publication date, retrieval date, and claim creation date. This lets a
credible later cancellation or construction update supersede an earlier planning state without
deleting either claim. The import summary logs every change to the materialized `current_status`.

After a CSV import, the same field-by-field resolver also refreshes the project's materialized
navigational values for operator, owner, developer, country, region, department, municipality,
address, coordinates, and scope type. These values are a current summary only: the underlying
claims remain immutable, competing values remain available to resolution and reporting, and
`canonical_name` is never rewritten automatically. Every changed materialized field is returned
as an immutable before/after audit item in the import summary. An exact historical identity may
be used to find a project after one of these values changes, but only when a single project matches
the complete source-scoped identity; partial or cross-source identities never trigger a merge.

This ordering makes precise administrative and regulatory sources strongest by default while
still allowing source-specific authority, primacy, confidence, and date to affect the result.
Source type alone never determines the winner.

Competing distinct values are returned with the selected candidate. Numeric differences of at
least 5 percent are marked as material conflicts; any different text or date is a material
conflict. Smaller numeric differences remain visible as competitors without a conflict flag.
Resolution never modifies claims and never describes the selected value as certain.

Claims remain attached to one project scope rather than carrying a separate campus-versus-phase
dimension. Editors must therefore keep programme, campus, phase, building, and tenant records
separate and connect only source-supported scopes with `ProjectRelationship`. Portfolio reports
apply the recorded rollup policy to each power field after deterministic claim resolution. Missing
or ambiguous relations still require editorial review; the application never infers relationships
from matching names, addresses, operators, or capacities.

## Deduplication

An exact candidate key combines normalized operator, municipality, and project name. Accents,
punctuation, whitespace, case, and common company suffixes are normalized. Approximate review
candidates use 55% name similarity, 25% operator similarity, and 20% municipality equality. A score
of 0.78 or above is reported. No approximate match causes an automatic merge.

CSV rows may use `claimed_municipality` when the source's location wording differs from the
canonical project municipality. Semicolon-separated `project_aliases` are stored independently and
linked to that row's source document.

Site-inventory candidates use a separate, explainable 100-point review score:

- 40 points when both records have coordinates less than 150 metres apart;
- 25 points when normalized operators are equal;
- 20 points when normalized names are at least 85 percent similar or share an operator-style site
  code such as `PA4`, `PAR13`, or `MRS2`;
- 15 points when normalized addresses or French postal codes match.

Scores of 75 or more are probable duplicates, 45 through 74 require human review, and lower scores
are weak match signals. The application records only the best canonical-project hint and computes
cross-source candidate pairs on demand. Even a 100-point score never causes an automatic merge,
because two buildings on one campus may legitimately share operator, address, and coordinates.
When both a candidate and a canonical project expose different French postal codes, the project
hint is rejected unless their coordinates independently place them within 150 metres or their
names share the same explicit facility code. Candidate pairs with conflicting postal codes remain
visible as review conflicts. They cannot augment a site proposal's evidence unless a shared
facility code retains them as an explicit identity-with-postal-conflict review link.
Explicit, normalized facility codes are also negative evidence: when both names contain different
codes such as `MRS1` and `MRS5`, the records cannot create a canonical-project hint or augment a
site proposal. Spatial clustering still takes precedence for already geocoded records, so nearby
buildings with different codes can remain members of the same proximity proposal.
Compact lists and ranges such as `MRS1/2/3/4`, `MRS1-4`, and `PA8X-PA12X` are expanded before this
comparison.

## National gap queue

`build-national-gap-queue` consumes one frozen review-only cluster inventory and one or more
hash-verified EnRezo or DRIEAT candidate envelopes. The baseline file hash, raw snapshot hashes,
retrieval timestamps, source IDs, and candidate counts are retained in the output. New reference
records are compared only with pre-existing baseline candidates; reference records never satisfy
one another's baseline coverage.

The output classifies the closest located baseline candidate into the existing 50-metre building,
150-metre site, and 500-metre campus bands. Records beyond the site band enter `review_queue`;
records beyond the configured gap radius, 500 metres by default, also enter `gap_queue`. Records
without coordinates enter `unlocated_records`. Every row requires human review, `automatic_merge`
is always false, and the number of rows must not be interpreted as a distinct-site count.

## Campus-aware proximity proposals

`cluster-candidates` produces a review artifact rather than canonical database entities. Every
geocoded non-rejected candidate appears in three nested complete-link proximity bands:

- `building`: every geocoded member is within 50 metres of every other member;
- `site`: every geocoded member is within 150 metres of every other member;
- `campus`: every geocoded member is within 500 metres of every other member.

Complete-link grouping prevents a chain of nearby points from bridging facilities that are farther
apart than the band's radius. Ungeocoded candidates stay as explicit unlocated leads. Names,
addresses, postal codes, site codes, and operator families create review links and priority
signals, but never add a candidate to a spatial cluster automatically. Interxion/Digital
Realty, Scaleway/OpCore, and Euclyde/nLighten are normalized as historical operator families for
scoring only; this mapping is not sufficient evidence for a merge.

The output nests `Campus -> Site -> Building`, retains every source URL and source record, lists
cross-cluster identity links, and ranks site proposals for review. The review priority score is:

- 35 points for simultaneous official-operator, PeeringDB, and OSM coverage, or 25 points for an
  official operator record plus either independent inventory;
- 20 points for a candidate pair scoring at least 75, or 10 points for a pair scoring 45–74;
- 20 points for a hint to an existing canonical project;
- 15 points for conflicting or scope-sensitive identity signals;
- 2 points per available source record, capped at 10 points.

Only geocoded records participate in the 50/150/500 metre hierarchy. Ungeocoded source records are
retained in `unlocated_leads` with any explicit semantic links to geocoded sites; they never create
standalone physical site or campus proposals. This prevents region names, service locations, and
addressless directory records from inflating the national physical-site count.

The score prioritizes analyst work; it is not an entity-match probability or operational-status
confidence. Operator portfolio presence accompanied by PeeringDB or OSM is labelled
`operational_probable`, never `operational_confirmed`, because the candidate inventories do not
yet contain the independent administrative or direct operational evidence required for the
stronger status. The official record must use a current-status value and have been observed within
180 days of the inventory's explicit generation time. Historical, stale, future-dated, and manual
operator evidence is excluded from this promotion even when an OSM or PeeringDB record is present.
All other cluster status assessments remain `unknown`.

## Administrative enrichment quarantine

Administrative enrichment manifests are immutable, file-backed review artifacts under
`data/administrative/`; they are not database entities or canonical claims. Each API request stores
the source endpoint, exact query URL, input candidate coordinates, retrieval time, SHA-256 response
hash, raw snapshot path, feature identifiers, properties, and a geometry hash. The originating
cluster inventory is also content-hashed so an analyst can reconstruct which proximity proposals
were queried.

Cadastre and urban-planning features establish spatial context only. A parcel intersection, GPU
zone, prescription, information layer, or servitude does not by itself prove that a data center
exists or operates. The manifest schema therefore requires `status_claims_created` to equal zero.
Any later promotion to `location`, `existence`, `construction_status`, or `operational_status`
requires source-specific human review and a canonical `SourceDocument` plus immutable `Claim`.

The whole-inventory candidate enrichment manifest binds one frozen cluster inventory by path and
SHA-256 hash. Every candidate appears exactly once in `candidate_bindings`, including records that
cannot be queried. Seven-decimal coordinates and normalized street-address strings form
deduplicated query groups whose results fan out to all contributing candidate IDs. Coordinate
groups contain RNB closest-building and API Carto parcel requests; address groups contain an RNB
address request and its BAN geocoding metadata. Each successful response retains its exact URL,
retrieval time, raw path, response hash, result count, and a bounded summary. RNB building geometry
is represented by a hash in the manifest while the full geometry remains in the raw snapshot.

The manifest is resumable. Previously successful requests are skipped only after their raw files
still match their recorded hashes; failed or pending requests are retried. `candidate_updates_created`
and `status_claims_created` must equal zero, and `automatic_merge` must be false. A nearby RNB
building, building lifecycle label, BAN score, or intersecting parcel is a review lead rather than
proof of data-center identity, scope, construction state, or operation.

The residual enrichment manifest is a separate immutable child of the whole-inventory pass. It
hash-binds both the same candidate inventory and its completed parent manifest, then reproduces the
exact set of candidates with no successful RNB result. Every residual candidate has one outcome:
direct RNB suggestion, semantic-site evidence reuse, or manual review. Request records distinguish
Géoplateforme address searches, RNB BAN-key searches, RNB parcel searches, the single allowed
closest-building fallback, and API Carto parcel queries. Successful records require a raw path,
retrieval timestamp, SHA-256 response hash, and reproducible derived summaries.

A downstream geocode is accepted only for a point feature of type `housenumber`, above the explicit
score threshold, with a compatible postcode and BAN interoperability ID. The accepted latitude and
longitude remain `suggested_latitude` and `suggested_longitude`; the manifest requires
`candidate_updates_created = 0`, `status_claims_created = 0`, and `automatic_merge = false`.
Semantic-site evidence has a separate outcome and records the located member candidates from which
the context came. It does not assert that any of those buildings belongs to the unlocated alias.

The ICPE manifest stores the national snapshot hash, Lambert-93/WGS84 distance, a deterministic
match score, and the signals contributing to that score. Proximity alone can create a review lead;
an ICPE authorization, registration, inspection, or cessation state applies to the named regulated
installation and is never transferred automatically to the colocated data center.

The SITADEL manifest pins the Dido resource ID and millésime, hashes the datafile metadata and
commune-filtered CSV, and links back to a content-hashed API Carto manifest. Commune membership is
used only to reduce the downloaded dataset and adds no score. Review matches require an exact
cadastral parcel (60 points), applicant operator-family or name similarity (35 points), terrain
address containment (25 points), or postal-code agreement (5 points), with a default threshold of
45. Authorization, DOC, and DAACT dates remain separate source fields. They are not promoted to
`planned`, `under_construction`, `completed`, or `operational` without identity and scope review.

## Administrative casefiles

The casefile manifest consolidates one coherent API Carto, ICPE, and SITADEL run without changing
the canonical database. It content-hashes the cluster inventory and all three manifests, rechecks
every referenced raw snapshot hash, and rejects inconsistent counts, duplicate site IDs, changed
coverage, or mixed inventory versions. Carto feature summaries and retained ICPE/SITADEL records
are reproduced from the raw snapshots; association scores and signals are recalculated rather than
trusted from an intermediate manifest. `automatic_merge` is always `false` and
`status_claims_created` is always zero.

The evidence catalogue separates a source record's factual payload from its site-specific
association. Stable keys are the cadastral/GPU identity, ICPE `code_aiot`, and SITADEL
`commune_code + permit_type + permit_number`. Match scores, distance, and signals remain on the
association. Repeated API Carto responses are deduplicated without relying on transient feature
IDs, while the raw response path and hash retain the complete source representation.

Every casefile contains exactly five review axes: `location`, `existence`, `construction`,
`completion`, and `operation`. Their possible signals are `no_signal`, `lead`, `strong_lead`, and
`conflicted`; these are analyst-routing labels, not claim values. A SITADEL DOC can create a strong
construction lead and a DAACT can create a strong completion lead. Neither affects the operation
axis. ICPE proximity alone affects no identity or operation conclusion.

Shared administrative records are classified as:

- `same_campus_scope_overlap`: possible building or phase ambiguity;
- `cross_campus_proximity_overlap`: a nearby ICPE record without identity signals on multiple
  campuses;
- `cross_campus_identity_conflict`: identity-bearing evidence associated with multiple campuses.
- `unknown_campus_scope_overlap`: at least one association lacks a campus identity, so same-campus
  scope cannot be inferred.

None triggers an automatic merge. The review priority score is an urgency ranking, not a truth
probability. It combines 0–40 points from the discovery priority, then boolean bonuses for cadastral
context (5), a SITADEL match (15), DOC (10), DAACT (10), an ICPE identity signal (10), a shared
administrative record (10), and an explicit upstream contradiction (10), capped at 100.

## Recurring quarantine monitor manifest

`fcw monitor run` writes immutable, file-backed schema-v1 JSON manifests under
`data/discovery/state/` and raw fetched payloads under `data/discovery/raw/` without touching the
canonical database (`canonical_mutations: false`).

Each manifest records:

- explicit UTC generation timestamp, registry version, and selection filters (`cadence`,
  `priority_min`, `methods`, `source_ids`);
- `registry_health` reporting enabled/disabled counts and any overdue or upcoming `review_after`
  dates;
- per-source results containing `raw_snapshot_path`, `raw_sha256`, and either RSS item fingerprints
  (`seen_fingerprints`, `new_items`) or normalized webpage text hashes (`normalized_sha256`) and
  regulatory/search-term link diffs (`seen_link_urls`, `new_matching_links`);
- per-source `errors` recorded without aborting other sources, preserving prior baseline hashes or
  seen fingerprints so transient fetch failures never hide later changes.

XML RSS/Atom payloads containing `DOCTYPE` or `ENTITY` declarations are refused before parsing.
Existing manifest and digest files are never overwritten.

## Portfolio summary export

`fcw export-summary` writes a deterministic schema-v1 JSON snapshot (`reports/portfolio_summary.json`
by default) computed exclusively from resolved canonical claims and active project relationships:

- `totals`: project, claim, distinct source, primary source, unknown-IT-power, conflict,
  low-confidence, and stale (>90 day) counts;
- `scope_aware_capacity`: separate `announced_it_mw`, `announced_total_mw`, and `estimated_it_mw`
  aggregates with explicit exclusion counts; grid/total electrical power is never converted to IT
  power;
- `regulatory_friction`: operational, active-construction, pre-construction pipeline, and inactive
  (`paused`/`cancelled`) counts plus pre-construction and attrition shares of non-existing entries;
- `pipeline_by_stage`, `pipeline_by_status`, `regional_distribution`, and `operator_counts`.

Schema or scoring changes must be documented here and accompanied by offline tests.
