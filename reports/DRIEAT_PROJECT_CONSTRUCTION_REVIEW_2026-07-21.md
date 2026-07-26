# DRIEAT Project and Construction Review — 2026-07-21

Research cut-off: 2026-07-21. Scope: the 22 records in the national gap queue whose DRIEAT
source-scoped lifecycle is `en projet` or `en construction` (16 project records and 6 construction
records). The DRIEAT layer was updated on 2026-06-02 and the local snapshot was retrieved on
2026-07-21.

## Outcome

- 13 records resolve to existing canonical projects or campuses;
- 8 records support new canonical physical scopes;
- 1 record, Tricolore Computing Coupvray, remains unconfirmed and quarantined;
- no DRIEAT lifecycle label was promoted mechanically;
- the MGX Fouju coordinate is rejected while its Campus AI identity is retained;
- no record was automatically merged or imported.

## Decision register

| # | DRIEAT ID | Candidate ID | Source record | Reviewed identity and scope | Reviewed lifecycle | Decision |
| ---: | ---: | --- | --- | --- | --- | --- |
| 1 | 3 | `0526c877-ae18-4a35-bf4f-4c4e67bb7e3c` | CDG2 | Second building/phase of CloudHQ CDG Campus Lisses | Campus `under_construction`, with building 1 operational and building 2 not proven operational | Link to existing CloudHQ campus; retain `CDG2` as a building alias; do not duplicate 74.4 MW |
| 2 | 109 | `d129a694-77ec-40c8-9175-abad66e91975` | Centre de Recherche et de Surveillance Galileo | Galileo Security Monitoring Centre France, Saint-Germain-en-Laye | `operational` | Create a strategic public-infrastructure exception with unknown capacity |
| 3 | 22 | `0b72014b-f470-4099-b254-87aa630ccadb` | CyrusOne | CyrusOne PAR1 Wissous phased expansion | `permitted` at expansion scope; phase 1 operational | Link to existing CyrusOne PAR1 expansion; do not promote the whole expansion to construction |
| 4 | 118 | `39a3fc94-d6de-4fad-8245-34b5a4cf0a6c` | DataHills Aulnay | Data Hills Aulnay-sous-Bois campus | `permitted` | Link and update existing canonical status from `planning` to `permitted` |
| 5 | 113 | `bea502d8-0549-47f1-9031-49d9e44a876c` | Goodman | Goodman PAR01 Tremblay Data Centre | `site_preparation` | Create new campus; the energized substation is enabling infrastructure and does not prove data-hall civil works |
| 6 | 100 | `10ff4ed0-81d1-4f1d-b03f-cf5d7694fe0c` | IBX PA12x | Equinix PA12x Argenteuil | `under_construction` | Link existing PA12x and add the 1–3 rue Charles Michels address |
| 7 | 101 | `cf7ba158-024e-4229-9a3a-ab0b0d1deb61` | IBX PA16 | Equinix PA16, a distinct contiguous building/tranche | `permitted` | Create new building and record same-site scope overlap with PA12x |
| 8 | 30 | `720a4849-f1ff-4a9d-bee2-10ecc0b820c8` | ITrium | ITrium 1 Jouy-en-Josas | `under_construction` | Create new building; operation remains unproven |
| 9 | 112 | `98242e35-a016-433a-8e9d-39cb9ea502b2` | Icade / Equinix | Equinix PA14 common shell and two existing phases | both phases `under_construction` | Link primarily to PA14 Phase 1; enrich both phases; do not create a third project |
| 10 | 122 | `59b69a86-2b27-4d7e-8d02-6d874d1b5b4c` | Icade DC Hyperscale | Icade Rungis Data Center | `permitted` | Link existing project; preserve 2029–2031 schedule versus older planning dates |
| 11 | 1 | `5a1e932d-4f78-42b7-ad02-752d4ed928d0` | LCP-FR-DC1 | NTT Paris 1 / Data Village Paris-Essonne campus | `under_construction` | Link existing NTT campus and retain LCP/Data Village aliases |
| 12 | 132 | `795f282b-04e8-44af-af63-3a92f74a7a2d` | MGX Fouju | Campus AI Fouju | `planning` | Link existing campus; reject point on Crisenoy parcel ZL145; create no capacity claim |
| 13 | 115 | `5dcab08d-a6c5-47a9-bcbc-2d8b3b103d72` | PAR II - A | Goodman PAR02 building A | `under_construction` | Create one 54 MW IT building scope; keep campus relationship in notes |
| 14 | 116 | `f25e117c-798c-434c-945e-b4e3844893e5` | PAR II - B | Goodman PAR02 building B | `permitted` | Create one 54 MW IT building scope; do not treat marketing availability as operation |
| 15 | 13 | `b8c80320-ff11-4420-9c24-270dbeea4c6a` | PAR13 | Construction phase on BO0152 within Digital Realty PAR13 Les Ulis | mixed: operational building plus construction phase | Link existing campus; keep BO0152 and operational BO0153 distinct |
| 16 | 117 | `dc2539bd-1d9f-4cef-a8db-743d9a14c7d1` | PAR15 | Digital Realty PAR15, first building of the Dugny Digital Hub | `under_construction` | Link the separately represented PAR15 building to its Dugny campus context; preserve the 2027/2030 target conflict |
| 17 | 114 | `cc2498d3-ad46-46a0-a65e-e093d7ae9b20` | PAR2 | Colt DCS Paris 2, Villebon-sur-Yvette | `under_construction` | Link existing Colt project; do not merge with nearby Alionis |
| 18 | 120 | `48567de5-3121-4fe2-bf6b-f4be252b37cf` | Prologis | Prologis Tremblay-en-France Data Center redevelopment | `planning` | Create new retrofit; operator/tenant remains unknown |
| 19 | 119 | `c7259266-fae8-4813-a62a-30c55dcb91cf` | SEGRO Bourget | Segro Le Bourget Data Center | `paused` | Link existing project; preserve permit-withdrawal uncertainty and do not claim construction |
| 20 | 121 | `86659df0-c9b8-42d3-b19f-7e755d927e8f` | Segro DC | Segro Bonneuil/Sucy Data Center | `permitted` | Link existing project; add the Sucy parcel and two-municipality alias |
| 21 | 124 | `4efa6c48-43f1-447c-bf57-7441f736fc9f` | Studios | Pôle Image Bry-Villiers data-center component, former Lot E1 | `planning` | Create new project with NEMOA as developer and unknown operator |
| 22 | 123 | `6bc909d9-bbf6-49d3-a176-575ed3f901d9` | Ticolore Computing Coupvray | Unconfirmed Tricolore Computing lead | `unknown` | Keep `needs_research`; do not link to Google Ozans and do not create a project |

