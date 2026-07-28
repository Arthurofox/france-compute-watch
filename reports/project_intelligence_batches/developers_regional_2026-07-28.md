# Developer and Regional Project Intelligence — 15 Projects

Research cutoff: **2026-07-28**
Machine-readable companion: `reports/project_intelligence_batches/developers_regional_2026-07-28.json`

## Method and evidence boundary

This batch reviews the 15 assigned canonical projects against existing local claims and current web evidence. First-party operator/developer material and public administrative records are preferred; a second source family is used whenever one exists. Marketing capability is not treated as installed compute, intended use is not treated as an active tenant workload, and programme/campus numbers are never allocated residually to a building.

Power terms are deliberately separated:

- **IT power** is retained only when a source explicitly labels IT or critical IT load.
- **Facility power** covers whole-site electrical consumption or an untyped marketed site capacity.
- **Grid connection** covers secured, requested, contracted, pre-reserved, or documented connection capacity, with that qualification preserved.
- **Estimated IT power** is included only where a source supplies enough project-specific information for a transparent method. No generic PUE or arbitrary total-to-IT ratio is used.

Compute findings distinguish **capability** from **deployment**. CPU, GPU, TPU, FPGA, ASIC, vendors, models, rack counts, and rack density remain unknown unless explicitly disclosed. Workload labels are confirmed only by project-specific use evidence; AI-ready or high-density capability alone yields, at most, an inferred workload.

## Executive findings

| Project | Scope / status | Defensible power result | Compute and workload result |
| --- | --- | --- | --- |
| Data Hills Aulnay | `new_campus` / `permitted` | 240 MW grid and facility maximum; 200 MW average facility; estimated IT range 160–200 MW from project PUE | Rooftop refrigeration confirmed; workload and hardware unknown |
| Goodman PAR02 B | `new_building` / `permitted` | 54 MW IT building; no building-specific facility/grid allocation | Waterless cooling capability; cloud/AI only inferred |
| Icade Rungis | `new_campus` / `permitted` | 84 MW IT; 130 MW grid connection | Non-evaporative heat rejection; hyperscale platform, cloud/colocation inferred |
| SEGRO Bonneuil/Sucy | `new_building` / `permitted` | 70 MW facility; estimated 51.9–53.8 MW IT from project PUE | Refrigerant cooling and buffer tanks; workload unknown |
| Datavest Mâcon | `new_building` / `planning` | Reported 20 MW initial / 60 MW ultimate, semantics untyped | AI-ready and immersion are generic capabilities only |
| Éclairion Bessé-sur-Braye | `new_campus` / `planning` | Unresolved operator conflict: 335 MW versus 75 MW; both untyped | GPU/high-density/cooling capabilities inferred; AI/HPC/colocation intended use inferred |
| Éclairion La Maxe | `new_campus` / `planning` | 250 MW untyped facility capacity; no site grid MW | GPU/high-density/cooling capabilities and workloads inferred |
| Éclairion Richemont | `new_campus` / `planning` | 150 MW untyped facility capacity; no site grid MW | GPU/high-density/cooling capabilities and workloads inferred |
| OpCore Montereau | `new_campus` / `planning` | 700 MW RTE pre-reserved grid envelope; no IT conversion | Hyperscale AI-compute capability; workload subtypes inferred |
| Prologis Tremblay | `retrofit` / `planning` | Petitioner-stated 30 MW IT; 45 MW requested RTE connection | Existing warehouse still marketed; operator, hardware and workload unknown |
| Pôle Image Bry-Villiers | `new_building` / `planning` | No defensible MW | 30,130 m² component; audiovisual/private workload inferred, hardware unknown |
| Goodman PAR01 | `new_campus` / `site_preparation` | 72 MW IT; 105 MW secured/required connection | Powered hyperscale capability; cloud/AI inferred |
| CloudHQ CDG Lisses | `new_campus` / `under_construction` | 150 MW critical IT campus; two 74.4 MW buildings | Hyperscale capability; cloud/wholesale colocation inferred |
| Goodman PAR02 A | `new_building` / `under_construction` | 54 MW IT building; no building-specific facility/grid allocation | Waterless cooling capability; cloud/AI inferred |
| ITrium 1 | `new_building` / `under_construction` | Supporting report states 1 MW IT for 1,000 planned servers | Immersion confirmed; AI/HPC purpose inferred; chip types and rack density unknown |

