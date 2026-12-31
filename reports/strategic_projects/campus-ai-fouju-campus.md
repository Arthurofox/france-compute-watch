# Campus AI Fouju Campus — Strategic Timeline Dossier

Research cut-off: 2026-08-06. Canonical project UUID: `992e4ce3-ffa7-4b30-bae8-36babcbc0e90`.

## 1. Executive assessment

The campus is now **permitted** (high confidence) at the environmental-authorization scope. On 29
July 2026, the Seine-et-Marne prefecture authorized the campus/RTE works and separately authorized
the operation of DC1, DC2, and DC4 under the ICPE regime. Fouju's municipal council had approved
the project declaration making the PLU compatible on 23 July; the published act became visible
after the prior review. No granted division building permit `PC 077 195 250 0003` or physical civil-
construction start was located through 6 August. The separate Phase 1 record therefore remains
`site_preparation`, while DC1, DC2, and DC4 advance to `permitted`.

## 2. Canonical identity and aliases

Canonical: Campus AI Fouju Campus. Aliases: Campus IA; Fouju AI campus. Child records: Phase 1, DC1, DC2, DC4, and Mistral AI tenant deployment. Parent: up-to-3 GW French AI-campus programme.

## 3. Actors and legal entities

Campus AI SAS is campus sponsor; shareholders announced by Bpifrance are MGX, Bpifrance, Mistral AI, and NVIDIA. Campus AI SPV1, SPV2, and SPV4 are applicants for DC1, DC2, and DC4. RTE co-applies for campus connection works. Mistral is a tenant/deployment partner, not the owner of all campus capacity.

## 4. Site, coordinates, land, and parcel assessment

Approximately 90 hectares of agricultural land in the ZAC des Bordes area, Fouju, Seine-et-Marne. The dossier identifies 48 hectares of built/infrastructure footprint. Exact verified centroid/parcel list is not stored; no inferred coordinate is added. Land-title details remain incomplete.

## 5. Current status decision and reasoning

Previous/current campus decision (2026-07-26 -> 2026-08-06): `planning` -> `permitted` (0.99).
The prefectural environmental authorization is a granted authorization relevant to the campus and
RTE works. The three ICPE decrees support `permitted` only for DC1, DC2, and DC4. They do not prove
that the division building permit was granted or that construction started. Phase 1 remains
`site_preparation` because the evidenced archaeology is physical preparatory activity.

## 6. Chronological event table

| Date | Event | Status after | Evidence |
|---|---|---|---|
| 2025-05-19 | JV/programme announced. | planning | Bpifrance |
| 2025-10-06 | Fouju council initiated project-declaration/PLU compatibility. | planning | MRAe dossier account |
| 2025-10-13–11-23 | CNDP-supervised prior consultation. | planning | CNDP/Campus AI |
| 2026-01-26 | RTE published the accelerated-connection contract: 240 MW by end-2027, then a 700 MW tier before end-2029, with infrastructure designed for 1,400 MW eventually. | planning | RTE |
| 2026-04-08 | MRAe opinion issued. | planning | MRAe AP numbers 011708/AP et al. |
| 2026-04-30–05-30 | Single public inquiry ran. | planning | Prefectural order `2026-01/DCSE/BPE/EPU` |
| 2026-05-18 | INRAP began the deeper preventive-archaeology campaign announced by the municipality, expected to continue through July. | site_preparation (Phase 1 only) | Commune de Fouju |
| 2026-06-02 | Eiffage was appointed general contractor for the 400/33 kV substation and shared infrastructure; the award did not evidence physical works. | site_preparation (Phase 1 only) | Eiffage |
| 2026-07-23 | Fouju council approved the project declaration making the PLU compatible for Campus AI. | permitted planning framework | Commune de Fouju |
| 2026-07-29 | The prefect granted the campus/RTE environmental authorization and separate ICPE authorizations for DC1, DC2, and DC4. | permitted (campus and named buildings) | Préfecture de Seine-et-Marne |

## 7. Administrative and permit chain

The inquiry covered IOTA AIOT `0100306181`; ICPE AIOT `0100306123` (DC1), `0100306122`
(DC2), and `0100306121` (DC4); project declaration/PLU compatibility; and division permit
`PC 077 195 250 0003`. The commission's report and favorable conclusions were published on
15 July. Fouju council approved PLU compatibility on 23 July. On 29 July, prefectural decrees
`2026-07/DCSE/BPE/E`, `2026-31/DCSE/BPE/IC`, `2026-32/DCSE/BPE/IC`, and
`2026-33/DCSE/BPE/IC` granted the environmental and three ICPE authorizations. The DC1 decree
explicitly says that its authorization is not a building permit or grid-connection authorization.
No granted decision for division permit `PC 077 195 250 0003` was located through 6 August.

## 8. Grid and utilities

