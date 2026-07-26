# National Gap Deduplication Review — 2026-07-21

## Outcome

The complete 138-record national gap queue was reviewed against the expanded inventory, canonical SQLite database, aliases, and manual decisions. It yields 126 deterministic groups: 12 multi-record groups, 45 linked singleton groups, and 69 distinct quarantine singletons. No automatic merge is authorized.

| Metric | Count |
| --- | ---: |
| Stable source records | 138 |
| DRIEAT / EnRezo | 39 / 99 |
| Review groups | 126 |
| Multi-record / linked singleton / distinct singleton | 12 / 45 / 69 |
| Unresolved / proposed new canonical / false positive | 1 / 1 / 0 |
| Automatic merges | 0 |

Coverage is exactly **138/138** stable `(source_name, source_external_id)` records.

## Frozen inputs

| Path | SHA-256 |
| --- | --- |
| `reports/france_data_center_national_gap_queue.json` | `b6704628dbd67254a5b9fdfe6c74a166bb7efcfc554e8cb8365f2e59b265d0a2` |
| `reports/france_data_center_cluster_review_with_public_inventories.json` | `4bcc57afc5a3957c766036883b6e4d23464550465d21e2b81fbda77675de215c` |
| `reports/MANUAL_50_CANDIDATE_REVIEW_2026-07-21.md` | `366cb3232a8633f94529d55d5cea041da84c30f1d719fc16aeb5a0d010cef033` |
| `data/processed/france_compute_watch.db` | `d8478f7f8c964690c749302028207d13a79e2bdfa44ff7d738652ed76b432894` |

## Methodology

Records were mapped to stable candidate UUIDs and checked against pairwise distance, expanded 50/150/500 metre proposals, normalized identity, address, canonical projects/aliases, and manual decisions. Distance alone never authorizes a merge. Documented campus identity may override 500 metres; numbered buildings and phases stay separate.

Later research identifies `Studios` as the Pôle Image data-center component at Bry-sur-Marne, a planning-stage new canonical candidate. Ticolore Coupvray remains the only unresolved identity.

## Multi-record groups

| Group | Disposition | Scope | Members | Canonical target(s) | Rationale / action |
| --- | --- | --- | --- | --- | --- |
| `review-group-001` | `same_campus` | `campus` | `drieat-idf-datacenters:1` LCP-FR-DC1 (`5a1e932d-4f78-42b7-ad02-752d4ed928d0`)<br>`cerema-enrezo:DC517` Paris 1 Data Center (`98787473-0b87-4da9-b538-930d690312dd`) | `d067b490-4def-4f67-9356-7ea02b356131` NTT Paris 1 Campus | 670.5 m apart; NTT/NTTDATA and the documented cross-municipality Paris 1 identity establish one campus. **Action:** Link both to NTT Paris 1; preserve lifecycle and point scope. |
| `review-group-002` | `same_campus` | `campus` | `drieat-idf-datacenters:10` Data4 - PAR3 (`30eb1ff5-abfc-4c77-b749-b1ceb7773b29`)<br>`cerema-enrezo:DC505` Campus PAR03 (`580fd9f4-0d34-41b9-9ecd-0f5fa22b43f6`) | `7bfaffa1-535f-4cd8-b21e-bda8160607f6` DATA4 PAR3 Nozay Campus | 478.2 m apart in Nozay; same DATA4 PAR3/PAR03 identity. **Action:** Link both at campus scope; retain the exploitation/planning conflict. |
| `review-group-003` | `same_site` | `site` | `drieat-idf-datacenters:100` IBX PA12x (`10ff4ed0-81d1-4f1d-b03f-cf5d7694fe0c`)<br>`drieat-idf-datacenters:101` IBX PA16 (`cf7ba158-024e-4229-9a3a-ab0b0d1deb61`) | `b71ff6d8-9283-4962-9ff7-e167cf16c511` Equinix PA12x | 149.3 m, same address/operator, distinct PA12x and PA16 codes. **Action:** Keep separate buildings/phases; link PA12x only. |
| `review-group-004` | `same_site` | `site` | `drieat-idf-datacenters:115` PAR II - A (`5dcab08d-a6c5-47a9-bcbc-2d8b3b103d72`)<br>`drieat-idf-datacenters:116` PAR II - B (`f25e117c-798c-434c-945e-b4e3844893e5`) | — | 151.7 m; Goodman PAR II A/B denote separate components. **Action:** Keep two phases under one site. |
| `review-group-005` | `same_building` | `building` | `drieat-idf-datacenters:46` BT Services Paris (`4590ff54-6216-4405-bff7-1216da1706ed`)<br>`cerema-enrezo:DC26` DC Paris (`82123b21-f6bd-4825-b590-462a64ff61ce`) | — | 20.2 m at 30 rue du Château des Rentiers; different operator labels. **Action:** One building group; preserve both identities. |
| `review-group-006` | `same_site` | `site` | `drieat-idf-datacenters:52` Atos 4 (`06bf14e7-4deb-4f87-97ee-4f23c4c7072d`)<br>`cerema-enrezo:DC205` Bull 4 - Datacenter des Clayes-Sous-Bois - Atos 4 et 5 (`8ea1bd40-740c-4cb3-b355-8b9384091f29`) | — | 144.2 m; Atos/Bull/Agarik; one record aggregates Atos 4 and 5. **Action:** Link at site scope; retain building granularity. |
| `review-group-007` | `exact_source_duplicate` | `facility` | `drieat-idf-datacenters:69` Global SP (`3c2784ff-0cfe-4d17-8776-bae652de9fa3`)<br>`cerema-enrezo:DC19` Global SP (`f144b46b-bf16-43af-803c-6a29a2c3fff5`) | — | 12.3 m; identical normalized name/operator. **Action:** One facility with two source links. |
| `review-group-008` | `exact_source_duplicate` | `facility` | `drieat-idf-datacenters:86` Atos 3 (`57742723-be73-4748-9ab2-0f8658ec6777`)<br>`cerema-enrezo:DC206` Bull 3 - Datacenter de St Ouen - Atos 3 (`4f7e870c-3966-4d02-bd92-5d17fed40a07`) | — | 12.1 m; same Atos 3/Bull 3/Agarik facility. **Action:** One facility with two source links. |
| `review-group-009` | `same_site` | `site` | `cerema-enrezo:DC574` DC Saclay 1 (`7fde3726-50b0-447a-98cf-d727e7857fe4`)<br>`cerema-enrezo:DC576` DC Saclay 2 (`2aac3907-b4f5-4545-bbf9-788731a714eb`) | — | 39.4 m; same operator/place, distinct numbered codes. **Action:** Keep two logical phases pending building evidence. |
| `review-group-010` | `same_site` | `site` | `cerema-enrezo:DC177` Data center Normandie 1 (`05378711-342c-468c-abf4-a1d9fcd39fa2`)<br>`cerema-enrezo:DC453` Data center Normandie 2 (`e54be68d-3a22-46d9-bb81-b6b5c4b7736b`) | — | 135.6 m; manual review establishes a multi-parcel Orange campus. **Action:** Keep Normandie 1 and 2 as distinct components. |
| `review-group-011` | `exact_source_duplicate` | `facility` | `drieat-idf-datacenters:37` DATAXION (`84e7d628-8138-48d3-91bc-2192eee091ff`)<br>`cerema-enrezo:DC501` DC Trappes (`aa273fbe-53ed-4449-80b8-f4f335028cab`) | — | 7.1 m; same Dataxion/Trappes identity. **Action:** One facility with DRIEAT, EnRezo, and PeeringDB links. |
| `review-group-012` | `same_campus` | `campus` | `drieat-idf-datacenters:13` PAR13 (`b8c80320-ff11-4420-9c24-270dbeea4c6a`)<br>`cerema-enrezo:DC278` DC SFR (`04063f15-119b-476e-88a1-aa469a408ca2`) | `dbc6bc36-8dd9-4168-9579-b55a80f5c957` Digital Realty PAR13 Les Ulis | 495.3 m but different operators; PAR13 construction is distinct from operational PAR13. **Action:** Keep PAR13 phase and SFR facility distinct. |

