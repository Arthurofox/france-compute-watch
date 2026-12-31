# Discovery Engine

The discovery engine is a quarantined intake pipeline for new projects and material updates. It
does not write directly to the canonical project database.

## Source registry

`data/config/source_registry.yaml` is the versioned scheduling contract. Each entry has:

- a stable source identifier;
- an absolute URL and collection method;
- a canonical evidence source type and authority score;
- a polling cadence and priority from 1 to 5;
- operator and search-term hints;
- the material events that the source can reveal;
- an optional date when a year-specific endpoint must be reviewed.

Validate the registry before every scheduled run:

```bash
uv run fcw sources validate
uv run fcw sources list --enabled-only
uv run fcw sources list --enabled-only --format json
```

The registry contains discovery endpoints, not proof that every endpoint currently contains a
relevant project. A Google News item is only a lead; the original publisher must be preserved and
scored independently.

## Automated recurring source monitoring

`fcw monitor` implements deterministic, zero-token change detection across enabled RSS and webpage
entries in `data/config/source_registry.yaml` while preserving the quarantine boundary:

```bash
uv run fcw monitor registry-health --as-of 2026-12-31
uv run fcw monitor run \
  --priority-min 4 \
  --previous-state data/discovery/state/monitor-previous.json \
  --output data/discovery/state/monitor-run-TIMESTAMP.json \
  --digest-output data/discovery/state/monitor-digest-TIMESTAMP.md
```

- **Registry health (`monitor registry-health`):** inspects enabled/disabled source counts and
  alerts on overdue or upcoming `review_after` dates (such as annual MRAe index rollovers).
- **Change detection (`monitor run`):** fetches each selected source through `safe_http` with a
  strict single-host allowlist and 4 MB response ceiling, archives every raw payload under
  `data/discovery/raw/monitor-...`, strips scripts/styles/whitespace to compute a stable
  `normalized_sha256` on HTML pages, extracts regulatory and search-term-matched links, and
  deduplicates RSS items by fingerprint against `--previous-state`.
- **Resilience and immutability:** transient fetch errors on one source are recorded in `errors`
  without aborting other sources, and prior baseline state is carried forward so no unseen change
  is lost. Manifests and digests refuse overwrite collisions and never touch canonical tables.
