# Contributing to France Compute Watch

Contributions to both the codebase and the public-data research corpus are welcome. Because this
project tracks real infrastructure with conflicting public figures, every data and code change
follows strict provenance rules.

## Data and research pull requests

If you add or update projects, claims, sources, or relationships:

- **Cite every factual claim.** Provide `source_url` or `quoted_evidence` for dates, capacities,
  operators, locations, and statuses. Prefer primary regulatory filings (prefectural authorizations,
  MRAe opinions, CNDP dossiers, ICPE/SITADEL records) and official operator disclosures.
- **Keep competing claims.** Add a new claim row when a newer or conflicting source appears. Do not
  overwrite or erase older evidence.
- **Keep power units separate.** Record IT load in `announced_it_mw` or `estimated_it_mw` and total
  electrical capacity in `announced_total_mw`. Do not convert total electrical power into IT load.
- **Keep scopes separate.** Do not allocate a multi-site programme's power across individual sites
  without a source. Use explicit `add-relationship` / `import-relationships` rollup policies.
- **Respect status boundaries.** Land promises, grid reservations, and public inquiries support at
  most `planning`. `permitted` requires a granted authorization. Archaeology, demolition, and site
  servicing do not prove data-center construction. A passed target date does not prove completion.

Validate any CSV import with a dry run before opening a pull request:

```bash
uv run fcw import-projects path/to/evidence.csv --dry-run --strict
```

See [`docs/SCOPE.md`](docs/SCOPE.md) and [`docs/RESEARCH_METHODOLOGY.md`](docs/RESEARCH_METHODOLOGY.md)
for the full editorial standards.

## Code pull requests

- Target Python 3.11+ and manage dependencies with [uv](https://docs.astral.sh/uv/).
- Keep automated tests offline using temporary SQLite databases and explicitly fictional fixtures.
- Preserve quarantine boundaries: collectors (`discover`, `admin`, `satellite`, `monitor`,
  `triage-candidates`) must write only to their quarantine directories and must never mutate
  canonical projects or claims automatically.
- Update [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) when changing database schemas, validation
  rules, or claim resolution logic.
- Keep code, comments, CLI text, configuration, and documentation in English.

Run the CI checks locally before opening a pull request:

```bash
uv lock --check
uv sync --frozen --all-groups
uv run --frozen ruff format --check .
uv run --frozen ruff check .
uv run --frozen pytest --cov=france_compute_watch --cov-fail-under=80
```
