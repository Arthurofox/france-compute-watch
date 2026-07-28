# Project intelligence review: 58 active French compute projects

Research cut-off: **2026-07-28**. This is an evidence-first research synthesis, not a database
update and not a forecast of delivered national capacity. Read it with the frozen
[cohort](project_intelligence_58_cohort_2026-07-28.json), the
[methodology](../docs/PROJECT_INTELLIGENCE_METHODOLOGY.md), the three batch artifacts
([AI/hyperscale](project_intelligence_batches/ai_hyperscale_2026-07-28.json),
[colocation](project_intelligence_batches/colocation_2026-07-28.json), and
[developers/regional](project_intelligence_batches/developers_regional_2026-07-28.json)), and the
[scope-family ledger](project_intelligence_scope_families_2026-07-28.json). The
[reproducibility manifest](project_intelligence_58_manifest_2026-07-28.json) pins the cohort and
three machine-readable batches by SHA-256 and records the exact validation command.

## Executive outcome

- All **58** frozen active-pipeline records were researched and pass the offline
  [validator](../research/validate_project_intelligence.py). The cohort contains 7 announced, 30
  planning, 8 permitted, 2 site-preparation, and 11 under-construction records; none is frozen as
  commissioning.
- Public evidence is much stronger for electrical envelopes and facility capabilities than for
  installed compute. Twenty-five projects have at least one declared IT finding, three have a
  reproducible estimated-IT finding, and 31 have neither; Telehouse has both a declared
  per-building input and a derived campus estimate. These raw counts precede scope de-duplication.
- Only **Mistral AI Bruyères-le-Châtel** has a site-specific accelerator model and quantity: a
  financed, planned deployment of **13,800 NVIDIA GB300 GPUs** on Grace Blackwell infrastructure.
  Installation and commissioning are not independently confirmed. ITrium also has a non-unknown
  deployment assertion for a reported 1,000-server installation, but no processor/accelerator
  vendor or model.
- A conservative, non-overlapping analytical boundary produces **1,196.6–1,220.0 MW of declared
  IT design/claim capacity** plus **259.9–301.8 MW of separately estimated IT capacity**, or
  **1,456.5–1,521.8 MW combined**. This is not operating load, energized capacity, or a national
  total. It excludes unresolved scope families, the withdrawn Fluidstack proposal, and all
  facility/grid-only values.
- The declared subtotal includes BXIA's 250 MW IT figure from secondary reporting. Removing that
  weaker item gives 946.6–970.0 MW. Estimated values remain a distinct analytical layer and must
  not be presented as operator-declared capacity.
- Six scope families require explicit anti-double-count treatment. Campus AI, AWS/CyrusOne, and
  Microsoft remain unresolved and are excluded from the simple aggregate; SoftBank and Colt use
  their child projects; Dugny uses the campus parent rather than PAR15.
- Fluidstack is the clearest status-review item: the frozen `announced` status preserves the
  cohort, but March 2026 reporting says the sponsor withdrew. It is excluded from the aggregate
  pending a deliberate canonical status decision.

## Coverage and evidence inventory

### Frozen cohort

| Dimension | Count |
| --- | ---: |
| Announced | 7 |
| Planning | 30 |
| Permitted | 8 |
| Site preparation | 2 |
| Under construction | 11 |
| Commissioning | 0 |
| New campus | 25 |
| New building | 19 |
| Expansion | 12 |
| Retrofit | 2 |

### Research findings

| Evidence object | Count and distribution |
| --- | --- |
| Power findings | 194: 73 declared, 3 estimated, 118 unknown |
| Power metrics | 57 IT, 46 facility, 45 grid-connection, 46 estimated-IT records |
| Compute findings | 106: 37 confirmed, 22 inferred, 47 unknown |
| Compute assertion shape | 82 capability and 24 deployment objects; most deployment objects are explicit unknown placeholders, and only 3 non-unknown deployment findings occur across 2 projects |
| Workload findings | 131: 30 confirmed, 93 inferred, 8 unknown |
| Source registry | 151 project-local entries, 113 unique URLs, 140 entries marked primary; 56 projects have at least one primary source |
| Evidence gaps | 122 documented gaps with negative searches and next triggers |
| Numeric IT coverage | 25 projects with declared IT; 3 with estimated IT; 31 with neither before de-duplication; Telehouse appears in both positive groups |

