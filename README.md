# France Compute Watch

[![CI](https://github.com/Arthurofox/france-compute-watch/actions/workflows/ci.yml/badge.svg)](https://github.com/Arthurofox/france-compute-watch/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

France Compute Watch is an evidence-first local database and public-data research toolkit for major
data center and AI compute infrastructure projects in France.

Public announcements in this sector contradict one another, mix grid capacity with IT load, and
blur multi-site programmes with individual buildings. This repository stores source documents and
immutable claims side by side in SQLite, then uses deterministic scoring to propose resolved values
without erasing competing evidence.

## What is in this repository

- **Canonical SQLite evidence engine** (`src/france_compute_watch`): SQLAlchemy models, Pydantic
  import validation, immutable claims, deterministic field resolution, duplicate scoring, and
  scope-aware project relationships (`programme_contains`, `campus_contains`, `phase_contains`,
  `hosts_tenant_deployment`).
- **Public inventory & administrative collectors**: Quarantine collectors for PeeringDB,
  OpenStreetMap, official operator portfolios, IGN API Carto (cadastre/planning), RNB, Géorisques
  ICPE, and SITADEL building permits, plus a Copernicus Sentinel-2 L2A pilot collector.
- **Recurring source monitor**: Deterministic RSS and webpage change detection (`fcw monitor`) backed
  by a validated registry (`data/config/source_registry.yaml`) and twice-weekly GitHub Actions runs
  (`.github/workflows/monitor.yml`).
- **Self-contained static dashboard**: `fcw build-dashboard` compiles canonical exports into a single
  offline HTML claims audit view (`dashboard/index.html`).
- **Versioned French research corpus** (`reports/`): Seed sweeps, strategic dossiers, relationship
  manifests, and portfolio snapshots audited through `2026-12-31`.

Collectors write to quarantine directories and never create or modify canonical records on their
own. Human verification sits between raw discovery and canonical evidence.

## Portfolio snapshot (`2026-12-31`)

From [`reports/portfolio_summary.json`](reports/portfolio_summary.json):

| Metric | Value |
| --- | --- |
| Canonical projects tracked | **106** |
| Stored sources (primary sources) | **194** (165 primary) |
| Immutable claims preserved | **2,023** (36 projects with recorded conflicts) |
| Scope-aware announced IT capacity | **2,243.8 MW** (1 tenant excluded to avoid double-counting) |
| Scope-aware announced total electrical capacity | **7,256.0 MW** (tracked separately from IT load) |
| Operational / Under construction | **37** operational / **12** under construction |
| Pre-construction pipeline | **47** (8 announced, 24 planning, 13 permitted, 2 site preparation) |
| Paused or cancelled | **9** (4 paused, 5 cancelled) |

IT load and total electrical capacity stay separate and are never converted into one another.
Unknown capacities are kept null rather than treated as zero.

## Quickstart

Install [uv](https://docs.astral.sh/uv/) (Python 3.11+ required), then initialize a local database
and import a seed sweep:

```bash
uv sync
uv run fcw init

# Validate and import a versioned seed dataset
uv run fcw import-projects "reports/Microsoft France Seed Projects.csv" --dry-run --strict
uv run fcw import-projects "reports/Microsoft France Seed Projects.csv" --strict

# Inspect resolved projects and provenance
uv run fcw list-projects
uv run fcw show <PROJECT_ID_OR_PREFIX>

# Generate exports, Markdown report, and the standalone HTML dashboard
uv run fcw export-summary --output reports/portfolio_summary.json
uv run fcw report --output reports/france_compute_watch.md
uv run fcw build-dashboard --output dashboard/index.html
```

The default SQLite database lives at `data/processed/france_compute_watch.db`. Override it for any
command with `FCW_DB_PATH`:

```bash
FCW_DB_PATH=/tmp/fcw-scratch.db uv run fcw init
```

To inspect the latest committed snapshot without running the CLI, open
[`dashboard/index.html`](dashboard/index.html) directly in a browser or read
[`reports/portfolio_summary.json`](reports/portfolio_summary.json).

## Core evidence rules

1. **Preserve competing claims.** Re-importing exact duplicate claims is idempotent; conflicting
   values are stored alongside earlier claims and surfaced in `fcw show` and exports.
2. **Separate power fields.** `announced_it_mw` (IT load), `announced_total_mw` (total electrical
   capacity), and `estimated_it_mw` (analytical IT estimate) are distinct columns.
3. **Require source backing.** Every row needs `canonical_name`, `source_publisher`, and
   `source_title`. Factual dates and numeric values require `source_url` or `quoted_evidence`.
4. **Enforce scope boundaries.** Parent/child relationships carry explicit rollup policies
   (`independent_capacity`, `count_parent_exclude_child`, `count_children_exclude_parent`,
   `exclude_from_portfolio_until_review`) and reject cycles or self-references.
5. **Quarantine all automated collection.** Discovery, administrative enrichment, satellite scenes,
   and shadow triage write to git-ignored directories under `data/` and cannot mutate canonical
   tables.

## CLI workflows

### 1. Canonical evidence and relationships

```bash
# Import evidence CSVs (use --dry-run to validate inside a rolled-back transaction)
uv run fcw import-projects path/to/evidence.csv --dry-run --strict
uv run fcw import-projects path/to/evidence.csv --strict

# Query projects and provenance
uv run fcw list-projects --status under_construction --limit 50
uv run fcw list-projects --operator "Microsoft"
uv run fcw list-projects --municipality "Petit-Landau"
uv run fcw show <PROJECT_ID_OR_PREFIX>

# Manage source-backed scope relationships
uv run fcw add-relationship <PARENT_ID> <CHILD_ID> \
  --type campus_contains \
  --capacity-rollup-policy count_parent_exclude_child \
  --source-id <SOURCE_ID> \
  --quoted-evidence "Source excerpt supporting this link." \
  --confidence 0.9

uv run fcw import-relationships reports/france_compute_watch_relationships.csv --dry-run --strict
uv run fcw export-relationships --format json
```

Additional committed sweep CSVs under `reports/` include `Microsoft France Expansion Sweep.csv`,
`AWS France Seed Projects.csv`, `SoftBank and Campus AI Deep Sweep Projects.csv`,
`France Operator Infrastructure Sweep Projects.csv`, `France Additional Operator Projects 2026-07.csv`,
`France AI Compute Deep Sweep Projects 2026-07.csv`, and the dated refresh CSVs through
`France Portfolio Refresh 2026-12-31.csv`.

### 2. Source registry, monitoring, and site discovery

The discovery source registry lives in `data/config/source_registry.yaml` (39 sources, 37 enabled).

```bash
# Validate registry and check recurring monitor health
uv run fcw sources validate
uv run fcw sources list --enabled-only
uv run fcw monitor registry-health
uv run fcw monitor run --priority-min 4 --dry-run

# Collect public inventories into quarantine
uv run fcw discover peeringdb
uv run fcw discover osm
uv run fcw discover operators
uv run fcw discover ovh --evidence-pack data/config/ovhcloud_evidence_pack.json

# Import into candidate queue, score duplicates, cluster, and review
uv run fcw import-candidates data/discovery/inbox/peeringdb-TIMESTAMP.json
uv run fcw duplicates --threshold 45
uv run fcw cluster-candidates --output reports/france_data_center_cluster_review.json
uv run fcw review-candidates --limit 100
uv run fcw apply-candidate-reviews reports/candidate-review-decisions.json --dry-run
uv run fcw export-candidates --output reports/france_data_center_candidates.csv
```

Optional shadow triage via `fcw triage-candidates --prepare-only` writes the request bundle offline
without an API key; live runs read `TYPESAFE_API_KEY` from the environment and write immutable audit
files without changing candidate review state. See
[`docs/DISCOVERY_ENGINE.md`](docs/DISCOVERY_ENGINE.md).

### 3. French public administrative enrichment

Enrich geocoded site proposals against official French registries (RNB, IGN API Carto, Géorisques
ICPE, SITADEL Dido) with size-bounded HTTPS reads and SHA-256 manifest verification:

```bash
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
```

`admin build-casefiles` verifies raw snapshot hashes and separates evidence across five independent
review axes: location, existence, construction, completion, and operation. See
[`docs/ADMINISTRATIVE_ENRICHMENT.md`](docs/ADMINISTRATIVE_ENRICHMENT.md).

### 4. Satellite monitoring pilot (Sentinel-2 L2A)

Discover free Copernicus Sentinel-2 L2A scenes for provenance-bearing GeoJSON AOIs and optionally
archive true-colour previews in quarantine:

```bash
uv run fcw satellite collect \
  --aoi research/satellite/fouju/aoi.geojson \
  --start 2026-04-01 \
  --end 2026-07-30 \
  --max-cloud 20 \
  --download-previews
```

The collector never infers construction state or updates canonical records. See
[`docs/SATELLITE_METHOD.md`](docs/SATELLITE_METHOD.md) and the
[Fouju pilot assessment](reports/strategic_projects/campus-ai-fouju-satellite-pilot.md).

### 5. Exports and reporting

```bash
uv run fcw export --format json --output reports/projects.json
uv run fcw export --format csv --output reports/projects.csv
uv run fcw export-summary --output reports/portfolio_summary.json
uv run fcw export-relationships --format json --output reports/relationships.json
uv run fcw export-relationships --format csv --output reports/relationships.csv
uv run fcw report --output reports/france_compute_watch.md
uv run fcw build-dashboard --output dashboard/index.html
```

## Documentation map

| Document | Focus |
| --- | --- |
| [`docs/SCOPE.md`](docs/SCOPE.md) | Editorial boundaries, inclusion criteria, and claim rules |
| [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) | SQLite schema, immutable claims, and deterministic resolution |
| [`docs/RESEARCH_METHODOLOGY.md`](docs/RESEARCH_METHODOLOGY.md) | Source search, decomposition, power normalization, and coverage scoring |
| [`docs/DISCOVERY_ENGINE.md`](docs/DISCOVERY_ENGINE.md) | Source registry, quarantine boundaries, monitor, and shadow triage |
| [`docs/ADMINISTRATIVE_ENRICHMENT.md`](docs/ADMINISTRATIVE_ENRICHMENT.md) | RNB, API Carto, ICPE, SITADEL, and five-axis casefiles |
| [`docs/SATELLITE_METHOD.md`](docs/SATELLITE_METHOD.md) | Sentinel-2 STAC collection and AOI provenance rules |
| [`docs/PROJECT_INTELLIGENCE_METHODOLOGY.md`](docs/PROJECT_INTELLIGENCE_METHODOLOGY.md) | Power, hardware, cooling, and workload review contract |
| [`docs/SOURCES_FR.md`](docs/SOURCES_FR.md) | French public registries and regulatory portals |
| [`reports/PRIORITY_MONITORING.md`](reports/PRIORITY_MONITORING.md) | Trigger-based monitoring for top strategic programmes |
| [`reports/RESEARCH_COVERAGE.md`](reports/RESEARCH_COVERAGE.md) | Dated operator-by-operator completeness audit |

## Development

Tests run offline against temporary SQLite databases using fictional fixtures:

```bash
uv lock --check
uv sync --frozen --all-groups
uv run --frozen ruff format --check .
uv run --frozen ruff check .
uv run --frozen pytest --cov=france_compute_watch --cov-fail-under=80
```

To reset a scratch database cleanly, verify `FCW_DB_PATH`, remove only the SQLite file plus any
`-wal` / `-shm` sidecars, and run `uv run fcw init`. Never delete a database with unexported
research.

## Contributing and License

- Read [`CONTRIBUTING.md`](CONTRIBUTING.md) before submitting data or code pull requests.
- Report security issues privately via [`SECURITY.md`](SECURITY.md).
- Released under the [MIT License](LICENSE).
