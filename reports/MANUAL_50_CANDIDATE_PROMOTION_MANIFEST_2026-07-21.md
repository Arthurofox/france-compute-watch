# Manual 50-Candidate Promotion Manifest

*Prepared: 2026-07-21 | Evidence rows: 66 | Canonical targets: 33 | Candidate decisions: 50*

## Frozen inputs and outputs

This promotion package converts the analyst conclusions in
`reports/MANUAL_50_CANDIDATE_REVIEW_2026-07-21.md` into reproducible, reviewable inputs. The
source report SHA-256 is:

```text
366cb3232a8633f94529d55d5cea041da84c30f1d719fc16aeb5a0d010cef033
```

The package consists of:

- `reports/France Manual Candidate Promotions 2026-07.csv`: evidence-bearing project rows in the
  standard project-import format;
- `reports/manual_50_candidate_review_decisions_2026-07-21.json`: hash-bound candidate queue
  decisions using stable `(source_name, source_external_id)` identities and stable project keys;
- this manifest, which records the editorial boundaries and rehearsal results.

The source report remains the controlling analyst record. These artifacts do not reinterpret an
unresolved lead as a project, a product code as a building, or a campus/context point as a building
centroid.

## Canonical inclusions

The CSV covers exactly 33 unique canonical keys. It creates 28 projects and enriches five existing
projects.

### New canonical projects

1. DTIX Dijon Data Center
2. DTiX Chalon-sur-Saône Data Center
3. Telehouse Paris Jeûneurs
4. BT-BLUE Datacenter 1
5. UltraEdge Rennes Data Center
6. OVHcloud Gravelines Campus
7. Digital Realty MRS3
8. Digital Realty MRS4
9. Datacampus Cassin1
10. RUBIX DC-1 Le Creusot
11. Maxnod Saint-Trivier-sur-Moignans Data Center
12. Somme Numérique Amiens Data Center
13. Equinix PA9x
14. Digital Realty PAR3
15. UltraEdge Rezé Data Center
16. Equinix BX1
17. OPCORE DC2 Vitry-sur-Seine
18. Telehouse TH3 Magny-les-Hameaux Campus
19. Equinix PA8x
20. Digital Realty PAR5
21. Orange Normandy Val-de-Reuil Campus
22. CELESTE CAPELLA Data Center
23. Telehouse TH2 Voltaire
24. Felix Datacenter Nouméa
25. Digital Realty PAR15
26. Digital Realty MRS2
27. PAM00 Pamiers Data Center
28. Digital Realty PAR4

### Existing canonical enrichments

The CSV uses the exact pre-import canonical name, operator, and municipality key for each target:

| Canonical project | Existing stable key purpose |
| --- | --- |
| Digital Realty MRS5 | Add the reviewed former sugar-silo parcel address while preserving the older conflicting address claims. |
| Microsoft Petit-Landau–Hombourg Data Center Campus | Add the RD52/two-commune site wording and `DC Microsoft` alias without replacing the canonical municipality key. |
| Campus AI Fouju Campus | Add the `MGX Fouju` alias while explicitly rejecting the DRIEAT point. |
| Digital Realty PAR13 Les Ulis | Reaffirm the operational BO0153 building without transferring the separate BO0152 construction phase. |
| DATA4 PAR1 Nozay Campus | Add the Marcoussis source wording and alias without replacing the canonical Nozay municipality key. |

## Candidate queue decisions

The JSON contains exactly 50 unique source identities. `candidate_id` is retained as a drift check,
but the source name and external ID are the primary stable identity.

Expected decisions:

| Review status | Count | Meaning |
| --- | ---: | --- |
| `validated` | 28 | A `resolved_precise`, `resolved_site`, `resolved_phase`, or `resolved_identity_bad_coordinate` conclusion with a stable canonical target. |
| `probable_duplicate` | 7 | A manually resolved `link_duplicate` or `link_existing` record linked to the one canonical target; it cannot create another project. |
| `rejected` | 11 | A product code, telecom PoP, battery-storage false positive, or dissolved/unverified operator record with no canonical target. |
| `needs_research` | 4 | An open lead with no canonical target. |

The seven source-level links are the PeeringDB PAR4 duplicate, OVHcloud GRA1, OT - Rezé,
Equinix BX1, Scaleway DC2, DATA4 Paris Marcoussis - PAR1, and OVHcloud GRA3.

## Explicit exclusions

No project or canonical claim is created for these 11 rejected records:

- OVHcloud GRA5, GRA7, GRA9, GRA11, and SBG7: active product-location codes without separately
  verified physical buildings;
- Neuf Caen, Neuf Rouen, and NetaPOP Besançon: telecom PoP/edge records outside the conventional
  data-center project register;
- OpenStreetMap ways `1426724849` and `1426724850`: Sainte-Rose battery-storage buildings falsely
  tagged as data centers;
