# AI and hyperscale project intelligence batch

Research cutoff: **2026-07-28**
Batch: `ai_hyperscale_2026-07-28`
Coverage: **22 projects** from the frozen 58-project research cohort.

This report is a readable companion to `ai_hyperscale_2026-07-28.json`. The JSON file is the authoritative machine-readable artifact and contains every finding, source, confidence score, negative search, and next trigger.

## Executive findings

- Only one reviewed record contains a site-specific, model-specific planned hardware deployment: **Mistral AI at Bruyères-le-Châtel**, with financing communications naming **13,800 NVIDIA GB300 GPUs** and Grace Blackwell infrastructure. This is a financed plan; installation and commissioning are not independently confirmed.
- **evroc Mougins** publishes a **design capacity of up to 50,000 GPUs**. This is capability, not an installed count; vendor and model are not disclosed.
- Microsoft publishes a France-wide target of up to **25,000 advanced GPUs**, but none can be allocated to Paris, Marseille, or Petit-Landau from current evidence.
- NVIDIA participation in Campus AI and global NVIDIA partnerships involving Nebius are not treated as proof of site deployment.
- Programme, campus, phase, building, tenant, facility, IT, and grid figures remain separate. Nested figures must never be added together.
- Fluidstack's historical French 1 GW proposal remains `announced` to preserve the frozen cohort status, but March 2026 reporting says Fluidstack withdrew. The status should be reviewed for cancellation before operational use.
- The strongest project-level power evidence is administrative or grid evidence at Fouju. Several headline figures elsewhere are only unlabeled data-center or compute-capacity envelopes and are not converted to IT power.

## Project-by-project synthesis

| Project | Status / scope | Defensible power finding | Compute and workload finding | Main unresolved issue |
|---|---|---|---|---|
| AWS Paris Region Cloud Infrastructure Expansion Programme | announced / expansion | No Paris MW allocation | AWS cloud capability confirmed; general cloud confirmed; AI training and inference inferred | Site list, power, hardware, schedule |
| Campus AI France Network Programme | announced / programme expansion | No typed MW; the published 3 GW is compute capacity and is not mapped to IT, facility, or grid power | National AI-factory network; AI training, inference, sovereign cloud | Site allocation and technical meaning of 3 GW |
| Fluidstack France AI Supercomputer Programme | announced / programme expansion | No typed current MW; historical 1 GW supercomputer capacity excluded | Historical AI-supercomputer proposal, no deployed hardware | Withdrawal suggests cancellation; no surviving operator plan |
| GazelEnergie Saint-Avold Data Center | announced / new campus | 300 MW eventual campus envelope, facility category, secondary report | Operator, platform, and workload unknown | Primary project dossier and electrical scope |
| Microsoft Marseille expansion | announced / expansion | No site MW | Azure/cloud expansion confirmed; France-wide GPU capability only; cloud plus inferred AI | Site GPU allocation and delivery |
| Microsoft Paris expansion | announced / expansion | No site MW | Azure/cloud expansion confirmed; France-wide GPU capability only; cloud plus inferred AI | Site GPU allocation and delivery |
| SoftBank France AI Data Center Programme | announced / programme expansion | 5,000 MW programme envelope; nested 3,100 MW first phase; both facility | AI infrastructure confirmed; training, inference and HPC inferred | Site split, electrical semantics, hardware |
| BXIA Bordeaux-Lac AI Campus | planning / new campus | 250 MW IT reported by trade press; not independently confirmed; 380 MW “available power” not typed as grid | Sovereign AI campus inferred; closed-loop cooling reported | Primary developer and grid documents |
| Campus AI Fouju Campus | planning / new campus | 848 MW IT design; 1,200 MW electrical demand; 1,400 MW eventual facility/grid envelopes; nested 240 and 700 MW phase connections | AI campus confirmed; no campus-wide chip inventory; DC1 water-free only | Building allocation, later cooling, commissioning sequence |
| Campus AI Fouju DC1 | planning / new building | 80 MW IT; 130 MW connection | Water-free cooling confirmed; hardware and workload unknown | Technical cooling design and tenant |
| Campus AI Fouju DC2 | planning / new building | 48–96 MW IT range | Cooling, hardware, and workload unknown | Exact IT value, cooling, tenant |
| Campus AI Fouju DC4 | planning / new building | 48–96 MW IT range | Cooling, hardware, and workload unknown | Exact IT value, cooling, tenant |
| Campus AI Fouju Phase 1 | site preparation / phase | 700 MW grid connection; no phase IT figure | AI uses inferred; cooling varies by building | Phase IT allocation and energization milestones |
| Google Ozans-Châteauroux Campus | planning / new campus | No MW; 225/400 kV references are not power values | Google data-center capability; general cloud inferred | Operator capacity, hardware, cooling, schedule |
| Microsoft Petit-Landau–Hombourg Campus | planning / new campus | No MW; annual energy and 225 kV are not converted | France-wide GPU capability only; cloud plus inferred AI | Site GPU count and actual power design |
| Mistral AI Bruyères-le-Châtel | planning / tenant expansion | 44 MW “powered capacity”, recorded as tenant facility power | Planned 13,800 NVIDIA GB300 / Grace Blackwell deployment; training, inference, sovereign cloud | Installation, commissioning, cooling and go-live |
| Mistral AI Fouju | planning / tenant expansion | 96 MW initial IT, nested within up to 200 MW IT | Accelerator capability inferred; no vendor, model, count, order, or building assignment | Hardware contract and tenant location |
| Nebius Béthune | under construction / retrofit | 240 MW campus envelope, facility | Liquid plus high-capacity air cooling confirmed; NVIDIA capability inferred, not a Béthune deployment | Power semantics, hardware order, phase schedule |
| Sesterce SoftBank Bosquel | planning / new campus | 1,000 MW campus facility envelope; nested 240 MW initial grid phase and 1,000 MW grid reservation | GPU capability inferred; AI, HPC and sovereign uses | Hardware, cooling, phase-to-campus allocation |
| SoftBank Bouchain | planning / new campus | 400 MW facility envelope | AI training and inference inferred; no site hardware | Grid scope, hardware, cooling, schedule |
| SoftBank Loon-Plage | planning / new campus | No site MW; no residual derived from programme totals | AI training and inference inferred; no site hardware | Primary site announcement and all technical scope |
| evroc Mougins AI Factory | under construction / new campus | 96 MW facility envelope | Up-to-50,000-GPU design capability; operator-wide liquid cooling inferred; AI, cloud and sovereign uses | Installed count, model, Mougins cooling and density |

