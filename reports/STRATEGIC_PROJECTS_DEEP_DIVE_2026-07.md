# France Strategic Projects Deep Dive — July 2026

Research cut-off: 2026-07-15. Scope: exactly ten pre-selected strategic physical projects. This work did not repeat the national discovery sweep and did not start a complete French facility inventory.

## Material findings

Two canonical status corrections are supported. CloudHQ CDG Campus Lisses moves from `permitted` to `under_construction`, with building 1 operational but building 2/full campus not proven operational. NTT Paris 1 moves from `planning` to `under_construction`: MRAe records building A's 2022 authorization and says its realization was in progress on 2025-05-07; B/C remain in application review. Vantage's 400 MW is constrained to campus grid-connection authorization. Fouju's administrative design supplies 848 MW IT, distinct from approximately 1,200 MW electrical demand, 700 MW Phase 1 grid, and the nested Mistral deployment.

The other eight canonical statuses remain `planning`. Completed public inquiries at Fouju and Microsoft do not support `permitted` before final conclusions and orders. SoftBank, DATA4, Google, and Vantage still lack at least one decisive permit/works chain.

## Ten-project comparison

| Project | Before → after | Confidence / evidence | Location quality | Capacity type and scope | Last material event | Next trigger | Primary coverage | High-risk unresolved claim | Completeness |
|---|---|---|---|---|---|---|---|---|---:|
| SoftBank Loon-Plage | planning → planning | 0.97; two primary announcements | Municipality only | No site allocation; 3.1 GW is parent phase | 2026-05-31 site named | Land/grid/permit filing | Good for announcement; absent admin | Exact site and capacity | 42% |
| Sesterce SoftBank Bosquel | planning → planning | 0.97; partner + government corroboration | Municipality only | 1 GW unknown type, campus | 2026-06-01 partner confirmation | Land/grid/permit filing | Strong announcement; absent admin | Capacity type and parcel | 50% |
| SoftBank Bouchain | planning → planning | 0.98; EDF + SoftBank | Named EDF site, parcel unknown | 400 MW unknown type, site | 2026-05-31 programme nesting | Executed lease/permit | Strong selection; absent later chain | Due-diligence/lease outcome | 55% |
| Campus AI Fouju | planning → planning | 0.99; full admin dossier/inquiry | ZAC/90 ha, exact parcel set not stored | 848 MW IT campus design; 700 MW grid Phase 1 | 2026-05-30 inquiry closed | Conclusions and final orders | Excellent through inquiry | Authorization outcome | 88% |
| Microsoft Petit-Landau–Hombourg | planning → planning | 0.99; PLU, MRAe, prefecture | Two municipalities, parcel unresolved | No authoritative MW | 2026-07-03 inquiry closed | Conclusions/permits/PLU order | Excellent through inquiry | Final decisions and capacity | 82% |
| DATA4 Escaudain | planning → planning | 0.96; operator only | Named former park/33 ha | 700 MW unknown type, campus | 2026-06-12 announcement | Admin/grid/land instrument | Strong announcement; one-source concentration | Capacity type and tenure | 48% |
| Google Ozans-Châteauroux | planning → planning | 0.98; CNDP/local authority | ZAC/195 ha, no exact parcel | MW unknown; 225/400 kV are grid voltage | 2026-06-02 consultation still upcoming | Consultation/land/permit | Strong CNDP; incomplete commercial chain | Final investment/land and MW | 64% |
| CloudHQ CDG Lisses | permitted → under_construction | 0.99; authorization, contractor, municipality, operator | Exact site/address and stored coordinates | 150 MW IT campus; 240 MW grid; building 1 = 74.4 MW IT | 2025-06-02 building 1 inaugurated | Building 2 commissioning | Excellent | Building 2 delivery/full-campus operation | 92% |
| NTT Paris 1 | planning → under_construction | 0.99; MRAe + operator | Cross-municipality brownfield/address | 84 MW IT operator plan; 125 MW LCP design envelope | 2025-05-07 A in progress/B-C review | A commissioning; B/C grants | Excellent admin/operator | Reconcile 84 vs 125 by design vintage | 87% |
| Vantage Bordeaux Region | planning → planning | 0.98; two Altarea primaries | Region only; land owned | 400 MW grid authorization, campus | 2026-04-28 grid/condition clarification | End-user agreement/exact site/permits | Strong commercial; no local admin | Municipality and launch condition | 52% |

Completeness is an evidence-coverage judgment across identity, land, administrative chain, grid, capacity, construction, and delivery—not a probability of project completion.

## Status audit

### CloudHQ CDG Campus Lisses