- BeTech Solution: dissolved historical operator with no verified successor facility.

No project or canonical claim is created for the four open cases: Sanef Telecom Reims,
Ticolore/Tricolore Coupvray, Viatel/Zayo Amiens, and Serinya Telecom Eslettes.

## Source, status, and location boundaries

- Each CSV row represents one source assertion. Two rows are provided for every canonical target;
  shared URLs already present in the database are deliberately reused rather than duplicated.
- Publication dates are blank unless they were explicitly verified. No date was inferred from a URL
  or filename.
- Current operator pages and certificates may support `operational`. Registry-only or contextual
  corroboration rows use `unknown` and therefore create no status claim.
- Digital Realty MRS5 receives no new status claim. Its reviewed parcel is promoted, while the stale
  MRS3 point on the operator page is excluded.
- Digital Realty PAR15 is `permitted` from the prefectural authorization and retains the operator's
  separate `planning` assertion. The 2027/2030 date conflict is documented but not imported because
  the exact dates were not independently extracted into this package.
- Felix Datacenter Nouméa remains `unknown`: the OSM building is retained, but the Nautile page does
  not directly establish current operation.
- Site, campus, entrance, operator, parcel, and campus-land points are intentionally left null. The
  only imported numeric point is the exact OpenStreetMap building geometry for Felix Datacenter.
- PA8x and PA9x retain address-level evidence without forcing one of the competing point semantics.
- TH2, TH3, Orange Val-de-Reuil, CAPELLA, PAM00, OVHcloud Gravelines, Microsoft
  Petit-Landau–Hombourg, and PAR15 retain their point semantics in notes rather than generic
  latitude/longitude fields.
- Aliases preserve source identities and ownership history; they do not create physical projects.

## Expected import rehearsal

The initial strict CSV dry-run against a disposable copy of the current database produced:

| Metric | Expected |
| --- | ---: |
| Rows read | 66 |
| Projects created | 28 |
| Projects found | 38 |
| Sources created | 61 |
| Aliases created | 19 |
| Claims created | 413 |
| Exact duplicates ignored | 21 |
| Invalid rows | 0 |
| Potential duplicate notices | 10 |
| Status updates | 0 |

`Projects found` includes the second evidence row for each of the 28 new projects and both evidence
rows for the five pre-existing projects.

The ten expected potential-duplicate notices are review warnings, not merge instructions:

- MRS3 versus MRS5;
- MRS4 versus MRS5;
- MRS4 versus MRS3;
- Telehouse TH3 Campus versus the existing Magny 2 expansion;
- PAR5 versus PAR3;
- PAR15 versus the existing Dugny Digital Hub campus;
- PAR15 versus PAR5;
- MRS2 versus MRS5;
- MRS2 versus MRS3;
- MRS2 versus MRS4.

The MRS and PAR facility codes are explicit identity boundaries. PAR15 is a building scope inside
the separately represented Dugny campus. TH3 is a campus scope alongside separately represented
expansions. None of these warnings authorizes a merge.

After importing into the disposable copy, the candidate decision dry-run resolved all 50 targets
and reported 50 updates. Applying it to that disposable copy produced:

```text
VALIDATED           28
PROBABLE_DUPLICATE   7
REJECTED            11
NEEDS_RESEARCH       4
NEW               1162
```

The real database was not used as an import target.

## Before and after invariants

| Invariant | Before | Expected after promotion |
| --- | ---: | ---: |
| Canonical projects | 68 | 96 |
| Source documents | 99 | 160 |
| Claims | 1,220 | 1,633 |
| Project aliases | 84 | 103 |
| Discovery candidates | 1,212 | 1,212 |

Additional invariants:

- no source document, claim, alias, project, candidate, or candidate snapshot is deleted;
- old and conflicting claims remain queryable;
- no rejected or open candidate acquires a canonical target;
- every validated or probable-duplicate decision resolves to exactly one stable canonical key;
- the two PAR4 source records resolve to one project;
- GRA1 and GRA3 resolve to one Gravelines campus and do not become buildings;
- raw discovery coordinates remain source-scoped and are not silently copied to canonical projects;
- a repeated CSV dry-run after the disposable import creates zero projects, sources, aliases, or
  claims and reports all 434 exact claim assertions as duplicates;
- a repeated candidate-decision dry-run reports zero updates and 50 unchanged decisions.

## Application order

1. Verify the source-report SHA-256.
2. Run the project CSV with `--dry-run --strict` and review the ten expected duplicate notices.
3. Import the project CSV.
4. Run the candidate decision manifest with `--dry-run` so all stable project keys resolve.
5. Apply the candidate decision manifest.
6. Re-run both dry-runs and confirm the idempotence invariants above.

This order is required because 28 stable project targets do not exist until the evidence CSV has
been imported.
