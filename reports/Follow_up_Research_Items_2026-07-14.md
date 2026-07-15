# Follow-up Research — France Compute Watch
**Date:** 2026-07-14
**Task:** EDF Seine-et-Marne, Sesterce Grand Est, NDC sites, Datavest Capital, contractor-developer projects

---

## ITEM 1: EDF ex-centrale Seine-et-Marne Data Center

### VERDICT: ALREADY TRACKED — SAME as OpCore Montereau

The Le Parisien article (Nov 17, 2025) confirms that the former EDF thermal plant at Montereau-Vallée de la Seine IS the OpCore project already tracked in the database.

**Key evidence:**
- Location: Vernou-la-Celle-sur-Seine AND La Grande-Paroisse, Seine-et-Marne
- Operator: OpCore (filiale du groupe Iliad, maison mère de Free)
- EDF is the landowner and partner
- Investment: ~€4 billion
- Former coal/oil plant, active 1959–2004, demolished 2011
- Announced at Choose France summit, Nov 17, 2025, with Minister Anne Le Hénanff present

**Source:** https://www.leparisien.fr/seine-et-marne-77/seine-et-marne-le-site-de-lex-centrale-thermique-au-charbon-dedf-va-accueillir-un-data-center-17-11-2025-NSZ57MQXGBASPEVCM4DVJOGBK4.php

**Quoted evidence:** "Sur ce terrain, propriété d'EDF, l'électricien se lie à Opcore (filiale du groupe Iliad, maison mère de Free en France) pour y créer un data center. Soit un investissement d'environ 4 milliards d'euros."

**DB match:** Already in DB as "OpCore Montereau EDF Data Center" (700 MW grid connection, planning status). No new entry needed.

---

## ITEM 2: Sesterce Grand Est 600 MW Sites

### VERDICT: DEFERRED — municipalities NOT publicly disclosed

Sesterce announced two data centers in Grand Est totaling 600 MW (500,000 GPUs by 2028, scaling to 1.2 GW / 1M GPUs by 2030). However, **no municipalities have been publicly named** for these two sites.

**What was found:**
- All sources (DCD, DCmag, Filière 3E, Le Journal des Entreprises) repeat the same 600 MW / Grand Est claim without naming locations
- The EDF sites at **La Maxe** and **Richemont** (Moselle) are going to **Éclairion**, NOT Sesterce (already tracked in DB)
- Sesterce has a separate JV with SoftBank for **Bosquel** (Hauts-de-France, 1 GW) — already tracked in DB

**Sources:**
- https://www.datacenterdynamics.com/en/news/sesterce-invests-450m-in-ai-data-center-in-valence-france/
- https://dcmag.fr/sesterce-lance-un-plan-dinvestissement-de-52-milliards-pour-le-deploiement-de-15-gw-dinfrastructures-dentrainement-de-lia-en-france/
- https://www.filiere-3e.fr/2025/04/25/sesterce-implantera-son-premier-datacenter-dedie-a-lia-pres-de-valence/

**Quoted evidence:** "Dans un second temps, le plan se poursuivra dans la Région Grand Est sur deux sites d'une puissance globale de 600MW pour 500 000 GPU d'ici 2028, puis 1,2 GW d'ici 2030 soit plus d'1 million de GPUs." (DCmag)

**No administrative records** (permis de construire, ICPE, enquête publique) found for Sesterce in Grand Est departments.

**Recommendation:** Monitor French administrative registers (ICPE, enquêtes publiques) in Grand Est departments for Sesterce filings. Revisit in Q3 2026.

### IMPORTANT STATUS UPDATE for existing Sesterce Valence:
The **Valence building permit was SUSPENDED** by the Grenoble administrative court on July 10, 2026.
- Source: https://www.latribune.fr/article/regions/auvergne-rhone-alpes/41314201475505/data-center-suspension-du-permis-de-construire-du-mega-projet-de-sesterce-a-valence
- This is a material status change for an already-tracked project. Recommend updating the Valence entry from "under_construction" to reflect this legal suspension.

