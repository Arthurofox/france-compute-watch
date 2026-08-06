# Research Methodology

This document defines the repeatable research flow used to discover, verify, and import French
data-center and compute-infrastructure projects. It is intended to evolve after each operator
sweep.

## 1. Define the research unit

Start with one operator, developer, investor, or named programme. Build a candidate inventory
before extracting claims. A candidate may be a campus, building, bounded phase, expansion,
retrofit, or programme.

Programmes and physical projects must remain distinct. A programme record may preserve a national
investment or capacity commitment, but the same capacity must not also be summed across its child
sites. Add a source-backed canonical relationship only when the parent/child or host/tenant link is
explicitly evidenced, and select a capacity policy for that exact overlap. Do not infer a relation
from a shared operator, address, name, or coincident capacity.

## 2. Run a layered source search

Search in this order, widening only when the preceding layer is incomplete:

1. Current operator portfolio, location, project, newsroom, and investor pages.
2. Developer, landowner, joint-venture partner, contractor, and energy-partner pages.
3. French administrative evidence: MRAe, ICPE, prefectures, municipal planning records, public
   inquiries, parliamentary records, and court decisions.
4. Grid and utility evidence, especially RTE connection language.
5. Trade and local press for discovery, chronology, and leads that still require primary-source
   confirmation.

Use at least two independent source families for a high-confidence status when practical. An
operator announcement and a government planning document count as different families; mirrored
press releases do not.

## 3. Build a project timeline

Record separately:

- announcement;
- land or partnership agreement;
- planning or environmental review;
- permit or authorization;
- site preparation;
- construction start;
- commissioning or operation;
- pause, refusal, withdrawal, or cancellation.

Never infer that a target quarter has been met merely because it has passed. If the latest current
page still shows a past target without a commissioning announcement, keep the last evidenced
status and add a follow-up item.

Only exact dates belong in date fields. Quarter-only and year-only dates stay in notes until the
schema supports date precision.

## 4. Normalize power conservatively

Classify each figure from the source's own wording:

- explicit IT, critical IT, or client IT load -> `announced_it_mw`;
- electrical connection, grid reservation, site power, or unlabeled capacity ->
  `announced_total_mw`;
- analytical conversion with documented assumptions -> `estimated_it_mw`.

Do not convert grid capacity to IT load. Do not treat backup-generator thermal or combustion
capacity as data-center power. Preserve rounded and exact figures as competing claims when they
describe the same concept. Preserve different concepts separately in notes when the schema cannot
represent them safely.

## 5. Decompose without double counting

Prefer the smallest authoritative scope that has its own name, status, or capacity. Split buildings
or phases when sources provide distinct facts. Keep a campus total only once when the source does
not allocate it across buildings.

Before import, perform a capacity ledger check:

1. list every numeric capacity claim;
2. label it programme, campus, building, phase, or connection;
3. mark parent-child overlap;
4. record every evidenced overlap with `add-relationship` and an explicit rollup policy;
5. leave uncertain edges unmodeled or use `exclude_from_portfolio_until_review` rather than
   selecting a convenient total.

Rollup is field-specific. A campus total-electrical value does not suppress a tenant's explicit IT
value, and no capacity type may be converted to another. Export the relationship graph with the
project data when publishing an aggregate so the exclusions remain auditable.

## 6. Import evidence, not conclusions

Each CSV row represents one source-backed assertion. Older or contradictory claims remain in the
database. Run a strict dry-run first, review potential duplicates, then import and re-run the same
file to confirm idempotence.

Required verification sequence:

```bash
uv run fcw import-projects path/to/sweep.csv --dry-run --strict
uv run fcw import-projects path/to/sweep.csv --strict
uv run fcw import-projects path/to/sweep.csv --strict
uv run fcw import-relationships path/to/relationships.csv --dry-run --strict
uv run fcw import-relationships path/to/relationships.csv --strict
uv run fcw report
uv run pytest
uv run ruff check .
```

## 7. Score research coverage

Coverage is a research-completeness estimate, not a probability that the claims are true. Score
each research target using the following fixed weights:

| Dimension | Weight | Full-credit test |
| --- | ---: | --- |
| Portfolio discovery | 20% | Current portfolio, newsroom, and known aliases were searched. |
| Project decomposition | 15% | Campus, building, phase, and programme overlap were resolved. |
| Location | 10% | Municipality and address or parcel were checked where public. |
| Power semantics | 15% | Capacity type and scope were verified without conversion. |
| Status and timeline | 15% | Current status and material milestones were checked. |
| Primary-source coverage | 15% | Key claims have operator or official primary evidence. |
| Independent validation | 10% | Administrative, grid, court, or other independent evidence was checked. |

Scores must include a dated rationale and explicit gaps. A high score can still contain unresolved
conflicts; it means the conflicts were found and documented. Recalculate a score after material
new evidence, not merely after rereading the same sources.

## 8. Stop and follow-up criteria

A sweep can pause when every discovered in-scope project has a source-backed identity, the latest
known status, correctly typed power or an explicit unknown, and a documented follow-up list. It is
not complete when major portfolio pages, obvious administrative records, or passed target dates
remain unchecked.

Each sweep should end with:

- an importable evidence CSV;
- a checklist of included and excluded leads;
- the updated coverage register;
- regenerated exports and report;
- tests and lint results.

## 9. Run priority monitoring by evidence trigger

Place a project in priority monitoring when an administrative decision, land or grid milestone,
contractor mobilization, or announced works window is imminent. Monitoring is event-driven: define
the exact document or observable activity that could change the record before choosing a cadence.

Use these boundaries consistently:

- a selected bidder, land promise, grid commitment, permit filing, or public inquiry supports
  `planning`, but not `permitted` or `under_construction`;
- archaeological excavation, demolition, remediation, or enabling works can support
  `site_preparation` when directly evidenced;
- a contractor appointment or notice describing an implementation phase does not prove civil
  works started;
- `permitted` requires the relevant grant or authorization, not merely an application;
- `under_construction` requires evidence of project-specific civil, structural, or installation
  work beyond preparatory activity.

### Communication categories

Every public list, export, or portfolio report must show both the exact evidence-backed status and
one conservative communication category:

| Communication category | Exact statuses | Meaning |
| --- | --- | --- |
| `existing` | `operational` | The data center is evidenced as operating. |
| `under_construction` | `under_construction`, `commissioning` | Project-specific construction or commissioning is evidenced, but operation is not yet established. |
| `project` | `announced`, `planning`, `permitted`, `site_preparation` | The development exists as a project, but qualifying construction is not yet evidenced. |
| `inactive` | `paused`, `cancelled` | Delivery is paused or cancelled; never communicate it as active capacity. |
| `uncertain` | `rumor`, `unknown` | Evidence is insufficient for one of the stronger categories. |

`site_preparation` remains a project for communication purposes: archaeology, demolition,
remediation, or enabling works do not independently prove data-center construction. Always retain
the exact status next to the category so the grouping never erases lifecycle detail.

For large programmes, maintain a programme-to-site-to-phase capacity ledger in the monitoring
dossier. Never assign a mathematical residual to an individual site unless a source does so. A
related factory, grid project, or port land process must remain separate until primary evidence
explicitly links it to the data-center site.

Every monitored project should record its current status, unresolved authorization chain, next
status-changing triggers, review cadence, and last checked date. A review with no new evidence is
useful monitoring history but must not create a new factual claim.
