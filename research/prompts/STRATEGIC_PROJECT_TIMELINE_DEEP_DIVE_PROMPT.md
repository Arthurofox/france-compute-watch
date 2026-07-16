# Strategic Project Timeline Deep-Dive Prompt

You are the principal OSINT researcher, senior data engineer, and software engineer responsible
for the next France Compute Watch research phase.

Read `HANDOFF.md` completely and treat it as the mission manifest. Read every locally required
file listed there before browsing. Do not redo the national discovery sweep and do not start the
complete French operational-facility inventory.

## Objective

Deepen exactly these ten strategic physical projects and reconstruct their evidence-backed
timelines:

1. SoftBank Loon-Plage AI Data Center
2. Sesterce SoftBank Bosquel AI Campus
3. SoftBank Bouchain AI Data Center
4. Campus AI Fouju Campus
5. Microsoft Petit-Landau–Hombourg Data Center Campus
6. DATA4 Escaudain Campus
7. Google Ozans-Châteauroux Data Center Campus
8. CloudHQ CDG Campus Lisses
9. NTT Paris 1 Campus
10. Vantage Bordeaux Region Campus

The research cut-off is the actual execution date. All prose, filenames, code, configuration,
tables, CLI text, and repository documentation must be in English.

## First action: establish the baseline

For every project:

1. Load its canonical database record and all associated claims, aliases, sources, and conflicts.
2. Read its existing reports, checklists, and research notes.
3. Build a known-facts ledger before searching the web.
4. List the precise missing facts and status-changing triggers.
5. Do not create a new claim merely by repeating evidence already stored.

## Research layers

Search each project through these layers, in order:

1. Current operator, developer, owner, investor, and joint-venture pages.
2. Official project, consultation, investor-relations, and contractor pages.
3. MRAe, IGEDD, ICPE, Géorisques, prefecture, public-inquiry, municipal, intermunicipal, PLU/PLUi,
   council, court, and parliamentary records.
4. RTE, Enedis, utility, substation, and grid-development evidence.
5. Cadastre, development-zone, port, landowner, and public-property records.
6. Trade and local press for leads, chronology, interviews, and observable site activity.

Search in French and English. Use known aliases, legal entities, project vehicles, addresses,
permit identifiers, AIOT identifiers, cadastral references, and nearby substations as search keys.

## Required investigation dimensions

For each physical project, investigate:

### Identity and ownership

- canonical and alternative project names;
- operator, owner, developer, investor, tenant, contractor, and legal project vehicle;
- relationships to national programmes, joint ventures, campuses, buildings, and phases.

### Location and land

- municipality and cross-municipality boundary;
- full address when public;
- coordinates and confidence level;
- parcel, cadastral section, development zone, port lot, or former industrial site;
- landowner and the legal status of sale, lease, promise, exclusivity, or selection.

Do not invent coordinates from a municipality centroid. If only an approximate site is known,
label it approximate and explain the basis.

### Administrative chain

- planning compatibility and zoning;
- building-permit application, grant, refusal, withdrawal, modification, or appeal;
- environmental authorization and ICPE/AIOT procedure;
- MRAe opinion;
- public inquiry and commissioner conclusions;
- archaeological, water, biodiversity, flood, noise, air, generator, and cooling procedures;
- court decisions and suspensions.

Record exact identifiers and document dates where published.

### Grid and utilities

- RTE or Enedis connection request, commitment, agreement, reservation, and commissioning target;
- voltage and substations;
- grid capacity versus IT capacity;
- water, cooling, heat reuse, fuel, and backup-generation information;
- whether a grid figure applies to a programme, site, phase, or shared connection.

### Construction and delivery

- demolition, remediation, archaeology, and enabling works;
- contractor appointment;
- notice to proceed;
- civil works, foundations, structure, fit-out, commissioning, and operation;
- separate target dates and observed milestones;
- delays, pauses, redesigns, or cancellation risks.

### Capacity and investment

- capacity value;
- capacity type: IT, grid, total, or unknown;
- capacity scope: programme, campus, building, phase, tenant, or unknown;
- initial versus eventual capacity;
- investment scope and currency;
- explicit overlap with parent or child values.

Never calculate a site's capacity as the remainder of a programme total.

## Timeline event format

Create a structured event for each material milestone. The interim JSON must be an array of
objects using this structure:

```json
{
  "project_id": "canonical project UUID",
  "project_name": "Canonical project name",
  "event_type": "announcement",
  "event_date": "2026-05-31",
  "date_precision": "day",
  "status_after": "planning",
  "description": "Concise evidence-backed event description.",
  "source_publisher": "Publisher",
  "source_title": "Document title",
  "source_url": "https://example.com/document",
  "source_published_at": "2026-05-31",
  "is_primary": true,
  "evidence_excerpt": "Exact supporting passage.",
  "confidence": 0.95,
  "capacity": {
    "value_mw": 400,
    "type": "grid",
    "scope": "campus",
    "phase": null
  },
  "notes": "Boundary or uncertainty note."
}
```