`Declared` means that a cited source states the value; it does not mean the facility is built,
energized, or loaded. `Estimated` means the batch records a reproducible, source-bounded method.
Grid capacity is never converted into IT power by itself, and a facility or programme claim is
not silently relabelled as IT.

## Exhaustive project matrix

Legend: **C** = confirmed, **I** = inferred, **U** = unknown. “Capability” describes what a design
can support; “deployment” describes named planned or installed equipment. Neither label implies
that a future project is operating. Power entries retain their exact project, campus, phase,
building, tenant, facility, grid, or estimate scope.

| # | Project | Exact status / scope | Best typed power evidence | Hardware, racks, and cooling boundary | Workloads | Key gap |
| ---: | --- | --- | --- | --- | --- | --- |
| 1 | AWS Paris Region Cloud Infrastructure Expansion Programme | announced / expansion | IT, facility, grid, and estimate **unknown** at Paris-programme scope | AWS cloud/AI platform **capability C**; no site hardware or cooling deployment | Cloud **C**; AI training/inference **I** | Physical sites, MW, hardware, and schedule are not allocated |
| 2 | BXIA Bordeaux-Lac AI Campus | planning / new_campus | **250 MW IT declared**, campus, secondary trade evidence; facility/grid unknown | Sovereign-AI platform and closed-loop cooling **capability I**; no hardware deployment | AI training, sovereign cloud **I** | Primary developer, permit, and grid evidence absent |
| 3 | Campus AI Fouju Campus | planning / new_campus | **848 MW IT**; **1,200/1,400 MW facility**; **1,400 MW grid** with nested 240/700 MW tiers | AI-factory platform **capability C**; DC1 water-free cooling only; no campus chip inventory | AI training/inference, sovereign cloud **I** | Building allocation, permits, and later-building cooling |
| 4 | Campus AI Fouju DC1 | planning / new_building | **80 MW IT** and **130 MW grid**, building | Water-free cooling **capability C**; hardware deployment unknown | **U** | Tenant, hardware, detailed cooling, and energization |
| 5 | Campus AI Fouju DC2 | planning / new_building | **48–96 MW declared IT range**, building; facility/grid unknown | Cooling and compute deployment **U** | **U** | Exact IT value, cooling system, and tenant |
| 6 | Campus AI Fouju DC4 | planning / new_building | **48–96 MW declared IT range**, building; facility/grid unknown | Cooling and compute deployment **U** | **U** | Exact IT value, cooling system, and tenant |
| 7 | Campus AI Fouju Phase 1 | site_preparation / new_campus | **700 MW grid**, phase; IT/facility/estimate unknown | Mixed building cooling **capability I**; phase hardware unknown | AI training/inference **I** | Phase IT allocation and project-specific construction evidence |
| 8 | Campus AI France Network Programme | announced / expansion | Published 3 GW compute envelope is not safely typed; all power metrics **unknown** | National AI-factory network **capability C**; no deployed chips | AI training/inference, sovereign cloud **I** | Site list and electrical meaning of the programme envelope |
| 9 | CloudHQ CDG Campus Lisses | under_construction / new_campus | **150 MW IT**, campus; facility/grid unknown | Hyperscale and mechanical-refrigeration **capabilities C**; compute deployment unknown | Cloud, colocation **I** | Tenant hardware, connection, and full-campus commissioning |
| 10 | Colt DCS Paris 2 | under_construction / new_building | **40 MW IT**, building | Hybrid air/direct-liquid-to-chip cooling **capability C**; no deployed accelerator | Colocation **C** | Tenant hardware, rack count, and density |
| 11 | Colt DCS Paris 3 | planning / new_building | Conflicting **32–36 MW IT**, building | Hybrid air/direct-liquid-to-chip cooling **capability C**; deployment unknown | Colocation **C** | Reconcile operator 32 MW with administrative 36 MW |
| 12 | Colt DCS Paris 4 | planning / new_building | Conflicting **9.6–12 MW IT**, building | General high-load cooling **capability C**; deployment unknown | Colocation **C** | Reconcile operator 9.6 MW with administrative 12 MW |
| 13 | Colt DCS Paris 5 and Paris 6 Les Ulis Development | planning / new_campus | **55 MW IT**, combined campus; no building split | Compute, racks, and site cooling deployment **U** | Colocation **C** | Paris 5/6 allocation is prohibited without evidence |
| 14 | Colt DCS Paris Expansion Programme | planning / expansion | **170 MW facility/programme**; not clean incremental IT | Hybrid/direct-liquid cooling and zero-water-waste **capabilities C** | Colocation, enterprise-private **C** | Site allocation, endpoint, and hardware unknown |
| 15 | CyrusOne PAR1 Wissous AWS Dedicated Data Center Expansion | permitted / expansion | **27 MW IT**, building; 4.5/6.9/15.6 MW phases are nested | Compute, rack density, and cooling deployment **U** | Cloud **C** | Cooling and AWS hardware undisclosed |
| 16 | DATA4 Escaudain Campus | planning / new_campus | **700 MW facility**, campus; IT/estimate unknown | Compute, rack, and cooling deployment **U** | Cloud **C**; AI training/inference **I** | Electrical semantics and technical design |
| 17 | DATA4 PAR3 Nozay Campus | planning / new_campus | **250 MW facility**, campus; IT/estimate unknown | Nearly 200,000-GPU future housing **capability C**, not deployment; model/density unknown | Cloud, sovereign cloud **C**; AI training/inference **I** | Typed IT power and installed hardware absent |
| 18 | Data Hills Aulnay-sous-Bois Data Center | permitted / new_campus | **200 MW average / 240 MW maximum facility**, **240 MW grid**; **160–200 MW estimated IT** | Rooftop refrigeration **capability C**; compute deployment unknown | **U** | Canonical 240 MW IT interpretation needs review; no tenant/hardware |
| 19 | Datavest Capital Mâcon Data Center | planning / new_building | **20 MW phase / 60 MW campus facility** from supporting report; IT/grid unknown | AI-ready/immersion options **capability I**, not Mâcon commitments | Cloud, AI training/inference **I** | No primary technical, permit, grid, tenant, or hardware source |
| 20 | Digital Realty Dugny Digital Hub | under_construction / new_campus | **176 MW IT**, campus | AI-infrastructure platform **capability C**; no hardware/cooling deployment | Sovereign cloud **C**; colocation **I** | No allocation to PAR15/PAR16/PAR17 or named tenant |
| 21 | Digital Realty MRS5 | planning / new_building | **22 MW IT**, building | N+1 cooling **capability C**; medium, density, and hardware unknown | Colocation **C** | Energized load, commissioning, and tenant hardware |
| 22 | Digital Realty MRS6 | planning / new_building | **50 MW IT**, building | Compute and cooling deployment **U** | Cloud, sovereign cloud **C** | Tenant, installed IT, racks, and cooling topology |
| 23 | Digital Realty PAR15 | permitted / new_building | **176 MW IT applies to parent campus**, not PAR15; building IT/estimate unknown | Campus AI capability does not prove PAR15 deployment | Sovereign cloud **C** at campus; colocation **I** | No PAR15 power allocation or tenant |
| 24 | Eclairion Bessé-sur-Braye Data Center | planning / new_campus | Conflicting **75/335 MW facility**, campus; IT/grid/estimate unknown | GPU hosting, >100 kW racks, immersion/direct-to-chip **capabilities I**, portfolio-derived | AI training/inference, HPC, colocation, sovereign cloud **I** | Resolve operator capacity conflict and site-specific design |
| 25 | Eclairion La Maxe Data Center | planning / new_campus | **250 MW facility**, campus; IT/grid/estimate unknown | GPU hosting, >100 kW racks, immersion/direct-to-chip **capabilities I** | AI training/inference, HPC, colocation, sovereign cloud **I** | Site PUE, grid, tenant, model, racks, and cooling choice |
| 26 | Eclairion Richemont Data Center | planning / new_campus | **150 MW facility**, campus; IT/grid/estimate unknown | GPU hosting, >100 kW racks, immersion/direct-to-chip **capabilities I** | AI training/inference, HPC, colocation, sovereign cloud **I** | Site PUE, grid, tenant, model, racks, and cooling choice |
| 27 | Equinix PA12x | under_construction / new_building | IT/facility/grid/estimate **unknown**; incompatible third-party figures excluded | xScale hyperscale **capability C**; hardware/cooling deployment unknown | Colocation **C**; cloud **I** | Power and opening confirmation after passed Q2 2026 target |
| 28 | Equinix PA14 Phase 1 | under_construction / new_building | All MW metrics **unknown**; cabinet count not converted | Compute, rack density, and cooling deployment **U** | Colocation **C** | Phase power and tenant hardware |
| 29 | Equinix PA14 Phase 2 | under_construction / expansion | All MW metrics **unknown**; cabinet count not converted | Compute, rack density, and cooling deployment **U** | Colocation **C** | Phase power and inconsistent public schedule |
| 30 | Equinix PA16 Argenteuil | permitted / new_building | **55 MW grid**, building; **240 MW grid**, multi-project programme; IT/estimate unknown | Heat recovery/PUE design **capability C**; hardware deployment unknown | Colocation **I** | Connection-scope discrepancy and tenant compute |
| 31 | Fluidstack France AI Supercomputer Programme | announced / expansion | Historical 1 GW supercomputer envelope not safely typed; all power metrics **unknown** | Historical AI-supercomputer **capability C**; no deployment | AI training **I** | Sponsor withdrawal requires status review; no site survives |
| 32 | GazelEnergie Saint-Avold Data Center | announced / new_campus | **300 MW facility**, eventual campus ceiling; IT/grid/estimate unknown | Platform, hardware, racks, and cooling **U** | **U** | No selected operator, permit, grid agreement, or design |
| 33 | Goodman PAR01 Tremblay Data Centre | site_preparation / new_campus | **72 MW IT** and **105 MW grid**, campus | Hyperscale/cloud/AI-ready **capability I**; cooling and hardware unknown | Cloud, AI training/inference **I** | Tenant, compute, cooling, and proof of data-hall construction |
| 34 | Goodman PAR02 Building A | under_construction / new_building | **54 MW IT**, building | Waterless cooling **capability C**; hardware and density unknown | Cloud, AI training/inference **I** | Building facility/grid allocation, tenant, and commissioning |
| 35 | Goodman PAR02 Building B | permitted / new_building | **54 MW IT**, building | Waterless cooling **capability C**; hardware and density unknown | Cloud, AI training/inference **I** | Building facility/grid allocation, tenant, and commissioning |
| 36 | Google Ozans-Châteauroux Data Center Campus | planning / new_campus | IT/facility/grid/estimate **unknown**; voltage is not MW | Google campus **capability C**; TPU/GPU/CPU and cooling deployment unknown | Cloud **I**; AI and other workloads **U** | Consultation MW, hardware, cooling, and delivery schedule |
| 37 | ITrium 1 Jouy-en-Josas | under_construction / new_building | **1 MW IT**, building, supporting trade evidence | Reported **1,000-server deployment C** without vendor/model; immersion cooling/heat recovery **capability C** | AI training/inference, HPC, sovereign cloud **I** | Primary fleet/power sheet, chip types, grid, racks, commissioning |
| 38 | Icade Rungis Data Center | permitted / new_campus | **84 MW IT** and **130 MW grid**, campus; temporary 15 MW phase is nested | Non-evaporative heat rejection and hyperscale shell **capabilities C**; hardware unknown | Cloud, colocation **I** | Operator/JV partner, tenant, hardware, racks |
| 39 | Microsoft Marseille Existing Cloud and AI Infrastructure Expansion | announced / expansion | All site power metrics **unknown** | Azure platform **capability C**; national 25,000-GPU target **capability I**, unallocated | Cloud **C**; AI training/inference **I** | Physical scope, MW, GPU allocation, and delivery |
| 40 | Microsoft Paris Existing Cloud and AI Infrastructure Expansion | announced / expansion | All site power metrics **unknown** | Azure platform **capability C**; national 25,000-GPU target **capability I**, unallocated | Cloud **C**; AI training/inference **I** | Campus scope, MW, GPU allocation, and delivery |
| 41 | Microsoft Petit-Landau–Hombourg Data Center Campus | planning / new_campus | IT/facility/grid/estimate **unknown**; annual energy and voltage not converted | National 25,000-GPU target **capability I**, unallocated; cooling unknown | Cloud, AI training/inference **I** | Typed MW, administrative decisions, site hardware, cooling |
| 42 | Mistral AI Bruyères-le-Châtel Compute Deployment | planning / expansion | **44 MW facility/powered capacity**, tenant; IT/grid/estimate unknown | Planned **13,800 NVIDIA GB300 GPU deployment C** and Grace Blackwell platform; installation unconfirmed; cooling unknown | AI training **C**; AI inference, sovereign cloud **I** | Commissioning, tenant IT load, racks, network, cooling |
| 43 | Mistral AI Fouju Compute Deployment | planning / expansion | **96 MW initial / 200 MW eventual IT**, tenant, nested in Fouju | Accelerator **capability I**; vendor, model, count, building, racks, cooling unknown | AI training/inference, sovereign cloud **I** | Procurement, building allocation, and deployment milestone |
| 44 | NTT Paris 1 Campus | under_construction / new_campus | **84 MW IT**, campus; first-building **36 MW is nested** | High-density N+1 cooling **capability C**; hardware deployment unknown | Colocation **C**; cloud **I** | Tenant hardware, racks, density, and commissioning |
| 45 | Nebius Béthune AI Data Center | under_construction / retrofit | **240 MW facility**, campus; IT/grid/estimate unknown | Liquid/high-capacity-air cooling **capability C**; NVIDIA GPU capability **I**, not a site order | AI training/inference **I** | Typed power, phase schedule, site GPU model/count |
| 46 | OpCore Montereau EDF Data Center | planning / new_campus | **700 MW grid pre-reservation**, campus; facility imprecise, IT/estimate unknown | Hyperscale AI platform **capability C**; hardware/cooling unknown | AI training/inference, HPC, sovereign cloud **I** | Contracted grid, exact facility/IT power, tenant and design |
| 47 | Penta Infra Lyon Saint-Priest Data Center | planning / new_building | **23 MW grid**, building; IT/estimate unknown | Hardware, racks, density, and cooling deployment **U** | Colocation **C** | IT boundary and operator technical sheet |
| 48 | Prologis Tremblay-en-France Data Center | planning / retrofit | **30 MW IT** and **45 MW requested grid**, building | Platform, hardware, racks, and cooling **U** | **U** | Property still marketed as warehouse; permit/operator/tenant absent |
| 49 | Pôle Image Bry-Villiers Data Center | planning / new_building | All power metrics **unknown**; area not converted | Hardware, racks, and cooling **U** | Enterprise-private/audiovisual **I** | Current independent lot scope, operator, power, and design |
| 50 | Segro Bonneuil-sur-Marne Data Center | permitted / new_building | **70 MW facility**; **51.9–53.8 MW estimated IT**, building | Refrigerant cooling/buffer tanks **capability C**; compute unknown | **U** | Declared IT/grid, tenant, hardware, racks |
| 51 | Sesterce SoftBank Bosquel AI Campus | planning / new_campus | **1,000 MW facility**, campus; **240 MW phase / 1,000 MW campus grid**; IT/estimate unknown | GPU hosting **capability I**; cooling/design/hardware unknown | AI training/inference, HPC, sovereign cloud **I** | Site IT semantics, permits, hardware, cooling, schedule |
| 52 | SoftBank Bouchain AI Data Center | planning / new_campus | **400 MW facility**, campus; IT/grid/estimate unknown | Compute platform and cooling **U** | AI training/inference **I** | Lease/due diligence, grid, permits, tenant, hardware |
| 53 | SoftBank France AI Data Center Programme | announced / expansion | **5,000 MW facility programme**, with nested **3,100 MW first phase**; IT/grid/estimate unknown | AI/HPC platform **capability C**; hardware/cooling undisclosed | AI training/inference, HPC **I** | Site allocation and electrical semantics |
| 54 | SoftBank Loon-Plage AI Data Center | planning / new_campus | All site power metrics **unknown**; no residual from programme totals | Compute and cooling **U** | AI training/inference **I** | Primary site capacity, grid/land instrument, design |
| 55 | Telehouse Cezanne Les Pennes-Mirabeau Campus | permitted / new_campus | **6 MW IT declared per building**; **48 MW estimated campus IT** from 8 × 6 MW; **50 MW facility** claim is semantically ambiguous | Rooftop cooling/air treatment **capability C**; hardware deployment unknown | Colocation **C** | Operator-declared campus total, customer hardware, rack density |
| 56 | Thésée Aubergenville Campus | planning / expansion | Conflicting **33–50 MW IT**, campus; not summed | Air/water cooling for next building **capability C**; hardware unknown | Colocation **C**; sovereign cloud **I** | Reconcile capacity scope; primary technical/tenant evidence |
| 57 | Vantage Bordeaux Region Campus | planning / new_campus | **400 MW grid**, campus, with nested **120 MW phase**; IT/estimate unknown | Hardware, racks, density, and cooling deployment **U** | Cloud, colocation **C**; AI training/inference **I** | IT power, tenant, hardware, cooling |
| 58 | evroc Mougins AI Factory | under_construction / new_campus | **96 MW facility**, campus; IT/grid/estimate unknown | Up-to-**50,000-GPU capability C**, not deployment; liquid cooling **capability I**; Mougins density unknown | Cloud, sovereign cloud **C**; AI training/inference **I** | Installed GPU/model, site cooling/density, commissioning |

