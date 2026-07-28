# Project Intelligence Methodology

## Purpose and research boundary

This protocol governs the project-intelligence review of the 58 active French compute projects
frozen on 2026-07-28. It extends the repository's general research methodology for a focused pass
on power, compute hardware, rack density, cooling, and workload. It does not change the canonical
data model and does not authorize database ingestion. Batch results remain research artifacts until
their claims are reviewed and deliberately mapped to canonical fields.

The frozen cohort is `reports/project_intelligence_58_cohort_2026-07-28.json`. It contains every
project whose exact status at extraction time was one of:

- `announced`;
- `planning`;
- `permitted`;
- `site_preparation`;
- `under_construction`;
- `commissioning`.

Operational, paused, cancelled, rumor, and unknown projects are outside this cohort. Missing data
is never zero, and inclusion in the cohort is not a prediction that a project will be delivered.

## 1. Research unit and scope ledger

Research one canonical `project_id` at a time, but first map its relationship to any programme,
campus, building, phase, tenant deployment, and expansion mentioned by sources. A commercial name,
legal vehicle, grid request, facility building, and tenant cluster may describe different scopes
at the same location.

Every numeric finding must carry exactly one scope:

| Scope | Meaning |
| --- | --- |
| `programme` | Multi-site or national commitment that is not safely allocated to one campus. |
| `campus` | Whole physical site containing one or more buildings or phases. |
| `building` | One named or bounded data-center building. |
| `phase` | A delivery tranche with its own capacity or milestone. |
| `tenant` | A customer deployment inside a host facility or campus. |
| `expansion` | Incremental capacity added to an existing facility. |
| `unknown` | The source does not establish a safe scope. |

Before extracting figures, create a scope ledger in working notes. Give each source statement one
scope, identify overlaps, and nominate the non-overlapping boundary that could later be aggregated.
Never calculate an unreported residual merely to allocate a programme or campus total to children.

## 2. Evidence-first search sequence

Search current evidence before historical material, and record the exact page or document rather
than a search-result snippet. Use these layers:

1. Current operator, developer, tenant, cloud-platform, investor, and project-vehicle pages.
2. Current technical sheets, sustainability reports, audited filings, hardware-partner material,
   certification scopes, procurement notices, and contractor announcements.
3. French administrative sources: public inquiries, MRAe, ICPE, Géorisques, permits, prefectures,
   municipal planning records, court decisions, and official open data.
4. RTE, distribution-grid, utility, heat-network, and energy-partner evidence.
5. Hardware vendors and named technology partners, limited to the exact deployment they describe.
6. Trade and local press for discovery, chronology, quotations, and unresolved leads.
7. Registries, PeeringDB, OpenStreetMap, and other inventories as identity/location leads only.

Source precedence is claim-specific, not a single global ranking. Administrative instruments
control their own authorization scope; grid operators control connection facts; operators and
tenants are normally strongest for current commercial offerings and deployed equipment. Exact
scope, direct wording, currency, and independence all matter. A recent exact primary source can
outweigh an older generic official record, but the older claim remains recorded as a conflict.

Mirrors of one press release are one source family. Two companies repeating their joint release
are not independent corroboration unless each adds independently attributable evidence.

## 3. Power taxonomy

Power findings use only these metrics:

| Metric | Allowed meaning | Forbidden interpretation |
| --- | --- | --- |
| `it_power_mw` | Explicit IT, critical IT, customer IT, or data-hall load stated for the finding's scope. | Facility input, grid reservation, backup generation, thermal capacity, or an unlabeled MW figure. |
| `facility_power_mw` | Explicit whole-facility/site electrical demand, utility input, or total electrical capacity, excluding a separately described grid envelope. | IT load unless the source explicitly equates them. |
| `grid_connection_mw` | Requested, offered, reserved, contracted, or authorized grid connection capacity. The precise milestone belongs in `method` and `assumptions`. | Delivered IT capacity or evidence that the full connection will be used immediately. |
| `estimated_it_power_mw` | Analyst-derived IT range produced by an allowed method below. | A renamed grid, facility, backup-generator, heat, voltage, investment, or area figure. |