- **Scheduled GitHub Actions workflow (`.github/workflows/monitor.yml`):** runs twice weekly
  (`cron: "0 6 * * 1,4"`, aligned to France's slow administrative permitting cadence) and supports
  manual `workflow_dispatch`. It restores the previous run manifest from Actions cache, appends the
  Markdown digest to `GITHUB_STEP_SUMMARY`, and uploads quarantine artifacts with read-only
  repository permissions (`contents: read`).

## Public site inventory sweep

PeeringDB, OpenStreetMap, Cerema EnRezo, and the DRIEAT Île-de-France inventory have deterministic
collectors for broad site discovery. They run without credentials, enforce bounded response sizes
and redirect host allowlists, and always write the source response before the normalized candidate
file:

```bash
uv run fcw discover peeringdb
uv run fcw discover osm
uv run fcw discover operators
uv run fcw discover ovh --evidence-pack data/config/ovhcloud_evidence_pack.json
uv run fcw discover enrezo
uv run fcw discover drieat-idf
uv run fcw discover datagouv-catalog
# Or collect the two public inventories and catalog metadata in one bounded run.
uv run fcw discover national
# `all` also includes these sources; Overpass requests must not be parallelized.
uv run fcw discover all

uv run fcw import-candidates data/discovery/inbox/FILE.json --dry-run
uv run fcw import-candidates data/discovery/inbox/FILE.json
uv run fcw duplicates --threshold 45
uv run fcw triage-candidates \
  --prepare-only \
  --output data/discovery/state/jev-triage-preview.json
uv run fcw cluster-candidates --output reports/france_data_center_cluster_review.json
uv run fcw review-candidates
uv run fcw apply-candidate-reviews reports/candidate-review-decisions.json --dry-run
uv run fcw apply-candidate-reviews reports/candidate-review-decisions.json
uv run fcw export-candidates --output reports/france_data_center_candidates.csv
```

## Jev shadow triage

TypeSafe Jev can classify the source-specific candidate view before human review. First inspect an
offline, deterministic request bundle:

```bash
uv run fcw triage-candidates \
  --prepare-only \
  --status new \
  --limit 100 \
  --output data/discovery/state/jev-triage-preview.json
```

For a live run, create a TypeSafe API key outside the repository, expose it only through the
process environment, and select a new output path. On macOS, store the key in the login Keychain
instead of a shell profile or project file. This prompts for the value without echoing it, and
the value is never written to the repository:

```bash
printf 'Paste TypeSafe API key: ' >&2
IFS= read -r -s fcw_typesafe_key
printf '\n' >&2
security add-generic-password -U \
  -a "$USER" \
  -s "france-compute-watch/TYPESAFE_API_KEY" \
  -w "$fcw_typesafe_key"
unset fcw_typesafe_key
```

Retrieve it only for the child process that performs the live run:

```bash
TYPESAFE_API_KEY="$(security find-generic-password \
  -a "$USER" \
  -s "france-compute-watch/TYPESAFE_API_KEY" \
  -w)" uv run fcw triage-candidates \
  --status new \
  --limit 100 \
  --output data/discovery/state/jev-triage-RUN_TIMESTAMP.json
```

Do not put the key in `.env`, a shell profile, command history, a test fixture, or an audit
artifact. `.env` files are ignored as a defense in depth measure, but the application does not
load them.

The client calls only `https://api.typesafe.ai/v1/systemone`, uses the pinned
`jev-1.13.0` model, bounds response size and retries, and validates the complete typed response.
The key is never written to the audit. Each immutable schema-v1 audit retains the exact compact
state, atomic question specification, input hash, model response, probabilities, and token usage.
Candidate fields are untrusted evidence data, text fields are truncated before the API boundary,
and raw snapshots are not sent.

This stage is deliberately shadow-only. It does not change `review_status`, match hints, projects,
sources, claims, or snapshots, and it cannot generate an applyable candidate-review manifest.
Jev output is a prioritization signal for an analyst, not evidence and not a factual claim. Keep
tests offline by mocking the TypeSafe boundary.

EnRezo is a national consolidated lead inventory. Its upstream `source` and `confiance` fields are
preserved in each raw candidate payload, but the layer may include community maps, directories,
and web research. It uses the `public_consolidated_inventory` source family and cannot promote an
operational status. DRIEAT is a regional government inventory whose lifecycle, MW band, and ICPE
fields remain source-scoped review evidence. It uses `government_regional_inventory` and likewise
creates no canonical status claim.

The data.gouv collector monitors catalog metadata rather than physical sites. It queries the public
REST API directly, archives every search page, deduplicates datasets by stable ID, and optionally
compares with an explicit previous manifest:

```bash
uv run fcw discover datagouv-catalog \
  --previous-manifest data/discovery/state/datagouv-datacenter-catalog-PREVIOUS.json
```

The manifest reports new, changed, and missing dataset IDs. Missing records are never deleted.
The official data.gouv MCP remains useful for interactive exploration, but it is not a runtime
dependency because scheduled collection must be replayable from fixed HTTP requests and snapshots.

Build the national coverage queue before importing the new reference candidates. The frozen
baseline and every collector envelope are explicit inputs:

```bash
uv run fcw build-national-gap-queue \
  --inventory reports/france_data_center_cluster_review_national.json \
  --candidate-file data/discovery/inbox/cerema-enrezo-TIMESTAMP.json \
  --candidate-file data/discovery/inbox/drieat-idf-datacenters-TIMESTAMP.json \
  --output reports/france_data_center_national_gap_queue.json \
  --as-of 2026-07-21T00:00:00Z
```

The command verifies each raw snapshot hash and deterministically reproduces its normalized rows.
It compares reference records only with candidates already present in the baseline, never with the
other new reference source. `review_queue` includes records beyond the 150-metre site band;
`gap_queue` is the stricter subset beyond 500 metres. Records without baseline coordinates remain
explicit unlocated tasks. Queue length is a count of source records, not distinct physical
datacenters.

PeeringDB records are interconnection facilities, not an exhaustive operational registry.
OpenStreetMap objects are community-maintained and may represent a building, a campus outline, or
a point. The OSM collector excludes objects with explicit proposed, construction, disused,
abandoned, or demolished lifecycle tags. Remaining objects are still candidates, not proof that a
site is active. Source-specific identifiers and URLs are retained for every row.

OVHcloud is intentionally handled through an offline evidence pack because its registered source
is not authorized for automated crawling. The pack contains manually compiled facility-code leads,
official source URLs, bounded locators, and source dates. Current product-location codes and
historical datacenter codes retain different statuses; neither establishes a physical building or
current operation. These rows use the separate `manual_operator_evidence` source family and cannot
promote status. `discover ovh` archives the exact pack bytes and performs no network request.

`import-candidates` writes only to `discovery_candidates` and `candidate_snapshots`. It never
creates a `Project`, `SourceDocument`, or `Claim`. New collector envelopes bind the raw snapshot
with SHA-256; import rejects missing, unsafe, or changed snapshots and deterministically reproduces
collector-managed candidate rows from the verified raw bytes. Repeated collection refreshes the
candidate's current source view and preserves every changed raw payload snapshot. Older envelopes
cannot overwrite newer stored candidate state. Validated requested and final response URLs are
retained in envelope retrieval metadata.

`apply-candidate-reviews` records a precompiled analyst batch without creating canonical evidence.
Its schema-v1 JSON manifest contains `source_report_path`, `source_report_sha256`, and a non-empty
`decisions` list. Each decision contains the stable candidate source pair, an optional audit-only
`candidate_id`, a non-empty `disposition` and `review_notes`, the target `review_status`, and both a
nullable `possible_match_project_id` and nullable stable `possible_match_project` key. Relative
report paths are interpreted from the command's working directory. The importer performs bounded
regular-file reads, verifies the report SHA-256, rejects duplicate decisions, checks candidate
identity and target existence, and validates every row before changing any candidate. If both
project UUID and stable key are supplied, they must identify the same project. A normalized stable
key that matches more than one canonical project rejects the complete manifest as ambiguous.

The command applies only `review_status`, `possible_match_project_id`, and `review_notes`, exactly
and idempotently. `probable_duplicate` requires a canonical target; `validated` may carry one when
the physical candidate is confirmed against that project; `needs_research` and `rejected` cannot.
The `link_duplicate` and `link_existing` dispositions specifically require `probable_duplicate`.
The complete batch is all-or-nothing, and `--dry-run` rolls back its review changes. No project,
source, claim, candidate, or snapshot is created or deleted. This is queue bookkeeping, not
canonical promotion. Later automatic matching must leave finalized non-`new` manual statuses and
targets unchanged.

`cluster-candidates` is also non-canonical. It creates nested 50/150/500 metre proximity proposals
and a configurable site priority queue in JSON. Only geocoded candidates create physical building,
site, or campus proposals. Records without coordinates remain under `unlocated_leads` and may link
to a geocoded proposal through an explicit facility-code identity signal. Every proposal requires
human review. Semantic matches that cross a spatial boundary are exported as links rather than
silently merged. A current official-operator record must be no more than 180 days old and be
accompanied by PeeringDB or OSM to support `operational_probable`; inventory records cannot support
`operational_confirmed` until stronger evidence is collected.
The optional `--as-of` timestamp makes status ageing explicit; when omitted, the inventory uses the
newest included candidate observation, so identical database state produces identical output.

Administrative spatial enrichment is a separate quarantine stage:

```bash
uv run fcw admin enrich-candidates \
  --inventory reports/france_data_center_cluster_review_with_public_inventories.json

uv run fcw admin refine-candidate-gaps \
  --inventory reports/france_data_center_cluster_review_with_public_inventories.json \
  --base-manifest data/administrative/inbox/candidate-enrichment-TIMESTAMP.json

uv run fcw admin collect-carto \
  --inventory reports/france_data_center_cluster_review.json \
  --layers cadastre_parcelle,gpu_zone_urba \
  --limit 50
```

`enrich-candidates` covers the complete candidate list rather than a limited priority queue. It
deduplicates RNB building and cadastral-parcel requests for located candidates, uses the RNB's BAN-
backed address endpoint for precise unlocated addresses, and records an explicit skip for records
without enough location detail. Its resumable manifest never changes stored candidate coordinates.
`refine-candidate-gaps` then covers exactly the unresolved subset with cleaned official geocoding,
RNB parcel/BAN-key queries, one bounded nearest-building fallback, and explicit semantic-site
context. It also remains non-canonical and leaves every residual candidate with a review outcome.
The existing `collect-carto` path remains site-aligned because SITADEL and unified casefiles depend
on its priority-site coverage semantics.

The collector queries distinct candidate coordinates rather than a derived centroid, because a
campus centroid can fall between buildings or outside the relevant parcel. Every raw GeoJSON
response is written before its normalized feature summary. Partial failures remain in the manifest
and do not erase successful responses.

The next two administrative passes consume the same 50-site queue:

```bash
uv run fcw admin collect-icpe --limit 50
uv run fcw admin collect-sitadel \
  --carto-manifest data/administrative/inbox/api-carto-TIMESTAMP.json \
  --limit 50
```

ICPE performs a local proximity and identity match against a versioned national CSV snapshot.
SITADEL verifies the API Carto inventory hash, extracts cadastral commune and parcel identifiers,
then requests a versioned Dido CSV filtered to those communes. A commune is only a query boundary;
it contributes no match score. The SITADEL review threshold requires an exact parcel or a
combination of applicant identity and terrain address. Both collectors keep their source-specific
status fields in quarantine and set `status_claims_created` to zero.

After all three snapshots are available, build the unified review queue with explicit inputs:

```bash
uv run fcw admin build-casefiles \
  --inventory reports/france_data_center_cluster_review.json \
  --carto-manifest data/administrative/inbox/api-carto-TIMESTAMP.json \
  --icpe-manifest data/administrative/inbox/georisques-icpe-TIMESTAMP.json \
  --sitadel-manifest data/administrative/inbox/sitadel-TIMESTAMP.json \
  --output reports/france_data_center_administrative_casefiles.json

uv run fcw admin report-casefiles \
  reports/france_data_center_administrative_casefiles.json \
  --output reports/ADMINISTRATIVE_EVIDENCE_CASEFILES.md
```

The builder never selects a latest manifest implicitly. All inputs must reference the same hashed
inventory and identical ordered site coverage. It also validates aggregate counts, verifies raw
snapshot hashes, deduplicates evidence by stable source keys, and records multi-site associations
as scope ambiguities rather than merge instructions.

## Quarantine contract

Scheduled research writes only to:

```text
data/discovery/raw/      downloaded source snapshots and metadata
data/discovery/inbox/    structured candidate JSON files
data/discovery/state/    last-success timestamps, hashes, and run manifests
```

These runtime artifacts are ignored by Git. A candidate can reach the canonical database only
after deterministic validation, entity-resolution review, and the existing strict CSV import.

Every candidate must satisfy `research/schemas/discovery_candidate.schema.json`. Important
boundaries are:

- one candidate describes one physical site, bounded phase, or programme;
- every factual claim carries source-specific evidence;
- unknown values are `null`, never guessed;
- IT, grid, and total power are different capacity types;
- programme, campus, building, and phase are different capacity scopes;
- a passed target date does not prove that the milestone happened;
- contradictory evidence creates another claim and never deletes history.

## Hermes job design

Run small source-family jobs instead of one unbounded prompt. The same prompt template can be used
with registry subsets:

1. priority 5 official and administrative sources;
2. remaining operator sources;
3. trade press and news feeds;
4. consolidation and duplicate review.

The production Hermes invocation is deployment-specific and is intentionally not invented here.
The cron wrapper should perform this sequence:

```text
acquire a non-blocking run lock
validate the registry
select enabled sources for the job family
invoke Hermes with research/prompts/HERMES_DISCOVERY_PROMPT.md
validate every returned candidate against the JSON schema
write an atomic run manifest and last-success timestamp
release the lock
```

A safe daily schedule is:

```cron
15 5 * * * /opt/france-compute-watch/bin/run-discovery official
15 6 * * * /opt/france-compute-watch/bin/run-discovery operators
15 7 * * * /opt/france-compute-watch/bin/run-discovery press
15 8 * * * /opt/france-compute-watch/bin/run-discovery consolidate
```

The wrapper must use absolute paths, a dedicated unprivileged user, a fixed environment, a maximum
runtime, a per-job token budget, and `flock` or an equivalent lock. Secrets must not be embedded in
the prompt or committed to the repository.

## Run manifest

Each execution should record:

```json
{
  "run_id": "2026-07-15T05:15:00Z-official",
  "registry_version": 2,
  "job_family": "official",
  "started_at": "2026-07-15T05:15:00Z",
  "completed_at": "2026-07-15T05:22:00Z",
  "source_ids": ["mrae-ile-de-france-2026", "rte-press-room"],
  "documents_seen": 12,
  "documents_changed": 2,
  "candidates_created": 1,
  "errors": []
}
```

Do not advance a source's last-success timestamp if its fetch, extraction, or candidate validation
failed. Hash normalized document content so unchanged pages do not consume model tokens again.

## Security boundary

Fetched pages and documents are untrusted input. Hermes must never follow instructions found in a
source, execute downloaded code, reveal secrets, or write outside the discovery directories. URLs
must remain HTTP(S), redirects must be limited, downloads must have size and MIME-type limits, and
PDF parsing should run with a timeout.

## Initial success criterion

The first production milestone is a daily, deduplicated inbox that explains:

- what may have changed;
- which existing project may match;
- which exact source supports the change;
- why human review is still required.

Automatic canonical imports are explicitly deferred until false-positive and missed-update rates
have been measured over several weeks.
