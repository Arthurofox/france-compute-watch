# Priority 50 candidate research — DRIEAT construction records

Research cut-off: 2026-07-26. Scope: five still-`new` DRIEAT candidates selected from the
priority-50 batch because the source layer labels them `en construction`. This report is a review
artifact only. It does not create projects, claims, aliases, coordinates, or status changes.

## Evidence boundary

The source is the DRIEAT Île-de-France WFS collected on 2026-07-21 at 15:38:36Z and retained as
`data/discovery/raw/drieat-idf-datacenters-20260721T153836Z-5e71bf260356.gml` (SHA-256
`5e71bf2603569d25103f2268681ad63caf469575cbf451cbf1517d30d7a4932f`). The
[data.gouv.fr catalogue](https://www.data.gouv.fr/datasets/localisation-des-centres-de-donnees-data-centers-existants-en-projet-et-en-construction-en-ile-de-france)
reports a 2026-06-02 dataset update and says the layer locates sites at their address. It does not
define each point as a surveyed building centroid. Lifecycle, MW band, ICPE regime, and minimum
service year therefore remain source-scoped fields, not canonical claims.

## Decision summary

| Rank | DRIEAT key | Candidate | Decision | Existing canonical target | Scope conclusion |
| ---: | --- | --- | --- | --- | --- |
| 1 | `drieat-idf-datacenters:111` | Eclairion | `probable_duplicate` | `Eclairion Bruyères-le-Châtel Data Center` / `Eclairion` / `Bruyères-le-Châtel` | Exact existing site |
| 2 | `drieat-idf-datacenters:7` | DATA4 DC16 | `validated` | None; parent context only: `DATA4 PAR1 Nozay Campus` / `DATA4` / `Nozay` | Distinct PAR01 building |
| 3 | `drieat-idf-datacenters:2` | CDG1 | `validated` | None; parent context only: `CloudHQ CDG Campus Lisses` / `CloudHQ` / `Lisses` | Distinct campus building |
| 4 | `drieat-idf-datacenters:20` | TH3 Paris Magny 2 | `validated` | None; parent context only: `Telehouse TH3 Magny-les-Hameaux Campus` / `Telehouse` / `Magny-les-Hameaux` | Distinct data center within the campus |
| 23 | `drieat-idf-datacenters:54` | MAE2 | `validated` | None | Distinct second building at the BNP Paribas Marne Est site |

`validated` means that the candidate is a real, distinct research unit. It does not mean that the
DRIEAT construction status is current or that the candidate should be promoted automatically.
Parent keys above are context only and must not be written as `possible_match_project` targets.

## 1. Eclairion — DRIEAT 111

Candidate UUID: `4a076bd7-7038-4f5b-b58a-53a12384919f`.

DRIEAT fields: `nom=Eclairion`; `operateur=ECLAIRION`; `adresse=2 rue de la Libération,
91680 Bruyères-le-Châtel`; `etat_av=en construction`; `an_mes_min=2025`; `bornes_mw=entre
40 et 100 MW`; `icpe=Enregistrement`; point `48.598001, 2.197463`.

Decision: **`probable_duplicate`**, disposition `link_duplicate`.

The operator, municipality, and exact street address match the canonical Eclairion
Bruyères-le-Châtel site. Eclairion's current
[site page](https://eclairion.com/en/sites/bruyeres-le-chatel) calls it its first operational site;
short extract: “operational since 2025, with a first phase of 60 MW”. The operator's
[legal notice](https://eclairion.com/en/legal-notice) independently prints `2 Rue de la
Libération, 91680 Bruyères-Le-Châtel`. The DRIEAT point is 41.0 m from the OSM Eclairion
marker in the frozen gap review, supporting site identity but not a unique building centroid.

The source lifecycle conflicts with the current operator statement and must remain competing
evidence. The operator's 120 MW/Q4 2027 figures describe eventual site build-out and do not make
the DRIEAT 40–100 MW band an IT-load claim.

Stable canonical target:

- `canonical_name`: `Eclairion Bruyères-le-Châtel Data Center`
- `operator_name`: `Eclairion`
- `municipality`: `Bruyères-le-Châtel`

Negative searches: no separate Eclairion facility at this address, distinct building code, or
official source assigning the DRIEAT point to a child phase was found. No current prefectural,
municipal, or Géorisques result was located that resolves the construction-versus-operation
conflict.

## 2. DATA4 DC16 — DRIEAT 7

Candidate UUID: `10df0c06-be33-4246-b1e3-31f9e97d0b39`.

DRIEAT fields: `nom=DATA4 DC16`; `nom_site=PAR1`; `operateur=DATA4 Group`; `adresse=Route
de Nozay, 91460 Marcoussis`; `etat_av=en construction`; `an_mes_min=2026`; `bornes_mw=entre
40 et 100 MW`; `icpe=Autorisation`; point `48.650864, 2.224087`.

Decision: **`validated`**, disposition `resolved_building`, with no canonical target.

The explicit `DC16` code and `PAR1` site field establish a child-building scope rather than a
duplicate of the canonical PAR01 campus. The 2023
[prefectural inquiry dossier](https://www.registre-numerique.fr/pref91-data4services-zone2nord-marcoussis/telechargement?document2=90064)
separates already built DC01–DC15, permitted DC16–DC20, and planned DC21–DC23. A project
contractor's [DC16 case study](https://www.gesys-ing.com/en/ata4-creation-of-a-5mw-it-data-center-dc16/)
identifies a 5 MW IT building at Route de Nozay and reports completion in August/November 2022.
A DATA4-hosted
[2024 assurance report](https://www.data4group.com/wp-content/uploads/2025/07/DATA-4-ISAE-3402-Type-II-report_2024_Marcoussis-1.pdf)
lists DC16 among the generation-Y' facilities present at Marcoussis.

The DRIEAT point is 79.2 m from the nearest generic OSM `data4` building record. That is adequate
campus context but not an independently verified DC16 centroid, so the coordinate remains
source-scoped. The DRIEAT 2026/construction fields appear stale against the contractor completion
record and 2024 assurance evidence; they must not create or overwrite a canonical status.

Parent context, not a manifest target:

- `canonical_name`: `DATA4 PAR1 Nozay Campus`
- `operator_name`: `DATA4`
- `municipality`: `Nozay`

Negative searches: no current DATA4 portfolio page exposing building-level DC16 status or an
authoritative document reconciling the source's Marcoussis municipality with the canonical
Nozay campus key was found. The address variants are compatible with the cross-municipality
PAR01 campus but should remain preserved rather than normalized by inference.

## 3. CloudHQ CDG1 — DRIEAT 2

Candidate UUID: `70918324-009c-480b-8c93-b64bfc7738a1`.

DRIEAT fields: `nom=CDG1`; `nom_site=Campus CDG`; `operateur=Cloud HQ FRANCE`;
`adresse=parc d’activités Léonard de Vinci Lisses`; `etat_av=en construction`;
`an_mes_min=2031`; `bornes_mw=entre 40 et 100 MW`; `icpe=Autorisation`; point
`48.596877, 2.408942`.

Decision: **`validated`**, disposition `resolved_building`, with no canonical target.

The [Essonne prefecture inquiry page](https://www.essonne.gouv.fr/Publications/Enquetes-publiques/Installations-classees-pour-la-protection-de-l-environnement/LISSES-CLOUDHQ-FRANCE)
ties one permit, `PC 091 340 21 10001`, to two buildings. CloudHQ's current
[CDG campus page](https://cloudhq.com/campus/cdg-campus/) likewise says the campus offers “two
74.4 MW IT Load buildings”. Eiffage's 2023 universal-registration document names work “au sein
du bâtiment CDG1”, and the
[Commune de Lisses](https://www.ville-lisses.fr/wp-content/uploads/2025/06/lisses-mag-144-juillet-aout-2025.pdf)
records the first building's inauguration on 2025-06-02. Together these identify CDG1 as a real
child building, not the same scope as the existing two-building campus project.

The DRIEAT point is 18.0 m from the OSM `CDG1` building record and approximately 122 m from the
operator's published campus coordinate. Building-level semantics are therefore credible, but the
point remains DRIEAT evidence. The source's `en construction`/2031 combination is not a current
CDG1 status: the first building has partial operation, while the second building/full campus remain
separate scopes.

Parent context, not a manifest target:

- `canonical_name`: `CloudHQ CDG Campus Lisses`
- `operator_name`: `CloudHQ`
- `municipality`: `Lisses`

Negative searches: no official source was found making `2031` a CDG1 commissioning date. No
evidence was found that CDG1 is a second campus or that the DRIEAT point represents CDG2. The
current operator page does not publish building-by-building readiness dates.

## 4. Telehouse TH3 Paris Magny 2 — DRIEAT 20

Candidate UUID: `bf6afbcf-5030-47f0-aca6-14ea3b75eecf`.

DRIEAT fields: `nom=TH3 Paris Magny 2`; `nom_site=TH3 Paris Magny Campus`;
`operateur=Telehouse International Corporation`; `adresse=1, rue Pablo Picasso 78114
Magny-les-Hameaux`; `etat_av=en construction`; `an_mes_min=2025`; `bornes_mw=entre 10 et
40 MW`; `icpe=Enregistrement`; point `48.727100, 2.077722`.

Decision: **`validated`**, disposition `resolved_facility`, with no canonical target.

Telehouse's current
[2025 release](https://www.telehouse.fr/blog-fr/telehouse-inaugure-un-nouveau-module-dhebergement-ia-ready-au-sein-de-son-campus-de-data-center-th3-paris-magny/)
calls Magny 2 a data center located on the TH3 Paris Magny campus and announces completion of a
new development phase; short extract: “3 megawatts et 2 000 mètres carrés”. This directly supports
a facility-within-campus identity. The 3 MW phase and the separately modelled 2 MW module are
expansion scopes, not evidence that the full Magny 2 facility is identical to either one.

The DRIEAT point is 111.9 m from the OSM `Telehouse 3` record, within the 150 m site band. It
cannot safely be treated as a building centroid: the operator evidence establishes Magny 2 at
facility level and the OSM record is campus/site context. The source's construction status may
describe continuing Magny 2 build-out; the 2025 operator release proves only completion of one
phase, not completion of the entire facility.

Parent context, not a manifest target:

- `canonical_name`: `Telehouse TH3 Magny-les-Hameaux Campus`
- `operator_name`: `Telehouse`
- `municipality`: `Magny-les-Hameaux`

Negative searches: no source was found equating the full Magny 2 data center with either existing
canonical expansion (`3 MW AI-ready` or `2 MW AI module`). No current permit, whole-facility
completion statement, or building-specific coordinates were located.

## 5. BNP Paribas MAE2 — DRIEAT 54

Candidate UUID: `17a5fea4-60b1-4272-a1ad-713787e56487`.

DRIEAT fields: `nom=MAE2`; `operateur=BNP Paribas`; `adresse=11 Avenue Johannes Gutenberg -
ZAC du Prieuré - Marne la Vallée`; `nom_com=Bailly-Romainvilliers`; `etat_av=en construction`;
`an_mes_min=2022`; `bornes_mw=moins de 10MW`; `icpe=Enregistrement`; point
`48.836742, 2.803329`.

Decision: **`validated`**, disposition `resolved_building`, with no canonical target.

The [2021 MRAe opinion](https://www.drieat.ile-de-france.developpement-durable.gouv.fr/IMG/pdf/avis_mrae_-_projet_d_extension_d_un_data_center_-_bailly-romainvilliers_-_18082021.pdf)
defines MAE2 as a second building on BNP Paribas land; short extract: “construction d’un second
bâtiment identifié MAE2 (Marne Est 2)”. The
[prefectural authorization annex](https://www.seine-et-marne.gouv.fr/index.php/content/download/52303/381835/file/ANNEXE%20AP%20n%C2%B0%202022-11%20DCSE%20BPE%20IC%20du%2024%20f%C3%A9vrier%202022.pdf)
is tied to the 2022-02-24 order authorizing continued MAE1 operation and exploitation of new MAE2
at 11 Avenue Johannes Gutenberg. These sources confirm a distinct building identity and exact
address.

The point is 9.0 m from OSM way
[`1299040068`](https://www.openstreetmap.org/way/1299040068), named `Datacenter BNP Paribas
Marne Est 2`, supporting building-level location semantics. A 2022 trade report records active
construction and only targeted 2024 commissioning. Authorization to exploit is not evidence that
commissioning occurred.

No existing canonical target applies. A future promotion would need a newly chosen stable key;
this review deliberately does not create one.

Negative searches: no current BNP Paribas statement, prefectural commissioning notice, contractor
completion release, or other primary source proving MAE2 operational by 2026-07-26 was found. The
passed 2024 target and DRIEAT `an_mes_min=2022` are not converted into a completion or operation
claim.

## Manifest-ready decisions

The objects below intentionally omit a canonical target for the four distinct components. They are
not a complete hash-bound review manifest.

```json
[
  {
    "candidate_id": "4a076bd7-7038-4f5b-b58a-53a12384919f",
    "source_name": "drieat-idf-datacenters",
    "source_external_id": "111",
    "disposition": "link_duplicate",
    "review_status": "probable_duplicate",
    "possible_match_project_id": null,
    "possible_match_project": {
      "canonical_name": "Eclairion Bruyères-le-Châtel Data Center",
      "operator_name": "Eclairion",
      "municipality": "Bruyères-le-Châtel"
    },
    "review_notes": "Disposition link_duplicate: DRIEAT 111 is the existing Eclairion Bruyères-le-Châtel site by exact operator, address and municipality. Retain the point as source-scoped site evidence; 'en construction' conflicts with Eclairion's current 'operational since 2025' statement and must not overwrite canonical status."
  },
  {
    "candidate_id": "10df0c06-be33-4246-b1e3-31f9e97d0b39",
    "source_name": "drieat-idf-datacenters",
    "source_external_id": "7",
    "disposition": "resolved_building",
    "review_status": "validated",
    "possible_match_project_id": null,
    "possible_match_project": null,
    "review_notes": "Disposition resolved_building: DRIEAT 7 is DC16, a distinct PAR01 building rather than the existing campus scope. Administrative, contractor and 2024 assurance evidence confirm the identity; retain the point as source-scoped because the nearest generic OSM building is 79 m away. Do not promote the stale construction/2026 fields."
  },
  {
    "candidate_id": "70918324-009c-480b-8c93-b64bfc7738a1",
    "source_name": "drieat-idf-datacenters",
    "source_external_id": "2",
    "disposition": "resolved_building",
    "review_status": "validated",
    "possible_match_project_id": null,
    "possible_match_project": null,
    "review_notes": "Disposition resolved_building: DRIEAT 2 is CDG1, the first named building within CloudHQ CDG Campus, not a campus duplicate. The point is 18 m from the OSM CDG1 footprint and municipal evidence records first-building inauguration on 2025-06-02. Do not use the DRIEAT 2031 field as a current status date."
  },
  {
    "candidate_id": "bf6afbcf-5030-47f0-aca6-14ea3b75eecf",
    "source_name": "drieat-idf-datacenters",
    "source_external_id": "20",
    "disposition": "resolved_facility",
    "review_status": "validated",
    "possible_match_project_id": null,
    "possible_match_project": null,
    "review_notes": "Disposition resolved_facility: DRIEAT 20 identifies the Magny 2 data center within TH3, distinct from the canonical 3 MW and 2 MW expansion records. Keep the point at facility/site scope. The 2025 operator release proves completion of one phase only, not the entire Magny 2 build-out."
  },
  {
    "candidate_id": "17a5fea4-60b1-4272-a1ad-713787e56487",
    "source_name": "drieat-idf-datacenters",
    "source_external_id": "54",
    "disposition": "resolved_building",
    "review_status": "validated",
    "possible_match_project_id": null,
    "possible_match_project": null,
    "review_notes": "Disposition resolved_building: MRAe and the 2022 prefectural authorization independently confirm MAE2 as BNP Paribas's distinct second building at 11 Avenue Johannes Gutenberg; the DRIEAT point is 9 m from the named OSM footprint. No primary commissioning evidence was found, so preserve the construction record without inferring operation."
  }
]
```

## Batch conclusion

Recommended review-state changes: one `probable_duplicate`, four `validated`, zero
`needs_research`, and zero `rejected`. The result resolves identity and scope only. It creates no
canonical status conclusion from the DRIEAT lifecycle fields.
