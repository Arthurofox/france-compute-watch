# Manual Review of the 50 Residual Data-Center Candidates

*Review date: 2026-07-21 | Candidates: 50 | Automatic merges: 0 | Canonical changes: 0*

## Evidence boundary

This report manually reviews the complete 50-candidate queue left after the reproducible RNB,
cadastre, and Géoplateforme residual pass. It records source-backed analyst dispositions; it does
not update discovery coordinates, merge candidates, create canonical projects, or promote status
claims. A precise address can still cover multiple buildings, and a campus or product-location
code is never silently converted into a building.

Frozen inputs:

- Cluster inventory SHA-256: `4bcc57afc5a3957c766036883b6e4d23464550465d21e2b81fbda77675de215c`
- Residual manifest SHA-256: `9539e4463421a68cd1d8c7d2e2de8ec261e96246e085fa41488518dc896ff333`
- Sorted 50-candidate ID set SHA-256: `33920643aaf4caabbad34cbc27bb0641ca2c2d84b30f4ce3c7eb6d32f89b2138`

## Disposition counts

- `inactive_unverified`: 1
- `link_duplicate`: 3
- `link_existing`: 4
- `needs_confirmation`: 4
- `non_physical_code`: 5
- `reclassify_pop`: 3
- `reject_false_positive`: 2
- `resolved_identity_bad_coordinate`: 1
- `resolved_phase`: 2
- `resolved_precise`: 14
- `resolved_site`: 11

`needs_confirmation` is the only open research category. Other non-location outcomes are positive
classifications: duplicate/site links, non-physical product codes, telecom POPs, inactive records,
or false positives.

## Complete candidate register