Evidence levels are also strict:

- `declared`: the cited source states the number and its power semantics directly;
- `estimated`: a reproducible calculation produces a bounded numerical result;
- `inferred`: evidence supports a qualitative conclusion but not a defensible numerical range;
- `unknown`: no safely typed value is available after the documented search.

A declared finding normally uses `value_mw` and leaves `low_mw`/`high_mw` null. An estimate uses
`low_mw` and `high_mw`; `value_mw` is null unless the cited method has a meaningful central
estimate. Unknown and non-numeric inferred findings keep all three numeric fields null.

### Grid evidence is not an IT estimate

[RTE's 2025 electricity review](https://analysesetdonnees.rte-france.com/bilan-electrique-2025/consommation)
states that nominal project power can be lower than requested connection power. RTE's
[2026 data-center key figures](https://www.rte-france.com/bases-electricite/consommation-electricite/essor-data-centers-france)
also explains that connection requests are not used immediately and that roughly 80% of their use
may unfold over 10–15 years. Therefore `grid_connection_mw` must never, by itself, produce
`estimated_it_power_mw`, a delivery date, or a utilization assumption.

The European Commission's
[data-center energy-performance framework](https://energy.ec.europa.eu/topics/energy-efficiency/energy-efficiency-targets-directive-and-rules/energy-performance-data-centres_en)
provides reporting context above 500 kW and treats PUE as a reportable metric. It does not supply a
site-specific PUE and must not be used as a default conversion assumption.

### Allowed estimation methods

Use an estimate only when every input is sourced, scope-compatible, and explicitly cited.

1. **Facility power divided by site-specific PUE**
   - `low_mw = facility_low_mw / pue_high`;
   - `high_mw = facility_high_mw / pue_low`.
   The PUE must be actual, contracted, designed, or bounded for the same site and delivery scope.
   State which kind it is. Do not import a portfolio PUE or industry average.
2. **Rack count times evidenced rack-density and occupancy ranges**
   - `low_mw = rack_count_low × density_low_kw × occupancy_low / 1000`;
   - `high_mw = rack_count_high × density_high_kw × occupancy_high / 1000`.
   All three factors must be site/phase-specific. A maximum supported rack density is a capability,
   not an average deployment density.
3. **Documented module or data-hall design**
   Sum only modules whose IT rating and inclusion in the reviewed phase are both evidenced. Do not
   extrapolate a typical module across an unconfirmed building count.
4. **Hardware deployment envelope**
   A sourced hardware count and model-level board or system power may bound the named hardware
   component. It does not represent total site IT load unless networking, storage, CPU hosts,
   utilization, redundancy, and other equipment are also bounded. State exclusions explicitly.

Forbidden methods include grid-to-IT conversion, MW-per-hectare, investment-to-MW, generic
MW-per-building, cooling capacity conversion, backup-generator aggregation, and unsourced default
PUE, occupancy, rack density, or accelerator utilization.

Every estimate must put the formula in `method`, list each numerical and scope assumption in
`assumptions`, preserve source units before conversion, round no more precisely than the inputs,
and explain the dominant uncertainty. If a safe range cannot be produced, record an inferred or
unknown finding rather than a point estimate.

## 4. Compute hardware, rack density, and cooling

Compute findings cover `cpu`, `gpu`, `tpu`, `fpga`, `asic`, `rack_density_kw`, `cooling`, and
`platform`. Evidence levels are:

- `confirmed`: a current source directly identifies the component, specification, or deployment
  for this project and scope;
- `inferred`: the conclusion is indirect but traceable, such as a named platform whose public
  architecture constrains likely components; the missing link is stated;
- `unknown`: the search found no project-specific support.

### Capability versus deployment

Every `compute_findings[].value` must be an object containing:

- `assertion_type`: `capability` or `deployment`;
- `description`: a concise normalized statement;
- optional `vendor`, `model`, `quantity`, and `unit` when the source supports them.

`capability` means the facility can support a technology, for example high-density racks, direct
liquid cooling, or an AI-ready colocation product. `deployment` means named equipment is announced,
contracted, installed, or operating at the project. The lifecycle verb belongs in `description`
and `rationale`. A colocation campus that accepts 120 kW racks or offers liquid cooling does not
prove that any GPU is present. Never convert capability into deployment.

For hardware, retain vendor, model/family, quantity, unit, deployment phase, and tenant when public.
Do not infer a GPU model from a cloud-product brand unless the project-specific source binds them.
Do not treat a national procurement total as a site deployment.

For `rack_density_kw`, distinguish maximum supported, design target, contracted rack, average
deployed, and measured values. A maximum is never used as an average without a separate occupancy
and distribution source.

For `cooling`, normalize the description when supported: air, chilled-water, evaporative,
adiabatic, rear-door heat exchanger, direct-to-chip liquid, immersion, hybrid, or heat-reuse
interface. Record whether it is a design capability or deployed system. Water-use, heat-export,
and free-cooling claims remain separate source statements.

For `platform`, capture a named compute or cloud platform, cluster product, orchestration layer,
interconnect, or storage platform only when project-specific. A generic operator portfolio is not
a site deployment.

## 5. Workload taxonomy

Use one or more of these normalized workload values:

- `ai_training`;
- `ai_inference`;
- `hpc_scientific`;
- `cloud_general_purpose`;
- `sovereign_cloud`;
- `colocation`;
- `enterprise_private`;
- `financial_services`;
- `storage_backup_disaster_recovery`;
- `content_delivery_network`;
- `telecom_edge`;
- `cryptocurrency_mining`;
- `mixed`;
- `unknown`.

`confirmed` requires a project-specific operator, tenant, administrative, or similarly direct
source. `inferred` requires a documented reasoning chain and names the missing link. `unknown` is
the default after a negative search. Confirmed `colocation` does not confirm `ai_training`.
AI-ready racks, liquid-cooling capability, an AI-oriented project name, or proximity to a compute
tenant may support an explicitly bounded inference, but not confirmed training or deployed GPUs.

Use `mixed` only when multiple workloads are directly evidenced but cannot be allocated. Prefer
separate findings when each workload has distinct sources or tenants.

## 6. Confidence rubric

Confidence measures evidence quality and scope fit, not project-success probability.

| Score | Interpretation |
| ---: | --- |
| `0.95–1.00` | Exact, current, direct evidence plus independent corroboration; semantics and scope are explicit. |
| `0.80–0.94` | Exact current primary evidence; minor independent, date, or allocation gap remains. |
| `0.65–0.79` | Multiple credible sources support the finding, with a material scope or lifecycle caveat. |
| `0.45–0.64` | Reproducible estimate or reasoned inference; assumptions materially affect the result. |
| `0.20–0.44` | Weak or single-source lead retained for follow-up, never for an asserted numeric estimate. |
| `0.00–0.19` | Unknown, contradicted, stale, inaccessible, or insufficiently project-specific. |

Direct evidence does not automatically merit high confidence when it is old, promotional,
programme-scoped, or semantically ambiguous. Findings with unresolved material conflicts must name
the conflict in `rationale` and cannot exceed 0.79. Unknown findings should normally use 0.0 and
explain the completed search in `gaps` rather than manufacture a weak positive finding.

## 7. Negative-search protocol

Absence of public evidence is not evidence of absence. For every project, search and record:

1. exact canonical name and aliases with operator, municipality, address, and project vehicle;
2. capacity terms: IT load, critical load, facility power, connection, RTE, PUE, racks, and phases;
3. compute terms: CPU, GPU, accelerator, model families, cluster, supercomputer, and named vendors;
4. density and cooling terms: kW/rack, liquid, immersion, direct-to-chip, water, and heat reuse;
5. workload and tenant terms; and
6. permit, inquiry, ICPE, MRAe, grid, contractor, construction, commissioning, pause, and closure.

Each `gaps[]` item records the topic, queries or source families checked, cut-off date, result,
access limitations, next evidence trigger, and why the missing evidence matters. A blocked page is
not a negative result. Search snippets, AI summaries, and inaccessible citations are leads only.

## 8. Double-count controls

Apply these boundaries before any portfolio aggregation:

- A programme total and its campus allocations overlap unless the source explicitly makes them
  additive.
- A campus total and its building or phase values overlap. Sum children only when the source says
  they are non-overlapping and the child set is complete for the aggregation being made.
- A phase figure can be incremental or cumulative. If wording is ambiguous, do not add it to an
  earlier phase.
- An expansion capacity is incremental only when the source says so; end-state potential is not an
  increment.
- A tenant deployment is contained within host IT capacity unless evidence proves separate power.
  Never add tenant MW to its host campus.
- Grid feeds may be redundant, alternative, staged, requested, or shared. Do not sum them without
  an explicit net-available statement.
- Requested, authorized, contracted, energized, and used connection capacity are distinct
  milestones.
- Hardware announcements can be programme-wide, ordered, delivered, installed, or active. Count
  only the exact lifecycle and site allocation stated.
- Aliases, acquisitions, and colocation partnerships do not create additional physical capacity.
- Backup-generation electrical or thermal ratings, voltage, land area, heat potential, rack
  capability, and investment are not additive IT capacity.

If overlap cannot be resolved, preserve every finding with its scope and sources, list the conflict
in `gaps`, and exclude the family from aggregation.

## 9. Batch workflow and acceptance gate

Each batch receives a non-overlapping list of IDs from the frozen cohort and returns one project
result per ID. It must not modify the database. The researcher should:

1. verify canonical identity and scope relationships;
2. search all evidence layers and record negative searches;
3. extract typed power findings without conversion drift;
4. separate compute capability from deployment;
5. classify workloads conservatively;
6. run the double-count ledger;
7. validate the JSON contract and source references; and
8. report every unresolved gap and status-changing trigger.

Batch acceptance requires: exact cohort IDs, no duplicates or omissions, valid enums, every
non-unknown finding linked to at least one `source_id`, every source ID defined in `sources[]`,
confidence within 0–1, low not greater than high, explicit scope, no grid-only IT estimate, no
capability represented as deployment, and no confirmed AI workload derived only from colocation or
cooling capability.

## 10. Conceptual JSON contract

This is a research interchange contract, not a canonical ingestion schema. All keys shown in the
project object are required; arrays may be empty only after an explicit negative search is captured
in `gaps`.

### Project result

| Field | Contract |
| --- | --- |
| `project_id` | UUID from the frozen cohort. |
| `canonical_name` | Exact frozen canonical name. |
| `scope_type` | Exact frozen scope type. |
| `current_status` | Exact frozen status; research can propose a change in `gaps`, not silently rewrite it. |
| `power_findings[]` | Objects with `metric`, `evidence_level`, nullable `value_mw`/`low_mw`/`high_mw`, `scope`, `method`, `assumptions[]`, `confidence`, and `source_ids[]`. |
| `compute_findings[]` | Objects with `component`, structured `value`, `evidence_level`, `confidence`, `rationale`, and `source_ids[]`. |
| `workload_findings[]` | Objects with taxonomy `value`, `evidence_level`, `confidence`, `rationale`, and `source_ids[]`. |
| `sources[]` | Source registry local to the project result. |
| `gaps[]` | Missing evidence, conflicts, negative searches, and next triggers. |

`sources[]` entries use `source_id`, `url`, `publisher`, `title`, `source_type`, `published_at`,
`retrieved_at`, `is_primary`, and `scope_note`. `gaps[]` entries use `topic`, `description`,
`negative_searches[]`, `as_of_date`, and `next_trigger`.

### Example

```json
{
  "project_id": "00000000-0000-4000-8000-000000000001",
  "canonical_name": "Example Compute Campus",
  "scope_type": "new_campus",
  "current_status": "planning",
  "power_findings": [
    {
      "metric": "facility_power_mw",
      "evidence_level": "declared",
      "value_mw": 120.0,
      "low_mw": null,
      "high_mw": null,
      "scope": "phase",
      "method": "Direct phase electrical-demand statement; no conversion to IT power.",
      "assumptions": [],
      "confidence": 0.88,
      "source_ids": ["src-operator-1"]
    },
    {
      "metric": "estimated_it_power_mw",
      "evidence_level": "estimated",
      "value_mw": null,
      "low_mw": 80.0,
      "high_mw": 92.31,
      "scope": "phase",
      "method": "facility_power_mw / site-specific design PUE; low=120/1.50, high=120/1.30.",
      "assumptions": [
        "The 120 MW facility figure and PUE range both describe the same phase.",
        "Design PUE is a target, not a measured operating value."
      ],
      "confidence": 0.58,
      "source_ids": ["src-operator-1", "src-design-2"]
    }
  ],
  "compute_findings": [
    {
      "component": "cooling",
      "value": {
        "assertion_type": "capability",
        "description": "Direct-to-chip liquid cooling supported in the announced phase",
        "vendor": null,
        "model": null,
        "quantity": null,
        "unit": null
      },
      "evidence_level": "confirmed",
      "confidence": 0.87,
      "rationale": "The site design explicitly offers the capability; no installed GPU or active liquid-cooled rack is claimed.",
      "source_ids": ["src-design-2"]
    },
    {
      "component": "gpu",
      "value": {
        "assertion_type": "deployment",
        "description": "No project-specific GPU deployment identified",
        "vendor": null,
        "model": null,
        "quantity": null,
        "unit": null
      },
      "evidence_level": "unknown",
      "confidence": 0.0,
      "rationale": "AI-ready cooling capability does not establish deployed accelerators.",
      "source_ids": []
    }
  ],
  "workload_findings": [
    {
      "value": "colocation",
      "evidence_level": "confirmed",
      "confidence": 0.9,
      "rationale": "The operator markets colocation for this exact phase.",
      "source_ids": ["src-operator-1"]
    },
    {
      "value": "ai_training",
      "evidence_level": "unknown",
      "confidence": 0.0,
      "rationale": "No tenant or deployed hardware binds AI training to the project.",
      "source_ids": []
    }
  ],
  "sources": [
    {
      "source_id": "src-operator-1",
      "url": "https://example.invalid/project",
      "publisher": "Example Operator",
      "title": "Example Compute Campus phase announcement",
      "source_type": "operator_press_release",
      "published_at": "2026-01-15",
      "retrieved_at": "2026-07-28",
      "is_primary": true,
      "scope_note": "Names the first phase, not the end-state campus."
    },
    {
      "source_id": "src-design-2",
      "url": "https://example.invalid/design",
      "publisher": "Example Operator",
      "title": "Example Compute Campus technical design",
      "source_type": "company_document",
      "published_at": "2026-02-01",
      "retrieved_at": "2026-07-28",
      "is_primary": true,
      "scope_note": "Design targets for phase one; not measured operation."
    }
  ],
  "gaps": [
    {
      "topic": "compute deployment",
      "description": "No tenant, accelerator model, quantity, installation, or commissioning evidence was found.",
      "negative_searches": [
        "Operator and partner pages searched for GPU, accelerator, cluster, tenant, and commissioning terms.",
        "Administrative and trade sources searched using the project name and municipality."
      ],
      "as_of_date": "2026-07-28",
      "next_trigger": "Named tenant or hardware deployment announcement."
    }
  ]
}
```

The example is fictional. Its conversion is allowed only because the facility figure and PUE range
are represented as same-phase, site-specific evidence. Without that scope match, the IT estimate
must be unknown.
