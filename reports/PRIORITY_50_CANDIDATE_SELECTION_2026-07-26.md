# Priority 50 candidate selection — 2026-07-26

## Outcome

This local-only triage selects exactly **50** records from the **1,143** candidates whose
`review_status` is `NEW`. It is a research queue, not a validation, promotion, lifecycle
confirmation, or merge decision. Every factual conclusion still requires source-level review.

Candidates carrying an earlier explicit decision in the national deduplication, manual-50, or
DRIEAT decision artifacts were excluded. Current database fields, latest local snapshots, the
national cluster review, and existing decision artifacts were the only inputs.

## Scoring method

The deterministic score is capped to 0–100:

| Component | Maximum | Local signals |
| --- | ---: | --- |
| Lifecycle | 30 | DRIEAT en construction = 30; other government lifecycle values, first-party portfolio status, and mapped construction signals receive less weight. |
| Importance or capacity | 25 | DRIEAT MW band; EnRezo Tier-3 heat-potential proxy; PeeringDB network/IX/carrier footprint; first-party portfolio or explicit physical-building evidence. |
| Identity and location | 20 | Non-generic name, named operator, address, municipality/postcode, and coordinates. |
| Source-family diversity | 15 | 0 for one local source family, 7 for two, 11 for three, and 15 for four or more around the proposed site. |
| No prior decision | 10 | All selected records receive this because earlier explicit decision IDs are ineligible. |

Penalties reduce the score for battery, power or storage false-positive risk; PoP, telecom-only
or technical-site classification; generic identity; zero visible registry footprint; lowest
EnRezo confidence; and an already-suggested canonical match. OSM-only physical leads receive a
conservative telecom-classification discount because the tag can also describe edge or technical
assets; the five retained OSM rows still rank highest inside that source after site deduplication.

Ties are ordered by score descending, source name, case-folded candidate name, then candidate ID.
At most one representative is retained for each site proposal present in the local cluster
artifact. Source caps make the batch operationally diverse: 15 DRIEAT, 12 EnRezo, 10 PeeringDB,
8 first-party portfolio, 5 OSM, and 0 historical-only OVHcloud records. These caps are portfolio
guardrails, not statements about source authority.

## Distribution

### Sources

| Source | Selected | Share |
| --- | ---: | ---: |
| `cerema-enrezo` | 12 | 24% |
| `drieat-idf-datacenters` | 15 | 30% |
| `official-operator-portfolios` | 8 | 16% |
| `openstreetmap` | 5 | 10% |
| `peeringdb` | 10 | 20% |

### Categories

| Category | Selected | Share |
| --- | ---: | ---: |
| Construction lifecycle | 5 | 10% |
| High-capacity operational | 3 | 6% |
| High-energy public inventory | 12 | 24% |
| Mapped physical site | 5 | 10% |
| Network-significant facility | 10 | 20% |
| Official operator inventory | 8 | 16% |
| Operational capacity | 7 | 14% |

## Selected candidates