## Hardware, rack, and cooling conclusions

### Deployment evidence

Only two projects contain non-unknown `deployment` assertions:

1. **Mistral AI Bruyères-le-Châtel** — a financed, planned deployment of **13,800 NVIDIA
   GB300 GPUs** and NVIDIA Grace Blackwell infrastructure. This is the only site-specific
   accelerator claim with both model and quantity. It is not evidence that the equipment is
   installed, accepted, commissioned, or serving workloads.
2. **ITrium 1** — supporting reporting describes a **1,000-server installation**. The batch marks
   the platform deployment as confirmed at lower confidence, while CPU, GPU, TPU, FPGA, ASIC,
   vendor, model, rack count, and rack density remain unknown.

All other positive hardware statements are capabilities or inferences. In particular:

- evroc Mougins is designed for up to **50,000 GPUs**, not shown with 50,000 installed GPUs;
- DATA4 PAR3 plans capacity to house nearly **200,000 GPUs**, with no installed count, vendor, or
  model;
- Microsoft's target of up to **25,000 advanced GPUs** is France-wide and cannot be allocated to
  Paris, Marseille, or Petit-Landau;
- Nebius's NVIDIA partnership is operator-wide and does not establish a Béthune order;
- NVIDIA participation in Campus AI does not establish a Fouju hardware deployment; and
- Mistral Fouju, Sesterce, and Éclairion support accelerator-oriented use but publish no
  site-specific installed fleet.