| Candidate ID | Candidate | Disposition | Verified location or scope | Coordinate semantics | Confidence | Recommended review action | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `00ee420f-f4d7-4050-a0de-0839735869da` | DTIX Dijon | `resolved_precise` | 9 Boulevard de l'Europe, 21800 Chevigny-Saint-Sauveur | 47.281448, 5.135839 | High | Keep as current data center; use verified number 9. | [DTIX ISO certificate](https://www.dtix.fr/wp-content/uploads/2025/12/20251202-Certificat-ISO-27001.pdf); [DTIX](https://www.dtix.fr/) |
| `013219a1-007e-49b8-bff7-bf9a8956700a` | Neuf Caen | `reclassify_pop` | Rue de la Cotonnière, 14000 Caen | — | High | Reclassify as an UltraEdge telecom PoP, not a data center. | [UltraEdge Normandy](https://www.ultraedge.com/regions/normandie); [PeeringDB](https://www.peeringdb.com/fac/719) |
| `01960f5a-167e-4055-ba8d-43740fd20629` | DTiX Chalon-sur-Saône | `resolved_site` | 999 Rue de Corcelle, 71880 Châtenoy-le-Royal | — | High address | Keep; exact building point remains unpublished. | [DTIX facilities](https://www.dtix.fr/les-datacenters-dtix/); [Covage 2026 list](https://www.covage.com/wp-content/uploads/2026/02/BPEDC-Liste-DC-Covage-17022026.pdf) |
| `0af74bb1-0929-455d-a284-78fa192d98ae` | Telehouse Paris Jeûneurs | `resolved_precise` | 38 Rue des Jeûneurs, 75002 Paris | 48.869708, 2.344165 | High | Keep; unique RNB building RNS9J6DKBB42. | [Telehouse](https://www.telehouse.com/global-data-centers/emea/paris-data-centers-and-hosting-services/telehouse-paris-jeuneurs/); [Annuaire des Entreprises](https://annuaire-entreprises.data.gouv.fr/entreprise/408024115) |
| `0ca46227-3b3d-4b2b-b0db-12ffba04a2a3` | BT-BLUE Datacenter 1 | `resolved_precise` | ZI de Bellevue, 32 Rue Blaise Pascal, 35220 Châteaubourg | 48.100625, -1.403764 | High site / medium-high number | Keep under current BLUE/BT-BLUE identity. | [BT-BLUE HDS certificate](https://www.bt-blue.com/wp-content/uploads/2026/03/Certificate-BRETAGNE-TELECOM-HDS.pdf); [France Datacenter](https://www.france-datacenter.fr/actualite/entretien-nicolas-boittin-bretagne-telecom/) |
| `1181859d-9d6e-4279-add5-7bb4aee73b8e` | Digital Realty Paris PAR4 | `link_duplicate` | 21 Rue du Port, Parc de l'Île–Allée Bleue, 92000 Nanterre | 48.894250, 2.174944 | High | Link to the official PAR4 candidate; definite source duplicate. | [Digital Realty PAR4](https://www.digitalrealty.com/fr/data-centers/emea/paris/par4); [Annuaire des Entreprises](https://annuaire-entreprises.data.gouv.fr/entreprise/423945799) |
| `15b19ebb-d6f6-411d-8253-391b80585d32` | OVHcloud GRA9 | `non_physical_code` | Gravelines campus, 59820 Gravelines | — | High | Retain as product-location provenance; do not count as a physical data center. | [OVHcloud product availability](https://www.ovhcloud.com/fr/public-cloud/regions-availability/); [OVHcloud physical regions](https://www.ovhcloud.com/en/about-us/global-infrastructure/regions-new/) |
| `1bec24ff-0ba4-4a72-846a-d6e95431cef4` | OVHcloud SBG7 | `non_physical_code` | 9 Rue du Bassin de l'Industrie, 67000 Strasbourg (campus context only) | — | High | Product code only; do not merge with or count as SBG5. | [OVHcloud physical regions](https://www.ovhcloud.com/en/about-us/global-infrastructure/regions-new/); [Géorisques](https://www.georisques.gouv.fr/risques/installations/donnees/details/0003012388) |
| `20319849-f63a-45da-82a6-689b4094c7b7` | Neuf Cesson | `resolved_precise` | 7–9 Allée de Bray, ZA de Bray, 35510 Cesson-Sévigné | 48.109900, -1.613540 | High | Keep as current UltraEdge Rennes data center; preserve Neuf/SFR history. | [UltraEdge Rennes](https://www.ultraedge.com/datacenter/rennes); [PeeringDB](https://www.peeringdb.com/fac/720) |
| `23c8a2a2-a4ea-4ee4-b1a1-c84a7483141a` | OVHcloud GRA1 | `link_existing` | ZI des Huttes – Route de la Ferme Masson, 59820 Gravelines | 51.016718, 2.154799 | High | Link to shared Gravelines building/site; internal DC section, not a separate building. | [Official public-inquiry report](https://www.nord.gouv.fr/contenu/telechargement/97236/691512/file/Rapport%20d%27enqu%C3%AAte%20publique%20-%20OVH%20CLOUD%20%C3%A0%20GRAVELINES.pdf); [Géorisques](https://www.georisques.gouv.fr/risques/installations/donnees/details/0100021020) |
| `34fc41d9-7f01-408c-9803-1ede6d7280a6` | Digital Realty MRS5 | `resolved_phase` | Former sugar-silo parcel 807-A-134, between port gates 3 and 4, Marseille 2e | — | High parcel / low point | Keep as distinct MRS5 project/phase; reject stale MRS3 coordinates on operator HTML. | [Prefectural authorization](https://www.bouches-du-rhone.gouv.fr/contenu/telechargement/57962/413147/file/DigitalMrs5SansAnnexeConfidentielleMarseilleAPauto-20241209.pdf); [Digital Realty MRS5](https://www.digitalrealty.com/fr/data-centers/emea/marseille/mrs5) |
| `3652fbff-87c7-4b37-8f9d-8803e82992e1` | Digital Realty MRS3 | `resolved_precise` | Port enclosure, Gate 4, Building MRS3, 13015 Marseille | 43.338650, 5.346460 | High address / medium-high point | Keep as distinct port building; do not inherit aggregate PeeringDB point. | [Digital Realty MRS3](https://www.digitalrealty.com/fr/data-centers/emea/marseille/mrs3); [DREAL inspection](https://www.georisques.gouv.fr/webappReport/ws/installations/inspection/3bxvbRPUnpVwMeLd6otXs3Ghr7kIjxWB) |
| `382f2ffc-1a19-4776-82be-2c054cb9eddf` | Digital Realty MRS4 | `resolved_precise` | Port enclosure, Gate 4, Building MRS4, 13015 Marseille | 43.339610, 5.346700 | High address / medium-high point | Keep as distinct port building. | [Digital Realty MRS4](https://www.digitalrealty.com/fr/data-centers/emea/marseille/mrs4); [Géorisques](https://www.georisques.gouv.fr/risques/installations/donnees/details/0006413799) |
| `3df7eea8-1062-42a0-8ddb-b4d9b5f55ace` | Sanef Telecom Reims | `needs_confirmation` | ZAC Reims-Thillois / Parc commercial Champéa, 51370 Thillois | — | High existence / medium-low exact address | Keep facility lead; exact postal address still needs operator confirmation. | [Sanef Télécoms](https://www.groupe.sanef.com/fr/nous-connaitre/sanef-telecoms); [PeeringDB](https://www.peeringdb.com/fac/732) |
| `44bbc43a-1d11-495b-8bfe-6714906fc570` | DC Microsoft | `resolved_site` | RD52 project site, Petit-Landau–Hombourg, 68490 | 47.743554, 7.528263 (campus land point) | High | Link to Microsoft Petit-Landau/Hombourg campus; greenfield point is not a building centroid. | [Haut-Rhin public inquiry](https://www.haut-rhin.gouv.fr/Publications/Consultation-du-public-et-installations-classees/Avis-de-consultation/2026-05-13-MICROSOFT-1985-France-Sarl-a-Petit-Landau-et-Hombourg); [m2A plan](https://www.m2a.fr/wp-content/uploads/2025/10/2025_10_13_99_DE-2762C.pdf) |
| `4526ba07-b99d-4c3c-bd29-e9abce76a383` | Cassin1 | `resolved_precise` | 27 Avenue René-Cassin, 86360 Chasseneuil-du-Poitou | 46.660874, 0.356192 | High | Keep; correct stale PeeringDB postcode 86130 to 86360 in review context. | [Datacampus](https://datacampus.fr/datacenter); [BODACC](https://www.bodacc.fr/pages/annonces-commerciales-detail/?q.id=id%3AC201801339295) |
| `4aaa3555-2b7e-46fb-8cdf-2ed39f4d3612` | RUBIX DATACENTER - DC-1 | `resolved_site` | 60 Allée Gustave Eiffel, 71200 Le Creusot | — | High address | Keep; Boulevard de l'Industrie and Allée Gustave Eiffel refer to the same parcel BH297. | [RUBIX contact](https://rubix-datacenter.fr/contact/); [public land document](https://www.creusot-montceau.org/wp-content/uploads/wpallimport/files/seances/seance_108318/21_d1661506421600.pdf) |
| `4f39cc03-223e-47d9-a33a-a61cd2b36673` | Maxnod | `resolved_precise` | 1411 Route de Sandrans, ZA Chanstrival, 01990 Saint-Trivier-sur-Moignans | 46.069307, 4.915916 | High | Keep; retain 2023 fire history while current sources show continued activity. | [Maxnod access](https://www.maxnod.com/index.php?page=acces); [ADÉLI contract](https://www.adeli.biz/pdf/conditions%20particulieres%20fibre%20noire%20debit%20garanti%20lambda.pdf) |
| `55b4b21f-5349-4d74-8004-bdfb82c1274f` | Somme-numerique DC1 | `resolved_precise` | 43 Avenue d'Italie, 80090 Amiens | 49.871457, 2.281160 | High | Replace legacy Rue Saint-Fuscien location in review context. | [Somme Numérique hosting](https://www.sommenumerique.fr/services/informatique-et-connectivite/hebergement-de-serveur/); [Somme Numérique contact](https://www.sommenumerique.fr/contact/) |
| `56cd6c9b-2e85-48ab-9ac2-e70e82c1b46f` | Equinix PA9X | `resolved_site` | 114 Rue Ambroise Croizat, 93200 Saint-Denis | Operator point 48.928220, 2.352008; building candidate 48.926852, 2.348975 | High address / medium building | Keep distinct PA9x facility; address is campus-shared, building assignment remains secondary. | [Equinix PA9x](https://www.equinix.com/data-centers/europe-colocation/france-colocation/paris-data-centers/pa9x); [Géorisques](https://www.georisques.gouv.fr/risques/installations/donnees/details/0007407362) |
| `5aff8c88-1ef0-4e71-a11d-2614457ba367` | OVHcloud GRA5 | `non_physical_code` | Gravelines campus, 59820 Gravelines | — | High | Product-location code; do not count as an additional building. | [OVHcloud availability](https://www.ovhcloud.com/fr/public-cloud/regions-availability/); [OVHcloud physical regions](https://www.ovhcloud.com/en/about-us/global-infrastructure/regions-new/) |
| `5bd245e8-a8e3-40c5-a9fd-78ea9888889d` | Digital Realty PAR3 | `resolved_precise` | 7–9 Avenue des Arts et Métiers, 93200 Saint-Denis | 48.914694, 2.362417 | High | Keep; link official and PeeringDB records as source duplicates. | [Digital Realty PAR3](https://www.digitalrealty.com/fr/data-centers/emea/paris/par3); [Annuaire establishment](https://annuaire-entreprises.data.gouv.fr/etablissement/42394579900066) |
| `5c3369ba-463d-4141-a291-818820b8c9df` | OT - Rezé | `link_duplicate` | 24 Rue Félix-Eboué, 44400 Rezé | 47.196473, -1.561053 | High | Link as legacy Oceanet/tenant alias of current UltraEdge Rezé; no second site. | [UltraEdge Pays de la Loire](https://www.ultraedge.com/regions/pays-de-la-loire); [PeeringDB UltraEdge](https://www.peeringdb.com/fac/4472) |
| `6bc909d9-bbf6-49d3-a176-575ed3f901d9` | Ticolore Computing Coupvray | `needs_confirmation` | DRIEAT road point near Les Cents Arpents, Coupvray | 48.883337, 2.806366 (source lead only) | Low-medium | Retain as a DRIEAT lead; no parcel, permit, ICPE, MRAe, or operator confirmation found. | [DRIEAT dataset](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france); [distinct Tricolore Ozans project](https://www.debatpublic.fr/data-center-ozans-chateauroux-de-google-et-son-raccordement-electrique-8996) |
| `726d7456-28e5-4b2c-bf87-a4801143fd5f` | Equinix BX1 | `link_existing` | 39 Rue de Strasbourg, 33520 Bruges | 44.895940, -0.610990 | High | Link to existing BX1/Bruges candidate and site; do not add another facility. | [Equinix BX1](https://www.equinix.com/fr/fr/data-centers/europe-colocation/france-colocation/bordeaux-data-centers/bx1); [France-IX Bordeaux](https://www.franceix.net/en/infrastructure/our-exchange-points-in-france/france-ix-bordeaux/) |
| `795f282b-04e8-44af-af63-3a92f74a7a2d` | MGX Fouju | `resolved_identity_bad_coordinate` | Campus AI Fouju, south-west edge of Fouju, Seine-et-Marne | Reject DRIEAT point 48.584928, 2.740684 | High | Link identity to Campus AI Fouju; reject point because it falls on Crisenoy parcel ZL145 outside official footprint. | [MRAe map](https://www.seine-et-marne.gouv.fr/contenu/telechargement/71752/584548/file/2026%2004%2008%20Avis%20MRAe.pdf); [RTE–Campus AI](https://assets.rte-france.com/prod/public/2026-01/20260122_CP_RACCORDEMENT_FASTTRACK_CAMPUSIA_VDEF_0.pdf) |
| `7f41bb38-ed6d-443f-bb54-539f93d6fdc1` | Valorem OSM way 1426724850 | `reject_false_positive` | Sainte-Rose battery storage facility, Guadeloupe | — | Very high | Reject: BESS technical building incorrectly tagged as data center in OSM. | [Valorem battery storage](https://www.valorem-energie.com/en/battery-energy-storage-systems/); [OSM storage enclosure](https://www.openstreetmap.org/way/1426724848) |
| `8da6ba3f-7447-4760-9ecd-6c15ff8164d7` | Scaleway DC2 | `link_existing` | 29 Rue Édith Cavell, 94400 Vitry-sur-Seine | 48.794729, 2.411819 | High | Link to existing DC2 site; preserve Scaleway history and current OPCORE operator. | [Scaleway/OPCORE certificate](https://www-uploads.scaleway.com/IS_787020_FR_e169d24d43.pdf); [DRIEAT inspection](https://georisques.gouv.fr/webappReport/ws/installations/inspection/5VS5FFLcp2Cz8OKQa1shxSND78Vhu4Vz) |
| `93559cfe-cf3d-46df-9bf3-0f918ce337cf` | OVHcloud GRA7 | `non_physical_code` | Gravelines campus, 59820 Gravelines | — | High | Product-location code; do not count as an additional building. | [OVHcloud availability](https://www.ovhcloud.com/fr/public-cloud/regions-availability/); [OVHcloud physical regions](https://www.ovhcloud.com/en/about-us/global-infrastructure/regions-new/) |
| `95967c3c-af85-45eb-a4de-b39783da274f` | Neuf Rouen | `reclassify_pop` | Chemin de l'Allée / Rond-point des Vaches, 76800 Saint-Étienne-du-Rouvray | — | High classification / medium point | Reclassify as UltraEdge telecom PoP, not a data center. | [UltraEdge Normandy](https://www.ultraedge.com/regions/normandie); [PeeringDB](https://www.peeringdb.com/fac/728) |
| `96873739-0c95-42b7-aed1-775f87bd1e4e` | Telehouse TH3 Magny-Les-Hameaux | `resolved_site` | 1 Rue Pablo Picasso, ZAC de Gomberville, 78114 Magny-les-Hameaux | 48.726529, 2.079394 (entrance) | High campus | Keep as TH3 campus; nine/multiple buildings mean no unique RNB building. | [Telehouse TH3](https://www.telehouse.fr/connectivite-data-center-telehouse/france/paris/telehouse-paris-magny-les-hameaux/); [Telehouse site specification](https://www.telehouse.com/wp-content/uploads/2017/03/telehouse_Paris_magny_les_hameaux.pdf) |
| `a13adf29-93fc-4a58-ae8e-b9fcf2d03915` | Equinix PA8X | `resolved_site` | 110 bis Avenue du Général Leclerc, Building 19, 93500 Pantin | BAN point 48.899236, 2.409169; OSM building candidate 48.900702, 2.421986 | High address / medium building | Keep; preserve operator postcode/address-document conflicts and avoid claiming BAN point as centroid. | [Equinix PA8x](https://www.equinix.com/fr/fr/data-centers/europe-colocation/france-colocation/paris-data-centers/pa8x); [Annuaire establishment](https://annuaire-entreprises.data.gouv.fr/entreprise/429840853) |
| `a88e731c-2149-4972-b6e6-a211f24fa4e8` | Viatel Amiens | `needs_confirmation` | 522 Rue d'Abbeville, Parc d'Étouvie, 80000 Amiens | 49.911649, 2.253503 | High identity/address / medium facility | Preserve Viatel→Zayo lineage; current commercial data-center function needs confirmation. | [Zayo establishment](https://www.pappers.fr/entreprise/zayo-infrastructure-france-sa-413567132); [PeeringDB legacy record](https://www.peeringdb.com/fac/1783) |
| `aad3fdac-d009-4395-96f4-63b2c227c491` | Digital Realty PAR5 | `resolved_precise` | 11–13 Avenue des Arts et Métiers, 93200 Saint-Denis | 48.914139, 2.362417 | High | Keep; link official and PeeringDB duplicates, but do not merge unrelated 4 Rue du Sel OSM record. | [Digital Realty PAR5](https://www.digitalrealty.com/fr/data-centers/emea/paris/par5); [Annuaire establishment](https://annuaire-entreprises.data.gouv.fr/etablissement/42394579900074) |
| `b63de901-8f49-4434-8c57-e4a09a9c2c2e` | Betech Solution | `inactive_unverified` | Only historical PO box BP 50039, 28631 Gellainville Cedex | — | High inactivity / no site confidence | Mark historical candidate inactive/unverified; company dissolved and no successor facility found. | [PeeringDB](https://www.peeringdb.com/fac/2703); [company history](https://entreprises.lefigaro.fr/betech-solution-bts-28/entreprise-807381157) |
| `b8e25bfc-1113-4614-80ce-02bc704f9dbc` | Valorem OSM way 1426724849 | `reject_false_positive` | Sainte-Rose battery storage facility, Guadeloupe | — | Very high | Reject: BESS technical building incorrectly tagged as data center in OSM. | [Valorem battery storage](https://www.valorem-energie.com/en/battery-energy-storage-systems/); [OSM object](https://www.openstreetmap.org/way/1426724849) |
| `b8f848e5-8d07-43f8-91c0-2ec803791318` | Orange / Val de Rueil | `resolved_site` | 7 Voie de l'Orée, Parc d'Affaires des Portes, 27100 Val-de-Reuil | 49.262794, 1.190500 | Very high campus | Keep as multi-parcel Orange Normandy campus; normalize municipality spelling. | [Eure ICPE dossier](https://www.eure.gouv.fr/content/download/26479/176798/file/INGEROP_ProjetsORANGE_ND2_RevA_bis.pdf); [Géorisques](https://www.georisques.gouv.fr/risques/installations/donnees/details/0005804966) |
| `bd1d24a5-0743-4a7d-9b1b-14a799f266a6` | OT - Capella | `resolved_site` | 6 Rue Képler, 44240 La Chapelle-sur-Erdre | 47.264532, -1.552822 | High site | Keep; certified CAPELLA/RTE site, but multiple buildings share the address. | [CELESTE/Oceanet ISO certificate](https://www.celeste.fr/wp-content/uploads/2025/09/Certi-Trust-Certificat-ISO-27001-COFRAC-FR-CELESTE-SIGNED.pdf); [PeeringDB](https://www.peeringdb.com/fac/3590) |
| `c105c62b-c208-4538-8625-84a85176567f` | OVHcloud GRA11 | `non_physical_code` | Gravelines campus, 59820 Gravelines | — | High | Product-location code; do not count as an additional building. | [OVHcloud availability](https://www.ovhcloud.com/fr/public-cloud/regions-availability/); [OVHcloud physical regions](https://www.ovhcloud.com/en/about-us/global-infrastructure/regions-new/) |
| `cac1fab8-3c82-4fd9-9f18-8b9a13557e88` | Serinya Telecom | `needs_confirmation` | ZA du Polen, Route de Montville, 76710 Eslettes | — | High office / low data-center site | Keep as office/NOC plus unverified facility; no defensible point or parcel. | [Annuaire des Entreprises](https://annuaire-entreprises.data.gouv.fr/entreprise/751005190); [Serinya](https://serinyatelecom.fr/) |
| `cd5a94b0-e881-4bd3-9bc5-af8612932a0e` | Digital Realty PAR13 | `resolved_precise` | 14 Rue de l'Orme à Moineaux, 91940 Les Ulis | 48.677889, 2.207583 | High | Keep operational PAR13 on parcel BO0153; distinguish separate DRIEAT construction phase BO0152. | [Digital Realty PAR13](https://www.digitalrealty.com/fr/data-centers/emea/paris/par13); [DRIEAT dataset](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) |
| `cfeeb737-41e4-431c-b731-9f29f817152b` | Telehouse TH2 Voltaire | `resolved_site` | 137 Boulevard Voltaire, 75011 Paris | 48.856082, 2.383332 | High site | Keep; address maps to three RNB components, not one forced building. | [Telehouse TH2](https://www.telehouse.fr/connectivite-data-center-telehouse/france/paris/telehouse-paris-voltaire/); [2026 expansion](https://www.telehouse.fr/actualites/le-datacenter-emblematique-th2-paris-voltaire-setend-avec-linauguration-dun-nouvel-etage-it/) |
| `d505687d-a71d-4a48-b0b8-21d7184c94f0` | Felix Datacenter | `resolved_site` | 5 Rue Félix Broche, 98800 Nouméa | -22.269431, 166.461007 | Medium-high | Retain exact OSM building; direct Nautile facility confirmation remains absent. | [OSM building](https://www.openstreetmap.org/way/909192653); [Nautile](https://www.nautile.nc/); [PeeringDB network](https://www.peeringdb.com/net/3050) |
| `dc2539bd-1d9f-4cef-a8db-743d9a14c7d1` | PAR15 | `resolved_phase` | Dugny Digital Hub, 1 Avenue de la 2ème Division Blindée, 93440 Dugny | 48.955844, 2.425501 | Very high | Keep PAR15 as first campus building on authorized parcel OJ105; preserve 2027/2030 date conflict. | [Prefectural parcel annex](https://www.seine-saint-denis.gouv.fr/contenu/telechargement/26830/215291/file/APA%202025-1024%20du%2006_03_2025_DigitalDugny_Annexes_vf.pdf); [Digital Realty Dugny](https://www.digitalrealty.com/fr/about/projects/dugny-digital-hub) |
| `e088179d-4a28-4459-a203-dd1c5f7315e9` | Digital Realty MRS2 | `resolved_precise` | Port enclosure, Gate 4, Building MRS2, 13015 Marseille | 43.338650, 5.347120 | High address / medium-high point | Keep as distinct port building; reject operator campus marker as centroid. | [Digital Realty MRS2](https://www.digitalrealty.com/fr/data-centers/emea/marseille/mrs2); [Géorisques](https://www.georisques.gouv.fr/risques/installations/donnees/details/0006413104) |
| `e52a3002-7178-4e25-ba21-cf1c8762e77a` | DATA4 Paris Marcoussis - PAR1 | `link_duplicate` | PAR1 campus, Route de Nozay / 3 Route de Marcoussis, Nozay–Marcoussis | 48.647825, 2.236706 | High | Link to existing PAR01; preserve both official municipality/address formulations. | [DATA4 campus access plan](https://www.data4group.com/wp-content/uploads/2024/10/2024_PARIS_campus_access_plan-1.pdf); [DATA4 Paris campus](https://www.data4group.com/en/data-center-in-paris-france/) |
| `eb191622-525b-4429-ae3d-0898a4b36b15` | NetaPOP Besançon | `reclassify_pop` | ZA Trépillot, 25000 Besançon | — | High classification | Reclassify as telecom POP/edge technical facility, not a major conventional data center. | [Netalis NetaPOP definition](https://www.netalis.fr/2019/03/25/reseau-netalis-cree-un-ecosysteme-de-netapop/); [Netalis network](https://www.netalis.fr/a-propos/connectivite/) |
| `f07cd926-e137-4dfa-84a6-1de39b841c53` | PAM00 | `resolved_site` | 3 Avenue de Gabriélat, 09100 Pamiers | 43.146549, 1.606448 | High campus / medium building | Keep access/campus point; ADISTA says its agency is adjacent to PAM00. | [ADISTA Pamiers](https://www.adista.fr/agences/agence-adista-pamiers/); [PeeringDB](https://www.peeringdb.com/fac/10854) |
| `f0dfb329-bb73-4d2f-be96-7e6a8102a597` | Digital Realty PAR4 | `resolved_precise` | 21 Rue du Port, Parc de l'Île–Allée Bleue, 92000 Nanterre | 48.894250, 2.174944 | High | Keep canonical review anchor; unique RNB building NZMQ45B622XX. | [Digital Realty PAR4](https://www.digitalrealty.com/fr/data-centers/emea/paris/par4); [official factsheet](https://go2.digitalrealty.com/rs/087-YZJ-646/images/PAR4_FR_factsheet_022025.pdf?version=0) |
| `f575f1a6-a1d2-4f9f-8f8f-65cb742cba44` | OVHcloud GRA3 | `link_existing` | ZI des Huttes – Route de la Ferme Masson, 59820 Gravelines | 51.016718, 2.154799 | High | Link internal GRA3 section to shared Gravelines building/site. | [Official public-inquiry report](https://www.nord.gouv.fr/contenu/telechargement/97236/691512/file/Rapport%20d%27enqu%C3%AAte%20publique%20-%20OVH%20CLOUD%20%C3%A0%20GRAVELINES.pdf); [RNB parcel lookup](https://rnb-api.beta.gouv.fr/api/alpha/buildings/plot/59273000AI0052/) |

## Cross-candidate conclusions

### Definite duplicates and existing-site links

- The two PAR4 records are the same Digital Realty facility in Nanterre.
- DATA4 “Paris Marcoussis – PAR1” is the same PAR01 campus already represented under the
  Nozay/Marcoussis address variants.
- OT Rezé is a legacy Oceanet/tenant alias at the current UltraEdge Rezé site.
- Scaleway DC2 is the historical identity of the site now operated by OPCORE.
- Equinix BX1 already has a located Bruges representation.
- OVHcloud GRA1 and GRA3 are internal data-center sections in one shared Gravelines building.

### Records that must not add physical data centers

- OVHcloud GRA5, GRA7, GRA9, GRA11, and SBG7 are active product-location codes, but current
  operator and administrative inventories do not describe five corresponding physical buildings.
- Neuf Caen, Neuf Rouen, and NetaPOP Besançon are telecom POP/edge records rather than conventional
  major data centers.
- The two Valorem OSM buildings are part of a 5 MW / 5 MWh battery storage plant. Their
  `telecom=data_center` tags are false positives.
- BeTech Solution is a dissolved historical operator with no public successor facility.

### Important location conflicts retained

- MRS5 is resolved to a prefectural parcel at the former sugar silo. The operator HTML repeats MRS3
  coordinates and must not be used as an MRS5 building point.
- The DRIEAT MGX point lies on Crisenoy parcel ZL145 outside the official Campus AI Fouju footprint;
  identity is resolved, but that coordinate is rejected.
- Equinix PA8x has a verified Pantin address, while Equinix documents contain conflicting postcode
  and Saint-Denis rows. The address is usable; an exact building centroid remains secondary.
- Equinix PA9x is a distinct facility at a campus-shared Saint-Denis address. The operator point and
  mapped-building centroid retain different semantics.
- PAR13 has an operational building on BO0153 and a separate DRIEAT construction phase on BO0152.
  These should remain two scoped records within one campus.
- PAR15 is confirmed on an authorized Dugny parcel; the operator's 2027 target and DRIEAT's 2030
  value remain competing dated claims.

## Remaining human follow-up

Only four candidates retain `needs_confirmation`:

1. **Ticolore/Tricolore Coupvray** — genuine DRIEAT lead, but no public parcel, permit, ICPE,
   environmental opinion, or operator announcement was found.
2. **Sanef Telecom Reims** — facility existence is supported, but the exact ZAC/Champéa postal
   point remains unpublished.
3. **Viatel/Zayo Amiens** — identity and address are resolved; current commercial data-center
   function is not independently confirmed.
4. **Serinya Telecom Eslettes** — active office/NOC and hosting business are confirmed, but no
   public evidence isolates a data-center building.

## Methodology

Research followed the project source order: current operator materials, public company records,
French administrative/environmental records, network registries, then secondary infrastructure
sources. High-confidence physical conclusions normally use two independent source families.
Official BAN, RNB, cadastre, and source-published coordinates are labelled by their actual
semantics; street centroids and campus entrance points are not presented as building centroids.
Every unresolved point remains explicit.
