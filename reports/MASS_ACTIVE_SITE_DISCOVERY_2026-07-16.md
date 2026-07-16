# France Data Center Site Discovery — Initial Mass Sweep

**Run date:** 2026-07-16  
**Scope:** Public discovery of French data-center facilities and active-site leads  
**Canonical database impact:** None; all results remain in the discovery queue

## Outcome

The first mass sweep produced **641 source-specific candidates** and preserved **641 immutable raw
payload snapshots**:

| Source family | Candidates | Operator known | City known | Coordinates known |
|---|---:|---:|---:|---:|
| PeeringDB France facilities | 226 | 226 | 226 | 203 |
| OpenStreetMap data-center objects | 375 | 281 | 81 | 375 |
| Five priority official operator portfolios | 40 | 40 | 40 | 0 |
| **Total** | **641** | **547** | **347** | **578** |

The official-operator collector currently covers:

| Operator source | Extracted records | Interpretation |
|---|---:|---|
| Digital Realty | 18 | 13 Paris and 5 Marseille facility codes listed by the operator |
| Equinix | 11 | 10 Paris and 1 Bordeaux facility codes listed by the operator |
| Scaleway | 4 | Data-center codes with current product-availability signals |
| Telehouse | 4 | Paris Jeûneurs, TH2, TH3, and THM1 Marseille |
| DATA4 | 3 | PAR01, PAR02, and PAR03 with official addresses |

These are source records, not 641 unique or proven-active sites. OSM may map several buildings on
one campus, PeeringDB represents interconnection facilities, and an operator page may list a site
that is still under construction. The exported queue is therefore deliberately named
`Candidates`.

## Cross-source resolution

The explainable review matcher found:

- **289** cross-source pairs scoring at least 45/100;
- **38** pairs scoring at least 75/100;
- **197** distinct source records participating in at least one scored pair;
- **28** candidate-to-existing-project hints against the 68 canonical projects;
- **32 of 40** official-portfolio candidates with at least one PeeringDB or OSM counterpart;
- **19 of 40** official-portfolio candidates with counterparts in both PeeringDB and OSM.

These are review leads, not automatic merges. Facilities on the same campus can share an operator,
postal code, address, and near-identical coordinates while remaining distinct buildings. All 68
canonical projects and all 1,220 pre-existing claims were left unchanged.

## Reproducible commands

```bash
uv run fcw discover peeringdb
uv run fcw discover osm
uv run fcw discover operators

uv run fcw import-candidates data/discovery/inbox/peeringdb-TIMESTAMP.json
uv run fcw import-candidates data/discovery/inbox/openstreetmap-TIMESTAMP.json
uv run fcw import-candidates data/discovery/inbox/official-operator-portfolios-TIMESTAMP.json

uv run fcw duplicates --threshold 45
uv run fcw review-candidates --limit 100
uv run fcw export-candidates \
  --output "reports/France Data Center Site Discovery Candidates 2026-07.csv"
```

Every collection writes the complete source response under `data/discovery/raw/` before creating a
normalized inbox file. Runtime discovery artifacts and the SQLite database remain ignored by Git;
the review export is retained in `reports/` for audit.

## Source interpretation

- [PeeringDB France facility API](https://www.peeringdb.com/api/fac?country=FR&limit=1000&depth=1)
  is the broad colocation/interconnection seed. A record with API status `ok` is retained as a
  candidate, not treated as proof of current physical operation.
- [OpenStreetMap data-center tagging](https://wiki.openstreetmap.org/wiki/Tag%3Atelecom%3Ddata_center)
  supplies buildings, areas, points, coordinates, operators, and alternate names. Explicit
  lifecycle-tagged inactive objects are excluded by the collector.
- [Equinix France](https://www.equinix.com/fr/fr/data-centers/europe-colocation/france-colocation),
  [Digital Realty France](https://www.digitalrealty.com/fr/data-centers/emea),
  [DATA4 France](https://www.data4group.com/en/data-center-in-paris-france/),
  [Scaleway availability](https://www.scaleway.com/en/product-availability-by-region/), and
  [Telehouse France](https://www.telehouse.fr/connectivite-data-center-telehouse/france/) provide
  the first operator-controlled validation layer.

## Coverage gaps and next wave

The target of more than 200 sourced candidates is achieved. The stronger target of 150 unique sites
confirmed by two independent sources is **not yet demonstrated**, because pair resolution still
requires campus/building review and operational-status verification.

Next operator-specific collectors should cover Colt DCS, NTT Global Data Centers, Orange,
UltraEdge, SFR, Free Pro, Euclyde/nLighten, Thésée DataCenter, Penta Infra, Vantage, CloudHQ, and
regional operators visible in only one public inventory. Telehouse is covered in the initial
collector, but its deeper building/phase structure still needs review. Commercial directories can
be used later as low-confidence lead generators only after their licenses and automated-access
terms have been reviewed.

No API credential is required for the current PeeringDB, OSM, or five-operator workflow. API access
would become useful only for licensed commercial directories, high-volume compliant search, or a
hosted review interface; it is not a blocker for continuing the public-source sweep. OVHcloud's
current `robots.txt` explicitly blocks OpenAI agents, so its automated portfolio collector remains
disabled until an authorized API or explicit permission is available.