## Material evidence decisions

### Existing projects

- **CloudHQ Lisses:** CloudHQ describes two fully permitted 74.4 MW IT buildings, while the
  municipality records only the first building's 2025-06-02 inauguration. The campus therefore
  remains under construction with partial operation. Sources: [CloudHQ](https://cloudhq.com/campus/cdg-campus/),
  [Commune de Lisses](https://www.ville-lisses.fr/wp-content/uploads/2025/06/lisses-mag-144-juillet-aout-2025.pdf).
- **CyrusOne Wissous:** the operator identifies 4.5 MW operational in phase 1, while later phases
  remain incomplete or await authorization. Source: [CyrusOne PAR1](https://www.cyrusone.com/data-centers/emea/paris-france).
- **Data Hills Aulnay:** the Seine-Saint-Denis prefecture published authorization order
  `2025-3758`; no civil-construction evidence was found. Sources: [prefectural dossier](https://www.seine-saint-denis.gouv.fr/Actions-de-l-Etat/Environnement-risques-et-nuisances/1-Installations-classees-pour-la-protection-de-l-environnement/Enquetes-et-consultations-du-public-en-cours/Enquetes-publiques/Dossiers-ICPE/Enquete-publique-centre-de-donnees-Data-Hills-a-Aulnay-sous-Bois),
  [MRAe](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2025-02-12-aulnay-sous-bois_centre_de_donnees_data_hills_avis_adopte_-__1_.pdf).
- **Equinix PA14:** Equinix's ICPE application and Icade reporting identify one common shell with
  two phases. Equinix's 2025 annual report lists both phases under construction. Sources:
  [prefectural filing](https://www.seine-saint-denis.gouv.fr/contenu/telechargement/22966/186070/file/EQUINIX%20(demande%20d%27enregistrement).pdf),
  [Icade 2025 registration document](https://www.icade.fr/finance/publications/document-d-enregistrement-universel-2025.pdf),
  [Equinix 2025 annual report](https://investor.equinix.com/sec-filings/all-sec-filings/content/0001101239-26-000032/eqix-20251231.htm).
- **Icade Rungis:** environmental authorization was granted on 2025-10-29; Icade's newer schedule
  anticipates construction during 2029–2031. Sources: [Val-de-Marne prefecture](https://www.val-de-marne.gouv.fr/Publications/Enquetes-publiques-et-concertations-prealables/Projet-de-centre-de-donnees-informatiques-datacenter-de-la-societe-ICADE-a-Rungis),
  [MRAe](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2025-05-07_rungis_94_projet_de_datacenter_dicade_delibere.pdf).
- **NTT Paris 1:** the MRAe recorded building A in progress, while later buildings remained in an
  authorization process. Sources: [MRAe](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2025-05-07_corbeil-essonnes_91_data_center_village_delibere_.pdf),
  [NTT](https://services.global.ntt/en-in/services-and-products/global-data-centers/global-locations/emea/paris-1-data-center).
- **Campus AI Fouju:** the identity is strong, but the candidate point falls outside the official
  footprint. Sources: [MRAe](https://www.seine-et-marne.gouv.fr/contenu/telechargement/71752/584548/file/2026%2004%2008%20Avis%20MRAe.pdf),
  [RTE](https://assets.rte-france.com/prod/public/2026-01/20260122_CP_RACCORDEMENT_FASTTRACK_CAMPUSIA_VDEF_0.pdf).
- **Digital Realty PAR13:** the authorization covers two data centers; the operational candidate
  on BO0153 and construction record on BO0152 are retained as distinct scopes. Sources:
  [Digital Realty](https://www.digitalrealty.com/fr/data-centers/emea/paris/par13),
  [Essonne inquiry](https://www.essonne.gouv.fr/Publications/Enquetes-publiques/Installations-classees-pour-la-protection-de-l-environnement/LES-ULIS-Ste-DIGITAL-LES-ULIS).
- **Digital Realty Dugny / PAR15:** the operator says campus construction began in 2025 and PAR15
  is the first building, targeted for 2027. PAR15 remains a separately represented building within
  the Dugny campus. Source: [Digital Realty](https://www.digitalrealty.com/fr/about/projects/dugny-digital-hub).
- **Colt Paris 2:** Colt records a 2025-05-14 construction launch. Sources:
  [facility page](https://www.coltdatacentres.net/fr-FR/our-locations/data-centre-locations-europe/paris-2),
  [groundbreaking release](https://www.coltdatacentres.net/fr-FR/press-releases/data-centres/2025/05/paris-ground-breaking).
- **SEGRO Bonneuil/Sucy:** environmental authorization was granted on 2025-09-17; no construction
  start was located. Source: [Val-de-Marne prefecture](https://www.val-de-marne.gouv.fr/Publications/Enquetes-publiques-et-concertations-prealables/Projet-de-centre-de-donnees-informatiques-datacenter-de-la-societe-SEGRO-a-Bonneuil-sur-Marne).

### New scopes

- **Galileo GSMC-FR:** EU law states that work on the French site ended in 2017; EUSPA currently
  describes Saint-Germain-en-Laye as an active GSMC site. Sources: [EU decision 2018/115](https://eur-lex.europa.eu/eli/dec_impl/2018/115/oj/eng),
  [EUSPA](https://www.euspa.europa.eu/eu-space-programme/galileo/galileo-security-monitoring-centre).
- **Goodman PAR01:** authorization was granted in 2024. The July 2026 substation energization opens
  the way to campus construction, so the canonical status is limited to `site_preparation`.
  Sources: [MRAe](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2023-11-02_tremblay-en-france_data_center_goodman_avis_delibere.pdf),
  [Goodman](https://fr.goodman.com/immobilier-dentreprise/nos-disponibilites/par01).
- **Equinix PA16:** environmental authorization `IC-25-140` was granted on 2025-12-04. It is a
  separate building but part of the same environmental project as PA12x. Sources:
  [MRAe](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2025-04-23-avis_projet_dc_pa_16_argenteuil_equinix_avis_delibere_.pdf),
  [authorization](https://www.val-doise.gouv.fr/contenu/telechargement/31611/232452/file/IC-25-140_EQUINIX%2BPT.pdf).
- **ITrium 1:** an investment authority and the municipal MRAe record actual construction; no
  dated commissioning source was found. Sources: [Île-de-France Investissements & Territoires](https://idf-invest-territoires.fr/itrium-green-data-center-2/),
  [MRAe](https://www.jouy-en-josas.fr/iso_album/avis_mrae_du_23_octobre.pdf).
- **Goodman PAR02 A/B:** municipal records publish separate permits and environmental
  authorizations. Goodman states 108 MW IT for the two-building site, 54 MW IT per building.
  Sources: [municipal environmental acts](https://www.villeneuve-saint-georges.fr/l-actu-a-villeneuve/1969-autres-actes-reglementaires.html),
  [Goodman PAR02](https://fr.goodman.com/fr-fr/immobilier-dentreprise/nos-disponibilites/par02).
- **Prologis Tremblay:** the regional approval describes a 30 MW IT data center with a requested
  45 MW RTE connection, but explicitly does not prejudge planning permission. Source:
  [regional approval](https://www.prefectures-regions.gouv.fr/ile-de-france/irecontenu/telechargement/123225/913590/file/recueil-idf-036-2024-12-recueil-des-actes-administratifs-special%20du%2018.12.2024.pdf).
- **Pôle Image Bry-Villiers:** the MRAe identifies a 30,130 m² data-center component. Later permit
  records merged former Lot E1 with the studio lot without explicitly cancelling the component.
  Source: [MRAe](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2024-04-10_bry-villiers-sur-marne_94_projet_pole_image_avis_delibere.pdf).

## Guardrails and unresolved items

- DRIEAT status values remain attributed discovery evidence and are not canonical claims by
  themselves.
- `en projet` never implies a granted permit. `en construction` requires corroborating scope and
  project-specific evidence.
- PA12x/PA16, PAR02 A/B, PA14 phases, PAR13 scopes, PAR15/campus, and CDG1/CDG2 must not be summed
  as unrelated campuses.
- The 108 MW IT PAR02 campus value is represented as 54 MW IT per building and must not also be
  stored as an independently aggregable third campus project.
- The Prologis 45 MW figure is a requested grid connection, not IT capacity.
- The Goodman PAR01 energized substation supports `site_preparation`, not data-hall construction.
- Ticolore/Tricolore Coupvray has no site-specific primary evidence beyond DRIEAT. It remains in
  quarantine and is not Google Ozans-Châteauroux.

## Methodology

The review used DRIEAT records for discovery, then checked operator, MRAe, prefectural,
municipal, cadastral, court, EU and grid sources. Identity, building/site/campus scope, location,
capacity semantics and lifecycle were decided independently. Proximity was used only as a review
signal. No historical claim or candidate snapshot was deleted.