## Power hierarchy and non-additivity

Power values were retained only with an explicit metric and scope. They are intentionally not normalized through PUE assumptions or subtraction of overlapping envelopes.

### Fouju

- Campus design: 848 MW IT.
- Campus electrical demand: approximately 1,200 MW facility power.
- Eventual campus envelopes: 1,400 MW facility and 1,400 MW grid connection.
- Phase connections: 240 MW and 700 MW, nested in the eventual connection.
- Phase 1: 700 MW grid connection, not an IT-power value.
- DC1: 80 MW IT and 130 MW connection.
- DC2 and DC4: each stated as a 48–96 MW IT range.
- Mistral tenant: 96 MW initial IT, potentially up to 200 MW, nested within campus capacity.

### SoftBank

- France programme: 5 GW data-center capacity.
- First programme phase: 3.1 GW, nested within the 5 GW programme.
- Bosquel: 1 GW facility envelope; 240 MW initial grid phase; 1 GW grid pre-reservation context.
- Bouchain: 400 MW facility envelope.
- Loon-Plage: no project MW found. No residual capacity is calculated from programme totals.

### Ambiguous capacity claims

- Campus AI network's 3 GW and Fluidstack's historical 1 GW are described as compute/supercomputer capacity without enough evidence to classify them as IT, facility, or grid power.
- BXIA's 380 MW “power available” claim lacks sufficient grid-connection semantics.
- Petit-Landau's annual energy and voltage references and Google's voltage references are not converted into MW.

## Hardware evidence boundary

`deployment` is reserved for site-specific hardware evidence. The batch therefore records:

- Mistral Bruyères-le-Châtel: confirmed financed plan for 13,800 NVIDIA GB300 GPUs and Grace Blackwell infrastructure. Delivery and commissioning remain open.
- evroc Mougins: confirmed design capability up to 50,000 GPUs, not deployment.
- Microsoft France: national capability up to 25,000 GPUs, not a Paris, Marseille, or Petit-Landau allocation.
- Mistral Fouju: accelerator capability inferred from the tenant's AI-compute purpose, with no site hardware contract disclosed.
- Nebius Béthune: NVIDIA capability inferred from an operator-wide partnership, not from a Béthune order.
- Sesterce Bosquel: GPU capability inferred from Sesterce's general business, not from a site deployment.

No TPU, FPGA, ASIC, CPU model, or defensible site rack-density value was found for this batch. The >150 kW/rack figure on evroc's website applies to Arlandastad, Sweden, and is explicitly excluded from Mougins.

## Priority evidence gaps and triggers

| Cluster | Negative searches completed | Next trigger |
|---|---|---|
| AWS Paris | Operator announcements reviewed for Paris MW, hardware, site allocation and delivery | AWS planning/grid filing or site-level operator disclosure |
| Campus AI network | MGX and partner releases reviewed for site split and definition of 3 GW | Network technical annex or per-site capacity table |
| Fluidstack France | Current operator material plus withdrawal reporting reviewed | Formal operator/government cancellation or replacement announcement |
| Microsoft France | Operator announcement and Petit-Landau administration reviewed for site GPU splits | Site design filing, GPU procurement, energization notice |
| Fouju | MRAe, RTE, public-inquiry and project-owner material reviewed by campus, phase, building and tenant | Building permits, connection milestones, tenant hardware orders |
| Google Ozans | CNDP and local-government pages reviewed for capacity and compute | Debate dossier, RTE connection specification, operator design filing |
| SoftBank sites | Programme/operator, EDF, Sesterce, RTE and planning material reviewed | Site technical dossiers and binding grid contracts |
| BXIA | Trade reporting reviewed; no primary developer or grid specification found | Developer filing, environmental review or RTE documentation |
| Nebius Béthune | Operator/partner material reviewed for chip model, count and phasing | Procurement disclosure or construction/energization milestone |
| evroc Mougins | Operator launch and current design pages reviewed | Commissioning disclosure with installed GPU and cooling specifications |

