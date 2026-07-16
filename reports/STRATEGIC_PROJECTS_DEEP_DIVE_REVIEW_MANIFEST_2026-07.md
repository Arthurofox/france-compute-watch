# Strategic Projects Deep Dive — Review Manifest

Research cut-off: 2026-07-15. Database and verification results below are final observed results after import and rebuild.

## Scope control

Exactly the ten projects in the mission prompt were researched. Existing discovery results formed the baseline. No national sweep was repeated and no general operational-facility inventory was started.

## Accepted corrections

1. **CloudHQ CDG Campus Lisses:** `permitted` → `under_construction`. Eiffage proves project-specific construction from 2022-11-22. The first building became operational on 2025-06-02, but campus scope remains under construction/partial operation.
2. **NTT Paris 1 Campus:** `planning` → `under_construction`. MRAe proves building A authorization (2022-10-28, order no. 217) and work in progress (observed in dated 2025-05-07 opinion). B/C remain application-stage.
3. **Vantage Bordeaux Region Campus:** 400 MW constrained to `grid` at `campus` scope; alias `Project Citadel` accepted; land ownership and end-user launch condition accepted.
4. **Microsoft Petit-Landau–Hombourg:** single-inquiry procedural claims accepted; status remains planning. m2A consultation-balance claim accepted as continuation, not final PLU compatibility.
5. **CloudHQ:** environmental authorization identifier/date and first-building inauguration accepted without overwriting older claims.

## Rejected or unsupported claims

- No 1.7 GW residual allocation to Loon-Plage.
- No conversion of Bosquel 1 GW, Bouchain 400 MW, or DATA4 700 MW to IT.
- No campus-wide Fouju permit after inquiry closure; no addition of Mistral tenant capacity.
- No Microsoft capacity derived from annual energy or backup generators.
- No Google MW derived from 225/400 kV voltage.
- No CloudHQ full-campus operational status from building 1.
- No NTT substitution of LCP's 125 MW development envelope for NTT's 84 MW IT operator plan.
- No Vantage construction/permit claim from land, partnership, or grid authorization.

## Programme/site/phase boundaries

- SoftBank: 5 GW France programme > 3.1 GW first phase > Loon-Plage/Bosquel/Bouchain; Schneider Dunkirk factories separate.
- Fouju: 3 GW programme > Fouju campus (1.4 GW total-electricity announcement; 848 MW IT submitted design) > 700 MW grid Phase 1 > buildings; Mistral is a nested tenant.
- CloudHQ: campus > building 1/building 2; 150 MW IT, 240 MW grid, and backup generation remain distinct.
- NTT: campus > A/B/C; NTT 84 MW current plan and LCP 125 MW design envelope remain competing-vintage/scope claims.
- Vantage: 400 MW is a grid authorization for Project Citadel, not IT or a tenant allocation.

## Status-change audit

Only CloudHQ and NTT change. Both have dated, project-specific physical-construction evidence. Public inquiries at Fouju and Microsoft, site selections at SoftBank/DATA4, CNDP action at Google, and grid authorization at Vantage do not meet the stronger status thresholds.

## Deterministic verification sample

- CloudHQ resolved status must be `under_construction`; earlier `permitted` claim remains in history.
- NTT resolved status must be `under_construction`; `84 MW` remains resolved IT capacity; `125 MW` remains a separate claim/conflict, not silently overwritten.
- Vantage resolved total capacity remains `400 MW` with notes stating grid scope and conditional launch.
- Microsoft remains `planning` after dated inquiry evidence.
- Exactly one new alias `Project Citadel` and one new alias `Data Village Paris-Essonne` are expected from the evidence CSV.

## PDF audit

All pages were rendered and visually inspected for nine PDFs. The 102-page CloudHQ authorization was scan-only; all pages were visually checked and the operative opening section was OCRed. No numerical capacity was taken from a diagram without surrounding textual semantics.

## Import and idempotence

- Evidence CSV rows: **8 valid rows / 33 columns**.
- Strict dry run: **8 rows read; 0 invalid; 0 projects created; 0 potential duplicates; 74 claims proposed; 8 exact duplicates ignored; 2 status updates**.
- First import: **7 sources, 2 aliases, and 74 claims created; 2 status updates; 0 projects created**.
- Reimport: **0 sources, aliases, claims, or status updates created; 82 exact duplicates ignored**.
- Idempotence: **passed**.

## Final database and generated exports

- Projects: **68**.
- Source documents: **99**.
- Claims: **1,220**.
- Aliases: **84**.
- Observations: **0**.
- JSON/CSV/Markdown exports: **rebuilt; 68 projects in each consolidated export**.
- Interim timeline: **24 validated events across exactly 10 canonical projects**.

## Tests and static checks

- `uv sync`: **passed; 22 packages resolved, 20 audited**.
- `uv run pytest`: **17 passed in 0.34s**.
- `uv run ruff format --check .`: **passed; 19 files already formatted**.
- `uv run ruff check .`: **passed**.
- `uv run fcw init`: **passed; processed SQLite database initialized without changing imported counts**.

## Artifacts

- Master report: `reports/STRATEGIC_PROJECTS_DEEP_DIVE_2026-07.md`
- Ten dossiers: `reports/strategic_projects/`
- Timeline events: `research/strategic_timelines/strategic_project_events_2026-07.json`
- Evidence CSV: `reports/France Strategic Projects Deep Dive 2026-07.csv`