No site-specific TPU, FPGA, or ASIC deployment was found. No defensible site-specific rack-density
number was found either: portfolio maximums and another country's facility specifications remain
capabilities and are not transferred to French sites. Cooling evidence is more common—waterless,
air, refrigerant, immersion, direct-to-chip, liquid, heat-recovery, and hybrid designs appear—but
it usually describes future facility capability, not populated racks or a deployed accelerator
architecture.

## Anti-double-count ledger

The [scope ledger](project_intelligence_scope_families_2026-07-28.md) assigns every project exactly
once across six overlap families or the standalone set.

| Family | Projects | Rule in the analytical aggregate |
| --- | ---: | --- |
| Campus AI network, Fouju campus, phase, buildings, and tenant | 7 | `unresolved`: exclude the entire family from the simple aggregate |
| SoftBank programme and three named first-phase sites | 4 | `exclude_parent`: retain Bosquel, Bouchain, and Loon-Plage; exclude programme parent |
| Colt Paris programme and five facilities | 5 | `exclude_parent`: retain Paris 2, 3, 4, and the combined Paris 5/6 record |
| Digital Realty Dugny and PAR15 | 2 | `exclude_children`: retain the Dugny campus; exclude PAR15 |
| AWS Paris programme and CyrusOne PAR1 | 2 | `unresolved`: exclude both until programme inclusion is proven or rejected |
| Microsoft France package scopes | 3 | `unresolved`: exclude all three from the simple aggregate |

