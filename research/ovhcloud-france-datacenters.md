# OVHcloud French Data Center Infrastructure — Research Report

**Date:** 2026-07-14
**Scope:** New builds, expansions, and major facilities in France (not exhaustive catalog of all existing operational DCs)
**Method:** Web searches, OVHcloud corporate press releases, French administrative sources (MRAe, Préfecture du Nord, ICPE), OVHcloud official infrastructure pages, VMS status monitoring

---

## Current State (July 2026)

OVHcloud operates **22 data centers** across 8 locations in France (per [OVHcloud Regions page](https://www.ovhcloud.com/en/about-us/global-infrastructure/regions/)):

| Location | DCs | Type | Opened |
|----------|-----|------|--------|
| Roubaix | 9 (RBX-1 through RBX-8, RBX-10) | Flagship campus | 2006 |
| Gravelines | 4 (GRA-1, GRA-2, GRA-3, GRA-4) | Hyperscale campus | 2013 |
| Paris | 3 (CCH-01, MR9-01, IEB-01) | 3-AZ Region | 2024 |
| Strasbourg | 2 (SBG-3, SBG-5) | Regional campus | 2012 |
| Bordeaux | 1 | Local Zone | 2023 |
| Croix | 1 | Local Zone | 2023 |
| Grenoble | 1 | Local Zone | 2023 |
| Tours | 1 | Local Zone | 2023 |

**Global:** 46 DCs in 9 countries, with announced plans for 7 more (including in France).

Source: [OVHcloud Regions](https://www.ovhcloud.com/en/about-us/global-infrastructure/regions/), [VMS Status](https://vms.status-ovhcloud.com/)

---

## ACCEPTED Projects

### 1. SBG5 — Strasbourg Hyper-Resilient Datacenter
- **Canonical name:** SBG5 (Strasbourg Campus)
- **Municipality/Department:** Strasbourg, Bas-Rhin (67)
- **Scope type:** New build (replacement for SBG2 destroyed in March 2021 fire)
- **Status:** operational (opened September 12, 2022)
- **Capacity:** 1,700 m², 19 isolated rooms, 7 energy rooms, 3 battery rooms. Investment: €30M
- **Source URL:** https://corporate.ovhcloud.com/en/newsroom/news/SBG5-opening/
- **Publisher:** OVHcloud Corporate
- **Title:** "With the grand opening of its new Strasbourg datacenter, OVHcloud unveils its latest generation of hyper-resilient and sustainable datacenters"
- **Type:** Press release
- **Date:** 2022-09-12
- **Quoted evidence:** "SBG5 is the first datacenter which design comes from the hyper-resilience plan laid out as early as April 2021, and representing an investment of 30 million Euros. The site, with a surface of 1700 m2, counts 19 isolated rooms benefiting from masonry to compartmentalize segments offering a fire resistance of up to two hours."
- **Claim confidence:** HIGH — official OVHcloud press release, attended by French government ministers

---

### 2. Paris 3-AZ Cloud Region
- **Canonical name:** Paris 3-AZ Region (CCH-01, MR9-01, IEB-01)
- **Municipality/Department:** Paris region / Île-de-France (exact municipalities not publicly disclosed)
- **Scope type:** New region (3 availability zones)
- **Status:** operational (launched April 2024)
- **Capacity:** 3 data centers, ≥30 km apart, independent power sources, low-latency interconnect
- **Source URL:** https://www.datacenterdynamics.com/en/news/ovhcloud-launches-multi-zone-cloud-region-in-paris-france/
- **Publisher:** Data Center Dynamics
- **Title:** "OVHcloud launches multi-zone cloud region in Paris, France"
- **Type:** News article
- **Date:** 2024-04-09
- **Quoted evidence:** "The company said its 3-AZ Paris region spans three data centers, located approximately 30km apart, to provide organizations with resilience and low latency."
- **Claim confidence:** HIGH — confirmed by OVHcloud regions page, VMS status (CCH-01, MR9-01, IEB-01 active), multiple news sources

---

### 3. RBX10 — Roubaix Campus Expansion
- **Canonical name:** RBX10 (Roubaix Campus)
- **Municipality/Department:** Roubaix, Nord (59)
- **Scope type:** Campus expansion (10th datacenter on RBX campus)
- **Status:** operational (opened FY2024)
- **Capacity:** Not publicly specified. Part of the Roubaix flagship campus (RBX1–RBX10)
- **Source URL:** https://corporate.ovhcloud.com/sites/default/files/2024-01/2024-01-17-ovhcloud-investor-day-presentation-vdef2-mel.pdf
- **Publisher:** OVHcloud Investor Day Presentation
- **Title:** "Shaping the Future"
- **Type:** Investor presentation
- **Date:** 2024-01-17
- **Quoted evidence:** "FY24 datacenters opening: […] Roubaix (RBX10)" — listed among opened DCs
- **Additional confirmation:** Active on VMS status page at https://vms.status-ovhcloud.com/index_rbx10.html; mentioned in OVHcloud URD 2025
- **Claim confidence:** HIGH — confirmed by investor presentation, VMS operational status, URD 2025

---

### 4. GRA4 + Gravelines Campus Extension (GRA3.3, GRA3.4)
- **Canonical name:** OVHcloud Gravelines Extension (GRA3.3, GRA3.4, GRA4)
- **Municipality/Department:** Gravelines, Nord (59) — Grand Port Maritime de Dunkerque
- **Scope type:** Campus expansion + administrative regularization
- **Status:** under_construction (partial) / operational (GRA4 active on VMS); ICPE autorisation delivered 24 September 2025
- **Capacity:** Adding 145,000 servers to existing 117,000. Electricity: 78 GWh → ~160 GWh/year. 69 backup generators, 185 MW total combustion power (not IT load). Water: 30,000 m³/year.
- **Source URL (MRAe):** https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/005469_ap__actualisation7183_datacenter_ovh_gravelines.pdf
- **Publisher:** MRAe Hauts-de-France (Autorité environnementale)
- **Title:** "Avis délibéré de la mission régionale d'autorité environnementale sur le projet de Datacentre OVHcloud (régularisation et extension) à Gravelines (59)"
- **Type:** Administrative — avis de l'autorité environnementale
- **Date:** 2025-10-28
- **Quoted evidence:** "OVHcloud doit procéder à la régularisation de son activité au titre des ICPE et souhaite ajouter 145 000 serveurs aux 117 000 déjà existants en créant trois nouveaux DC. […] La consommation du site en électricité, actuellement de 78 GWh atteindra environ 160 GWh. […] L'autorisation environnementale a été délivrée à OVH par l'autorité décisionnaire, le 24 septembre 2025."
- **Additional sources:**
  - Préfecture du Nord ICPE: https://www.nord.gouv.fr/…/OVH-CLOUD-a-GRAVELINES (APA dated 30/09/2025)
  - Investor Day presentation confirms GRA4 as "SNC location – Opened" in FY24
- **Claim confidence:** HIGH — backed by French administrative process (MRAe avis, préfecture ICPE authorization), investor presentation, VMS operational status
- **Notes:** The MRAe document describes this as both regularization (site occupied since 2012 without full ICPE authorization) and extension. The 185 MW figure is combustion power (backup generators) NOT IT load. Do NOT use this as IT capacity.

---

### 5. SecNumCloud Third Zone — Gravelines
- **Canonical name:** OVHcloud SecNumCloud Gravelines Zone
- **Municipality/Department:** Gravelines, Nord (59)
- **Scope type:** Certification/qualification of existing DC
- **Status:** operational (announced January 2024)
- **Capacity:** Part of the 3-site SecNumCloud region (Roubaix + Strasbourg + Gravelines) qualified at SecNumCloud 3.2 by ANSSI
- **Source URL:** https://corporate.ovhcloud.com/en/newsroom/news/secnumcloud-strategy-acceleration/
- **Publisher:** OVHcloud Corporate
- **Title:** "OVHcloud Accelerates on its SecNumCloud Strategy with SecNumCloud 3.2 Qualification on Three Distinct Datacenters"
- **Type:** Press release
- **Date:** 2024-01-09
- **Quoted evidence:** "OVHcloud today announces the opening of a new zone dedicated to SecNumCloud products and located in the Group's Datacenter in Gravelines, France. Designed to host the Group SecNumCloud certified Hosted Private Cloud solution, this zone complements Roubaix and Strasbourg existing zones."
- **Claim confidence:** HIGH — official press release

---

### 6. Bordeaux, Croix, Grenoble, Tours — Local Zones
- **Canonical name:** OVHcloud Local Zones (Bordeaux, Croix, Grenoble, Tours)
- **Municipality/Department:** Bordeaux (33), Croix (59), Grenoble (38), Tours (37)
- **Scope type:** Local Zones (small edge facilities, 1 DC each)
- **Status:** operational (opened 2023)
- **Capacity:** Small-scale edge facilities. Croix also hosts OVHcloud's quantum computer (inaugurated March 2024)
- **Source URL:** https://www.ovhcloud.com/en/about-us/global-infrastructure/regions/
- **Publisher:** OVHcloud
- **Title:** "OVHcloud Regions"
- **Type:** Corporate website
- **Date:** Accessed July 2026
- **Quoted evidence:** Regions table lists Bordeaux (2023, 1 AZ, 1 DC), Croix (2023, 1 AZ, 1 DC), Grenoble (2023, 1 AZ, 1 DC), Tours (2023, 1 AZ, 1 DC)
- **Claim confidence:** HIGH — official OVHcloud infrastructure page. Croix also confirmed as quantum computer location per https://corporate.ovhcloud.com/en/newsroom/news/inauguration-quantum-computer/
- **Notes:** These are Local Zone edge facilities, not major datacenters. Included for completeness as new (2023) infrastructure.

---

## REJECTED Leads

### REJECTED: OVHcloud Strasbourg SBG1/SBG2 — Destroyed
- **Reason:** SBG1 and SBG2 were destroyed in the March 2021 fire. SBG4 also gone. Only SBG3 and SBG5 remain operational on Strasbourg campus. No reconstruction of destroyed buildings announced — SBG5 was the replacement.

### REJECTED: OVHcloud Milan/Italy — Not France
- **Reason:** OVHcloud opened a 3-AZ region in Milan, Italy (May 2025). This is their first 3-AZ outside France but not in France. Source: https://corporate.ovhcloud.com/en/newsroom/news/ovhcloud-expansion-italy/

### REJECTED: "OVHcloud va implanter un troisième datacenter SNC en France" (Nov 2023 DCmag headline)
- **Reason:** This referred to the Gravelines SecNumCloud zone, which is already captured above (project #5). The "troisième" (third) refers to the third SecNumCloud site after Roubaix and Strasbourg. This opened in FY2024.

---

## DEFERRED Items

### DEFERRED: "7 additional datacenters announced" including France
- **Source:** https://www.ovhcloud.com/en/datacenter/ — "The OVHcloud presence spans 46 Datacenters in 9 countries around the world, with announced plans for 7 more OVHcloud Datacenters in Canada, Germany, Australia, Singapore and France."
- **Status:** At least 1 additional datacenter planned for France, but no specific location, timeline, or capacity details found in public sources. The "7 more" figure appears to be from the original Shaping the Future plan (Jan 2024) and some may already be counted in the 46 total.
- **Action needed:** Monitor OVHcloud corporate newsroom for specific French expansion announcements. Check French administrative sources (MRAe, préfectures) for any new ICPE filings by SAS OVH / OVHcloud.

### DEFERRED: 150 Local Zones plan
- **Source:** https://dcmag.fr/ovhcloud-va-implanter-un-troisieme-datacenter-en-france-et-150-mini-datacenters-local-zone/ (Nov 2023) and https://www.usinenouvelle.com/article/ovhcloud-compte-ouvrir-150-mini-datacenters-d-edge-computing-d-ici-a-2026.N2199818
- **Status:** OVHcloud announced plans for 150 Local Zones globally. Some in France may have already opened (e.g., Bordeaux, Grenoble, Tours) or be planned. Corporate press kit mentions "31 Local Zones available" as of 2025.
- **Action needed:** Track which of the 150 planned Local Zones are in France and which have opened. These are likely small (2-3 racks) and below the threshold for individual tracking unless they aggregate to significant capacity.

### DEFERRED: OVHcloud Smart Datacenter cooling retrofit
- **Source:** https://corporate.ovhcloud.com/en/newsroom/news/ovhcloud-smart-datacenter/ (Oct 2025)
- **Status:** New AI-powered cooling architecture being deployed at Roubaix datacenter (60 racks, 2,000 servers pilot). This is a technology retrofit, not new capacity.
- **Action needed:** Monitor if this leads to new build announcements using the Smart Datacenter design.

---

## Key Observations

1. **OVHcloud's French DC footprint is mature and expanding incrementally.** The major growth phase (12+ DCs opened 2021–2024) is largely complete. Current focus appears to be on filling existing capacity, technology upgrades (Smart Datacenter, Hyper-Resilience), and international expansion.

2. **The Gravelines ICPE regularization (2024-2025) was significant.** OVHcloud had been operating without full ICPE authorization since 2012. The 2025 administrative process (public inquiry Aug 2024, MRAe review, authorization Sept 2025) regularized the site and authorized the GRA3.3, GRA3.4, and GRA4 extensions.

3. **OVHcloud DCs are hard to track individually because many share a single building.** The Gravelines campus is one building housing multiple DCs (GRA1–GRA4). The Roubaix campus has multiple buildings. The MRAe document explicitly describes the Gravelines site as "un seul bâtiment dans lequel trois DC sont en exploitation" (one building with three DCs in operation).

4. **Power figures are difficult to obtain.** OVHcloud does not publicly disclose IT load (MW) for individual DCs. The only power figure found is the backup generator combustion power (185 MW total at Gravelines), which is NOT IT load and should not be used as such. The electricity consumption figure (78→160 GWh/year) is useful context.

5. **OVHcloud owns and operates its own DCs (not colocation).** This is a key differentiator and means they appear in ICPE records as the operator (SAS OVH, SIRET 424761419).

---

## Sources Index

| # | URL | Type | Date |
|---|-----|------|------|
| 1 | https://corporate.ovhcloud.com/en/newsroom/news/SBG5-opening/ | Press release | 2022-09-12 |
| 2 | https://www.datacenterdynamics.com/en/news/ovhcloud-launches-multi-zone-cloud-region-in-paris-france/ | News | 2024-04-09 |
| 3 | https://corporate.ovhcloud.com/sites/default/files/2024-01/2024-01-17-ovhcloud-investor-day-presentation-vdef2-mel.pdf | Investor presentation | 2024-01-17 |
| 4 | https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/005469_ap__actualisation7183_datacenter_ovh_gravelines.pdf | MRAe avis | 2025-10-28 |
| 5 | https://www.nord.gouv.fr/…/OVH-CLOUD-a-GRAVELINES | Préfecture ICPE | 2024-2025 |
| 6 | https://corporate.ovhcloud.com/en/newsroom/news/secnumcloud-strategy-acceleration/ | Press release | 2024-01-09 |
| 7 | https://www.ovhcloud.com/en/about-us/global-infrastructure/regions/ | Corporate website | Accessed 2026-07 |
| 8 | https://vms.status-ovhcloud.com/ | Monitoring | Live |
| 9 | https://www.ovhcloud.com/en/datacenter/ | Corporate website | Accessed 2026-07 |
| 10 | https://corporate.ovhcloud.com/en/newsroom/news/ovhcloud-smart-datacenter/ | Press release | 2025-10-16 |
| 11 | https://dcmag.fr/ovhcloud-va-implanter-un-troisieme-datacenter-en-france-et-150-mini-datacenters-local-zone/ | News | 2023-11-30 |
| 12 | https://corporate.ovhcloud.com/en/newsroom/news/investor-day-shaping-future/ | Press release | 2024-01-17 |
| 13 | https://corporate.ovhcloud.com/en/newsroom/news/inauguration-quantum-computer/ | Press release | 2024-03-18 |
