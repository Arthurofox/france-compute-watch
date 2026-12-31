# France Compute Watch Portfolio Refresh — 2026-12-31

Research cut-off: 2026-12-31, Europe/Paris. This refresh tracks all P0/P1 evidence gates, strategic
dossiers, court/administrative decisions, and national regulatory changes between 2026-08-24 and
2026-12-31. Every canonical update is backed by verified primary official, judicial, municipal, or
dated trade-press sources archived in `reports/France Portfolio Refresh 2026-12-31.csv`.

## Executive result

- **Two canonical statuses changed:**
  - **Microsoft Petit-Landau–Hombourg Data Center Campus** advances from `planning` to `permitted`
    following the Haut-Rhin prefectural environmental authorization signed on 2026-10-15 (published
    2026-10-16). Two judicial appeals were subsequently filed before the Cour administrative
    d'appel de Nancy on 2026-12-14; appeals are documented without revoking the granted permit.
  - **BXIA Bordeaux-Lac AI Campus** moves from `planning` to `cancelled` after Bordeaux mayor and
    Bordeaux Métropole president Thomas Cazenave declined to transfer the 19-hectare Bordeaux-Lac
    public site in September 2026.
- **Campus AI Fouju** crossed major permitting and scale milestones without yet proving vertical
  data-center structural construction:
  - Phase 1 obtained its divisional building permit (*Permis de Construire Valant Division*) on
    **2026-08-28** (CCBRC September 2026 schedule).
  - MRAe Île-de-France's **2026-12-23** deliberated opinion (*Avis n° 025516/AP et 025747/AP*) for
    Phase 2 (**DC3 and DC5**) confirms that Sector 1 earthworks and site servicing (*terrassement
    et viabilisation*) began at the end of August 2026, and raises total campus capacity from
    848 MW IT / 1,282 MW electrical to **944 MW IT / 1,402 MW electrical** (~89.6 ha).
  - Phase 1 stays `site_preparation` under strict evidence rules (earthworks and enabling works do
    not independently prove vertical building construction).
- **CNDP public consultations advanced on two mega-campuses:**
  - **SoftBank–Sesterce Bosquel (`Le Bosquel AI Factory`)** completed its CNDP prior consultation
    (`2026-11-02` to `2026-12-18`), publishing a 64-hectare, two-phase scope (**920 MW + 460 MW =
    up to 1.4 GW electrical**, EUR 15–20B, co-led with RTE). Guarantors' report due **2027-01-18**.
  - **Google Ozans–Châteauroux (Étrechet)** opened its CNDP prior consultation on `2026-11-02`
    through `2027-01-10` (closing meeting `2027-01-08`). Separately, Google halted exploratory
    studies on a proposed mirror site at Villedieu-sur-Indre in early December 2026.