Sibling records that are locally documented as distinct scopes are not merged merely because they
share an operator or municipality. Programme, campus, building, phase, tenant, expansion, facility,
grid, and IT figures remain separate unless evidence establishes an additive boundary.

## Conservative non-overlapping IT aggregate

### Boundary

The analytical set contains **42 projects**:

- the 35 standalone records, less the withdrawn Fluidstack programme: 34;
- the three site children of the SoftBank `exclude_parent` family;
- the four site/building children of the Colt `exclude_parent` family; and
- the Dugny campus parent from the Digital Realty `exclude_children` family.

It excludes all 12 projects in the three unresolved families, the two excluded programme parents,
PAR15, and Fluidstack. For each selected project, the calculation uses at most one non-overlapping
parent-scope IT value. Conflicting declared values form a range. Facility and grid values do not
enter the IT subtotal. Twenty-two of the 42 selected projects still have no numeric IT contribution.

### Declared IT layer

| Selected project | Included IT MW | Treatment |
| --- | ---: | --- |
| BXIA Bordeaux-Lac | 250.0 | Campus claim from secondary reporting; isolated as the weakest large contribution |
| CloudHQ CDG | 150.0 | Campus critical IT total; rounded building values not re-summed |
| Digital Realty MRS5 | 22.0 | Building IT |
| Digital Realty MRS6 | 50.0 | Building IT |
| Goodman PAR01 | 72.0 | Campus IT |
| Goodman PAR02 Building A | 54.0 | Building IT |
| Goodman PAR02 Building B | 54.0 | Distinct building IT |
| Icade Rungis | 84.0 | Campus IT |
| ITrium 1 | 1.0 | Lower-confidence supporting IT claim |
| NTT Paris 1 | 84.0 | Campus total; the 36 MW first building is not added |
| Prologis Tremblay | 30.0 | Building IT stated in the administrative record |
| Thésée Aubergenville | 33.0–50.0 | Unresolved current-source scope conflict |
| Colt Paris 2 | 40.0 | Building IT |
| Colt Paris 3 | 32.0–36.0 | Operator/administrative conflict |
| Colt Paris 4 | 9.6–12.0 | Operator/administrative conflict |
| Colt Paris 5 and 6 | 55.0 | Combined campus IT; no building split |
| Digital Realty Dugny | 176.0 | Campus parent; PAR15 excluded |
| **Declared IT subtotal** | **1,196.6–1,220.0** | Claims/design values, not operating load |

