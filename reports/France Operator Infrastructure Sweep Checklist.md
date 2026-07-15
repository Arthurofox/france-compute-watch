# France operator infrastructure sweep checklist

## Scope and imported records

This sweep adds 25 project records represented by 28 evidence rows across DATA4, Colt Data Centre
Services, NTT Global Data Centers, CloudHQ, Vantage Data Centers, evroc, SoftBank, Sesterce,
Campus AI, Digital Realty, Equinix, Telehouse, and Penta Infra.

The records deliberately separate national investment programmes from physical sites. Programme
capacity remains in evidence notes when importing it numerically would double count a separately
tracked site.

## Material editorial decisions

- DATA4 Escaudain's 700 MW, Vantage's 400 MW connection, evroc's 96 MW, and Sesterce Bosquel's
  1 GW are stored as total capacity because the cited sources do not explicitly identify IT load.
- Colt PAR2, PAR3, and PAR4 are separate buildings. PAR5 and PAR6 remain a combined Les Ulis
  development because authoritative building-level capacity was not found.
- NTT's 84 MW IT is stored once at campus level; the first 36 MW building is retained in notes.
- CloudHQ's 150 MW rounded IT campus total is stored once; its two 74.4 MW buildings are retained
  in notes rather than added separately.
- SoftBank's 5 GW national and 3.1 GW first-phase totals are retained in the programme and site
  notes. Only Bosquel has a site-specific 1 GW numeric value.
- Fouju preserves both the 1.4 GW eventual ambition and the 700 MW of contracted electrical power
  as competing claims.
- Digital Realty Dugny's 176 MW IT is stored once because the operator does not allocate it among
  PAR15, PAR16, and PAR17.
- Equinix cabinet counts are not converted into MW.
- Penta PAR01's 15 MW is planned campus potential, not an asserted incremental expansion amount.

## Follow-up research

- [ ] Locate Escaudain planning, grid, and parcel records and confirm whether 700 MW is connection
  or usable site capacity.
- [ ] Retrieve individual Colt permits and capacity evidence for PAR5 and PAR6.
- [ ] Verify NTT Paris 1 construction start and the parcel split between Le Coudray-Montceaux and
  Corbeil-Essonnes.
- [ ] Retrieve CloudHQ permit identifiers and verify whether construction has started.
- [ ] Identify the Vantage/Altarea municipality and planning file near Bordeaux.
- [ ] Verify evroc's physical construction progress and obtain a revised ready date.
- [ ] Find the site-specific grid allocation, parcel, and permit process for SoftBank Loon-Plage.
- [ ] Track SoftBank Bouchain beyond preferred-bidder due diligence into signed leases and permits.
- [x] Reconcile Campus AI's 700 MW first phase with the 1.4 GW campus end state.
- [ ] Track Fouju's final inquiry conclusions, permit and prefectural orders, and the first evidenced
  data-center civil works beyond archaeological preparation.
- [ ] Split Dugny into PAR15, PAR16, and PAR17 only when building-level capacity is authoritative.
- [ ] Confirm MRS6 construction start and complete a PAR8-PAR14 Digital Realty phase audit.
- [ ] Confirm PA12x commissioning and locate PA14's municipality, capacity, and permits.
- [ ] Determine whether Telehouse's 2025 3 MW platform and 2026 2 MW module have any shared
  capacity boundary.
- [ ] Separate Penta PAR01 delivered load from future campus-expansion capacity.

## Principal sources

- DATA4 Escaudain: https://www.data4group.com/en/news-data4/in-northern-france-data4-launches-its-largest-data-center-campus-to-support-europes-ai-growth/
- Colt Paris expansion: https://www.coltdatacentres.net/fr-FR/press-releases/data-centres/2025/05/paris-ground-breaking
- NTT Paris 1: https://services.global.ntt/en-in/services-and-products/global-data-centers/global-locations/emea/paris-1-data-center
- CloudHQ CDG campus: https://cloudhq.com/campus/cdg-campus/
- Vantage and Altarea: https://www.altarea.com/en/altarea-and-vantage-data-centers-announce-strategicpartnership-to-develop-ai-and-cloud-data-center-campus-in-france/
- evroc Mougins: https://evroc.com/news/evroc-mougins-datacenter/
- SoftBank France programme: https://group.softbank/en/news/press/20260531_0
- Sesterce Bosquel: https://www.sesterce.com/newsroom/softbank-group-sesterce-1gw-ai-data-center-bosquel-france
- Campus AI: https://presse.bpifrance.fr/mgx-bpifrance-mistral-ai-et-nvidia-annoncent-la-creation-dune-joint-venture-pour-developper-en-france-le-plus-grand-campus-ia-deurope/?lang=fra
- Digital Realty Dugny: https://www.digitalrealty.com/fr/about/projects/dugny-digital-hub
- Digital Realty MRS6: https://www.digitalrealty.com/fr/about/projects/mrs6
- Equinix expansions: https://www.equinix.com/fr/fr/data-centers/expansions
- Telehouse TH3 module: https://www.telehouse.fr/actualites/telehouse-renforce-lindependance-technologique-europeenne-avec-un-nouveau-module-haute-densite-dedie-a-lia-sur-son-campus-th3-paris-magny/
- Penta Infra PAR01: https://penta-infra.com/data-centers/paris