| Rank | Source record | Candidate | Operator and location | Score | Category | Selection rationale |
| ---: | --- | --- | --- | ---: | --- | --- |
| 1 | [`drieat-idf-datacenters:111`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **Eclairion**<br>`4a076bd7-7038-4f5b-b58a-53a12384919f` | ECLAIRION<br>2 rue de la Libération, 91680 Bruyères-le-Châtel, 91680 Bruyères-le-Châtel | **96** | Construction lifecycle | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 2 | [`drieat-idf-datacenters:7`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **DATA4 DC16**<br>`10df0c06-be33-4246-b1e3-31f9e97d0b39` | DATA4 Group<br>Route de Nozay, 91460 Marcoussis, 91460 Marcoussis | **92** | Construction lifecycle | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 3 | [`drieat-idf-datacenters:2`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **CDG1**<br>`70918324-009c-480b-8c93-b64bfc7738a1` | Cloud HQ FRANCE<br>parc d’activités Léonard de Vinci Lisses, Lisses | **90** | Construction lifecycle | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 4 | [`drieat-idf-datacenters:20`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **TH3 Paris Magny 2**<br>`bf6afbcf-5030-47f0-aca6-14ea3b75eecf` | Telehouse International Corporation<br>1, rue Pablo Picasso 78114 Magny-les-Hameaux, 78114 Magny-les-Hameaux | **89** | Construction lifecycle | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 5 | [`drieat-idf-datacenters:8`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **DATA4 DC01**<br>`f95714b0-fb2f-4878-98d4-421a2c6b190e` | DATA4 Group<br>Route de Nozay, 91460 Marcoussis, 91460 Marcoussis | **80** | High-capacity operational | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 6 | [`drieat-idf-datacenters:97`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **IBX PA2**<br>`a04f5a80-0ffc-4465-81ed-5facab7fbae8` | Equinix, Inc<br>114, rue Ambroise Croizat 93200 Saint Denis, 93200 Saint-Denis | **80** | High-capacity operational | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 7 | [`drieat-idf-datacenters:99`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **PAR10**<br>`cb5653f0-78bc-419d-ba3a-84a47eb25b8f` | Digital Realty Company<br>2-20 Rue Marcel Cachin, 93120 La Courneuve, 93120 La Courneuve | **80** | High-capacity operational | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 8 | [`peeringdb:8406`](https://www.peeringdb.com/fac/8406) | **dc2scale PAR2 (Vélizy-Villacoublay)**<br>`205ce128-4b4e-429e-aefc-b87f7c79de72` | dc2scale SAS<br>16 rue Grange Dame Rose, 78140 Vélizy-Villacoublay | **77** | Network-significant facility | The registry footprint indicates a network-significant facility. Precise operator/address data and multi-source site corroboration support focused reconciliation. |
| 9 | [`peeringdb:226`](https://www.peeringdb.com/fac/226) | **Digital Realty Marseille MRS1/2/3/4**<br>`6a71e16a-0b55-469a-ba24-ad3ccad4db4e` | Digital Realty<br>MRS1: 40 Avenue Roger Salengro, MRS2/3: Port of Marseille, Gate 4; Chemin du Littoral, MRS1: 13003  MRS2/3: 13015 Marseille | **77** | Network-significant facility | The registry footprint indicates a network-significant facility. Precise operator/address data and multi-source site corroboration support focused reconciliation. |
| 10 | [`peeringdb:56`](https://www.peeringdb.com/fac/56) | **Digital Realty Paris PAR1**<br>`db695497-c9cb-49ed-80c7-9fd482a86486` | Digital Realty<br>45 Avenue Victor Hugo, Aubervilliers, 93534 Paris | **77** | Network-significant facility | The registry footprint indicates a network-significant facility. Precise operator/address data and multi-source site corroboration support focused reconciliation. |
| 11 | [`peeringdb:75`](https://www.peeringdb.com/fac/75) | **Digital Realty Paris PAR2**<br>`be9341d7-a76e-4ba8-b54f-7f32354ee6fc` | Digital Realty<br>20 Rue des Gardinoux, Aubervilliers, 93300 Paris | **77** | Network-significant facility | The registry footprint indicates a network-significant facility. Precise operator/address data and multi-source site corroboration support focused reconciliation. |
| 12 | [`peeringdb:498`](https://www.peeringdb.com/fac/498) | **Digital Realty Paris PAR3**<br>`0a620a02-1c73-45bc-8441-707ddd600dcf` | Digital Realty<br>7-9 Avenue des Arts et Métiers, Saint Denis, 93200 Paris | **77** | Network-significant facility | The registry footprint indicates a network-significant facility. Precise operator/address data and multi-source site corroboration support focused reconciliation. |
| 13 | [`peeringdb:842`](https://www.peeringdb.com/fac/842) | **Equinix PA6 - Paris, Condorcet**<br>`61a753e8-4dab-47f8-afa3-928f13792e6d` | Equinix, Inc.<br>10 Rue Waldeck Rochet, Batiment 520, 93300 Paris | **77** | Network-significant facility | The registry footprint indicates a network-significant facility. Precise operator/address data and multi-source site corroboration support focused reconciliation. |
| 14 | [`peeringdb:72`](https://www.peeringdb.com/fac/72) | **Equinix PA7 - Paris, Energy Park**<br>`29b90713-7906-42b9-86b7-39b3d8381086` | Equinix, Inc.<br>130-136 Boulevard de Verdun, Energy Park 9, 92413 Paris | **77** | Network-significant facility | The registry footprint indicates a network-significant facility. Precise operator/address data and multi-source site corroboration support focused reconciliation. |
| 15 | [`peeringdb:181`](https://www.peeringdb.com/fac/181) | **Global Switch Paris**<br>`8d8b60b7-221c-4044-865a-5a8251a51f7a` | Global Switch<br>7-9 rue petit, 92110 Paris | **77** | Network-significant facility | The registry footprint indicates a network-significant facility. Precise operator/address data and multi-source site corroboration support focused reconciliation. |
| 16 | [`peeringdb:655`](https://www.peeringdb.com/fac/655) | **OPCORE - DC2 / PAR2**<br>`999d1865-cc2c-477d-9f0c-72b815fd05e3` | OPCORE<br>29 RUE ÉDITH CAVELL, 94400 Vitry-sur-Seine | **77** | Network-significant facility | The registry footprint indicates a network-significant facility. Precise operator/address data and multi-source site corroboration support focused reconciliation. |
| 17 | [`peeringdb:1402`](https://www.peeringdb.com/fac/1402) | **OPCORE - DC3 / PAR3**<br>`fd165098-f1dd-4dc2-95c2-54868c3feee8` | OPCORE<br>61 RUE JULIAN GRIMAU, 94400 Vitry-sur-Seine | **77** | Network-significant facility | The registry footprint indicates a network-significant facility. Precise operator/address data and multi-source site corroboration support focused reconciliation. |
| 18 | [`official-operator-portfolios:data4:par02`](https://www.data4group.com/en/data-center-in-paris-france/) | **DATA4 PAR02**<br>`5203fce7-7bb9-438d-bd65-239e04320df8` | DATA4<br>15 rue Angiboust, 91460 Marcoussis | **74** | Official operator inventory | A current first-party portfolio record warrants canonical reconciliation. Facility code and address are more precise than a generic inventory lead. |
| 19 | [`official-operator-portfolios:digital-realty:par1`](https://www.digitalrealty.com/fr/data-centers/emea/paris/par1) | **Digital Realty PAR1**<br>`36e87598-1d46-43e6-bb57-084f749afb1d` | Digital Realty<br>45 avenue Victor Hugo, 93300 Aubervilliers (Bâtiment 260), 93300 Paris | **74** | Official operator inventory | A current first-party portfolio record warrants canonical reconciliation. Facility code and address are more precise than a generic inventory lead. |
| 20 | [`official-operator-portfolios:digital-realty:par6`](https://www.digitalrealty.com/fr/data-centers/emea/paris/par6) | **Digital Realty PAR6**<br>`c1fa4da4-e76a-41f3-ade1-d708346736f9` | Digital Realty<br>11‑15 Rue Galilée, Ivry sur Seine 94200, France, 94200 Paris | **74** | Official operator inventory | A current first-party portfolio record warrants canonical reconciliation. Facility code and address are more precise than a generic inventory lead. |
| 21 | [`official-operator-portfolios:digital-realty:par7`](https://www.digitalrealty.com/fr/data-centers/emea/paris/par7) | **Digital Realty PAR7**<br>`940bd86c-471c-415b-b16b-d734bfddfc1b` | Digital Realty<br>1‑3 rue Rateau, 93120 La Courneuve, France, 93120 Paris | **74** | Official operator inventory | A current first-party portfolio record warrants canonical reconciliation. Facility code and address are more precise than a generic inventory lead. |
| 22 | [`drieat-idf-datacenters:12`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **Colt Paris SW**<br>`c24c3ad8-a8e5-45cf-8c54-751a174b6a03` | Colt Technology Services<br>15 Avenue Du Cap Horn 91400 Les Ulis, 91400 Les Ulis | **73** | Operational capacity | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 23 | [`drieat-idf-datacenters:54`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **MAE2**<br>`17a5fea4-60b1-4272-a1ad-713787e56487` | BNP Paribas<br>11 Avenue Johannes Gutenberg - ZAC du Prieuré - Marne la Vallée, Bailly-Romainvilliers | **73** | Construction lifecycle | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 24 | [`drieat-idf-datacenters:106`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **OpCore DC5**<br>`a2d5a9cd-2ee7-4aaa-9a3f-aaf2cda871c1` | OpCore<br>25 Avenue de l'Eguillette - Parc d’activités du Vert-Galant, Saint-Ouen-l'Aumône | **71** | Operational capacity | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 25 | [`drieat-idf-datacenters:45`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **PAR12**<br>`d9ce67b1-e35c-44f4-a650-3ead5ec84d4b` | Digital Realty Company<br>16 Avenue Joseph Froelicher, Ferrières-en-Brie, Ferrières-en-Brie | **71** | Operational capacity | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 26 | [`drieat-idf-datacenters:5`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **Albiant-IT Sirius**<br>`622f407b-bdf8-4b68-94dc-4df6ef1f4457` | Albiant IT (pour Groupe BPCE, Natixis)<br>100 RUE ALFRED KASTLER 77127 LIEUSAINT, 77127 Lieusaint | **69** | Operational capacity | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 27 | [`drieat-idf-datacenters:48`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **BNP Paribas Centre de Traitement Informatique (CTI) Marne Nord**<br>`d3b78170-b87f-4235-9e13-f3652e6ec229` | BNP Paribas<br>6 B Avenue Gutenberg  77600 Bussy-Saint-Georges, 77600 Bussy-Saint-Georges | **69** | Operational capacity | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 28 | [`drieat-idf-datacenters:43`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **Colt Node Malakoff (VAL)**<br>`b79d424a-093a-4fbf-82dc-a1f74e6560e2` | Colt Technology Services<br>27 Rue Pierre Valette, 92240 Malakoff, 92240 Malakoff | **69** | Operational capacity | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 29 | [`drieat-idf-datacenters:96`](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france) | **IBX PA10**<br>`e104c455-883a-44ce-ba6e-10a7a4431a3b` | Equinix, Inc<br>114, rue Ambroise Croizat 93200 Saint Denis, 93200 Saint-Denis | **69** | Operational capacity | Government lifecycle and capacity fields make this a decision-relevant project/site record. Identity, address and coordinates are sufficiently precise for targeted verification. |
| 30 | [`cerema-enrezo:DC20`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **DC4 - Paris**<br>`bb1211c3-771c-4554-996a-1fafe6483738` | OPCORE<br>Paris 15e Arrondissement | **65** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 31 | [`cerema-enrezo:DC273`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **Thésée Datacenter 1**<br>`d18c1d23-3876-4b4f-a1cc-44fb067e381e` | THESEE DATACENTER<br>Aubergenville | **65** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 32 | [`cerema-enrezo:DC513`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **PAX13 - Datacentre IBX**<br>`0e6e4730-3894-451a-aaed-6f5bd672de5b` | Equinix<br>Meudon | **64** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 33 | [`official-operator-portfolios:scaleway:dc1`](https://www.scaleway.com/en/product-availability-by-region/) | **Scaleway DC1**<br>`ee53ea77-f22a-4168-b777-f35d068101c1` | Scaleway<br>Paris | **63** | Official operator inventory | A current first-party portfolio record warrants canonical reconciliation. Facility code and address are more precise than a generic inventory lead. |
| 34 | [`official-operator-portfolios:telehouse:thm1-marseille`](https://www.telehouse.fr/connectivite-data-center-telehouse/france/marseille/) | **Telehouse THM1 Marseille**<br>`bd69c8cb-30bc-43d0-a0bb-8f26448d0658` | Telehouse<br>Marseille | **63** | Official operator inventory | A current first-party portfolio record warrants canonical reconciliation. Facility code and address are more precise than a generic inventory lead. |
| 35 | [`cerema-enrezo:DC312`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **Atos Worldline - Lille 1**<br>`cff332cb-c52f-441c-bee6-95ec1037622d` | WORLDLINE FRANCE<br>Noyelles-lès-Seclin | **62** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 36 | [`cerema-enrezo:DC267`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **BORDEAUX PERY NETCENTER**<br>`436cf861-c066-4634-800c-9a56307faff6` | UltraEdge<br>Bordeaux | **61** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 37 | [`cerema-enrezo:DC121`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **MRS3**<br>`c4817b51-9084-49f5-9cce-9ac78f0e9b6d` | Digital Realty<br>Marseille 15e Arrondissement | **61** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 38 | [`cerema-enrezo:DC157`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **RBX-6**<br>`c68ae98d-2e39-41e6-b8b7-20e8a9f3188b` | OVH<br>Roubaix | **61** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 39 | [`cerema-enrezo:DC13`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **Telehouse 2 Voltaire**<br>`a25631f9-16eb-4409-96d1-bb42bc23043e` | TELEHOUSE<br>Paris 11e Arrondissement | **61** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 40 | [`cerema-enrezo:DC10`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **PA4 - Pantin Campus**<br>`d9db4846-6ef2-4c51-aaec-4a4b87a999e8` | Equinix<br>Pantin | **60** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 41 | [`cerema-enrezo:DC287`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **Paris - PAR1**<br>`b808c196-204b-4f06-bfbb-fef99bcb0c16` | nLighten<br>Lognes | **59** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 42 | [`official-operator-portfolios:digital-realty:par10`](https://www.digitalrealty.com/fr/data-centers/emea/paris/par10) | **Digital Realty PAR10**<br>`629e79c1-d796-43cc-8d1d-38d741d0dad2` | Digital Realty<br>2 avenue Marcel Cachin, 93120 La Courneuve, France, 93120 Paris | **59** | Official operator inventory | A current first-party portfolio record warrants canonical reconciliation. Facility code and address are more precise than a generic inventory lead. |
| 43 | [`official-operator-portfolios:digital-realty:par11`](https://www.digitalrealty.com/fr/data-centers/emea/paris/par11) | **Digital Realty PAR11**<br>`50ea933d-f141-4474-a933-ac3e3a46d4ac` | Digital Realty<br>2 Avenue Marcel Cachin, 93120 La Courneuve, France, 93120 Paris | **59** | Official operator inventory | A current first-party portfolio record warrants canonical reconciliation. Facility code and address are more precise than a generic inventory lead. |
| 44 | [`cerema-enrezo:DC510`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **PAR13**<br>`ec54a8d6-93ae-45dd-8142-cd1b637539b4` | Digital Realty<br>Les Ulis | **58** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 45 | [`cerema-enrezo:DC380`](https://www.data.gouv.fr/datasets/enrezo-zones-dopportunite-pour-le-developpement-des-reseaux-de-chaleur-et-de-froid) | **Albiant It - Site Saphir**<br>`d2ee82fa-05de-4e69-80f2-e67ba2029456` | ALBIANT - IT<br>Castres | **57** | High-energy public inventory | The public inventory provides a material heat-potential proxy for apparent scale. The lead is corroborated by multiple local source families around the proposed site. |
| 46 | [`openstreetmap:way/69382833`](https://www.openstreetmap.org/way/69382833) | **Groupe ADISTA**<br>`f9038dda-2dae-4957-b6df-04be2e9d480e` | ADISTA<br>9 Rue de Suède, 37100 Tours | **42** | Mapped physical site | A named physical map object provides candidate-level location evidence. Multiple local source families support review while the map assertion still needs independent confirmation. |
| 47 | [`openstreetmap:way/875244715`](https://www.openstreetmap.org/way/875244715) | **OVHcloud Strasbourg - SBG-3**<br>`69450d0a-1304-4756-ba9c-96bf924789a5` | OVHcloud<br>9 Rue du Bassin de l'Industrie, 67000 Strasbourg | **42** | Mapped physical site | A named physical map object provides candidate-level location evidence. Multiple local source families support review while the map assertion still needs independent confirmation. |
| 48 | [`openstreetmap:way/88765054`](https://www.openstreetmap.org/way/88765054) | **TDF ProxiCenter Aix Marseille**<br>`3aa6fce5-cabc-4264-b6ad-78569773e76c` | TDF<br>8 Route de la Tour d'Arbois, 13290 Aix-en-Provence | **42** | Mapped physical site | A named physical map object provides candidate-level location evidence. Multiple local source families support review while the map assertion still needs independent confirmation. |
| 49 | [`openstreetmap:node/6289564874`](https://www.openstreetmap.org/node/6289564874) | **Level (3) Le Capitole Nanterre**<br>`2f12b6f3-972d-475d-ab59-407f1407696c` | Lumen Technologies<br>55 Avenue des Champs Pierreux, 92000 Nanterre | **41** | Mapped physical site | A named physical map object provides candidate-level location evidence. Multiple local source families support review while the map assertion still needs independent confirmation. |
| 50 | [`openstreetmap:node/9373660259`](https://www.openstreetmap.org/node/9373660259) | **zColo Poissonnière**<br>`076bc148-7e73-451f-b270-2d90daf35596` | zColo France<br>19,21 Rue Poissonnière, 75002 Paris | **41** | Mapped physical site | A named physical map object provides candidate-level location evidence. Multiple local source families support review while the map assertion still needs independent confirmation. |

## Recommended review order

1. Review ranks 1–4 and 23 first: all carry explicit construction lifecycle fields.
2. Review ranks 6–29 next: capacity, first-party identity, or network significance makes them
   strong reconciliation targets.
3. Review ranks 30–45 as public-inventory scale leads, checking the heat-potential proxy against
   current operator and administrative evidence.
4. Review ranks 46–50 as mapped physical objects, explicitly testing for stale names, tenant
   records, PoPs, and non-data-center technical uses.

Each review should end with one explicit disposition: link to an existing canonical project,
retain as NEEDS_RESEARCH, validate as a distinct site/phase, or reject with a sourced reason.
Older claims and source-specific identity must remain preserved.

## Local inputs and limitations

- `data/processed/france_compute_watch.db` supplied the 1,143 NEW rows and latest snapshots.
- `reports/france_data_center_cluster_review_with_public_inventories.json` supplied proposed-site
  membership and local source-family diversity. Its clusters are review proposals, not facts.
- The national deduplication, manual-50, and DRIEAT decision JSON artifacts supplied prior explicit decisions.
- No live web lookup was used. Capacity, lifecycle, operator identity, and current operation may
  have changed or may conflict with better primary evidence.
- EnRezo heat potential is an apparent-scale proxy, not a direct IT-load claim.
- PeeringDB counts indicate connectivity significance, not construction stage or electrical load.
- OSM tags and geometry are useful leads but can be stale, misclassified, or scoped to a tenant,
  campus, enclosure, or individual building.

The machine-readable queue is in `reports/priority_50_candidate_selection_2026-07-26.json`.
