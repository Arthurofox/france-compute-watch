# France Compute Watch Handoff

Handoff refreshed: 2026-08-06.

## Current objective

The repository has a working evidence-first local database, national discovery queue,
administrative evidence pipeline, strategic-project research corpus, and a quarantine-only
Sentinel-2 pilot. The P0 monitoring queue was refreshed through 2026-08-06. The next research
session should follow the documented evidence triggers rather than repeat the national discovery
sweep.

No status should change merely because a review date or announced target date has passed. Every
factual update still requires a source-backed claim and explicit scope review.

## Repository state

- Repository: `https://github.com/Arthurofox/france-compute-watch`
- Visibility: private
- Default branch: `main`
- Published `main` at this handoff: `976181f`
- Local database snapshot: 104 projects, 177 sources, 1,832 claims, 135 aliases, 8 canonical
  project relationships
- Discovery queue: 1,212 candidates and 1,224 immutable candidate snapshots
- Satellite observations in the canonical database: 0; the pilot remains in quarantine
- Source registry: 32 registered sources, 30 enabled, version 3

These counts describe the local snapshot after the 2026-08-06 P0 refresh, not a claim that the
French market has been comprehensively refreshed through that date.

## Implemented capabilities

### Canonical evidence database

- SQLAlchemy persistence for projects, sources, immutable claims, aliases, observations, discovery
  candidates, and candidate snapshots.
- Pydantic validation for CSV imports and review manifests.
- Deterministic field-level resolution that preserves competing claims.
- Source-backed programme, campus, phase, and tenant relationships with explicit capacity-rollup
  policies, cycle protection, CLI inspection, and JSON/CSV export.
- Scope-aware portfolio power aggregation, dry-run imports, and duplicate review.

### Discovery and administrative evidence

- Public inventory, operator, OVH evidence-pack, and national gap discovery workflows.
- Persistent human-review queue with hash-bound review decisions.
- API Carto, RNB/cadastre, Géorisques ICPE, and SITADEL quarantine collectors.
- Unified administrative casefiles with separate location, existence, construction, completion,
  and operation axes.
- Network responses are bounded and restricted to explicit HTTPS hosts; evidence snapshots refuse
  overwrite collisions.

### Strategic research and project intelligence

- Ten strategic-project dossiers and an interim structured timeline artifact.
- A reviewed active-project cohort with power, hardware, cooling, and workload evidence boundaries.
- Trigger-based priority monitoring for Campus AI Fouju and the SoftBank/Sesterce programme.

### Satellite pilot

- Sentinel-2 L2A STAC discovery for provenance-bearing GeoJSON AOIs.
- Optional true-colour AOI previews with hashes and immutable quarantine manifests.
- No automated construction interpretation and no canonical status mutation.

## Current priorities

1. **Review and publish the housekeeping worktree.** Keep the P0 evidence refresh, relationship
   model, satellite pilot, network hardening, dependency updates, and documentation refresh as
   reviewable commits before new feature work.
2. **Extend relationship coverage cautiously.** Add links only where a source states the scope
   relation and review unresolved rollup policies before publishing aggregate figures.
3. **Define manual promotion from administrative casefiles.** Preserve quarantine and require
   explicit claim mapping; never promote a casefile automatically.

## Critical evidence boundaries

- Never convert grid or total electrical power into IT power.
- Never allocate programme capacity to sites mathematically.
- Keep programme, campus, phase, building, and tenant scopes separate.
- Preserve older and contradictory claims instead of overwriting them.
- A selected bidder, land promise, grid commitment, filing, or inquiry supports at most `planning`
  unless stronger evidence exists.
- `permitted` requires the relevant granted authorization.
- Archaeology, demolition, remediation, and enabling works do not prove data-center construction.
- `under_construction` requires project-specific civil, structural, or installation evidence.
- A passed target date does not prove completion or commissioning.

## Required reading for the next research refresh

1. `AGENTS.md`
2. `docs/RESEARCH_METHODOLOGY.md`
3. `docs/DATA_MODEL.md`
4. `reports/RESEARCH_COVERAGE.md`
5. `reports/PRIORITY_MONITORING.md`
6. `reports/SoftBank France Strategic Programme.md`
7. `reports/Campus AI Fouju Strategic Dossier.md`
8. Existing strategic-project dossiers and canonical database evidence for the selected target

## Verification commands

```bash
uv sync --locked
uv lock --check
uv run pytest --cov=france_compute_watch --cov-report=term-missing --cov-fail-under=80
uv run ruff format --check .
uv run ruff check .
uv run pip-audit
uv run fcw sources validate
uv run fcw init
```

Use a temporary `FCW_DB_PATH` for verification when the existing local database must remain
untouched.