The campus design uses temporary then permanent 400 kV works, including a campus substation, RTE switching station, double underground link, and changes to existing lines. RTE's 2026-01-26 contract announcement specifies a 240 MW first tier by the end of 2027, a 700 MW second tier before the end of 2029, and infrastructure capable of reaching 1,400 MW eventually. These are grid-supply milestones, not IT capacity or evidence that the target dates have been met. Phase 1's separately documented 700 MW contracted grid figure remains child-phase scope. MRAe describes approximately 1,200 MW electrical demand and over 10 TWh/year at full design; neither is IT capacity. Cooling is described as water-free for DC1; later buildings may differ. Heat recovery starts with DC1/DC2/DC4.

## 9. Capacity and investment ledger

| Value | Type | Scope | Treatment |
|---|---|---|---|
| Up to 3 GW | Unknown/programme ceiling | France programme | Parent only |
| 1.4 GW | Total electricity | Fouju announced campus | Keep as announced campus envelope |
| 848 MW | IT | Eleven-building submitted design | Current administrative design |
| ~1,200 MW | Electrical demand | Full submitted design | Not IT |
| 240 MW by end-2027 | Grid-supply tier | RTE connection | Target only; no delivery inference |
| 700 MW | Grid | Phase 1 | Child phase only |
| 48–96 MW IT/building | IT | Individual buildings | Building range |
| 96–200 MW IT | IT | Mistral tenant deployment | Nested tenant, not additive |

## 10. Programme/site/phase overlap analysis

The canonical graph currently records Fouju campus > Phase 1 and, in parallel, Fouju campus >
DC1/DC2/DC4. The administrative evidence supports all four as campus scopes but does not state a
precise Phase 1 parent edge strongly enough to encode `phase_contains`; DC11 remains only in the
MRAe construction phasing. Tenant capacity sits within the campus. The 848 MW IT design, 1.4 GW
campus electricity announcement, 700 MW Phase 1 grid connection, and Mistral deployment measure
different scopes or power types and are never summed without an explicit same-field rollup policy.

## 11. Construction evidence

Archaeology supports `site_preparation` only for the Phase 1 child record. The municipality's
2026-05-17 notice expected the deeper excavation campaign to run through July, but no official
completion notice was located by 2026-08-06. Eiffage's contract covers the substation, shared civil
structures, roads, utilities, and landscaping; it does not state that those works have started.
Granted environmental and ICPE authorizations do not themselves evidence mobilization. No campus-
wide or building-specific civil/structural works were confirmed.

## 12. Conflicts and rejected claims

- Rejected: public inquiry means permitted.
- Rejected: 4,663 MWth backup generation is campus capacity.
- Rejected: adding Mistral 96–200 MW to campus totals.
- Constrained: “service from 2039” is a dossier target, not commissioning evidence.

## 13. Remaining research gaps

Granted division building permit, delivery of the RTE 240 MW and 700 MW tiers, land-title detail,
archaeological completion, and observed project-specific civil works.

## 14. Next status-changing triggers

The immediate administrative trigger is the mayoral decision on division permit
`PC 077 195 250 0003`. A dated archaeology-completion notice would close the preparatory-work
follow-up but would not prove construction. Dated, project-specific foundations, structures,
roads/utilities, substation works, or electrical installation would support `under_construction`
only at the evidenced scope. Continue weekly review while the building-permit and works gates remain
unresolved.

## 15. Source register