## Linked singleton categories

| Category | Count |
| --- | ---: |
| `campus_proximity` | 18 |
| `canonical_campus_component` | 3 |
| `canonical_match` | 10 |
| `external_source_match` | 12 |
| `researched_new_candidate` | 1 |
| `unresolved_identity` | 1 |

### Complete linked-singleton register

| Group | Category | Record | Disposition / scope | Target |
| --- | --- | --- | --- | --- |
| `review-group-013` | `canonical_match` | `drieat-idf-datacenters:114` PAR2 (`cc2498d3-ad46-46a0-a65e-e093d7ae9b20`) | `exact_source_duplicate` / `project` | `85f587e8-750a-4dd9-9fad-73ae2a828384` Colt DCS Paris 2 |
| `review-group-014` | `canonical_match` | `drieat-idf-datacenters:117` PAR15 (`dc2539bd-1d9f-4cef-a8db-743d9a14c7d1`) | `exact_source_duplicate` / `project` | `c1e314bb-84d3-487a-80db-2f34c90c8c80` Digital Realty Dugny Digital Hub |
| `review-group-015` | `canonical_match` | `drieat-idf-datacenters:118` DataHills Aulnay (`39a3fc94-d6de-4fad-8245-34b5a4cf0a6c`) | `exact_source_duplicate` / `project` | `c79d7d50-b369-400d-89aa-b45abd6b7cf1` Data Hills Aulnay-sous-Bois Data Center |
| `review-group-016` | `canonical_match` | `drieat-idf-datacenters:119` SEGRO Bourget (`c7259266-fae8-4813-a62a-30c55dcb91cf`) | `exact_source_duplicate` / `project` | `78a8283c-b1dd-46fa-9dee-96a52c51876d` Segro Le Bourget Data Center |
| `review-group-017` | `canonical_match` | `drieat-idf-datacenters:121` Segro DC (`86659df0-c9b8-42d3-b19f-7e755d927e8f`) | `exact_source_duplicate` / `project` | `b9c759c2-6043-4125-87bd-7f17d0df4bfa` Segro Bonneuil-sur-Marne Data Center |
| `review-group-018` | `canonical_match` | `drieat-idf-datacenters:122` Icade Dc Hyperscale (`59b69a86-2b27-4d7e-8d02-6d874d1b5b4c`) | `exact_source_duplicate` / `project` | `b0342cc5-a4dd-48b2-8db7-8474e19ae465` Icade Rungis Data Center |
| `review-group-019` | `canonical_match` | `drieat-idf-datacenters:22` CyrusOne (`0b72014b-f470-4099-b254-87aa630ccadb`) | `exact_source_duplicate` / `project` | `b6e53205-2d33-46f3-bb81-24cb66a19344` CyrusOne PAR1 Wissous |
| `review-group-020` | `canonical_match` | `cerema-enrezo:DC415` MRS5 (`a06d88db-2b8b-413d-84fd-c15699899c7d`) | `exact_source_duplicate` / `project` | `05f82b12-af14-4e26-a563-0325c0b527d0` Digital Realty MRS5 |
| `review-group-021` | `canonical_match` | `cerema-enrezo:DC469` DC Microsoft (`44bbc43a-1d11-495b-8bfe-6714906fc570`) | `exact_source_duplicate` / `project` | `1b3fd5f7-65f8-4a30-a8f0-6b14c0fd6d86` Microsoft Petit-Landau–Hombourg Campus |
| `review-group-022` | `canonical_match` | `cerema-enrezo:DC569` DXC TECHNOLOGY LYON (`1b9a3fab-db2b-4611-b893-6508649e059f`) | `exact_source_duplicate` / `project` | `e65b4a07-00a8-4754-b5a6-3a6a85e66dda` DataOne Villefontaine |
| `review-group-023` | `canonical_campus_component` | `drieat-idf-datacenters:125` DATA4 PAR2 (`eb16a7ed-0f24-4059-9360-54f7951fb806`) | `same_campus` / `campus_component` | `279f773b-37ab-4af1-ac61-eb7225b6771b` DATA4 PAR1 Nozay Campus |
| `review-group-024` | `canonical_campus_component` | `drieat-idf-datacenters:132` MGX Fouju (`795f282b-04e8-44af-af63-3a92f74a7a2d`) | `same_campus` / `campus_component` | `992e4ce3-ffa7-4b30-bae8-36babcbc0e90` Campus AI Fouju Campus |
| `review-group-025` | `canonical_campus_component` | `drieat-idf-datacenters:3` CDG2 (`0526c877-ae18-4a35-bf4f-4c4e67bb7e3c`) | `same_campus` / `campus_component` | `e034aee9-c800-40e0-a889-57fdef8e9c0d` CloudHQ CDG Campus Lisses |
| `review-group-026` | `external_source_match` | `cerema-enrezo:DC142` Neticenter (`40135569-9e2a-4ec5-94c7-027f5c42683a`) | `exact_source_duplicate` / `site` | — |
| `review-group-027` | `external_source_match` | `cerema-enrezo:DC148` Data center - Reims (`e4d63114-7dee-450f-b08f-88bca482636d`) | `exact_source_duplicate` / `site` | — |
| `review-group-028` | `external_source_match` | `cerema-enrezo:DC162` MAXNOD (`d4371f87-057c-4bd3-9107-767f1d1a52ed`) | `exact_source_duplicate` / `site` | — |
| `review-group-029` | `external_source_match` | `cerema-enrezo:DC401` DTiX Datacenter - Chalons-sur-Saône (`de13d706-8bb1-424e-8723-64a8b6eb9e87`) | `exact_source_duplicate` / `site` | — |
| `review-group-030` | `external_source_match` | `cerema-enrezo:DC403` DTiX Datacenter - Dijon 2 (`a6407ec8-0181-471e-985b-ffe98dec620a`) | `exact_source_duplicate` / `site` | — |
| `review-group-031` | `external_source_match` | `cerema-enrezo:DC404` Rubix Datacenter (`52ac933b-43a2-4731-9142-4dd89b1703f9`) | `exact_source_duplicate` / `site` | — |
| `review-group-032` | `external_source_match` | `cerema-enrezo:DC449` Orange Business Services - Chartres (`353619b7-03fa-4098-9f98-45d28974b4cc`) | `exact_source_duplicate` / `site` | — |
| `review-group-033` | `external_source_match` | `cerema-enrezo:DC458` Somme numérique (`b4576ffa-2a7b-4f98-887f-35be004b5082`) | `exact_source_duplicate` / `site` | — |
| `review-group-034` | `external_source_match` | `cerema-enrezo:DC459` Netcenter (`ae3a4f9d-7c64-41e2-bbbb-41f27a5ff1a8`) | `exact_source_duplicate` / `site` | — |
| `review-group-035` | `external_source_match` | `cerema-enrezo:DC475` Datacenter Cassin 1 (`edebf803-d546-48c4-a5ef-c097425d95b7`) | `exact_source_duplicate` / `site` | — |
| `review-group-036` | `external_source_match` | `cerema-enrezo:DC548` data center equadex (`7fa4ad7e-20ab-4ae1-b06f-dba212dd32d4`) | `exact_source_duplicate` / `site` | — |
| `review-group-037` | `external_source_match` | `cerema-enrezo:DC435` o2switch (`c400db03-80f0-45a5-9565-1125181f5b3d`) | `same_site` / `site` | — |
| `review-group-038` | `campus_proximity` | `drieat-idf-datacenters:112` Icade (`98242e35-a016-433a-8e9d-39cb9ea502b2`) | `same_campus` / `campus_neighbor` | — |
| `review-group-039` | `campus_proximity` | `drieat-idf-datacenters:4` TGCC (`5eed45f8-9dd7-47a9-93cc-0708ec57a083`) | `same_campus` / `campus_neighbor` | — |
| `review-group-040` | `campus_proximity` | `cerema-enrezo:DC126` MSI DC (`687d2bf0-6db4-4222-b2bc-6a5d3e75146b`) | `same_campus` / `campus_neighbor` | — |
| `review-group-041` | `campus_proximity` | `cerema-enrezo:DC201` Site Vélizy (`a045b53e-2d65-4ea7-97bd-507525111737`) | `same_campus` / `campus_neighbor` | — |
| `review-group-042` | `campus_proximity` | `cerema-enrezo:DC203` Site Lyon (`433472b3-7e79-4efc-8a85-1d2105b609da`) | `same_campus` / `campus_neighbor` | — |
| `review-group-043` | `campus_proximity` | `cerema-enrezo:DC220` Cogent Sophia - Antipolis (`da6f21c2-1e80-47bf-91fc-99f89c7d5b58`) | `same_campus` / `campus_neighbor` | — |
| `review-group-044` | `campus_proximity` | `cerema-enrezo:DC283` DC VERIZON (`c0c36da0-9199-4250-bac0-5ef7f2296a09`) | `same_campus` / `campus_neighbor` | — |
| `review-group-045` | `campus_proximity` | `cerema-enrezo:DC286` DC Fiducial Cloud (`f8cec66d-047d-48d6-bc4c-74b5008f3c62`) | `same_campus` / `campus_neighbor` | — |
| `review-group-046` | `campus_proximity` | `cerema-enrezo:DC42` Ad Valem France (`fe775f05-b9a5-473e-8678-31cdf1410d41`) | `same_campus` / `campus_neighbor` | — |
| `review-group-047` | `campus_proximity` | `cerema-enrezo:DC427` C-datacenters - Saint-Etienne (`3fbe00c0-f621-4e25-82d8-6e13b783212e`) | `same_campus` / `campus_neighbor` | — |
| `review-group-048` | `campus_proximity` | `cerema-enrezo:DC481` DC AGS Cloud (`68e301b3-053d-41ba-bb8c-42b1935bbc21`) | `same_campus` / `campus_neighbor` | — |
| `review-group-049` | `campus_proximity` | `cerema-enrezo:DC484` Kyndryl - MOPMAIN (`210de55f-2fe0-4510-866e-fb0ff0a7aff3`) | `same_campus` / `campus_neighbor` | — |
| `review-group-050` | `campus_proximity` | `cerema-enrezo:DC514` Kyndryl - FRCOLLEG (`f7330303-833b-4be8-8baa-b1f669852256`) | `same_campus` / `campus_neighbor` | — |
| `review-group-051` | `campus_proximity` | `cerema-enrezo:DC523` data center (`85ed6c65-775e-4f12-8ec2-b014baba412c`) | `same_campus` / `campus_neighbor` | — |
| `review-group-052` | `campus_proximity` | `cerema-enrezo:DC551` Claranet Rennes (`84191494-7238-488e-88e4-ecf0c6113a21`) | `same_campus` / `campus_neighbor` | — |
| `review-group-053` | `campus_proximity` | `cerema-enrezo:DC552` Claranet Paris (`d3794c32-f1a6-48a0-b460-f19ed950dc3d`) | `same_campus` / `campus_neighbor` | — |
| `review-group-054` | `campus_proximity` | `cerema-enrezo:DC575` DC Saint-Denis (`dc242170-37ee-4c68-ac10-30a60a39d059`) | `same_campus` / `campus_neighbor` | — |
| `review-group-055` | `campus_proximity` | `cerema-enrezo:DC75` IMS Networks (`4a3df00f-0a84-4b17-9170-f33c99918df7`) | `same_campus` / `campus_neighbor` | — |
| `review-group-056` | `unresolved_identity` | `drieat-idf-datacenters:123` Ticolore Computing Coupvray (`6bc909d9-bbf6-49d3-a176-575ed3f901d9`) | `unresolved` / `project_lead` | — |
| `review-group-057` | `researched_new_candidate` | `drieat-idf-datacenters:124` Studios (`4efa6c48-43f1-447c-bf57-7441f736fc9f`) | `distinct` / `building_component` | proposed `pole-image-bry-sur-marne-data-center` |