### Estimated IT layer

| Selected project | Estimated IT MW | Reproducible method |
| --- | ---: | --- |
| Data Hills Aulnay-sous-Bois | 160.0–200.0 | 240 MW facility maximum divided by site PUE range 1.50–1.20 |
| Segro Bonneuil-sur-Marne | 51.9–53.8 | 70 MW facility power divided by site PUE 1.35–1.30 |
| Telehouse Cezanne | 48.0 | Eight documented buildings × 6 MW IT per building |
| **Estimated IT subtotal** | **259.9–301.8** | Analytical estimates, kept separate from declarations |

The combined analytical range is therefore **1,456.5–1,521.8 MW**. This describes scoped future
claims and designs in a selected pipeline boundary. It is not current consumption, commissioned
IT, energized grid demand, or total French data-center capacity. It omits valid but untyped
facility/grid envelopes and intentionally excludes unresolved families, so it should not be used
as a market-total forecast.

## Status and evidence review queue

1. **Fluidstack France AI Supercomputer Programme** — review `announced` to `cancelled` or another
   evidenced state after obtaining direct sponsor/government confirmation; keep it excluded now.
2. **Mistral Bruyères-le-Châtel** — the Q2 2026 operation target passed without a primary
   commissioning notice. Verify hardware delivery, acceptance, energized tenant load, and service
   availability before changing status or calling the GB300 fleet installed.
