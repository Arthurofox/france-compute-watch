# Microsoft France seed checklist

This seed contains **5 distinct physical project records** represented by **10 source rows** so the evidence-first importer can preserve changing and contradictory claims.

## Local import status

The seed was imported successfully on 2026-07-14 with:

```bash
uv run fcw import-projects "reports/Microsoft France Seed Projects.csv" --strict
```

The local result contains 5 projects, 7 source documents, 96 claims, and 1 source-linked alias.
A repeat import creates no additional records. Current resolved statuses are one `planning`, three
`cancelled`, and one `paused`. Four projects retain explicit claim conflicts. This confirms local
data-model behavior only; it does not replace the external source verification tasks below.

## Projects

1. Microsoft Petit-Landau–Hombourg Data Center Campus
2. Microsoft Quaëdypre Data Center Proposal
3. Microsoft Zouafques Data Center Proposal
4. Microsoft Porte d’Opale Data Center Proposal
5. Microsoft La Janais Data Center Proposal

## Important caveat

Only Petit-Landau–Hombourg is currently a confirmed active Microsoft project in this five-project set.

- Quaëdypre, Zouafques, and Porte d’Opale were reported as Microsoft site-selection projects and were later abandoned by Microsoft.
- La Janais was an early-stage, contested site exploration whose current status still needs verification.
- The cancelled and ambiguous projects are intentionally retained because they test status history, claim conflicts, aliases, and source resolution.

## Manual research checklist for each project

- [ ] Save a local copy of every source document or page.
- [ ] Add a content hash and retrieval date.
- [ ] Find the exact parcel and coordinates.
- [ ] Search the municipal/intermunicipal planning portal.
- [ ] Search prefecture, DREAL, and MRAe records.
- [ ] Search for building permits and environmental authorizations.
- [ ] Search RTE/Enedis documents and nearby substations.
- [ ] Record all campus-area, power, building-count, and delivery-date claims separately.
- [ ] Preserve proposed, paused, and cancelled status claims rather than overwriting them.
- [ ] Add historical satellite observations only after the exact parcel is verified.

## Two official Microsoft programme records to add later

Microsoft also officially announced expansion of its existing datacenter footprint in the Paris and Marseille regions in May 2024. These are not included in the five physical-site records because Microsoft did not publicly identify precise campuses or parcels in the announcement.
