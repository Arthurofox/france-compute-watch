# Campus AI Fouju Satellite Pilot

Research cut-off: 2026-07-30.

## Assessment

Fouju is a suitable first satellite target. Free Sentinel-2 access works without an account or API
key, the project is large enough for 10 m imagery, and official milestones provide dates against
which visible changes can be tested.

The reviewed series shows a substantial change in land surface within the monitoring AOI between
late April and late May 2026, followed by a larger and brighter bare-ground pattern in June and
July. A municipal source independently places deeper preventive archaeological excavation from 18
May through July. The two evidence families are consistent with `site_preparation`.

This is not evidence that data-center civil construction has started. At 10 m resolution, the
imagery does not reliably distinguish archaeological excavation from later bulk earthworks, and no
verified foundations, structural frames, or data-center roofs are visible. The campus remains
`planning`; Phase 1 remains `site_preparation`.

## Monitoring footprint

The AOI was manually georeferenced from official project maps against IGN orthophotography and the
2024 agricultural parcel layer. Its derived area is approximately 94.25 ha versus 89.35 ha reported
in the official agricultural study, a difference of about 5.5%. This is adequate for scene search
and visual change screening, but it is not a cadastral or legal perimeter.

The reusable AOI is stored at `research/satellite/fouju/aoi.geojson`. Replace it only through a new,
versioned observation if an authoritative digital footprint or parcel annex becomes available.

## Reviewed observations

The cloud value below is the catalog value for the full Sentinel-2 scene, not a local AOI metric.
The selected AOI crops were visually clear enough for comparison.

| Acquisition | Sentinel-2 item | Scene cloud | Preliminary observation |
| --- | --- | ---: | --- |
| 2025-07-03 | `S2C_MSIL2A_20250703T105051_R051_T31UDP_20250703T164117` | 0.17% | Same-season baseline dominated by ordinary agricultural field patterns; no comparable continuous disturbance pattern |
| 2026-04-24 | `S2B_MSIL2A_20260424T104619_R051_T31UDP_20260424T132205` | 5.62% | Localized light and patterned ground in the north-west/central portion; attribution remains uncertain from imagery alone |
| 2026-05-24 | `S2B_MSIL2A_20260524T104619_R051_T31UDP_20260524T132030` | 4.92% | Newly enlarged bare-ground and track-like pattern, visible six days after the independently reported excavation start |
| 2026-06-18 | `S2C_MSIL2A_20260618T104621_R051_T31UDP_20260618T144511` | 0.47% | Extensive bright disturbed ground across the north-west/central work area |
| 2026-07-08 | `S2C_MSIL2A_20260708T104621_R051_T31UDP_20260708T143310` | 0.00% | Disturbed area persists and expands; surrounding field appearance also changes seasonally |
| 2026-07-28 | `S2C_MSIL2A_20260728T104621_R051_T31UDP_20260728T144218` | 0.00% | Large bare-ground pattern remains visible; no reliable building-construction signature |

The first reproducible collection retained 13 observations from 9 April to 28 July 2026. A separate
baseline collection retained the clear 3 and 13 July 2025 scenes. Raw responses and preview images
remain in ignored `data/satellite/` quarantine and do not alter canonical claims. The selected
scene URLs, query parameters, raw hashes, preview hashes, AOI hash, and limitations are preserved in
the versionable
[`evidence packet`](../../research/satellite/fouju/evidence-packet-2026-07-30.json), allowing the
review inputs to be reacquired and hash-checked even when the local quarantine is unavailable.

| Collection | Durable provenance | Raw STAC SHA-256 |
| --- | --- | --- |
| 2026-04-01 to 2026-07-30 | `research/satellite/fouju/evidence-packet-2026-07-30.json` | `2c14e9e156c1ae35e6ca97c44e2a65cf238b4ef1d353f2cd5e81753cff7657a6` |
| 2025-07-01 to 2025-07-15 | `research/satellite/fouju/evidence-packet-2026-07-30.json` | `0bd9b1506e0923ff73c40d76cf5be0589990a14ea1e18eac39ed5064b562e205` |

## Project and energy timeline

