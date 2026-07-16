# France Compute Watch Handoff

Handoff date: 2026-07-15.

## Objective for the next conversation

Deepen the ten highest-priority French data-center and AI-infrastructure projects and reconstruct
their evidence-backed timelines. Do not restart the national discovery sweep and do not build the
complete French facility inventory in this mission.

Use `research/prompts/STRATEGIC_PROJECT_TIMELINE_DEEP_DIVE_PROMPT.md` as the working prompt.

## Repository state

- Repository: `https://github.com/Arthurofox/france-compute-watch`
- Visibility: private
- Default branch: `main`
- Last published commit at handoff creation: `2d17c1a`
- Canonical database result: 68 projects, 92 sources, 1,146 claims, 82 aliases, 34 operators
- Primary review record: `reports/REFERENCE_BASE_REVIEW_MANIFEST.md`
- Consolidated export: `reports/france_compute_watch.json`
- Research method: `docs/RESEARCH_METHODOLOGY.md`
- Evidence and resolution rules: `docs/DATA_MODEL.md`

The user requires conversation in French or English. All repository code, comments, filenames,
configuration, CLI text, and documentation must remain in English.

## Discovery Engine state

The initial Discovery Engine foundation is complete:

- `data/config/source_registry.yaml`: 21 registered sources, 20 enabled
- `src/france_compute_watch/source_registry.py`: deterministic registry validation
- `research/prompts/HERMES_DISCOVERY_PROMPT.md`: evidence-first extraction contract
- `research/schemas/discovery_candidate.schema.json`: quarantined candidate schema
- `docs/DISCOVERY_ENGINE.md`: deployment and safety instructions

The user reports that the Hermes cron job is deployed and running twice per week, on Tuesday and
Friday. This external deployment has not been independently inspected from the repository. Do not
spend this mission rebuilding its candidate review queue unless the user changes priorities.

## Strategic project set

| Priority | Project ID | Canonical project | Current status | Stored capacity | Primary research gaps |
| ---: | --- | --- | --- | --- | --- |
| 1 | `7360c6cd-611e-4939-a049-f64f99ea184b` | SoftBank Loon-Plage AI Data Center | `planning` | Unknown | Exact parcel, project vehicle, site capacity, land rights, RTE agreement, permits, environmental procedure, delivery phases |
| 2 | `871fccb1-99e0-4f7c-a66a-4dd204955775` | Sesterce SoftBank Bosquel AI Campus | `planning` | 1,000 MW total | Parcel, construction-lease status, legal vehicle, permit and environmental files, detailed grid milestones, observable works |
| 3 | `12df01d5-a976-4e59-add1-a7ae38d5e2b5` | SoftBank Bouchain AI Data Center | `planning` | 400 MW total | Due-diligence outcome, preliminary/final lease, project vehicle, authorizations, grid scope, works start |
| 4 | `992e4ce3-ffa7-4b30-bae8-36babcbc0e90` | Campus AI Fouju Campus | `planning` | 1,400 MW total | Final inquiry conclusions, permit and prefectural orders, phase boundaries, confirmed civil works, building-level allocations |
| 5 | `1b3fd5f7-65f8-4a30-a8f0-6b14c0fd6d86` | Microsoft Petit-Landau–Hombourg Data Center Campus | `planning` | Unknown | Exact parcel and coordinates, PLU procedure outcome, permits, environmental authorization, grid capacity, construction schedule |
| 6 | `e1a1e92d-6c66-493d-9b89-53e0df111fed` | DATA4 Escaudain Campus | `planning` | 700 MW total | Parcel, administrative identifiers, RTE milestone, phase plan, permit status, construction evidence, capacity semantics |
| 7 | `dc03f3a2-5d2e-4f36-a5ec-2e7446be8dd3` | Google Ozans-Châteauroux Data Center Campus | `planning` | Unknown | Final investment and land decisions, consultation outcome, exact grid capacity, permits, construction, authoritative MW figure |
| 8 | `e034aee9-c800-40e0-a889-57fdef8e9c0d` | CloudHQ CDG Campus Lisses | `permitted` | 150 MW IT | Permit identifiers, authorization chain, two-building allocation, construction start, current on-site progress |
| 9 | `d067b490-4def-4f67-9356-7ea02b356131` | NTT Paris 1 Campus | `planning` | 84 MW IT | Municipality/site boundary across Le Coudray-Montceaux and Corbeil-Essonnes, permit status, phase plan, current construction evidence |
| 10 | `9ba70f97-7b2d-4add-8a81-b4b6bb060983` | Vantage Bordeaux Region Campus | `planning` | 400 MW total | Exact municipality and parcel, Altarea/Vantage ownership structure, grid meaning, permits, campus phases, construction evidence |

