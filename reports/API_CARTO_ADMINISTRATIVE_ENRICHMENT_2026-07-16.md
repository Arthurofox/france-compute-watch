# API Carto Administrative Enrichment Review

Run: `20260716T163637Z-api-carto`  
Retrieved: `2026-07-16T16:36:37.576130+00:00`  
Cluster inventory SHA-256: `cbf8b00d305c052bcbf4cf9e75b047d84ea9166eb43ecd8e97ce0388a619b5ca`

This report contains review context only. It created no canonical project, claim, or operational-status decision.

## Coverage

- Priority site proposals processed: 50
- Requests: 232 (232 successful, 0 failed)
- Returned features: 225
- Distinct cadastral parcel identifiers: 66
- Distinct GPU zone labels: 38
- `cadastre_parcelle`: 116 requests, 113 features, 49 site proposals with a hit
- `gpu_zone_urba`: 116 requests, 112 features, 49 site proposals with a hit

## Priority review table

| Score | Site proposal | Source names | Parcels | GPU zones | Review result |
| ---: | --- | --- | --- | --- | --- |
| 100 | `site-38f52e54a89e` | Digital Realty PAR3, Digital Realty PAR5, Interxion PAR3 | 93066000CJ0154, 93066000CJ0159 | UP33M | Parcel and GPU context found; identity review required |
| 100 | `site-4d82e9b4006e` | Equinix PA10, Equinix PA2, Equinix PA10 - Paris, Saint-Denis | 93066000BK0068 | UAa | Parcel and GPU context found; identity review required |
| 100 | `site-6623aac9853c` | Equinix PA10, Equinix PA2, Equinix PA3 | 93066000BK0068 | UAa | Parcel and GPU context found; identity review required |
| 100 | `site-f5f0a8ce3df0` | Digital Realty PAR5, Equinix PA5, Digital Realty Paris PAR5 | 930010000Q0049 | UEe | Parcel and GPU context found; identity review required |
| 98 | `site-ae5fb520ec32` | Digital Realty PAR6, Interxion PAR6, Digital Realty Paris PAR6 | 94041000AY0133 | UP14 | Parcel and GPU context found; identity review required |
| 96 | `site-1a6059d1149d` | Digital Realty MRS1, Digital Realty Marseille MRS1/2/3/4 | 132038140C0133 | UAe3 | Parcel and GPU context found; identity review required |
| 86 | `site-8baecbfe687b` | Digital Realty PAR6, Digital Realty Paris PAR6 | 94041000AY0181 | UIIIIIII | Parcel and GPU context found; identity review required |
| 80 | `site-0d85f7f197e6` | Digital Realty PAR2, GTT, Interxion PAR2 - Bâtiment 501 | 930010000P0005, 930010000P0311 | UEe, UP08-2 | Parcel and GPU context found; identity review required |
| 80 | `site-9f4bc0a3e319` | Digital Realty MRS2, Digital Realty MRS3, Digital Realty MRS4 | 132159000H0065, 132159000H0066, 132159000H0067 | UEsP1 | Parcel and GPU context found; identity review required |
| 80 | `site-c306b590f41d` | Equinix PA7, Alphalink Telco Center, Telco Center | 92026000AP0062, 92026000AP0090 | UP | Parcel and GPU context found; identity review required |
| 78 | `site-28c13d081bcf` | Equinix PA4, Equinix PA8X | 930550000S0087, 930550000S0088 | UA90B25 | Parcel and GPU context found; identity review required |
| 74 | `site-1277b182dc91` | Equinix PA13X | 92048000AS0113 | U5-C | Parcel and GPU context found; identity review required |
| 68 | `site-189a62d37229` | Digital Realty PAR1, Equinix PA7, Digital Realty Paris PAR1 | 930010000Q0045 | UMD | Parcel and GPU context found; identity review required |
| 65 | `site-c5960c2881c7` | Digital Realty PAR8, Digital Realty PAR9, PAR8 | 930270000R0236 | UAa | Parcel and GPU context found; identity review required |
| 63 | `site-1005316203ec` | Equinix BX1, Equinix, Equinix BX1 - Bordeaux | 33075000AB0041, 33075000AB0043 | US3 | Parcel and GPU context found; identity review required |
| 63 | `site-d814911be06f` | Digital Realty PAR2, Digital Realty Paris PAR5, Interxion PAR2 - Bâtiment 501 | — | UEe | GPU context found; no parcel returned |
| 61 | `site-4268a6a3f51c` | Digital Realty PAR8, PAR8, Digital Realty Paris PAR8 | 930270000R0236 | UAa | Parcel and GPU context found; identity review required |
| 61 | `site-4eba63e76619` | Scaleway DC5, OPCORE DC5, OPCORE - DC5 / PAR5 | 95572000AD0031 | UJ | Parcel and GPU context found; identity review required |
| 61 | `site-6de4fb151fc4` | Scaleway DC2, OPCORE DC2, OPCORE - DC2 / PAR2 | 94081000DF0183 | UIXXXXXX | Parcel and GPU context found; identity review required |
| 61 | `site-89cdd50b33ea` | Scaleway DC3, OPCORE DC3, OPCORE - DC3 / PAR3 | 94081000BD0446 | UIXXXXXX | Parcel and GPU context found; identity review required |
| 61 | `site-c94594c4a0fd` | Digital Realty PAR7, Interxion PAR7, Digital Realty Paris PAR7 | 930270000R0185 | UAL1 | Parcel and GPU context found; identity review required |
| 61 | `site-caa7f5993cbd` | Equinix PA6, Equinix PA6 - Paris, Condorcet | 930010000P0155 | UAL2 | Parcel and GPU context found; identity review required |
| 59 | `site-3bdd02917283` | Digital Realty PAR13, Digital Realty Paris PAR13 | 91692000BO0139 | UF | Parcel and GPU context found; identity review required |
| 56 | `site-7bc3686612e1` | Telehouse THM1 Marseille, Telehouse THM1, Free Pro - Datacenter Marseille (MAR02) | 132169100O0101 | UEb2 | Parcel and GPU context found; identity review required |
| 51 | `site-2ef42a5863f4` | Digital Realty PAR12, Digital Realty Paris PAR12 | 77181000ZA0318 | UI | Parcel and GPU context found; identity review required |
| 51 | `site-540235fa0f5c` | DATA4 PAR02, DATA4 Paris Marcoussis PAR2 | 913630000A0579 | UI | Parcel and GPU context found; identity review required |
| 51 | `site-689285b2a41b` | Digital Realty PAR12, Digital Realty Paris PAR12 | 77181000ZA0284 | UI | Parcel and GPU context found; identity review required |
| 51 | `site-8a6fbf0e3fc7` | Digital Realty PAR4, Interxion PAR4, Digital Realty Paris PAR4 | 920500000B0185 | UFa | Parcel and GPU context found; identity review required |
| 51 | `site-cf4578fbc34d` | DATA4 PAR02, DATA4 Paris Marcoussis PAR2 | 913630000A0565 | UI | Parcel and GPU context found; identity review required |
| 45 | `site-4e56674e1693` | Cogent Paris 2, dc2scale Vélizy, Cogent Velizy | 78640000AE0252, 78640000AE0274 | UKa | Parcel and GPU context found; identity review required |
| 43 | `site-7582bcc8ef70` | ETIX Nantes #1, OT - Armor, Oceanet Armor B | 44162000BW1153 | UEm | Parcel and GPU context found; identity review required |
| 39 | `site-23202c8003d3` | Hôtel des Telecoms, Hotel des Telecoms | 31254000BE0016, 31254000BE0022 | Um | Parcel and GPU context found; identity review required |
| 39 | `site-5b71c0e8ac5a` | Scaleway DC1, OPCORE DC1 | 95063000AL0270 | UIa | Parcel and GPU context found; identity review required |
| 39 | `site-5c647eaeb3fe` | Equinix PA4, Equinix PA4 - Paris, Pantin | 930550000R0004 | UA*00Qb3 | Parcel and GPU context found; identity review required |
| 39 | `site-88f764b7e8fe` | Datacenter Aqua Ray, Aqua Ray Aurora | 940410000A0091 | UIIIIIII | Parcel and GPU context found; identity review required |
| 39 | `site-b38fea738639` | Cogent Tours | 37261000BI0086 | UX | Parcel and GPU context found; identity review required |
| 33 | `site-8afa6dbac07e` | SFR Netcenter Courbevoie, TelecityGroup Paris Courbevoie, Le Prologue | 92026000AP0067, 92026000AP0068, 92026000AP0089 | UP | Parcel and GPU context found; identity review required |
| 33 | `site-cfcb11c856db` | Sungard AS IT, Penta Infra Paris PAR01 | 77258000AG0077, 77258000AG0091 | — | Parcel found; no published GPU zone returned |
| 33 | `site-d3133ca2ec52` | ETIX Toulouse #1, Centrinuity Toulouse, 10 Rue des Frères Peuge | 31044000CL0058, 31044000CL0073 | UA1-4 | Parcel and GPU context found; identity review required |
| 31 | `site-1145aedc3101` | SFR Netcenter Strasbourg, Datadock, UltraEdge Strasbourg | 67482000HW0118, 67482000HW0319, 67482000HW0320 | UXb2 | Parcel and GPU context found; identity review required |
| 31 | `site-14a91a2635c7` | ETIX Nantes #2, Sigma DC3 | 44026000AS0136, 44026000AS0138 | UEi | Parcel and GPU context found; identity review required |
| 31 | `site-620753e0c23f` | DC2SCALE Vélizy Latécoère, dc2scale PAR3 (Vélizy-Villacoublay), Multicoms Paris (Velizy) | 78640000AE0188, 78640000AE0228 | UKa | Parcel and GPU context found; identity review required |
| 31 | `site-85724b419670` | zColo Poissonnière, NeoCenter Paris, ETIX Paris #1 | 75102000AH0068 | UG | Parcel and GPU context found; identity review required |
| 31 | `site-8e97b52e6fa5` | CNAF Sophia-Antipolis, Euclyde DC3, nLighten Sophia Antipolis NCE2 | 06152000AH0027, 06152000AH0054 | USOHa1, USOJa | Parcel and GPU context found; identity review required |
| 31 | `site-9fb1b9503526` | Level (3) Le Capitole Nanterre, Level(3) Paris (Le Capitole), Green Data - Nanterre | 92050000AU0086 | UFd | Parcel and GPU context found; identity review required |
| 29 | `site-2351313c530a` | XL 360 - Data Center, XL360 | 83137000CO0384 | UB | Parcel and GPU context found; identity review required |
| 29 | `site-241ec1e97dcb` | Green DataCenter Eolas, Orange Business - La Fabrique [Grenoble] | 38185000HM0085 | UE2 | Parcel and GPU context found; identity review required |
| 29 | `site-67df8f6703df` | ETIX Nantes #3 | 44047000AP0739, 44047000AP0810 | UEm | Parcel and GPU context found; identity review required |
| 29 | `site-7e5d5f53d1d2` | Cogent Dijon | 21231000DI0158 | U | Parcel and GPU context found; identity review required |
| 29 | `site-7f0bf0943f9c` | Cogent Lille | 59350000BK0422 | UCM2.1.1 | Parcel and GPU context found; identity review required |

## Interpretation boundary

A parcel match establishes only that the queried source coordinate intersects that cadastral geometry. A GPU hit establishes published planning context at that point. Neither proves data-center identity, construction, completion, or operation. Empty results can reflect coordinate error, publication coverage, or a point falling outside the expected geometry and are not negative evidence.

Raw request-level provenance is retained in `data/administrative/inbox/api-carto-20260716T163637Z.json`.
