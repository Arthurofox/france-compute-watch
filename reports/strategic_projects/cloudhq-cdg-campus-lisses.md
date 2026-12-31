# CloudHQ CDG Campus Lisses — Strategic Timeline Dossier

Research cut-off: 2026-07-15. Canonical project UUID: `e034aee9-c800-40e0-a889-57fdef8e9c0d`.

## 1. Executive assessment

Status changes from **permitted** to **under_construction with partial operation** (very high confidence). Environmental authorization was granted in 2022, project-specific construction began by 2022-11-22, and the first building was inaugurated on 2025-06-02. The canonical object is the two-building campus; current operator material still separates available/future capacity, so the entire campus is not classified `operational`.

## 2. Canonical identity and aliases

Canonical: CloudHQ CDG Campus Lisses. Aliases: CloudHQ CDG; Lisses data center. The campus has two independent buildings, each described by CloudHQ as 74.4 MW IT.

## 3. Actors and legal entities

CloudHQ/CloudHQ France is owner/operator/applicant. Eiffage Génie Civil and Eiffage Énergie Systèmes executed the construction package. Grand Paris Aménagement/SPLA-IN Porte Sud appear in the development context. No tenant is public.

## 4. Site, coordinates, land, and parcel assessment

ZA/ZAC des Folies, Parc d'activités Léonard de Vinci, rue Léonard de Vinci, Lisses, Essonne; stored coordinates 48.59768, 2.40782 (site-level, high confidence). The authorization covers 13.7 hectares. Permit reference: `PC 091 340 21 10001`.

## 5. Current status decision and reasoning

Before: `permitted`. After: `under_construction` (0.99), with building 1 operational. The 2022 first-stone/work package satisfies physical-construction rules; the 2025 municipal source proves only the first building's inauguration. Campus-level partial operation is represented without over-upgrading the second building.

## 6. Chronological event table

| Date | Event | Status after | Evidence |
|---|---|---|---|
| 2021-05-15 | MRAe opinion on two-building application. | planning | MRAe 2021-1691 |
| 2022-02-02 | Environmental authorization `2022-PREF-DCPPAT/BUPPE/019`. | permitted | Prefecture/DRIEAT |
| 2022-11-22 | First stone; construction package active. | under_construction | Eiffage |
| 2025-06-02 | First building inaugurated. | under_construction (partial operation) | Commune de Lisses |

## 7. Administrative and permit chain

The MRAe reviewed the whole two-building site. Prefectural order `2022-PREF-DCPPAT/BUPPE/019` authorizes the data center and associated technical installations; the inquiry record identifies building permit `PC 091 340 21 10001`. Géorisques installation `0006523753` is “en exploitation avec titre” and lists later complementary instruments, but that ICPE state is not used to declare both buildings operational.

## 8. Grid and utilities

MRAe reports maximum RTE delivery of 240 MW total, 120 MW per building—grid/electrical supply, not IT. Operator specification is 2 × 74.4 MW IT (about 150 MW campus IT). The 114 generators and 798 MW thermal/285 MW electrical backup ratings in the authorization are emergency-generation metrics only. Full-site operation was planned before H1 2031; this is not proof of completion.

## 9. Capacity and investment ledger

| Value | Type | Scope | Treatment |
|---|---|---|---|
| 74.4 MW × 2 | IT | Buildings 1 and 2 | Operator specification |
| ~150 MW | IT | Campus | Rounded operator total |
| 240 MW | Grid/electrical delivery | Campus | MRAe dossier |
| 798 MWth / 285 MWe | Backup generation | Campus | Excluded from capacity |
| >EUR 1bn | Investment | Reported campus/first-building context | Municipal report; scope not sharpened beyond source |

## 10. Programme/site/phase overlap analysis

Campus = building 1 + building 2. Building 1 operation is nested within, and does not make, the entire campus operational. Available critical load and future ready-for-service marketing are commercial availability signals, not separate capacity additions.

## 11. Construction evidence

Eiffage records first stone, about 400 workers, and envelope, architectural, cooling, electrical-distribution, access-control, surveillance, and supervision work. The municipality records building 1 inauguration. Building 2 completion/commissioning remains unproven.

## 12. Conflicts and rejected claims

- Corrected: campus status `permitted` was stale after dated construction evidence.
- Rejected: first-building inauguration means whole campus operational.
- Rejected: 285 MWe emergency generation or 240 MW grid equals IT.
- Constrained: “fully permitted” is administrative coverage, not delivery state.

## 13. Remaining research gaps

Building 2 notice-to-proceed/progress, exact building 1 commissioned IT, tenant occupancy, full-campus RFS, and current complementary-order details.

## 14. Next status-changing triggers

Building 2 civil/fit-out evidence refines phase tracking; documented commissioning and service of both buildings can support campus `operational`.

## 15. Source register

- [MRAe opinion 2021-1691, 2021-05-15](https://www.mrae.developpement-durable.gouv.fr/IMG/pdf/2021-08-15__avis_projet_dc_lisses91_150521__signe.pdf) — 20 pages fully inspected; campus/grid/phasing.
- [DRIEAT authorization index](https://www.drieat.ile-de-france.developpement-durable.gouv.fr/les-derogations-pour-les-projets-d-amenagement-a2828.html) — links 102-page scanned order, fully rendered/visually inspected and key pages OCRed.
- [Eiffage, 2022-11-23](https://www.eiffage.com/medias/actualites/premiere-pierre-posee-pour-la-realisation-du-plus-grand-datacenter-de-france) — direct construction evidence.
- [Commune de Lisses, Magazine 144](https://www.ville-lisses.fr/wp-content/uploads/2025/06/lisses-mag-144-juillet-aout-2025.pdf) — first-building inauguration.
- [CloudHQ CDG campus](https://cloudhq.com/campus/cdg-campus) — current operator IT/availability specification.

Negative-search last checked 2026-07-15: no authoritative proof that building 2 is commissioned or that the entire campus is operational.

## Monitoring addendum — 2026-08-24

The [DRIEAT/Géorisques inspection of 2025-12-10](https://www.georisques.gouv.fr/webappReport/ws/installations/inspection/rO5meU7ZRBl3wSMON8yUSyaMrduZt7fn)
confirms progressive operation of some server rooms while campus construction remained underway.
It narrows the earlier inauguration wording: neither CDG1 nor the full two-building campus is
proven fully operational. The campus remains `under_construction` with partial operation.
