# Whole-Inventory Candidate Enrichment Review

Run: `20260721T160731Z-candidate-enrichment`
Retrieved: `2026-07-21T16:07:31.585586+00:00`
Completed: `2026-07-21T16:24:17.777527+00:00`
Candidate inventory SHA-256: `4bcc57afc5a3957c766036883b6e4d23464550465d21e2b81fbda77675de215c`

No candidate coordinate or canonical claim was changed. RNB building status, BAN geocoding quality, and parcel intersection remain separate review signals.

## Coverage

- Candidates represented: 1212
- Located candidates: 1137
- Address-query candidates: 43
- Explicitly skipped candidates: 32
- Deduplicated query groups: 1169
- Requests: 2301 (2301 successful, 0 failed)
- Candidates with at least one RNB result: 1120
- Candidates with at least one parcel result: 1112
- Distinct RNB IDs returned: 3762
- Distinct cadastral parcel IDs returned: 580
- RNB query groups with multiple possible buildings: 989
- Successful RNB query groups with no building: 54
- Successful parcel query groups with no parcel: 25
- Coordinate groups whose point falls inside one RNB building: 976
- Coordinate nearest-building bands: 976 inside, 77 within 10 m, 42 within 25 m, 18 within 50 m, 19 with no RNB result
- Address-query RNB statuses: 2 ok, 24 no geocoding result, 11 below score threshold

## Explicitly unqueryable candidates

| Candidate | Source | Reason |
| --- | --- | --- |
| Equinix BX1 | official-operator-portfolios | missing coordinates and street address |
| Equinix PA10 | official-operator-portfolios | missing coordinates and street address |
| Equinix PA13X | official-operator-portfolios | missing coordinates and street address |
| Equinix PA2 | official-operator-portfolios | missing coordinates and street address |
| Equinix PA3 | official-operator-portfolios | missing coordinates and street address |
| Equinix PA4 | official-operator-portfolios | missing coordinates and street address |
| Equinix PA5 | official-operator-portfolios | missing coordinates and street address |
| Equinix PA6 | official-operator-portfolios | missing coordinates and street address |
| Equinix PA7 | official-operator-portfolios | missing coordinates and street address |
| Equinix PA8X | official-operator-portfolios | missing coordinates and street address |
| Equinix PA9X | official-operator-portfolios | missing coordinates and street address |
| Scaleway DC1 | official-operator-portfolios | missing coordinates and street address |
| Scaleway DC2 | official-operator-portfolios | missing coordinates and street address |
| Scaleway DC3 | official-operator-portfolios | missing coordinates and street address |
| Scaleway DC5 | official-operator-portfolios | missing coordinates and street address |
| Telehouse Paris Jeûneurs | official-operator-portfolios | missing coordinates and street address |
| Telehouse TH2 Voltaire | official-operator-portfolios | missing coordinates and street address |
| Telehouse TH3 Magny-Les-Hameaux | official-operator-portfolios | missing coordinates and street address |
| Telehouse THM1 Marseille | official-operator-portfolios | missing coordinates and street address |
| OVHcloud GRA1 | ovhcloud-manual-evidence | missing coordinates and street address |
| OVHcloud GRA11 | ovhcloud-manual-evidence | missing coordinates and street address |
| OVHcloud GRA3 | ovhcloud-manual-evidence | missing coordinates and street address |
| OVHcloud GRA5 | ovhcloud-manual-evidence | missing coordinates and street address |
| OVHcloud GRA7 | ovhcloud-manual-evidence | missing coordinates and street address |
| OVHcloud GRA9 | ovhcloud-manual-evidence | missing coordinates and street address |
| OVHcloud RBX1 | ovhcloud-manual-evidence | missing coordinates and street address |
| OVHcloud RBX2 | ovhcloud-manual-evidence | missing coordinates and street address |
| OVHcloud RBX3 | ovhcloud-manual-evidence | missing coordinates and street address |
| OVHcloud RBX4 | ovhcloud-manual-evidence | missing coordinates and street address |
| OVHcloud SBG5 | ovhcloud-manual-evidence | missing coordinates and street address |
| OVHcloud SBG7 | ovhcloud-manual-evidence | missing coordinates and street address |
| Orange / Val de Rueil | peeringdb | missing coordinates and street address |

## Candidates without an RNB building result

