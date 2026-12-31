# France Compute Watch

France Compute Watch is an evidence-first local database for major data center and compute
infrastructure projects in France. It preserves source documents and every extracted claim,
including claims that contradict one another. A deterministic scoring system proposes reference
values without deleting competing evidence.

This MVP can initialize a local SQLite database, validate and import CSV evidence, identify
possible duplicates for review, inspect project provenance, export resolved records, and generate
a Markdown portfolio report. It also includes public PeeringDB and OpenStreetMap inventory
collectors, a persistent human-review candidate queue, a validated discovery source registry, and a
quarantined Hermes research contract. A pilot collector can also discover free Sentinel-2 scenes
and retain optional AOI previews without changing canonical claims. It does not include automatic
canonical imports, frontend, API, authentication, automated satellite interpretation, or cloud
deployment.

Real-world data always requires human verification. An imported row is evidence submitted for
review, not proof that a project or value is correct.

## Quickstart

Install [uv](https://docs.astral.sh/uv/) and run:

```bash
uv sync
uv run fcw init
uv run fcw sources validate
uv run fcw sources list --enabled-only
uv run fcw monitor registry-health
uv run fcw monitor run --priority-min 4 --dry-run
uv run fcw discover all
uv run fcw satellite collect --help
uv run fcw import-projects data/inbox/projects.csv --dry-run
uv run fcw import-projects data/inbox/projects.csv
uv run fcw import-relationships reports/france_compute_watch_relationships.csv --dry-run --strict
uv run fcw list-projects
uv run fcw export-relationships --format json
uv run fcw report
uv run pytest
uv run ruff check .
```

The default database is `data/processed/france_compute_watch.db`. Override it for any command:

```bash
FCW_DB_PATH=/absolute/path/watch.db uv run fcw init
```

## Discovery source registry

The executable source registry is stored in `data/config/source_registry.yaml`. Validate and
inspect the exact sources that a scheduled discovery worker may receive:

```bash
uv run fcw sources validate
uv run fcw sources list --enabled-only
uv run fcw sources list --enabled-only --format json
uv run fcw sources list --source-type planning_document
```

Hermes deployment, quarantine directories, run manifests, scheduling guidance, and the security
boundary are documented in [`docs/DISCOVERY_ENGINE.md`](docs/DISCOVERY_ENGINE.md). The reusable
prompt is [`research/prompts/HERMES_DISCOVERY_PROMPT.md`](research/prompts/HERMES_DISCOVERY_PROMPT.md),
and all candidate output must validate against
[`research/schemas/discovery_candidate.schema.json`](research/schemas/discovery_candidate.schema.json).

### Mass site discovery

Collect broad public inventories into quarantine, then import and score them for review:

```bash
uv run fcw discover peeringdb
uv run fcw discover osm
uv run fcw discover operators
uv run fcw discover ovh --evidence-pack data/config/ovhcloud_evidence_pack.json
uv run fcw import-candidates data/discovery/inbox/peeringdb-TIMESTAMP.json
uv run fcw import-candidates data/discovery/inbox/openstreetmap-TIMESTAMP.json
uv run fcw import-candidates data/discovery/inbox/official-operator-portfolios-TIMESTAMP.json
uv run fcw duplicates --threshold 45
uv run fcw triage-candidates --prepare-only \
  --output data/discovery/state/jev-triage-preview.json
uv run fcw cluster-candidates --output reports/france_data_center_cluster_review.json
uv run fcw admin enrich-candidates \
  --inventory reports/france_data_center_cluster_review_with_public_inventories.json
uv run fcw admin refine-candidate-gaps \
  --inventory reports/france_data_center_cluster_review_with_public_inventories.json \
  --base-manifest data/administrative/inbox/candidate-enrichment-TIMESTAMP.json
uv run fcw admin collect-carto --limit 50
uv run fcw admin collect-icpe --limit 50
uv run fcw admin collect-sitadel \
  --carto-manifest data/administrative/inbox/api-carto-TIMESTAMP.json \
  --limit 50
uv run fcw admin build-casefiles \
  --carto-manifest data/administrative/inbox/api-carto-TIMESTAMP.json \
  --icpe-manifest data/administrative/inbox/georisques-icpe-TIMESTAMP.json \
  --sitadel-manifest data/administrative/inbox/sitadel-TIMESTAMP.json
uv run fcw apply-candidate-reviews reports/candidate-review-decisions.json --dry-run
uv run fcw apply-candidate-reviews reports/candidate-review-decisions.json
uv run fcw review-candidates --limit 100
uv run fcw export-candidates --output reports/france_data_center_candidates.csv
```

Raw responses and normalized inbox files remain under `data/discovery/` and are ignored by Git.
PeeringDB and OSM results are source records, not automatically verified operational sites. The
review workflow never merges records or writes canonical claims automatically.

Optional Jev triage is shadow-only. `--prepare-only` writes the exact request bundle without a key
or network call. A live run reads `TYPESAFE_API_KEY` from the process environment and writes a new,
non-overwritable audit file; it never changes candidate review state or canonical evidence. See
[`docs/DISCOVERY_ENGINE.md`](docs/DISCOVERY_ENGINE.md#jev-shadow-triage).

### Satellite monitoring pilot

Discover free Copernicus Sentinel-2 L2A observations and optionally retain true-colour AOI crops:

```bash
uv run fcw satellite collect \
  --aoi research/satellite/fouju/aoi.geojson \
  --start 2026-04-01 \
  --end 2026-07-30 \
  --max-cloud 20 \
  --download-previews
```

Raw catalog responses, previews, hashes, and observation manifests remain under
`data/satellite/` quarantine. The AOI must carry its own geometry provenance and uncertainty. The
collector never interprets construction state or changes a project record. See
[`docs/SATELLITE_METHOD.md`](docs/SATELLITE_METHOD.md) and the
[`Fouju pilot assessment`](reports/strategic_projects/campus-ai-fouju-satellite-pilot.md).

`apply-candidate-reviews` validates an all-or-nothing, SHA-256-bound schema-v1 decision manifest and
records only candidate review status, canonical match target, and notes. Stable source identities
and canonical project keys keep manifests reusable after a database rebuild; optional UUIDs act as
additional audit checks. The command never creates canonical projects, sources, or claims, and
`--dry-run` saves nothing.

The cluster review command groups geocoded records into nested 50 m building, 150 m site, and
500 m campus proximity proposals. Ungeocoded records remain explicit leads and cannot inflate the
physical-site count. The command exports semantic links, provenance, conflicts, preliminary status
assessments, and a configurable number of priority proposals. These labels remain review bands,
not verified physical entities. The OVHcloud command is offline: it archives a manually compiled
evidence pack and never scrapes the operator website. Manual OVHcloud rows remain a separate
`manual_operator_evidence` family until their referenced artifacts have been independently
archived and verified; they cannot promote a site's operating status.

Administrative enrichment uses the public RNB, IGN API Carto, Géorisques ICPE, and SITADEL Dido
data. `admin enrich-candidates` creates resumable RNB building and cadastral-parcel query groups for
the full inventory. `admin refine-candidate-gaps` adds a hash-bound second pass for every unresolved
candidate using the official Géoplateforme geocoder, RNB parcel/BAN-key lookups, and semantic-site
context without changing candidate coordinates or canonical records.
Collectors archive raw responses under `data/administrative/raw/` and write validated review
manifests under `data/administrative/inbox/`. API Carto supplies parcel and planning context; ICPE
retains nearby regulated-installation leads; SITADEL downloads only the cadastral communes present
in the Carto snapshot and scores permit links by parcel, applicant, and address. None of these
collectors creates a canonical status claim. Administrative network reads are size-bounded and
restricted to explicit HTTPS hosts, and evidence artifacts refuse overwrite collisions. See
[`docs/ADMINISTRATIVE_ENRICHMENT.md`](docs/ADMINISTRATIVE_ENRICHMENT.md).

`admin build-casefiles` accepts explicit snapshots only. It rechecks the cluster inventory,
manifest, and referenced raw-snapshot hashes; reproduces Carto, ICPE, and SITADEL evidence from raw
data; rejects inconsistent counts or site coverage; and creates five independent review axes for
each proposal: location, existence, construction, completion, and operation. Report generation
rebuilds the derivation before rendering. Shared permits and AIOTs become review links and never
merge sites.

## Importing evidence

`data/inbox/projects.csv` contains the supported headers and intentionally contains no project
rows. Add one row per source-backed project assertion. At minimum, provide `canonical_name`,
`source_publisher`, and `source_title`. Factual dates and numeric values also require either
`source_url` or `quoted_evidence`.

Optional `claimed_municipality`, `project_aliases`, and `alias_type` columns preserve source-level
location conflicts and semicolon-separated alternate names without changing project identity.

Power fields are intentionally distinct:

- `announced_it_mw` is an explicit IT-load announcement.
- `announced_total_mw` is an explicit total electrical capacity.
- `estimated_it_mw` is an analytical IT-load estimate.

The importer never converts total power to IT power. It continues after invalid rows unless
`--strict` is passed. `--dry-run` performs validation and database operations inside a rolled-back
transaction. Re-importing the same evidence ignores exact duplicate claims.

```bash
uv run fcw import-projects path/to/evidence.csv --dry-run
uv run fcw import-projects path/to/evidence.csv --strict
```

Approximate matches are only reported as potential duplicates; they are never merged
automatically.

### Microsoft France seed dataset

The first real-data test corpus is stored in
`reports/Microsoft France Seed Projects.csv`. It contains five physical project records represented
by ten evidence rows. Import it reproducibly with:

```bash
uv run fcw init
uv run fcw import-projects "reports/Microsoft France Seed Projects.csv" --dry-run --strict
uv run fcw import-projects "reports/Microsoft France Seed Projects.csv" --strict
```

The accompanying `reports/Microsoft France Seed Checklist.md` documents unresolved manual research
tasks. Import success does not mean that external facts, parcels, coordinates, or documents have
been independently verified.

Additional hyperscaler sweep datasets can be imported with:

```bash
uv run fcw import-projects "reports/Microsoft France Expansion Sweep.csv" --strict
uv run fcw import-projects "reports/AWS France Seed Projects.csv" --strict
uv run fcw import-projects "reports/SoftBank and Campus AI Deep Sweep Projects.csv" --strict
uv run fcw import-projects "reports/France Operator Infrastructure Sweep Projects.csv" --strict
uv run fcw import-projects "reports/France Additional Operator Projects 2026-07.csv" --strict
uv run fcw import-projects "reports/France AI Compute Deep Sweep Projects 2026-07.csv" --strict
```

Their matching Markdown checklists document excluded leads, programme-level caveats, known AWS
locations that lack construction evidence, and required follow-up research.

The two highest-priority strategic dossiers are maintained in
[`reports/SoftBank France Strategic Programme.md`](reports/SoftBank%20France%20Strategic%20Programme.md)
and [`reports/Campus AI Fouju Strategic Dossier.md`](reports/Campus%20AI%20Fouju%20Strategic%20Dossier.md).
Their status-changing triggers and review cadence are consolidated in
[`reports/PRIORITY_MONITORING.md`](reports/PRIORITY_MONITORING.md).

The repeatable source-search, project-decomposition, power-normalization, and coverage-scoring
workflow is documented in [`docs/RESEARCH_METHODOLOGY.md`](docs/RESEARCH_METHODOLOGY.md). The dated
operator-by-operator completeness assessment is maintained in
[`reports/RESEARCH_COVERAGE.md`](reports/RESEARCH_COVERAGE.md).

The dated power, hardware, cooling, and workload review of the 58 active-pipeline records is in
[`reports/PROJECT_INTELLIGENCE_58_2026-07-28.md`](reports/PROJECT_INTELLIGENCE_58_2026-07-28.md).
Its research interchange contract and evidence rules are documented in
[`docs/PROJECT_INTELLIGENCE_METHODOLOGY.md`](docs/PROJECT_INTELLIGENCE_METHODOLOGY.md); the batch
artifacts are review inputs and must not be imported into the canonical database without manual
claim mapping.

## Querying and inspecting

```bash
uv run fcw list-projects --status under_construction --limit 50
uv run fcw list-projects --operator "Microsoft"
uv run fcw list-projects --municipality "Petit-Landau"
uv run fcw show PROJECT_ID_OR_UNIQUE_PREFIX
```

`show` displays selected values, scores, competing claims, sources, and observations. A selected
value is a deterministic proposal, not a replacement for the stored claims. It also displays
incoming and outgoing canonical project relationships.

Create only source-backed relationships. Both project arguments and the source accept a full UUID
or unique prefix:

```bash
uv run fcw add-relationship PARENT_ID CHILD_ID \
  --type campus_contains \
  --capacity-rollup-policy count_parent_exclude_child \
  --source-id SOURCE_ID \
  --quoted-evidence "The source excerpt supporting this link." \
  --confidence 0.9
```

Supported relationship types are `programme_contains`, `campus_contains`, `phase_contains`, and
`hosts_tenant_deployment`. Capacity policies are `independent_capacity`,
`count_parent_exclude_child`, `count_children_exclude_parent`, and
`exclude_from_portfolio_until_review`. Writes reject self-relations, cycles, invalid validity
ranges, and conflicting attempts to replace an existing immutable relationship.

Relationship exports are also rebuild manifests: the importer resolves exact canonical project
names and stable source content hashes, with normalized source URLs as an additional audit binding
when present, rather than depending on database UUIDs. Run the versioned export through a strict
dry-run before applying it:

```bash
uv run fcw import-relationships reports/france_compute_watch_relationships.csv --dry-run --strict
uv run fcw import-relationships reports/france_compute_watch_relationships.csv --strict
```

A later source may add a dated assertion for an existing edge. Earlier assertions remain stored;
reporting uses only assertions active on the report date.

## Exporting and reporting

```bash
uv run fcw export --format json --output reports/projects.json
uv run fcw export --format csv --output reports/projects.csv
uv run fcw export-summary --output reports/portfolio_summary.json
uv run fcw build-dashboard --output dashboard/index.html
uv run fcw export-relationships --format json --output reports/relationships.json
uv run fcw export-relationships --format csv --output reports/relationships.csv
uv run fcw report --output reports/france_compute_watch.md
```

Project exports contain resolved power fields and conflict flags. Relationship exports contain
both endpoints, the explicit rollup policy, and source provenance. Reports apply those policies per
power field and never treat unknown power as zero. The application deliberately does not infer
that two separately entered projects share one capacity.

## Development

```bash
uv run pytest
uv run ruff format --check .
uv run ruff check .
```

Tests use temporary SQLite databases and fictional evidence. They require no network access.

To delete a development database safely, confirm the resolved `FCW_DB_PATH`, stop any active
commands, and remove only the SQLite file plus its optional `-wal` and `-shm` files. Then run
`uv run fcw init` to recreate an empty schema. Never delete a database containing unexported
research.

See [`docs/SCOPE.md`](docs/SCOPE.md) for editorial rules and
[`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) for persistence and resolution details.