Every project has project-specific `gaps` entries in the JSON, including the precise negative searches, cutoff date, and next trigger.

## Principal sources

Primary/operator/administrative evidence was preferred. Key sources include:

- [AWS long-term investment in France](https://aws.amazon.com/fr/blogs/france/amazon-web-services-investit-en-france-sur-le-long-terme) and [Amazon's 2026 France investment plan](https://www.aboutamazon.fr/amazon-annonce-un-plan-dinvestissement-de-plus-de-15-milliards-deuros-en-france-qui-creera-plus-de-7-000-emplois-en-cdi).
- [MGX: 3 GW Campus AI network](https://www.mgx.ae/news-insights/bpifrance-mistral-and-mgx-expand-campus-ai-across-france-deliver-3-gw-network-ai).
- [Microsoft France infrastructure investment](https://news.microsoft.com/fr-fr/2024/05/13/microsoft-annonce-son-investissement-en-france-le-plus-important-a-ce-jour-pour-accelerer-ladoption-de-lia-les-competences-et-linnovation/).
- [Bpifrance: Fouju joint venture](https://presse.bpifrance.fr/mgx-bpifrance-mistral-ai-et-nvidia-annoncent-la-creation-dune-joint-venture-pour-developper-en-france-le-plus-grand-campus-ia-deurope?lang=fra), [RTE connection contract](https://www.rte-france.com/actualites/campus-ia-rte-signent-contrat-raccordement-accelere-campus-infrastructures-numeriques), [MRAe opinion](https://www.seine-et-marne.gouv.fr/contenu/telechargement/71752/584548/file/2026%2004%2008%20Avis%20MRAe.pdf), and [Campus AI public inquiry](https://www.cnce.fr/procedure/3097).
- [Bpifrance: Mistral Fouju allocation](https://presse.bpifrance.fr/mistral-securise-jusqua-200-mw-de-capacite-de-calcul-avec-campus-ai-en-france?lang=fra).
- [CNDP: Google Ozans-Châteauroux](https://www.debatpublic.fr/data-center-ozans-chateauroux-de-google-et-son-raccordement-electrique-8996).
- [MRAe Grand Est: Petit-Landau–Hombourg](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/20260319-cp-mrae-grand-est.pdf).
- [Mistral financing announcement](https://www.linkedin.com/posts/mistralai_weve-announced-today-our-first-debt-financing-activity-7444301546013622272-we3w) and [BNP Paribas CIB infrastructure description](https://www.linkedin.com/posts/activity-7444401927817330688-XYxn).
- [Inflect: Nebius/Azur Béthune engineering](https://inflect.com/blog/france-ai-data-center-investment-inside-the-nebius-azur-datacenters-and-inflect-240mw-deal) and [Nebius/NVIDIA global partnership](https://nebius.com/newsroom/nvidia-and-nebius-partner-to-scale-full-stack-ai-cloud).
- [SoftBank France programme](https://group.softbank/en/news/press/20260531_0), [SoftBank/Sesterce Bosquel](https://group.softbank/en/news/press/20260531), [EDF Bouchain selection](https://www.edf.fr/en/the-edf-group/dedicated-sections/journalists/all-press-releases/edf-selects-softbank-group-as-preferred-bidder-for-the-development-of-a-large-scale-data-center-at-its-bouchain-site), and [RTE suitable-site pre-reservations](https://www.services-rte.com/en/news/pre-reservation-of-capacity-on-four-suitable-sites.html).
- [evroc Mougins announcement](https://evroc.com/news/evroc-mougins-datacenter) and [evroc data-center design page](https://evroc.com/data-centers/).

Secondary reporting is used only where no adequate primary publication was located, and is explicitly marked in the JSON. This applies notably to the GazelEnergie headline envelope, BXIA details, and Fluidstack withdrawal reporting.

## Method

- Evidence was collected from current web sources and reconciled against the existing project identities without modifying the database.
- `declared` means the number is explicitly stated by a source; it does not imply independent verification.
- `estimated` is used only for a documented estimation method. No PUE-based residual estimates are introduced here.
- `inferred` means the conclusion follows from project context but is not stated as a site-specific fact.
- `unknown` findings have confidence `0.0` and preserve the exact missing evidence.
- Older contradictory claims are retained as provenance rather than overwritten.