Allowed `date_precision` values are `day`, `month`, `quarter`, `year`, and `unknown`. Do not create
placeholder days for imprecise dates. When precision is not `day`, use the source wording in
`description` and store `event_date` as null until a future schema supports partial dates safely.

Recommended event types are:

- `announcement`
- `site_selection`
- `land_agreement`
- `planning_change`
- `permit_filed`
- `permit_granted`
- `permit_refused`
- `environmental_review`
- `public_inquiry`
- `grid_agreement`
- `contract_award`
- `site_preparation`
- `construction_start`
- `commissioning`
- `operational`
- `delay`
- `pause`
- `cancellation`
- `capacity_change`
- `ownership_change`

If one document supports several genuinely different events, create separate events with the same
source. If several articles repeat one event, keep the strongest original or primary source and
record secondary corroboration in the dossier rather than duplicating the event.

## Dossier structure

Create one dossier per project under `reports/strategic_projects/`. Each dossier must contain:

1. Executive assessment
2. Canonical identity and aliases
3. Actors and legal entities
4. Site, coordinates, land, and parcel assessment
5. Current status decision and reasoning
6. Chronological event table
7. Administrative and permit chain
8. Grid and utilities
9. Capacity and investment ledger
10. Programme/site/phase overlap analysis
11. Construction evidence
12. Conflicts and rejected claims
13. Remaining research gaps
14. Next status-changing triggers
15. Source register

Every material conclusion must identify its supporting source. Distinguish confirmed facts,
reported facts, inference, and unknowns.

## Status decision rules

- A selected bidder, land promise, grid commitment, permit filing, or public inquiry does not
  support `permitted` or `under_construction`.
- `permitted` requires the relevant granted permit or authorization.
- Archaeology, remediation, demolition, and enabling works may support `site_preparation` when
  directly evidenced.
- A contractor appointment does not prove physical construction.
- `under_construction` requires project-specific civil, structural, or installation work.
- A future or passed delivery target does not prove commissioning.
- Do not downgrade or upgrade a status without a dated source and explicit rationale.

## Special boundary checks

### SoftBank

Keep separate:

- the up-to-5-GW France programme;
- the 3.1-GW first phase;
- Loon-Plage;
- Bosquel at 1 GW;
- Bouchain at 400 MW;
- Schneider Electric's related Dunkirk industrial activity.

Do not assign the unallocated first-phase remainder to Loon-Plage.

### Campus AI Fouju

Keep separate:

- the up-to-3-GW France programme;
- the 1.4-GW Fouju campus;
- the 700-MW Phase 1 connection;
- DC1, DC2, and DC4;
- later campus buildings;
- Mistral's 96-to-200-MW tenant IT deployment.

Do not add nested capacities together.

## Integration rules

Create `reports/France Strategic Projects Deep Dive 2026-07.csv` only for genuinely new or
corrected project claims supported by evidence. Use the existing evidence CSV schema exactly.

Before importing:

1. run a strict dry run;
2. inspect every invalid row;
3. inspect every potential duplicate;
4. audit every status change;
5. audit every numeric capacity boundary;
6. import only confirmed corrections;
7. reimport to prove idempotence;
8. rebuild JSON, CSV, and Markdown exports.

Never delete older claims because a new source disagrees. Never use fake or placeholder data.

## Master report and review manifest

The master comparison report must show, for all ten projects:

- status before and after the deep dive;
- confidence and evidence strength;
- exact or approximate location quality;
- capacity type and scope;
- last material event;
- next trigger;
- primary-source coverage;
- unresolved high-risk claims;
- research completeness percentage with an honest rationale.

The review manifest must document:

- every accepted correction;
- every rejected or unsupported claim;
- all programme/site/phase boundaries;
- all status changes;
- deterministic verification sample;
- final database counts;
- idempotence result;
- test and lint results.

## Required checks

Run:

```bash
uv sync
uv run pytest
uv run ruff format --check .
uv run ruff check .
uv run fcw init
```

Also run strict dry-run validation for every new evidence CSV. Tests must remain offline and use
fictional fixtures.

## Completion response

Respond in French. Lead with:

- what materially changed;
- which project statuses or capacities changed;
- which claims were removed or constrained;
- which projects remain blocked by missing evidence;
- final database and test counts;
- direct links to the ten dossiers, master report, interim timeline JSON, evidence CSV, and review
  manifest.

Do not describe the mission as complete if the files exist but the evidence boundaries, timelines,
and status decisions have not been audited.