## Project dossiers

### 1. Data Hills Aulnay-sous-Bois Data Center

**Power.** The project application states a **240 MW grid connection** through two underground 225 kV links. The MRAe separately states **1,753.62 GWh/year**, equivalent to **200 MW average whole-facility demand**, and **240 MW maximum whole-facility demand**. Its project PUE is 1.2 average and 1.5 maximum, supporting an analytical **160–200 MW estimated IT range** (`240 / 1.5` to `240 / 1.2`). This is not a developer-declared IT load. The existing canonical `240 MW IT` interpretation should therefore be reviewed.

**Compute and use.** Rooftop refrigeration groups are documented. No processor or accelerator type, vendor, server/rack count, rack density, or tenant is disclosed. The official use description covers general storage and processing of many data types; it does not commit the campus to AI, cloud, colocation, or HPC.

**Evidence.** [Data Hills application summary](https://www.seine-saint-denis.gouv.fr/contenu/telechargement/27277/218533/file/P1_RNT_DAPT_DAE_DataHills_20240712_v1.pdf), [MRAe opinion](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2025-02-12-aulnay-sous-bois_centre_de_donnees_data_hills_avis_adopte_-__1_.pdf), and [prefectural authorization dossier](https://www.seine-saint-denis.gouv.fr/Actions-de-l-Etat/Environnement-risques-et-nuisances/1-Installations-classees-pour-la-protection-de-l-environnement/Enquetes-et-consultations-du-public-en-cours/Enquetes-publiques/Dossiers-ICPE/Enquete-publique-centre-de-donnees-Data-Hills-a-Aulnay-sous-Bois).

**Negative research / gap.** Searches of the application, environmental opinion, authorization page, and current project identity did not locate a typed IT MW claim or project-specific hardware/workload commitment.

### 2. Goodman PAR02 Building B

**Power.** Goodman explicitly allocates **54 MW IT per building** within the two-building, 108 MW IT PAR02 campus. The same page gives campus-level power statements—160 MW secured and 200 MW capacity—but neither is allocated to Building B, so both remain excluded from this building record.

**Compute and use.** Waterless cooling is confirmed as a PAR02 design capability. No tenant fit-out, CPU/GPU/TPU/FPGA/ASIC vendor, rack count, or rack density is public. Goodman positions the campus for cloud/IT providers and cites AI demand at portfolio level; cloud and AI subtypes remain inferred, not confirmed workloads.

**Evidence.** [Goodman PAR02](https://fr.goodman.com/fr-fr/immobilier-dentreprise/nos-disponibilites/par02), [municipal PAR II A/B authorization acts](https://villeneuve-saint-georges.fr/l-actu-a-villeneuve/1969-autres-actes-reglementaires.html), and the [Goodman/CPP Investments partnership release](https://www.goodman.com/-/media/project/goodman/global/files/investor-centre/gmg-goodman-group/announcements/asx-announcements/2025/asx-release-cpp-investments-and-goodman-launch-a%2414-billion-european-data-centre-partnership.pdf).

**Negative research / gap.** No Building B-specific facility/grid MW, tenant, installed hardware, racks, or commissioning evidence was found. Campus power is not split residually.

### 3. Icade Rungis Data Center

**Power.** The MRAe explicitly distinguishes **84 MW dedicated to IT equipment** from the **130 MW grid connection**. A temporary 15 MW Enedis request relates to the first phase and is not added to the 130 MW full connection. Icade's later shorthand “130 MW hyperscale project” is therefore not reclassified as IT.

**Compute and use.** The administrative file confirms non-evaporative heat rejection to ambient air but not the equipment vendor. Icade describes a hyperscale powered-shell/co-operation model and says partner selection remains under study. General cloud and wholesale colocation are plausible but inferred; no tenant or installed compute is public.

**Evidence.** [MRAe Rungis opinion](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2025-05-07_rungis_94_projet_de_datacenter_dicade_delibere.pdf), [Icade 2025 annual integrated report](https://www.icade.fr/content/download/7119/file/rapport-annuel-int%C3%A9gr%C3%A9-2025.pdf), and [Val-de-Marne authorization page](https://www.val-de-marne.gouv.fr/Publications/Enquetes-publiques-et-concertations-prealables/Projet-de-centre-de-donnees-informatiques-datacenter-de-la-societe-ICADE-a-Rungis).

**Negative research / gap.** No operating/JV partner, tenant, processor/accelerator model, rack count, or rack density was found.

### 4. SEGRO Bonneuil-sur-Marne / Sucy-en-Brie Data Center

**Power.** The MRAe gives **70 MW forecast whole-facility consumption**. With the project's stated PUE of 1.35 and objective of 1.30, a transparent analytical range is **51.9–53.8 MW estimated IT**. No declared IT MW or grid connection MW was found.

**Compute and use.** The inquiry report confirms lower-energy refrigerant cooling and buffer tanks associated with the cooling groups. It does not name a coolant, vendor, compute fleet, rack count, density, tenant, or workload.

**Evidence.** [MRAe SEGRO opinion](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2025-04-28-bonneuil_sucy_en_brie_projet_dc_segro_avis_adopte_.pdf), [prefectural authorization dossier](https://www.val-de-marne.gouv.fr/Publications/Enquetes-publiques-et-concertations-prealables/Projet-de-centre-de-donnees-informatiques-datacenter-de-la-societe-SEGRO-a-Bonneuil-sur-Marne), and [public-inquiry report](https://www.val-de-marne.gouv.fr/contenu/telechargement/25777/197969/file/Rapport%20data%20Center%20Bonneuil-sur-marne.pdf).

**Negative research / gap.** No primary source exposed IT MW, connection MW, customer identity, accelerator deployment, or rack specification.

### 5. Datavest Capital Mâcon Data Center

**Power.** Supporting business reporting gives **20 MW initial** and **60 MW ultimate**, but labels both only as “power.” They are conservatively stored as untyped facility capacity, not IT or grid power. No site PUE exists for an IT estimate.

**Compute and use.** Datavest markets generic 20–200 MW modules, AI readiness, cloud-operator targeting, and optional partner-provided immersion cooling. None is a Mâcon-specific equipment commitment. Cloud and AI subtypes are low-confidence inferences.

**Evidence.** [Datavest Capital's current platform page](https://www.datavestcapital.com/) and [reporting on the Mâcon announcement](https://www.businessman.fr/information-veille-economique-actualite-entreprise-services/information-veille-economique-actualite-entreprise-immobilier/informatique-datavest-capital-va-investir-300-me-dans-un-centre-de-donnees-a-macon/766004).

**Negative research / gap.** Searches of Datavest, Mâcon/Mâconnais public pages, planning material, and current reporting did not locate a primary Mâcon technical sheet, permit, grid filing, tenant, hardware vendor, rack data, or committed cooling system.

### 6. Éclairion Bessé-sur-Braye Data Center

**Power.** Éclairion currently publishes conflicting values: the [French site page](https://eclairion.com/sites/besse-sur-braye) calls **335 MW** the final capacity, while the [English page](https://eclairion.com/en/sites/besse-sur-braye) and [portfolio page](https://eclairion.com/nos-sites) show **75 MW**. Neither value is typed as IT or grid power. Both are retained as conflicting facility-level marketed capacity; no preferred value or IT estimate is selected.

**Compute and use.** Éclairion's platform is designed for tenant-owned GPUs, immersion/direct-to-chip cooling, and racks above 100 kW. These are operator capabilities, not Bessé-specific deployments. AI training, AI inference, scientific HPC, high-density colocation, and sovereign-cloud use are inferred from the operating model and site purpose; no tenant or installed accelerator exists publicly.

**Evidence.** The two operator site pages above, [Éclairion's AI Factory FAQ](https://eclairion.com/en/faq), [platform overview](https://eclairion.com/en), and [Sarthe Numérique deliberations](https://sarthe-numerique.sarthe.fr/sites/default/files/documents_sarthe_numerique/D%C3%A9lib%C3%A9rations_CS_Sarthe%20Num%C3%A9rique_26.02.2026.pdf).

**Negative research / gap.** No site grid contract, PUE, tenant, GPU model/vendor, rack count, or final cooling selection was found. The 335/75 MW conflict remains unresolved at source.

### 7. Éclairion La Maxe Data Center

**Power.** Éclairion states **250 MW total capacity**, phased as 50 MW in Q4 2028 plus 200 MW by 2030. Because the value is not typed, it remains facility capacity. EDF's approximately 1 GW aggregate spans Montereau, La Maxe, and Richemont and cannot be allocated to La Maxe.

**Compute and use.** GPU hosting, racks above 100 kW, immersion, and direct-to-chip cooling are inferred site capabilities from the common Éclairion platform. AI training/inference, HPC, high-density colocation, and sovereign-cloud use are inferred intentions, not active deployments.

**Evidence.** [Éclairion La Maxe](https://eclairion.com/en/sites/la-maxe), [AI Factory FAQ](https://eclairion.com/en/faq), [platform overview](https://eclairion.com/en), and [EDF 2025 universal registration document](https://www.edf.fr/sites/groupe/files/2026-03/2026-03-31-edf-urd-2025.pdf).

**Negative research / gap.** No site-specific connection MW, PUE, tenant, accelerator vendor/model, rack count, or cooling selection was located.

### 8. Éclairion Richemont Data Center

**Power.** Éclairion states **150 MW on-site capacity** for Q2 2029, without IT/grid semantics. It remains facility capacity. EDF's three-site aggregate is not allocated to Richemont.

**Compute and use.** The same capability boundary as La Maxe applies: GPU hosting, high-density racks, immersion, and direct-to-chip are inferred from the platform, while AI/HPC/colocation/sovereign-cloud labels are inferred intended uses.

**Evidence.** [Éclairion Richemont](https://eclairion.com/en/sites/richemont), [AI Factory FAQ](https://eclairion.com/en/faq), [platform overview](https://eclairion.com/en), and [EDF 2025 universal registration document](https://www.edf.fr/sites/groupe/files/2026-03/2026-03-31-edf-urd-2025.pdf).

**Negative research / gap.** No site PUE, contracted connection MW, tenant, compute vendor/model, rack count, or final cooling design was found.

### 9. OpCore Montereau EDF Data Center

**Power.** RTE states **700 MW was pre-reserved** at the former Montereau power-station site under the fast-track process. RTE explicitly notes that pre-reserved capacity may differ from the capacity ultimately contracted; this is a grid envelope, not IT MW. EDF and OpCore disclose only “several hundred megawatts” for the facility. Without precise facility power or PUE, estimated IT remains null.

**Compute and use.** EDF/OpCore confirm a planned hyperscale strategic computing center supporting the AI sector and European digital sovereignty. They do not disclose CPU/GPU/TPU/FPGA/ASIC vendor or model, rack count/density, or cooling architecture. Training, inference, HPC, and sovereign-cloud workload labels remain inferred subtypes.

**Evidence.** [EDF/OpCore joint announcement](https://www.edf.fr/groupe-edf/espaces-dedies/journalistes/tous-les-communiques-de-presse/edf-et-opcore-s-engagent-pour-le-developpement-d-un-centre-de-donnees-de-grande-puissance-sur-le-site-de-l-ancienne-centrale-thermique-de-montereau-vallee-de-la-seine-seine-et-marne), [RTE fast-track pre-reservation](https://www.services-rte.com/en/news/pre-reservation-of-capacity-on-four-suitable-sites.html), and [EDF 2025 universal registration document](https://www.edf.fr/sites/groupe/files/2026-03/2026-03-31-edf-urd-2025.pdf).

**Negative research / gap.** Searches of EDF, OpCore, RTE, government fast-track material, and current project coverage found no exact IT MW, final contracted connection, PUE, tenant, hardware deployment, rack data, or cooling specification.

### 10. Prologis Tremblay-en-France Data Center

**Power.** The regional approval records the petitioner's explicit **30 MW IT estimate** and a **requested RTE connection limited to 45 MW**. The 30 MW claim is represented as declared IT because it is stated directly in the administrative record, not calculated by this study. The connection request is neither commissioned nor proof of final contracted capacity.

**Compute and use.** The current Prologis listing, updated 2026-07-08, still offers the 1981 building for short-term warehouse use. The data-center conversion therefore remains planning scope. No operator, tenant, compute platform, hardware vendor, rack count/density, cooling design, or workload is public.

**Evidence.** [Regional approval](https://www.prefectures-regions.gouv.fr/ile-de-france/irecontenu/telechargement/123225/913590/file/recueil-idf-036-2024-12-recueil-des-actes-administratifs-special%20du%2018.12.2024.pdf) and [current Prologis DC5 property listing](https://www.prologis.fr/en/properties/building/fr000558-prologis-park-paris-nord-ii-dc5).

**Negative research / gap.** No later permit, construction start, operator/tenant announcement, or technical design was found. The current warehouse listing is affirmative negative evidence against treating the retrofit as underway.

### 11. Pôle Image Bry-Villiers Data Center

**Power.** No IT, facility, grid, or estimable IT MW exists in the reviewed public record. The **30,130 m²** component area is not converted to power.

**Compute and use.** The MRAe identifies a data-center component within NEMOA's mixed Pôle Image programme but says its energy design remains insufficiently specified. Territorial material links the cluster to digital/audiovisual content storage and processing, supporting only an inferred enterprise-private/audiovisual use. All hardware and cooling fields remain unknown.

**Evidence.** [MRAe Pôle Image opinion](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2024-04-10_bry-villiers-sur-marne_94_projet_pole_image_avis_delibere.pdf), [Paris Est Marne & Bois proceedings](https://www.parisestmarnebois.fr/sites/default/files/2024-07/PV%20du%2022-04-2024.pdf), and [EPAMARNE project context](https://www.epamarne-epafrance.fr/actualites/pole-de-limage-du-son-et-de-la-photographie/).

**Negative research / gap.** No power, PUE, grid application, operator, tenant, compute vendor, racks, or cooling design was found. Later lot mergers leave the independent delivery scope of the original data-center lot insufficiently explicit.

### 12. Goodman PAR01 Tremblay Data Centre

**Power.** Goodman's current pipeline states **72 MW IT** and **105 MW secured power** for PAR01. The MRAe independently records a 105 MW connection requirement and a project PUE target of 1.3. The 105 MW figure is retained as grid connection, not facility or IT power.

**Compute and use.** The site is a powered hyperscale capability; neither the PUE nor general Goodman sustainability material identifies a site-specific cooling architecture. Cloud and AI workload subtypes remain inferred because no tenant or installed hardware is disclosed.

**Evidence.** [Goodman global pipeline](https://fr.goodman.com/our-properties/data-centres/global-data-centre-pipeline), [MRAe PAR01 opinion](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2023-11-02_tremblay-en-france_data_center_goodman_avis_delibere.pdf), and [Goodman/CPP Investments partnership](https://www.goodman.com/-/media/project/goodman/global/files/investor-centre/gmg-goodman-group/announcements/asx-announcements/2025/asx-release-cpp-investments-and-goodman-launch-a%2414-billion-european-data-centre-partnership.pdf).

**Negative research / gap.** No tenant, CPU/GPU/TPU/FPGA/ASIC deployment, rack count/density, or confirmed cooling design. Energized enabling infrastructure does not prove data-hall operation.

### 13. CloudHQ CDG Campus Lisses

**Power.** CloudHQ declares **150 MW total critical IT load** at campus scope and **two 74.4 MW IT buildings**. The 150 MW headline is retained instead of independently re-summing rounded building values. A 225 kV on-site substation gives voltage, not connection MW; grid and facility MW remain null.

**Compute and use.** The operator confirms customizable hyperscale capacity, while the environmental record confirms mechanical refrigeration/refrigerant systems. No customer hardware, processor/accelerator vendor, racks, or density is disclosed. General cloud and wholesale colocation are inferred from hyperscale positioning; no AI workload is asserted.

**Evidence.** [CloudHQ CDG campus](https://cloudhq.com/campus/cdg-campus/), [MRAe Lisses opinion](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2021-08-15__avis_projet_dc_lisses91_150521__signe.pdf), and [Commune de Lisses status reporting](https://www.ville-lisses.fr/wp-content/uploads/2025/06/lisses-mag-144-juillet-aout-2025.pdf).

**Negative research / gap.** No connection MW, facility MW, tenant, accelerator deployment, rack specification, or AI-specific use was found. Building 1 operation does not make the entire two-building campus operational.

### 14. Goodman PAR02 Building A

**Power.** Building A has the same explicit **54 MW IT** allocation as Building B. Campus power values remain unallocated at building scope.

**Compute and use.** Waterless cooling is confirmed at the two-building design level. Tenant hardware and racks remain unknown; cloud and AI are inferred market positioning only.

**Evidence.** [Goodman PAR02](https://fr.goodman.com/fr-fr/immobilier-dentreprise/nos-disponibilites/par02), [municipal authorization acts](https://villeneuve-saint-georges.fr/l-actu-a-villeneuve/1969-autres-actes-reglementaires.html), and [Goodman/CPP Investments partnership](https://www.goodman.com/-/media/project/goodman/global/files/investor-centre/gmg-goodman-group/announcements/asx-announcements/2025/asx-release-cpp-investments-and-goodman-launch-a%2414-billion-european-data-centre-partnership.pdf).

**Negative research / gap.** No Building A-specific facility/grid allocation, tenant, hardware vendor/model, rack count/density, or commissioning source.

### 15. ITrium 1 Jouy-en-Josas

**Power.** L'Usine Digitale reports a planned **1,000-server, 1 MW** installation dedicated to AI and supercomputing. It is retained as supporting, lower-confidence IT evidence because no equally specific primary technical sheet was found. Facility and grid MW remain unknown; the operator's PUE claim cannot create total power.

**Compute and use.** Full-server immersion cooling and heat recovery are confirmed by the project company, public co-investor, and MRAe/municipal material. ITrium claims PUE near 1.01 and WUE 0. The 1,000-server plan is recorded as a deployment assertion from supporting reporting, but chip types/vendors and rack density remain unknown. AI training, inference, scientific HPC, and sovereign-cloud use remain inferred because the project is not shown as commissioned with an active workload.

**Evidence.** [ITrium technical/commercial page](https://itrium.fr/commercialisation/), [Île-de-France Investissements & Territoires](https://idf-invest-territoires.fr/itrium-green-data-center-2/), [MRAe municipal-plan opinion](https://www.jouy-en-josas.fr/iso_album/avis_mrae_du_23_octobre.pdf), [L'Usine Digitale supporting report](https://www.usine-digitale.fr/article/totalinux-installe-le-premier-datacenter-francais-a-refroidissement-par-immersion.N2226978), and [TotaLinuX ITrium page](https://www.totalinux.fr/itrium/).

**Negative research / gap.** No primary 1 MW/1,000-server technical sheet, CPU/GPU/TPU/FPGA/ASIC vendor/model, rack count/density, grid MW, facility MW, or dated commissioning evidence was found.

## Cross-batch cautions

- Do not promote Data Hills 240 MW as IT; the primary record types it as connection and maximum facility demand.
- Preserve both Bessé-sur-Braye operator values until Éclairion resolves its 335/75 MW conflict.
- Treat Montereau's 700 MW as an RTE pre-reserved grid envelope, not IT or contracted load.
- Keep Goodman PAR02 campus capacity separate from the two 54 MW IT building records; do not create residual facility/grid splits.
- Keep CloudHQ's 150 MW at campus scope and its two 74.4 MW values at building scope; do not double count.
- Capability statements for AI-ready power, liquid/immersion cooling, or high-density racks do not establish installed accelerators or active AI workloads.