The 2022 environmental authorization and permit establish `permitted`. Eiffage's dated first-stone statement and defined work package establish physical construction. The Commune de Lisses records only the first building's 2025-06-02 inauguration. The two-building campus therefore resolves to `under_construction` with partial operation; declaring the whole campus operational would collapse building and campus scopes.

### NTT Paris 1 Campus

MRAe `APJIF-2025-043` reports building A authorized by prefectural order no. 217 on 2022-10-28 and explicitly says “La réalisation du premier bâtiment est en cours.” This meets the physical-work rule. The same opinion treats B/C as environmental-authorization and modified-permit applications. Campus status is `under_construction`, while child-building administrative states remain distinct.

### Unchanged projects

Public consultation, bidder selection, feasibility, partnership, land ownership, or a grid authorization alone does not satisfy `permitted` or `under_construction`. This keeps the remaining eight projects at `planning`, while Fouju Phase 1 separately retains `site_preparation` on archaeology evidence.

## Capacity and scope boundary matrix

| Family | Parent/programme | Campus/site | Phase/building/tenant | Non-capacity exclusions |
|---|---|---|---|---|
| SoftBank | Up to 5 GW France; 3.1 GW first phase | Bosquel 1 GW unknown; Bouchain 400 MW unknown; Loon unallocated | No authoritative child allocation | Schneider module factories |
| Fouju | Up to 3 GW programme | 1.4 GW total-electricity announcement; 848 MW IT submitted design; ~1,200 MW electrical demand | 700 MW grid Phase 1; 48–96 MW IT/building; Mistral 96–200 MW IT tenant | 4,663 MWth backup generation |
| CloudHQ | — | ~150 MW IT campus; 240 MW grid | 74.4 MW IT per building | 798 MWth/285 MWe backup |
| NTT/LCP | — | NTT 84 MW IT current plan; LCP 125 MW IT design envelope | NTT first building 36 MW IT | 527 MWth/198.4 MWe backup |
| Vantage | — | 400 MW grid authorization | No IT/tenant allocation | Partnership value is not capacity |
| Microsoft | EUR 4bn France programme investment | No authoritative MW | Two permit components, one campus | >1,500 GWh/year and 111 generators |
| DATA4 | — | 700 MW unknown type | Four buildings; no allocation | Rendering does not establish delivery |
| Google | — | MW unknown | Initial 225 kV and later 400 kV stages | Voltage is not capacity |

## Administrative PDF inspection

Nine primary PDFs were downloaded into `tmp/pdfs/strategic_deep_dive/`, text-extracted where possible, rendered page-by-page, and inspected through complete contact sheets: Fouju MRAe (27 pages), CloudHQ authorization (102 scanned pages, key pages OCRed), CloudHQ MRAe (20), NTT MRAe (35), Google CNDP decision (2), Microsoft inquiry notice (3), Microsoft PLU consultation balance (146), Altarea Q1 2026 (4), and DATA4 release (3). Rendering was used to verify layout and prevent text-extraction omissions.

## Evidence limitations and blocked projects

- Loon-Plage, Bosquel, and DATA4 are blocked mainly by absent public land, grid, and administrative filings.
- Bouchain is blocked by the conditional preferred-bidder/lease stage.
- Fouju and Microsoft are blocked by post-inquiry conclusions and final decisions.
- Google is blocked by the upcoming consultation, land/investment decision, and authoritative MW.
- CloudHQ is blocked only for building 2/full-campus commissioning.
- NTT is blocked for exact building A stage/commissioning and B/C decisions.
- Vantage is blocked by the end-user condition and undisclosed municipality/permit chain.

## Project dossiers

1. [SoftBank Loon-Plage](strategic_projects/softbank-loon-plage-ai-data-center.md)
2. [Sesterce SoftBank Bosquel](strategic_projects/sesterce-softbank-bosquel-ai-campus.md)
3. [SoftBank Bouchain](strategic_projects/softbank-bouchain-ai-data-center.md)
4. [Campus AI Fouju](strategic_projects/campus-ai-fouju-campus.md)
5. [Microsoft Petit-Landau–Hombourg](strategic_projects/microsoft-petit-landau-hombourg-data-center-campus.md)
6. [DATA4 Escaudain](strategic_projects/data4-escaudain-campus.md)
7. [Google Ozans-Châteauroux](strategic_projects/google-ozans-chateauroux-data-center-campus.md)
8. [CloudHQ CDG Lisses](strategic_projects/cloudhq-cdg-campus-lisses.md)
9. [NTT Paris 1](strategic_projects/ntt-paris-1-campus.md)
10. [Vantage Bordeaux Region](strategic_projects/vantage-bordeaux-region-campus.md)

Structured events are in `research/strategic_timelines/strategic_project_events_2026-07.json`; only genuinely new/corrected claims are in `reports/France Strategic Projects Deep Dive 2026-07.csv`.