---

## ITEM 3: Nation Data Center (Altarea) — Additional Sites

### VERDICT: ACCEPTED — 4 sites confirmed, none beyond the 4 already identified

NDC has exactly **4 sites** with confirmed locations:

| # | Site Name | Municipality | Status | Capacity | Notes |
|---|-----------|-------------|--------|----------|-------|
| 1 | NDC Rennes 1 | Noyal-sur-Vilaine | **OPERATIONAL** | 3 MW IT | First NDC facility, acquired from Groupama |
| 2 | NDC Rennes 2 | Mordelles | **OPERATIONAL** | 1.36 MW IT | Second Rennes-area facility; interoperable dual architecture with Rennes 1 |
| 3 | NDC Rouen / NDC Normandie | Val-de-Reuil | **UNDER CONSTRUCTION** | 14 MW IT | Opening 2027; 1,700 m² IT space |
| 4 | NDC Paris 1 / NDC Vélizy | Vélizy-Villacoublay | **PLANNED** | 7 MW IT | Opening 2027; hybrid air/liquid cooling; building permit obtained |

**Pipeline cities** (mentioned but NO confirmed sites): Bordeaux, Marseille, Nice, Toulouse, Lyon, Strasbourg, Lille — described as "in progress" on NDC website but no site addresses or permits filed.

**Sources:**
- https://nationdatacenter.fr/en/home/ (shows 4 current DCs)
- https://www.datacentermap.com/c/nation-data-center/ (confirms 4 locations with addresses)
- https://www.altarea.com/en/altarea-announces-major-progress-in-data-centersat-choose-france-summit/ (confirms Vélizy permit, Rennes 1 operational)
- https://www.datacenterdynamics.com/en/news/nation-data-center-announces-data-center-in-val-de-reuil-normandy/ (Val-de-Reuil announcement)

**Quoted evidence:** "NDC Rennes 1: Located 10 km east of Rennes... Open. NDC Rennes 2: Second high-tech data centre in the Rennes metropolitan area. 1.36 MW IT... Open. NDC Rouen: Located less than 100 km from Paris and 30 km from Rouen. 1 700m2 of IT Space. 14MW of power IT. Opening 2027. NDC Paris 1: A data center coupled with a university residence. 7 MW of computing power... Opening 2027." (nationdatacenter.fr)

**CSV-ready entries below.** These 4 sites are NOT currently in any CSV in the repo.

### NDC also has: Altarea hyperscale pipeline (NOT NDC-branded)
Altarea's press release mentions two additional hyperscale sites with 520 MW combined grid connection, plus a >100 MW IT pipeline in Île-de-France. These are separate from NDC and are developer projects without operator names yet.

---

## ITEM 4: Datavest Capital — Other French Projects

### VERDICT: DEFERRED — no other locations confirmed

Only the **Mâcon** project is publicly named and confirmed (already tracked in DB).

**Key facts:**
- Datavest Capital website says "10 datacenters en France" backed by Twentyfirst Capital
- Les Echos (March 10, 2026): "ambitionne d'ouvrir vingt data centers en France" and "Cinq autres projets sont également dans les tuyaux"
- Mâcon details: 20 MW initial, expandable to 60 MW, €300M investment, 40 employees, 9,000-10,000 m² site in Saône Digitale district
- No other locations, municipalities, or permit filings found

**Source:** https://www.lesechos.fr/pme-regions/bourgogne-franche-comte/le-nouveau-promoteur-datavest-capital-annonce-un-data-center-a-300-millions-deuros-a-macon-2220153

**Quoted evidence:** "Créée il y a moins d'un an, l'entreprise ambitionne d'ouvrir vingt data centers en France, dont un à Mâcon (Saône-et-Loire) d'ici 2028."

**Recommendation:** Monitor Datavest Capital website and French business press for new location announcements.

---

## ITEM 5: Contractor-Developer Projects

### VERDICT: REJECTED — none of the 5 companies acts as developer/owner