- [Bpifrance, 2025-05-19](https://presse.bpifrance.fr/mgx-bpifrance-mistral-ai-et-nvidia-annoncent-la-creation-dune-joint-venture-pour-developper-en-france-le-plus-grand-campus-ia-deurope?lang=fra) — primary JV/programme announcement.
- [Campus AI project site](https://www.concertation-campus-ia.fr/fr/comprendre-le-projet) — sponsor scope and phasing.
- [CNDP project page](https://www.debatpublic.fr/datacenters-et-infrastructure-de-raccordement-au-reseau-electrique-campus-ia-fouju-7813) — consultation record.
- [MRAe opinion, 2026-04-08](https://www.mrae.developpement-durable.gouv.fr/avis-rendus-sur-projets-de-la-mrae-ile-de-france-a1541.html) — 27-page administrative dossier; all pages visually inspected.
- [RTE, 2026-01-26](https://www.rte-france.com/actualites/campus-ia-rte-signent-contrat-raccordement-accelere-campus-infrastructures-numeriques) — grid tiers; short extract: "premier palier de puissance de 240 MW d’ici fin 2027".
- [Préfecture de Seine-et-Marne, updated 2026-04-15](https://www.seine-et-marne.gouv.fr/index.php/Publications/Enquetes-publiques/FOUJU-PROJET-CAMPUS-IA/Enquete-publique-unique) — inquiry dates and register.
- [Inquiry register](https://www.registre-numerique.fr/epu-campus-ia) — application/AIOT/permit boundaries.
- [CNCE procedure 3097](https://www.cnce.fr/procedure/3097) — checked 2026-07-26; documentation exposed: "Avis Arrêté Registre de la procédure", with no report listed.
- [Commune de Fouju, 2026-05-17](https://www.fouju.fr/actualites/867254) — archaeology notice; short extract: "jusqu’au mois de juillet".
- [Eiffage, 2026-06-02](https://www.eiffageenergiesystemes.com/newsroom/actualites/campus-ai--eiffage-retenu-pour-les-infrastructures-communes-du-campus-de-fouju) — contractor scope; short extract: "désignation d'Eiffage comme entreprise générale".
- [CCBRC project page](https://www.briedesrivieresetchateaux.fr/les-grands-projets/projet-campus-ia/) — checked 2026-07-26; target wording: "les premiers travaux devraient débuter fin 2026".
- [Commune de Fouju, 2026-07-08](https://www.fouju.fr/actualites/928735) — advertised a municipal bulletin issue containing a Campus AI section, but published no decision or physical-works evidence on the web page.
- [Préfecture de Seine-et-Marne decisions, 2026-07-29](https://www.seine-et-marne.gouv.fr/Publications/Enquetes-publiques/FOUJU-PROJET-CAMPUS-IA/DECISIONS) — campus/RTE environmental authorization and ICPE authorizations for DC1, DC2, and DC4.
- [Commune de Fouju PLU register, 2026-07-23](https://www.fouju.fr/page/plu) — published council approval of the project declaration making the PLU compatible.

## 16. Negative-search log — 2026-07-26

- Prefecture and inquiry chain: searched the Seine-et-Marne inquiry tree, the dedicated prefectural page, Registre Numérique, and CNCE procedure 3097 for the commission report, motivated conclusions, post-inquiry decisions, and authorization orders. No such document was located; the official pages still stop at the inquiry materials.
- Exact identifiers: searched `PC 077 195 250 0003` and AIOT `0100306181`, `0100306123`, `0100306122`, and `0100306121`. Results resolve to application/inquiry notices, not grants or refusals.
- Local authorities: checked the current Fouju news and project pages and the CCBRC project/deliberation pages. The municipality advertised *Le Forjavien* no. 144 on 2026-07-08, but its web post supplies no status-changing document. No archaeology-completion notice or final PLU decision was located.
- Sponsor, grid, and contractor: checked the current Campus AI consultation site, RTE project/news results, and Eiffage newsroom for post-2026-07-15 updates. No new connection delivery, construction-start, commissioning, or cancellation evidence was located.

## 17. Monitoring addendum — 2026-08-06

- The prefectural decisions page and four decrees were checked for exact beneficiary and scope.
- The municipal PLU page and 23 July council act were checked for the planning decision.
- Exact permit and AIOT identifiers, current municipal news, the Campus AI, RTE, and Eiffage pages,
  and construction-language searches were rechecked.
- No granted division building permit, archaeology-completion notice, or project-specific physical
  civil works were located.

Monitoring conclusion: the campus and DC1/DC2/DC4 advance to `permitted`. Phase 1 remains
`site_preparation`; no `under_construction` transition is supported.

## Monitoring addendum — 2026-08-24

The [CCBRC project page](https://www.briedesrivieresetchateaux.fr/les-grands-projets/projet-campus-ia/)
now publishes a schedule extending archaeology through October 2026, targeting Phase 1 works for
September 2026, and estimating early-2028 delivery. These are future schedule statements, not
construction evidence. No granted division building permit or project-specific data-center civil
works were located. Statuses remain unchanged.

## Monitoring addendum — 2026-12-31

- **Phase 1 building permit granted (2026-08-28):** The September 2026
  [CCBRC project schedule PDF](https://www.briedesrivieresetchateaux.fr/wp-content/uploads/2026/09/Calendrier_du_projet_Campus_IA_.pdf)
  records *"28 août 2026 : Obtention du Permis de Construire Valant Division de la phase 1"* and
  *"Septembre 2026 : Début des travaux phase 1"*.
- **Phase 2 (DC3/DC5) MRAe opinion and capacity revision (2026-12-23):**
  [Avis délibéré n° 025516/AP et 025747/AP](https://gatew-evaluation-environnementale.developpement-durable.gouv.fr/api/Attachment/PublishedDownload?ctsFileId=530115)
  reviews the updated October 2026 EIA for Sector 2 (**DC3 and DC5**), raising full-campus IT
  capacity from 848 MW IT to **944 MW IT** (DC3 doubled from 96 to 192 MW IT) and total electrical
  capacity from 1,282 MW to **1,402 MW** (~10.21 TWh/year at full load across ~89.6 ha). It also
  confirms Sector 1 earthworks and site servicing (*terrassement et viabilisation*) began at the
  end of August 2026.
- **Status boundary:** Campus remains `permitted` (now resolving **944 MW IT** / **1,402 MW total**
  with earlier figures retained as competing claims). Phase 1 remains `site_preparation` until
  direct evidence confirms vertical data-center structural construction.