- **Legal and municipal friction remained the dominant theme of H2 2026:**
  - Primary court record added for **Segro Le Bourget** (Tribunal administratif de Montreuil order
    of 2026-07-28 refusing to suspend the mayor's permit withdrawal; remains `paused`).
  - Nationally, **Décret n° 2026-1142** (signed 2026-12-09, published 2026-12-10, effective
    2027-01-01) introduced binding PUE (≤1.40–1.45 in 2027–2029, down to ≤1.20 for >10,000 m² from
    2030) and WUE (≤0.40 → 0.30 L/kWh) ceilings for reduced electricity excise tax eligibility.
- **Canonical snapshot as of 2026-12-31:** 106 projects, 194 sources (165 primary), 2,023 immutable
  claims, 139 aliases, and 8 scope-aware project relationships.
  - Scope-aware announced IT power: **2,243.8 MW** (1 tenant project excluded to prevent double
    counting).
  - Scope-aware announced total electrical power: **7,256 MW** (tracked strictly separately from IT
    load).
  - **Pipeline reality:** 37 existing (`operational`), 12 actively under construction, **47 in
    pre-construction** (69.1% of non-existing tracked entries), and **9 paused or cancelled**
    (13.2% attrition).

## Material canonical updates

| Project | Before | After | Primary evidence & boundary |
| --- | --- | --- | --- |
| Microsoft Petit-Landau–Hombourg | `planning` | `permitted` | Prefectural environmental authorization signed 2026-10-15 (published 2026-10-16). Appeals filed before CAA Nancy on 2026-12-14 are tracked as legal risk without overturning the permit. [Haut-Rhin Prefecture](https://www.haut-rhin.gouv.fr/publications/consultation-du-public-et-installations-classees/decisions/2026-10-15-societe-microsoft-1985-sarl-petit-landau-et-hombourg-autorisation-environnementale) |
| BXIA Bordeaux-Lac AI Campus | `planning` | `cancelled` | Bordeaux mayor and Métropole president Thomas Cazenave declined to transfer the 19 ha Parc des expositions site in September 2026. [DCmag](https://dcmag.fr/bordeaux-enterre-le-mega-data-center-bxia/) |
| Campus AI Fouju Campus | `permitted`, IT MW unknown | `permitted`, **944 MW IT** / **1,402 MW total** | MRAe Île-de-France Avis n° 025516/AP & 025747/AP (2026-12-23) reviewing the updated Oct 2026 EIA for Phase 2 (DC3 & DC5). Prior figures preserved as conflicts. [MRAe Opinion PDF](https://gatew-evaluation-environnementale.developpement-durable.gouv.fr/api/Attachment/PublishedDownload?ctsFileId=530115) |
| Campus AI Fouju Phase 1 | `site_preparation` | `site_preparation` | Divisional building permit granted 2026-08-28 ([CCBRC Sep 2026 PDF](https://www.briedesrivieresetchateaux.fr/wp-content/uploads/2026/09/Calendrier_du_projet_Campus_IA_.pdf)) and Sector 1 earthworks/site servicing began late August 2026 (MRAe 2026-12-23). Vertical building construction not yet independently proven. |
| Sesterce SoftBank Bosquel | `planning` | `planning`, **1,400 MW total** | CNDP prior consultation completed 2026-11-02 to 2026-12-18 (64 ha; Tranche 1 920 MW + Tranche 2 460 MW; EUR 15–20B; SPV *Silver Bands France Computcenter Bosquel* + RTE). [CNDP page](https://www.debatpublic.fr/le-bosquel-ai-factory-centre-de-calcul-et-son-raccordement-electrique-sur-la-commune-de-le-bosquel) |
| Google Ozans–Châteauroux | `planning` | `planning` | CNDP prior consultation active 2026-11-02 to 2027-01-10 (closing meeting 2027-01-08). Exploratory Villedieu-sur-Indre mirror site halted Dec 2026 and kept separate. [Consultation portal](https://www.concertation-centrededonnees-ozans.fr/fr/) |
| Segro Le Bourget | `paused` | `paused` | Primary judicial record added: TA Montreuil summary order of 2026-07-28 refused to suspend the mayor's 2026-06-12 permit withdrawal for PLU height non-compliance. [TA Montreuil](https://montreuil.tribunal-administratif.fr/qui-sommes-nous/vie-du-tribunal/data-center-du-bourget-pas-de-suspension-du-retrait-du-permis-de-construire-delivre-pour-sa-realisation) |
| Digital Realty MRS6 | `planning` | `planning`, 50 MW IT | RTE 7 km double 225 kV underground connection PPVE ran 2026-09-16 to 2026-10-20; operator page still lists future construction start and 2028 delivery. [Bouc-Bel-Air](https://boucbelair.fr/actualites/raccordement-du-datacenter-mrs6-une-participation-du-public-du-16-septembre-au-20-octobre/) |
| Penta Infra Lyon Saint-Priest | `planning` | `planning` | Municipal status update published 2026-11-06 confirming *Penta Lyon* project on rue Aristide Briand. [Ville de Saint-Priest](https://ville-saint-priest.fr/installation-dun-datacenter-a-saint-priest/) |

## Explicit negative-search confirmations (2026-12-31)

- **Dunkerque-Port / Bourbourg 700 MW AMI:** direct inspection of
  [dunkerque-port.fr/ami-mis/](https://www.dunkerque-port.fr/ami-mis/) on 2026-12-31 confirms
  *"Avis d'attribution ou de renonciation des AMI : Aucun document pour le moment."* No winner is
  published; the lead remains strictly separate from SoftBank Loon-Plage.
- **Equinix PA12x:** Equinix's official expansion timeline still shows PA12x with a passed Q2 2026
  target and does not list PA12x on its operating France colocation page. Under repository rules,
  PA12x remains `under_construction`.
- **SoftBank Bouchain:** no final construction lease, SPV, or granted permit located; press
  coverage indicates environmental and building-permit filings are targeted for spring 2027.

## Next 2027 evidence gates

1. **2027-01-10:** Close of Google Ozans–Châteauroux CNDP consultation; watch for guarantors'
   report and Google/RTE post-consultation decisions.
2. **2027-01-15:** Source registry maintenance rollover for `mrae-ile-de-france-2026` and
   `mrae-auvergne-rhone-alpes-2026` to their 2027 annual opinion index URLs.
3. **2027-01-18:** Expected publication of CNDP guarantors' report for SoftBank–Sesterce Bosquel
   (`Le Bosquel AI Factory`).
4. **Q1 2027:** Campus AI Fouju Phase 1 vertical civil/structural works verification (Eiffage
   substation & DC1/DC2/DC4 foundations) and Phase 2 (DC3/DC5) public inquiry / authorization.
5. **Q1–Q2 2027:** CAA Nancy judicial proceedings on Microsoft Petit-Landau–Hombourg; Dunkerque-Port
   AMI award notice; SoftBank Bouchain spring 2027 permit filings.
