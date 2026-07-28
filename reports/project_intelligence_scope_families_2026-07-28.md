# Project-intelligence scope families

This ledger is the anti-double-count view for the frozen 58-project cohort dated 2026-07-28. It
uses only the cohort, canonical database notes, project names, operators, and municipalities. It
does not assert that related figures are additive, and it contains no power calculation.

| Family | Included records | Aggregation rule | Why |
| --- | ---: | --- | --- |
| Campus AI Fouju nested scopes | 7 | `unresolved` | A national programme contains Fouju; the campus contains Phase 1; the phase contains DC1, DC2, and DC4; Mistral is a tenant. The mixed hierarchy and power semantics require metric-specific resolution. |
| SoftBank France programme and named sites | 4 | `exclude_parent` | The national programme includes Bosquel, Bouchain, and Loon-Plage. Retain site scopes and exclude the programme parent from a site-level aggregate. |
| Colt Paris expansion programme | 5 | `exclude_parent` | The programme explicitly covers Paris 2 through Paris 6. The Les Ulis record still combines Paris 5 and Paris 6. |
| Digital Realty Dugny and PAR15 | 2 | `exclude_children` | PAR15 is inside the Dugny campus total, which also covers PAR16 and PAR17 without building allocations. |
| AWS Paris region and CyrusOne PAR1 | 2 | `unresolved` | PAR1 is dedicated to AWS, but the database does not prove that it falls inside the broad AWS Paris-region programme boundary. |
| Microsoft France package scopes | 3 | `unresolved` | Paris, Marseille, and Petit-Landau are distinct physical scopes tied to an unallocated national package; copied package figures would overlap. |

The six families cover 23 cohort records. The other 35 records are listed as
`standalone_project_ids` in the JSON ledger. “Standalone” means that no overlap with another cohort
record was defensible from the allowed local evidence; it does not mean that the project has no
internal buildings, phases, tenants, or external programme relationships.

The conservative aggregate policy is therefore:

- apply `exclude_parent` or `exclude_children` exactly as recorded;
- exclude an `unresolved` family from any simple total until the relevant scope question is answered;
- do not copy a programme, campus, or national-package figure into child records; and
- do not infer relationships from shared municipality or operator alone.