| Company | Role in France | Evidence |
|---------|---------------|----------|
| **Schneider Electric** | Strategic industrial partnership with SoftBank in Dunkirk (supply chain). Equipment supplier, not developer. | SoftBank press release: "Strategic Industrial Partnership with Schneider Electric in Dunkirk" — Schneider provides equipment/supply chain, not ownership. |
| **Bouygues** | Construction contractor for data centers. Not a developer/owner. | Bouygues Construction website: "Nous construisons des data centers" — they build, don't own. |
| **Vinci** | No evidence found of data center developer role in France. | — |
| **Eiffage** | Selected as contractor for Fouju mega data center infrastructure. Not the developer. | mesinfos.fr: "l'entreprise Eiffage retenue pour le déploiement des infrastructures communes" — contractor role. |
| **SPIE** | Facilities management for Bouygues Telecom data centers. Not a developer. | SPIE press release: "SPIE is strengthening its partnership with Bouygues Telecom to operate its data centres" — FM services. |

**NOTA BENE — Separate finding:** **Icade** (not one of the 5 named) IS acting as a data center developer with a hyperscale project at **Rungis** (Val-de-Marne). This is a new developer-owner entry worth tracking separately.
- Source: https://www.val-de-marne.gouv.fr/Publications/Enquetes-publiques-et-concertations-prealables/Projet-de-centre-de-donnees-informatiques-datacenter-de-la-societe-ICADE-a-Rungis
- Environmental review ongoing as of May 2025

---

## CSV-READY ACCEPTED ENTRIES (NEW)

```csv
canonical_name,operator,municipality,department,region,status,capacity_mw_it,investment_eur,source_url,quoted_evidence
NDC Rennes 1,Nation Data Center (Altarea),Noyal-sur-Vilaine,Ille-et-Vilaine,Bretagne,operational,3,,https://nationdatacenter.fr/en/our-data-centers/ndc-rennes1/,"Located 10 km east of Rennes, NDC Rennes 1 uses the latest technologies to secure your IT infrastructures. Open."
NDC Rennes 2,Nation Data Center (Altarea),Mordelles,Ille-et-Vilaine,Bretagne,operational,1.36,,https://nationdatacenter.fr/en/home/,"Second high-tech data centre in the Rennes metropolitan area. 1.36 MW IT. Interoperable site planned with dual architecture alongside the NDC Rennes 1 site. Open."
NDC Rouen (Val-de-Reuil),Nation Data Center (Altarea),Val-de-Reuil,Eure,Normandie,under_construction,14,,https://nationdatacenter.fr/en/ndc-rouen/,"Located less than 100 km from Paris and 30 km from Rouen. 1 700m2 of IT Space. 14MW of power IT. Opening 2027."
NDC Paris 1 (Vélizy),Nation Data Center (Altarea),Vélizy-Villacoublay,Yvelines,Île-de-France,planning,7,,https://nationdatacenter.fr/en/ndc-velizy-en/,"A data center coupled with a university residence. 7 MW of computing power. Hybrid site: air and liquid cooling for high density. Opening 2027. Building permit obtained per Altarea press release Nov 2025."
```

---

## SUMMARY TABLE

| Item | Verdict | Action |
|------|---------|--------|
| ITEM 1: EDF Seine-et-Marne | ALREADY TRACKED | No action — same as OpCore Montereau in DB |
| ITEM 2: Sesterce Grand Est | DEFERRED | Municipalities undisclosed; monitor admin registers |
| ITEM 2b: Sesterce Valence | STATUS UPDATE | Building permit suspended (July 10, 2026) — update DB |
| ITEM 3: NDC sites | ACCEPTED | Add 4 new NDC entries to DB |
| ITEM 4: Datavest Capital | DEFERRED | Only Mâcon confirmed; monitor for announcements |
| ITEM 5: Contractor-developers | REJECTED | None of 5 companies act as developer/owner |
| ITEM 5b: Icade Rungis | BONUS FIND | Separate developer project worth tracking |