## Distinct quarantine singletons

These 69 records have no defensible merge or canonical link. They remain discovery leads.

| Group | Source record | Candidate ID | Name | Municipality | Coordinates | Status / nearest baseline |
| --- | --- | --- | --- | --- | --- | --- |
| `review-group-058` | `drieat-idf-datacenters:105` | `4d7b3a1f-a833-409d-89ed-57b639c978e3` | Comarch Data Center Santé | Cergy | 49.038518, 2.067812 | `en exploitation`; Datacenter des Douanes (1740 m) |
| `review-group-059` | `drieat-idf-datacenters:109` | `d129a694-77ec-40c8-9175-abad66e91975` | Centre de Recherche et de Surveillance Galileo | Saint-Germain-en-Laye | 48.917470, 2.084222 | `en construction`; Site technique SFR (6094 m) |
| `review-group-060` | `drieat-idf-datacenters:113` | `bea502d8-0549-47f1-9031-49d9e44a876c` | Goodman | Tremblay-en-France | 48.966016, 2.560627 | `en projet`; Lumen (3523 m) |
| `review-group-061` | `drieat-idf-datacenters:120` | `48567de5-3121-4fe2-bf6b-f4be252b37cf` | Prologis | TREMBLAY-EN-FRANCE | 48.978300, 2.504063 | `en projet`; Equinix PA1 - Paris, Roissy (639 m) |
| `review-group-062` | `drieat-idf-datacenters:16` | `d8aaaa81-3b16-44d0-95fe-939e8b072033` | Virtual Data Salle Vallée | Bures-sur-Yvette | 48.699586, 2.171622 | `en exploitation`; COLT DC Paris II (3241 m) |
| `review-group-063` | `drieat-idf-datacenters:17` | `961c632f-7c88-46ff-9ca4-a94ce63ae43b` | CNRS - IDRIS | Orsay | 48.707498, 2.174990 | `en exploitation`; Alionis VBO (3487 m) |
| `review-group-064` | `drieat-idf-datacenters:18` | `f6cd60cf-1097-45ea-bbff-aa2371831f5a` | Virtual Data Salle Plateau | Palaiseau | 48.712921, 2.207389 | `en exploitation`; Alionis DC1 (2732 m) |
| `review-group-065` | `drieat-idf-datacenters:19` | `0667b19f-0e5b-44ba-a8b9-1d896251fa85` | EDF Lab Paris-Saclay | Palaiseau | 48.716208, 2.194477 | `en exploitation`; Alionis DC1 (3369 m) |
| `review-group-066` | `drieat-idf-datacenters:30` | `720a4849-f1ff-4a9d-bee2-10ecc0b820c8` | ITrium | Jouy-en-Josas | 48.780637, 2.170563 | `en construction`; Cogent Paris 2 (2695 m) |
| `review-group-067` | `drieat-idf-datacenters:39` | `3594905e-ce60-4c73-b9d1-2b0b2b388f43` | CNRS Délégation Paris-Villejuif | Villejuif | 48.798035, 2.360683 | `en exploitation`; OPCORE - DC3 / PAR3 (2898 m) |
| `review-group-068` | `drieat-idf-datacenters:40` | `cd448c9b-4981-4965-a9c1-2fc9904bf96c` | Celeonet | Vitry-sur-Seine | 48.798795, 2.408744 | `en exploitation`; OPCORE - DC2 / PAR2 (502 m) |
| `review-group-069` | `drieat-idf-datacenters:70` | `d38640ef-e76f-41fb-8b53-450c2bb64fe1` | Spie Cloud Services Média Data Center | PARIS 17ÈME | 48.886143, 2.313616 | `en exploitation`; Salle Technique TV5MONDE (905 m) |
| `review-group-070` | `drieat-idf-datacenters:73` | `b39b6d54-d63b-4e04-893c-69fd1fc3aeb3` | Mairie de Paris | PARIS 18ÈME | 48.896112, 2.356484 | `en exploitation`; Digital Realty Paris PAR1 (1160 m) |
| `review-group-071` | `cerema-enrezo:DC101` | `c7f6014b-f659-431a-b820-798303d94c2e` | Asten Brest DC1 | Gouesnou | 48.431526, -4.461329 | `inventory_lead_confidence_2`; Data Center Bluecom (3553 m) |
| `review-group-072` | `cerema-enrezo:DC122` | `b9ee2eb4-8971-473d-9b12-16e16925a8ff` | Nancy SJ2 | Maxéville | 48.709203, 6.135594 | `inventory_lead_confidence_1`; EXA Edge DC Nancy (2501 m) |
| `review-group-073` | `cerema-enrezo:DC123` | `983e8706-13eb-40f4-9f85-97dd6f7430a8` | Nancy SJ1 | Maxéville | 48.704029, 6.140740 | `inventory_lead_confidence_3`; EXA Edge DC Nancy (2222 m) |
| `review-group-074` | `cerema-enrezo:DC16` | `b4a3ae33-9aaf-41ad-aadd-2c6e96388ced` | Mediactive Network Paris 10 | Paris 10e Arrondissement | 48.874925, 2.349227 | `inventory_lead_confidence_2`; NeoCenter Paris (599 m) |
| `review-group-075` | `cerema-enrezo:DC160` | `9ccaf663-1774-4db7-8aca-e82fccebc2f1` | Entrepôt numérique | Saint-Laurent-Blangy | 50.290148, 2.805324 | `inventory_lead_confidence_2`; EXA Edge DC Willerval (10297 m) |
| `review-group-076` | `cerema-enrezo:DC174` | `6ae13734-e5fb-4517-9cb9-1a290223f0e9` | NFrance Toulouse | Toulouse | 43.612698, 1.429933 | `inventory_lead_confidence_2`; Cogent Toulouse (1022 m) |
| `review-group-077` | `cerema-enrezo:DC189` | `05f2337e-1cda-4488-a52e-58deb30f1764` | Orange Business Services | Chevilly-Larue | 48.761451, 2.364437 | `inventory_lead_confidence_2`; OPCORE DC3 (1837 m) |
| `review-group-078` | `cerema-enrezo:DC194` | `ce66c09e-d38e-4a51-94cb-d962ea151da0` | IBM - Noisy-le-Grand | Noisy-le-Grand | 48.841367, 2.546051 | `inventory_lead_confidence_2`; Euroclear (732 m) |
| `review-group-079` | `cerema-enrezo:DC202` | `d28e4e53-a2e6-4a02-ae53-55df88b5a7a7` | Site Rouen | Mont-Saint-Aignan | 49.473986, 1.089627 | `inventory_lead_confidence_2`; PoP Faraday (Rouen) (3529 m) |
| `review-group-080` | `cerema-enrezo:DC204` | `2caa20d5-6214-4678-aeb0-817fb828cc90` | Site Monpellier | Baillargues | 43.652065, 4.005829 | `inventory_lead_confidence_2`; System-Net HDC 1 (2835 m) |
| `review-group-081` | `cerema-enrezo:DC209` | `95e9b38f-f057-4658-a6e7-1baaf295fd37` | zColo Courbevoie | Courbevoie | 48.892004, 2.251841 | `inventory_lead_confidence_2`; Groupe Cyllene - DC - Courbevoie (603 m) |
| `review-group-082` | `cerema-enrezo:DC211` | `270b7d51-0fad-4a0e-8596-1d328cf5cad4` | data center | Woippy | 49.148313, 6.177498 | `inventory_lead_confidence_2`; Advanced Mediomatrix (8222 m) |
| `review-group-083` | `cerema-enrezo:DC213` | `c4e53a56-48b7-4576-82ad-e8423442b960` | Titan DC1 | Mougins | 43.602335, 6.968884 | `inventory_lead_confidence_1`; B4 (5812 m) |
| `review-group-084` | `cerema-enrezo:DC219` | `03c37c88-3706-4664-a005-1b3a1753ffbc` | AZNETWORK | Alençon | 48.442108, 0.091890 | `inventory_lead_confidence_2`; DATAGREX (43729 m) |
| `review-group-085` | `cerema-enrezo:DC225` | `ed799ae4-e6bd-48b0-94e0-50bbe1acbc98` | AtaCenter1 | Carcassonne | 43.217397, 2.345369 | `inventory_lead_confidence_2`; Albiréo (37873 m) |
| `review-group-086` | `cerema-enrezo:DC230` | `c475c435-5cc0-4b16-b2ec-5c2b911269f1` | DC NGAnalystics | Ruaudin | 47.936546, 0.254041 | `inventory_lead_confidence_2`; Sartera (6963 m) |
| `review-group-087` | `cerema-enrezo:DC237` | `3799d1e1-fc1a-4175-9362-60575b066b75` | IELO-LIAZO | Marseille 8e Arrondissement | 43.277676, 5.390993 | `inventory_lead_confidence_2`; Marseille Nedelec (3021 m) |
| `review-group-088` | `cerema-enrezo:DC239` | `e34ff910-9263-45fc-a397-4db6e7dbebbb` | Exa Infrastructure Narbonne | Saint-Marcel-sur-Aude | 43.249582, 2.917068 | `inventory_lead_confidence_2`; Albiréo (61965 m) |
| `review-group-089` | `cerema-enrezo:DC244` | `0dd0e943-7453-4f55-bc06-6be3506e3b82` | DC Rodez | Bozouls | 44.422378, 2.669573 | `inventory_lead_confidence_2`; Celeste Fil d’Ariane (68080 m) |
| `review-group-090` | `cerema-enrezo:DC246` | `092daa76-0ced-4de0-959e-375ded1a94dd` | WebAxys - DC1 - ROUEN | Sotteville-lès-Rouen | 49.409610, 1.097819 | `inventory_lead_confidence_2`; Cogent Rouen (2633 m) |
| `review-group-091` | `cerema-enrezo:DC249` | `f5dd2ae9-8942-49ba-b561-cbaf4f380afe` | Orange Woldi | Strasbourg | 48.590804, 7.736662 | `inventory_lead_confidence_2`; Quiri (1210 m) |
| `review-group-092` | `cerema-enrezo:DC256` | `162b4fbe-f476-49a2-9f09-c9f89449e74e` | Data Center One System | Miribel | 45.865667, 4.906730 | `inventory_lead_confidence_1`; Nexeren (4717 m) |
| `review-group-093` | `cerema-enrezo:DC266` | `ab38a6a4-b895-4fe3-8c28-94efdc121467` | Asten Brest DC2 | Brest | 48.418037, -4.459668 | `inventory_lead_confidence_3`; Data Center Bluecom (4162 m) |
| `review-group-094` | `cerema-enrezo:DC268` | `6281397b-7539-4e8e-a17d-4506930e493c` | DC SFR | Rennes | 48.132016, -1.636010 | `inventory_lead_confidence_2`; TDF ProxiCenter de Rennes-Cesson (1025 m) |
| `review-group-095` | `cerema-enrezo:DC270` | `586837b1-73d8-497d-becb-74169452ac52` | DC Sigma | La Chapelle-sur-Erdre | 47.261302, -1.549323 | `inventory_lead_confidence_2`; Bouygues Télécom (1631 m) |
| `review-group-096` | `cerema-enrezo:DC274` | `867bb2e2-2d3e-45b0-8d16-8cf50339fd84` | DC UniMédia | Angers | 47.481592, -0.605134 | `inventory_lead_confidence_2`; ETIX Nantes #2 (68895 m) |
| `review-group-097` | `cerema-enrezo:DC280` | `a51e10af-4074-49de-b6f4-eee297c68eeb` | DC Fiducial Cloud | Aix-en-Provence | 43.479154, 5.372339 | `inventory_lead_confidence_2`; Bouygues Telecom (1533 m) |
| `review-group-098` | `cerema-enrezo:DC406` | `04f5ddd8-3616-4ce4-80d4-5c147c20e042` | SITEC Ajaccio | Ajaccio | 41.933673, 8.790302 | `inventory_lead_confidence_2`; Euclyde DC1 (232611 m) |
| `review-group-099` | `cerema-enrezo:DC407` | `7403da37-3822-48a1-a225-2c7ff73001a7` | SITEC Bastia | Bastia | 42.663646, 9.432775 | `inventory_lead_confidence_2`; Cogent Nice (210724 m) |
| `review-group-100` | `cerema-enrezo:DC412` | `0bb27a4a-b7e4-4a9d-83cf-a9427bd8b314` | Adista - Aix en Provence | Aix-en-Provence | 43.488198, 5.340270 | `inventory_lead_confidence_2`; Bouygues Telecom (1389 m) |
| `review-group-101` | `cerema-enrezo:DC413` | `645f929b-8ec5-4747-9fe7-2473cd9214fc` | C-datacenters - Aix-en-Provence | Septèmes-les-Vallons | 43.404252, 5.346154 | `inventory_lead_confidence_1`; Free Pro - Datacenter Marseille (MAR02) (4833 m) |
| `review-group-102` | `cerema-enrezo:DC428` | `6fdfc116-e437-4d4c-8ecf-c629d4f80857` | COM6 | Dardilly | 45.806884, 4.763040 | `inventory_lead_confidence_2`; Free Pro - Datacenter Limonest (LYO02 - DCForData) (707 m) |
| `review-group-103` | `cerema-enrezo:DC431` | `96468391-5b11-42da-9803-003d36d95569` | DC FMI | Saint-Priest | 45.713412, 4.955307 | `inventory_lead_confidence_2`; Bouygues Télécom (3311 m) |
| `review-group-104` | `cerema-enrezo:DC433` | `e11459fc-7e11-4695-beab-1e2f8c0c0948` | Koesio Datacenter | Valence | 44.905003, 4.904876 | `inventory_lead_confidence_2`; Axione ADTIM (10893 m) |
| `review-group-105` | `cerema-enrezo:DC434` | `97750396-60e3-4d46-b383-6615f7679f89` | Nexeren VI - Reventin Vaugris | Reventin-Vaugris | 45.489634, 4.826826 | `inventory_lead_confidence_2`; Bouygues Télécom (23511 m) |
| `review-group-106` | `cerema-enrezo:DC436` | `8ae44417-c4fd-425c-bc16-8a952b7ae774` | Telfax | Saint-Beauzire | 45.850825, 3.169039 | `inventory_lead_confidence_2`; Datacenter IBM (2903 m) |
| `review-group-107` | `cerema-enrezo:DC448` | `9657b24b-e88c-47aa-8da2-d771a3209bb1` | C'CIN | Le Coudray | 48.416857, 1.490941 | `inventory_lead_confidence_2`; Greenfield (5430 m) |
| `review-group-108` | `cerema-enrezo:DC451` | `b6e04d49-23f0-4e74-afca-83c1c7e6af12` | Dataouest DC1 | Saint-Lô | 49.105601, -1.059980 | `inventory_lead_confidence_2`; Webaxys (49621 m) |
| `review-group-109` | `cerema-enrezo:DC452` | `24ea0f3c-8f20-4405-92c1-67c25ce6b9b1` | Dataouest DC2 | Agneaux | 49.112447, -1.131991 | `inventory_lead_confidence_2`; Webaxys (54826 m) |
| `review-group-110` | `cerema-enrezo:DC457` | `a50fd1da-78d7-4006-90af-6495ff7a9197` | Kyndryl - FRMARCQ1 | Marcq-en-Barœul | 50.679419, 3.115807 | `inventory_lead_confidence_2`; dc2scale LIL1 (Lille Datacenter) (3323 m) |
| `review-group-111` | `cerema-enrezo:DC470` | `d43fcab5-11ad-4dc6-a871-4eb6e93afdea` | Agarik - Atos Bull 1 & 2 | Trélazé | 47.457402, -0.480928 | `inventory_lead_confidence_1`; ETIX Nantes #2 (77064 m) |
| `review-group-112` | `cerema-enrezo:DC471` | `1c649420-8d7f-4b80-8c0e-b2df3940dbc5` | DC Nantes | Nantes | 47.256642, -1.497345 | `inventory_lead_confidence_3`; ETIX Nantes #2 (3105 m) |
| `review-group-113` | `cerema-enrezo:DC473` | `56f1a076-75b0-46dc-be1a-78c4ce20f86e` | Linkt | Saint-Barthélemy-d'Anjou | 47.483793, -0.507486 | `inventory_lead_confidence_1`; ETIX Nantes #2 (75949 m) |
| `review-group-114` | `cerema-enrezo:DC482` | `b43f559f-2830-4c9c-8e93-ef29c83d6ea6` | DC Albi | Le Sequestre | 43.915751, 2.122427 | `inventory_lead_confidence_2`; Fil d'Ariane (4831 m) |
| `review-group-115` | `cerema-enrezo:DC483` | `21896117-ae9f-48ea-a601-c02cd8ba2611` | DC Toulouse | Toulouse | 43.584392, 1.494432 | `inventory_lead_confidence_2`; ETIX Toulouse #1 (4591 m) |
| `review-group-116` | `cerema-enrezo:DC493` | `e8834482-77a2-4c5b-9ff9-a8742cc3768c` | DC1 et DC2 | Paris 14e Arrondissement | 48.839626, 2.335089 | `inventory_lead_confidence_2`; Paris St Amand (2097 m) |
| `review-group-117` | `cerema-enrezo:DC496` | `5675c19f-e383-43a7-8bda-5044b0aa45f3` | Celeonet | Choisy-le-Roi | 48.764650, 2.411877 | `inventory_lead_confidence_2`; MEDIACTIVE MN3 (1319 m) |
| `review-group-118` | `cerema-enrezo:DC515` | `a2cc9edb-e8a6-4fb8-b738-6183d16aace4` | Kyndryl - FRLEVAL2 | Levallois-Perret | 48.890357, 2.294179 | `inventory_lead_confidence_2`; Salle Technique TV5MONDE (935 m) |
| `review-group-119` | `cerema-enrezo:DC516` | `921f0c91-5764-4d71-8009-26f6d97711d0` | Kyndryl -FRCOURBEVOIE | Courbevoie | 48.895599, 2.238564 | `inventory_lead_confidence_2`; Completel Val de Reuil (791 m) |
| `review-group-120` | `cerema-enrezo:DC550` | `9fb3a816-225e-4a8a-84b5-c96b4c854f85` | data center | Pérols | 43.582970, 3.937491 | `inventory_lead_confidence_2`; OSM data center way/76181813 (4641 m) |
| `review-group-121` | `cerema-enrezo:DC567` | `321b10fa-4f15-45bc-913a-df99d7938b40` | DC2 | Toulouse | 43.571588, 1.424842 | `inventory_lead_confidence_2`; Oscar (5007 m) |
| `review-group-122` | `cerema-enrezo:DC570` | `8b4139ee-fc7f-4373-b8d8-a801fa87940f` | Exa Infrastructure Mareuil sur Ay | Aÿ-Champagne | 49.048538, 4.022726 | `inventory_lead_confidence_2`; Ikoula IKDC1 (20620 m) |
| `review-group-123` | `cerema-enrezo:DC572` | `ba392031-1765-4242-849f-8fc8188653fd` | DC Vénissieux | Vénissieux | 45.707925, 4.879488 | `inventory_lead_confidence_2`; SFR Netcenter Vénissieux (2061 m) |
| `review-group-124` | `cerema-enrezo:DC61` | `3d4f26fc-64f8-4859-85b0-3dfe4cd7d2db` | Foyer Numérique - La poudrière | Arras | 50.283607, 2.758048 | `inventory_lead_confidence_2`; EXA Edge DC Willerval (12429 m) |
| `review-group-125` | `cerema-enrezo:DC69` | `2e41f66e-5425-43c7-a76c-a5417a85a8b0` | Adista - Bourges | Bourges | 47.064085, 2.370236 | `inventory_lead_confidence_2`; Datacenter Groupama (1116 m) |
| `review-group-126` | `cerema-enrezo:DC84` | `1158d434-9c1a-4e3a-92eb-f9640b55411e` | La Citadelle DC 1 et 2 | Clermont-Ferrand | 45.787265, 3.112583 | `inventory_lead_confidence_2`; Datacenter IBO (1458 m) |

## Guardrails

- Every group and member has `automatic_merge: false`.
- Do not canonicalize distinct singletons merely because no match was found.
- EnRezo location confidence is not operational confidence.
- DRIEAT lifecycle labels remain attributed claims.
- Preserve numbered buildings and phases.
- Reject only the MGX Fouju coordinate, not its Campus AI identity.
- Treat `Studios` as a Pôle Image planning-stage candidate; keep Ticolore unresolved.
- Preserve every source record and provenance link.

## Machine-readable artifact

Full member-level dispositions, actions, rationales, targets, hashes, and invariants are in `reports/france_data_center_national_deduplication_review.json`.
