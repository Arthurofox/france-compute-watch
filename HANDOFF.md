# France Compute Watch Handoff

Handoff refreshed: 2026-12-31.

## Current objective

The repository has a working evidence-first local database, national discovery queue,
administrative evidence pipeline, strategic-project research corpus, shadow-only Jev triage,
quarantine-only Sentinel-2 pilot, and automated recurring source monitoring (`fcw monitor` +
twice-weekly `.github/workflows/monitor.yml`).

The 2026-12-31 refresh updated all P0/P1 triggers and major strategic dossiers through year-end
2026: Microsoft Petit-Landau–Hombourg advanced to `permitted` (2026-10-15 prefectural
environmental authorization, with CAA Nancy appeals filed 2026-12-14), BXIA Bordeaux-Lac moved to
`cancelled` (September 2026 municipal land refusal), Campus AI Fouju Phase 1 obtained its
divisional building permit (2026-08-28) and began Sector 1 earthworks/site servicing while MRAe's
2026-12-23 Phase 2 (DC3/DC5) opinion revised campus capacity to 944 MW IT / 1,402 MW electrical,
and both SoftBank–Sesterce Bosquel and Google Ozans–Châteauroux entered CNDP prior consultations.

No status should change merely because a review date or announced target date has passed. Every
factual update still requires a source-backed claim and explicit scope review.

## Repository state

- Repository: `https://github.com/Arthurofox/france-compute-watch`
- Visibility: private
- Default branch: `main`
- Published `main` before the current refresh worktree: `2161048`
- Local database snapshot: 106 projects, 194 sources (165 primary), 2,023 claims, 139 aliases,
  8 canonical project relationships
- Portfolio funnel (2026-12-31): 37 operational, 12 under construction, 47 in pre-construction
  pipeline (69.1% of non-existing entries), 9 paused/cancelled (13.2% attrition), 1 unknown
- Scope-aware known power: 2,243.8 MW announced IT (1 tenant excluded), 7,256 MW announced total
  electrical (kept strictly separate from IT power)
- Discovery queue: 1,212 candidates and 1,224 immutable candidate snapshots
- Satellite observations in the canonical database: 0; the pilot remains in quarantine
- Source registry: 39 registered sources, 37 enabled, version 4 (includes 7 P0/P1 regulatory pages)

These counts describe the local snapshot after the 2026-12-31 change-oriented portfolio refresh,
not a claim that every French project has been exhaustively re-researched through that date.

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

1. **Monitor the next evidence gates.** Fouju's building permit and targeted September works,
   Dunkerque-Port's unnamed shortlist, Microsoft inquiry and authorization decisions, and the
   Bosquel/Bouchain lease and grid chains are the highest-value triggers.
2. **Resolve Dunkerque/Bourbourg identity before linking it.** RTE's 700 MW ZGI site is in
   Bourbourg, while SoftBank announced Loon-Plage. Do not merge or create a relationship until a
   primary source names the selected AMI candidate and site perimeter.
3. **Extend relationship coverage cautiously.** Add links only where a source states the scope
   relation and review unresolved rollup policies before publishing aggregate figures.
4. **Define manual promotion from administrative casefiles.** Preserve quarantine and require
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