3. **Equinix PA12x** — the published Q2 2026 expansion target passed without an opening notice.
   Check commissioning and available-capacity evidence.
4. **evroc Mougins** — the original 2025 completion target passed, while the current operator page
   still says the site is being built. Seek dated commissioning or capacity-availability evidence.
5. **Campus AI Fouju / Phase 1** — site preparation is supported, but the reviewed evidence did not
   establish final permits, inquiry conclusions, environmental authorization, or project-specific
   data-hall construction.
6. **Microsoft Petit-Landau–Hombourg** — recheck commissioner conclusions, permit/environmental
   decisions, RTE instruments, and PLU decisions after the inquiry.
7. **Prologis Tremblay** — the current property listing still markets a warehouse. Require a later
   data-center permit, operator/tenant announcement, or construction start before advancing status.
8. **Data Hills** — manually review the canonical 240 MW IT claim. The primary research batch types
   240 MW as maximum facility demand and grid connection, with 160–200 MW only as estimated IT.

## Recommended next phase

1. **Manual acceptance before promotion.** Review every non-unknown finding against its cited
   source, starting with status-changing evidence, secondary-only power claims, declared conflicts,
   and the three estimates. Do not bulk-import the research JSON directly.
2. **Resolve scope families first.** Promote a parent/child/tenant relation model or an explicit
   aggregation-exclusion mechanism before importing nested Fouju, SoftBank, Colt, Dugny, AWS, or
   Microsoft claims.
3. **Map power semantics deliberately.** Add or map canonical claim fields for IT, facility, grid,
   and estimated IT without overwriting older claims. Preserve phase, building, tenant, programme,
   conflict, and estimate-method provenance.
4. **Promote compute as structured evidence.** Keep `capability` separate from `deployment`, retain
   vendor/model/quantity/lifecycle, and require installation or commissioning evidence before
   presenting planned hardware as active.
5. **Create a review queue, not automatic status mutation.** Fluidstack, Mistral Bruyères, PA12x,
   evroc, Fouju, Petit-Landau, Prologis, and Data Hills each need a named manual decision and source
   check.
6. **Re-run validation and reporting after accepted changes.** Preserve the frozen cohort and batch
   artifacts as an audit snapshot; generate a new dated cohort rather than editing this one in
   place.