| Date or window | Evidence-backed event | Interpretation boundary |
| --- | --- | --- |
| 13 Oct–23 Nov 2025 | CNDP-backed preliminary consultation | Planning evidence only |
| 19 Dec 2025 | Divisional building-permit application filed | Filing is not a permit grant |
| Jan 2026 | Preventive archaeological diagnostic reported | Site preparation, not construction |
| 26 Jan 2026 | RTE and Campus IA announce an accelerated connection contract | Contractual grid milestone, not delivered power |
| 8 Apr 2026 | MRAe opinion issued | Environmental opinion, not authorization |
| 30 Apr–30 May 2026 | Unified public inquiry | Closed inquiry, not a final order |
| 18 May–Jul 2026 | Deeper preventive archaeological excavation reported | Consistent with the satellite disturbance series |
| 2 Jun 2026 | Eiffage appointed for the 400/33 kV substation and shared infrastructure | Contractor award does not prove mobilization or civil works |
| Aug 2026 | Agricultural study's planned start for phases 1 and 1 bis | Forecast to monitor, not an achieved milestone |

The electrical ledger must keep unlike quantities separate:

| Figure | Meaning | Current evidence state |
| --- | --- | --- |
| 240 MW by end-2027 | First RTE electrical connection tranche | Announced in the signed accelerated-connection agreement; not yet delivered |
| 700 MW before end-2029 | Second RTE electrical connection tranche and current contracted envelope | Electrical grid capacity, not IT load |
| Up to 1,400 MW | Ultimate infrastructure design capability | Requires later development and network capacity; the project site says the current RTE contract covers 700 MW |
| 848 MW IT | Planned cumulative computing load in the MRAe dossier | IT capacity across eleven data-center buildings; never add it to connection capacity |
| Approaching 1,200 MW and more than 10 TWh/year | Facility electricity and annual-consumption estimate reported by MRAe | Planning estimate, not present consumption |

Eiffage describes a 400/33 kV substation designed for 1.4 GW and a contract worth more than EUR 120
million. That strengthens confidence in the intended energy architecture, but an award still does
not prove that the substation is under construction.

## Next monitoring triggers

1. Obtain an authoritative parcel annex or digital project footprint.
2. Review the public-inquiry report, conclusions, permit decision, and ICPE/IOTA orders.
3. Query the first locally clear Sentinel-2 acquisition after the planned August 2026 Phase 1 start.
4. Look separately for access-road formation, bulk grading, foundations, structural frames, roofs,
   and the 400 kV/225 kV works.
5. Add Sentinel-1 only after a radar-specific validation protocol is tested against known events.
6. Require independent documentary or ground evidence before any transition to
   `under_construction`.

## Primary sources and access documentation

- [Seine-et-Marne public inquiry](https://www.seine-et-marne.gouv.fr/index.php/Publications/Enquetes-publiques/FOUJU-PROJET-CAMPUS-IA/Enquete-publique-unique)
- [MRAe opinion, 8 April 2026](https://www.seine-et-marne.gouv.fr/contenu/telechargement/71752/584548/file/2026%2004%2008%20Avis%20MRAe.pdf)
- [Official agricultural study and project maps](https://www.seine-et-marne.gouv.fr/index.php/contenu/telechargement/71711/584271/file/EPA_ARCADIS_DataCenterFunju_77_Vdef0.pdf)
- [Fouju municipal archaeological-work notice](https://www.fouju.fr/actualites)
- [RTE accelerated-connection agreement](https://www.rte-france.com/actualites/campus-ia-rte-signent-contrat-raccordement-accelere-campus-infrastructures-numeriques)
- [Campus IA project and electrical connection](https://www.concertation-campus-ia.fr/fr/comprendre-le-projet)
- [Eiffage appointment and substation scope](https://www.eiffageenergiesystemes.com/newsroom/actualites/campus-ai--eiffage-retenu-pour-les-infrastructures-communes-du-campus-de-fouju)
- [Copernicus Sentinel data license](https://cds.climate.copernicus.eu/licences/ec-sentinel)
- [Copernicus Sentinel-2 documentation](https://documentation.dataspace.copernicus.eu/Data/SentinelMissions/Sentinel2.html)
- [Microsoft Planetary Computer documentation](https://planetarycomputer.microsoft.com/docs)
