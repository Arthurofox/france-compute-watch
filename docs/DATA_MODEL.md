# Data Model

## Relationships

```mermaid
erDiagram
    PROJECT ||--o{ PROJECT_ALIAS : has
    PROJECT ||--o{ CLAIM : receives
    SOURCE_DOCUMENT ||--o{ CLAIM : supports
    PROJECT ||--o{ OBSERVATION : receives
    SOURCE_DOCUMENT o|--o{ OBSERVATION : supports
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

`DiscoveryCandidate` is a source-specific inventory lead and is never canonical evidence by
itself. The pair `(source_name, source_external_id)` is unique. Current source fields are refreshed
on later runs, while every distinct raw payload is retained as an immutable `CandidateSnapshot`
identified by a SHA-256 hash. Collector envelopes may also carry `raw_content_hash`, which the
importer verifies against a bounded regular-file read before changing the database. Review states
are `new`, `probable_duplicate`, `needs_research`,
`validated`, and `rejected`. Validation changes only the queue state; it does not create a project.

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

This ordering makes precise administrative and regulatory sources strongest by default while
still allowing source-specific authority, primacy, confidence, and date to affect the result.
Source type alone never determines the winner.

Competing distinct values are returned with the selected candidate. Numeric differences of at
least 5 percent are marked as material conflicts; any different text or date is a material
conflict. Smaller numeric differences remain visible as competitors without a conflict flag.
Resolution never modifies claims and never describes the selected value as certain.

The current schema does not attach an explicit campus-versus-phase dimension to each claim. Editors
must use separate project scopes and evidence notes. Parent-child project relationships and
scope-aware aggregation are planned schema additions; until then, reports count one selected value
per project and must be reviewed before publication.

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

Schema or scoring changes must be documented here and accompanied by offline tests.