| Candidate | Source | Query method | Outcome |
| --- | --- | --- | --- |
| C-datacenters - Aix-en-Provence | cerema-enrezo | coordinates | no building within 50 m |
| Data center Normandie 2 | cerema-enrezo | coordinates | no building within 50 m |
| DC Microsoft | cerema-enrezo | coordinates | no building within 50 m |
| PAR15 | drieat-idf-datacenters | coordinates | no building within 50 m |
| Segro DC | drieat-idf-datacenters | coordinates | no building within 50 m |
| Ticolore Computing Coupvray | drieat-idf-datacenters | coordinates | no building within 50 m |
| Studios | drieat-idf-datacenters | coordinates | no building within 50 m |
| PAR13 | drieat-idf-datacenters | coordinates | no building within 50 m |
| MGX Fouju | drieat-idf-datacenters | coordinates | no building within 50 m |
| DATA4 PAR02 | official-operator-portfolios | address | geocoding_score_is_too_low |
| DATA4 PAR03 | official-operator-portfolios | address | geocoding_score_is_too_low |
| Digital Realty MRS1 | official-operator-portfolios | address | geocoding_score_is_too_low |
| Digital Realty MRS2 | official-operator-portfolios | address | geocoding_no_result |
| Digital Realty MRS3 | official-operator-portfolios | address | geocoding_no_result |
| Digital Realty MRS4 | official-operator-portfolios | address | geocoding_no_result |
| Digital Realty MRS5 | official-operator-portfolios | address | geocoding_no_result |
| Digital Realty PAR1 | official-operator-portfolios | address | geocoding_no_result |
| Digital Realty PAR10 | official-operator-portfolios | address | geocoding_score_is_too_low |
| Digital Realty PAR11 | official-operator-portfolios | address | geocoding_score_is_too_low |
| Digital Realty PAR12 | official-operator-portfolios | address | geocoding_score_is_too_low |
| Digital Realty PAR13 | official-operator-portfolios | address | geocoding_no_result |
| Digital Realty PAR2 | official-operator-portfolios | address | geocoding_score_is_too_low |
| Digital Realty PAR3 | official-operator-portfolios | address | geocoding_no_result |
| Digital Realty PAR4 | official-operator-portfolios | address | geocoding_no_result |
| Digital Realty PAR5 | official-operator-portfolios | address | geocoding_no_result |
| Digital Realty PAR6 | official-operator-portfolios | address | geocoding_score_is_too_low |
| Digital Realty PAR7 | official-operator-portfolios | address | geocoding_score_is_too_low |
| Digital Realty PAR8 | official-operator-portfolios | address | geocoding_score_is_too_low |
| Digital Realty PAR9 | official-operator-portfolios | address | geocoding_score_is_too_low |
| Valorem | openstreetmap | coordinates | no building within 50 m |
| Valorem | openstreetmap | coordinates | no building within 50 m |
| Site technique SFR | openstreetmap | coordinates | no building within 50 m |
| Felix Datacenter | openstreetmap | coordinates | no building within 50 m |
| Advanced MedioMatrix | peeringdb | coordinates | no building within 50 m |
| PAM00 | peeringdb | address | geocoding_no_result |
| BT-BLUE Datacenter 1 | peeringdb | address | geocoding_no_result |
| RUBIX DATACENTER - DC-1 | peeringdb | address | geocoding_no_result |
| Digital Realty Paris PAR8 | peeringdb | coordinates | no building within 50 m |
| DTIX Dijon | peeringdb | address | geocoding_no_result |
| Cassin1 | peeringdb | address | geocoding_no_result |
| Crypteo Marssac | peeringdb | coordinates | no building within 50 m |
| Orange / Chartres | peeringdb | coordinates | no building within 50 m |
| DTiX Chalon-sur-Saône | peeringdb | address | geocoding_no_result |
| Webaxys DC4 - La Souterraine | peeringdb | coordinates | no building within 50 m |
| Viatel Amiens | peeringdb | address | geocoding_no_result |
| Somme-numerique DC1 | peeringdb | address | geocoding_no_result |
| Betech Solution | peeringdb | address | geocoding_no_result |
| Maxnod | peeringdb | address | geocoding_no_result |
| DATA4 Paris Marcoussis - PAR1 | peeringdb | address | geocoding_no_result |
| OT - Capella | peeringdb | address | geocoding_score_is_too_low |
| OT - Rezé | peeringdb | address | geocoding_score_is_too_low |
| Axione Lotim Telecom | peeringdb | address | geocoding_score_is_too_low |
| Digital Realty Paris PAR4 | peeringdb | address | geocoding_no_result |
| Serinya Telecom | peeringdb | address | geocoding_no_result |
| Neuf Caen | peeringdb | address | geocoding_no_result |
| Neuf Cesson | peeringdb | address | geocoding_no_result |
| Cogent Rennes | peeringdb | coordinates | no building within 50 m |
| Neuf Rouen | peeringdb | address | geocoding_no_result |
| Sanef Telecom Reims | peeringdb | address | geocoding_no_result |
| NetaPOP Besançon | peeringdb | address | geocoding_no_result |

## Request failures

None.

## Interpretation boundary

A result inside the configured RNB radius can be a neighbouring or campus building. An address can legitimately map to several buildings, and an RNB address link can be incomplete. A cadastral match is geometric context, not proof of ownership or fiscal association. Empty results are not negative evidence. Every identity or lifecycle decision still requires source and scope review.

Request-level evidence is retained in `data/administrative/inbox/candidate-enrichment-20260721T160731Z.json`.