## Critical scope boundaries

### SoftBank

- The national commitment, the 3.1 GW first phase, and the three physical sites are separate
  scopes.
- Bosquel has a sourced 1 GW site figure.
- Bouchain has a sourced 400 MW site figure.
- Do not assign the mathematical remainder of 3.1 GW to Loon-Plage.
- The Schneider Electric Dunkirk industrial partnership is related infrastructure, not proof of
  the Loon-Plage parcel or data-center capacity.
- Read `reports/SoftBank France Strategic Programme.md` before researching.

### Campus AI Fouju

- The France programme, Fouju campus, Phase 1, DC1, DC2, DC4, and Mistral tenant deployment are
  distinct scopes.
- The campus target is 1,400 MW total electrical capacity.
- The 700 MW Phase 1 connection is contained within the campus total.
- Mistral's 96 MW initial and 200 MW eventual figures are tenant IT capacity and must not be added
  to campus electrical capacity as an independent site.
- Archaeological excavation supports `site_preparation`, not data-center civil construction.
- Read `reports/Campus AI Fouju Strategic Dossier.md` before researching.

### General capacity rules

- Never convert grid or total power into IT power.
- Never allocate aggregate programme capacity to sites mathematically.
- Label every capacity as programme, campus, building, phase, tenant, or unknown scope.
- Label every capacity as IT, grid, total, or unknown type.
- Keep first-phase and eventual capacities separate.
- Preserve older and contradictory claims instead of overwriting them.

### General status rules

- A selected bidder, land promise, grid commitment, permit filing, or public inquiry supports at
  most `planning` unless stronger evidence exists.
- `permitted` requires the relevant granted permit or authorization.
- Archaeology, demolition, remediation, or enabling works may support `site_preparation`.
- `under_construction` requires project-specific civil, structural, or installation work.
- A passed target date does not prove the milestone occurred.
- A press description of a future opening does not prove commissioning or operation.

## Required local reading

Before browsing, read:

1. `AGENTS.md`
2. `docs/RESEARCH_METHODOLOGY.md`
3. `docs/DATA_MODEL.md`
4. `reports/REFERENCE_BASE_REVIEW_MANIFEST.md`
5. `reports/RESEARCH_COVERAGE.md`
6. `reports/PRIORITY_MONITORING.md`
7. `reports/SoftBank France Strategic Programme.md`
8. `reports/Campus AI Fouju Strategic Dossier.md`
9. `reports/Google France Sweep Checklist.md`
10. Existing CSV rows and database evidence for each selected project

## Mission outputs

Produce:

1. Ten English Markdown dossiers under `reports/strategic_projects/`.
2. One English master comparison report:
   `reports/STRATEGIC_PROJECTS_DEEP_DIVE_2026-07.md`.
3. One structured interim timeline artifact:
   `research/strategic_timelines/strategic_project_events_2026-07.json`.
4. One evidence-bearing CSV containing only new or corrected source-backed project claims:
   `reports/France Strategic Projects Deep Dive 2026-07.csv`.
5. One review manifest documenting inclusions, corrections, rejected claims, unresolved conflicts,
   capacity boundaries, and verification results.

The current database has no dedicated timeline-event table. Do not force timeline events into
unrelated claim fields. Use the interim JSON artifact for this research mission. A later schema
change can import those events after the event model is designed and documented.

## Research standard

- Browse current sources; research is time-sensitive.
- Prefer operator, government, administrative, grid, municipal, court, and contractor sources.
- Use trade or local press for discovery and chronology, then seek primary confirmation.
- Inspect relevant PDFs completely, including permit, MRAe, ICPE, public-inquiry, and council
  documents.
- Give every factual statement a URL and source-specific evidence excerpt.
- Record exact dates only when an exact date is published; preserve month, quarter, and year
  precision without inventing a day.
- Record negative searches and unresolved gaps so later runs do not repeat the same dead ends.

## Verification and completion

Run strict dry-run validation before importing any new CSV. Review every potential duplicate and
every material status change. Rebuild exports only after confirmed corrections.

Required repository checks:

```bash
uv sync
uv run pytest
uv run ruff format --check .
uv run ruff check .
uv run fcw init
```

Do not consider the mission complete merely because ten dossiers exist. It is complete when each
project has an evidence-backed identity, location assessment, timeline, capacity ledger, current
status decision, next status-changing trigger, and explicit unresolved gaps.
