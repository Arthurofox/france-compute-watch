# Satellite Observation Method

This method adds legally reusable Earth-observation evidence without allowing imagery to silently
change a canonical project status. It is a screening and monitoring layer, not an automated
construction classifier.

## Free source stack

| Source | Cost and access | Useful resolution or role | Main limitation |
| --- | --- | --- | --- |
| Copernicus Sentinel-2 L2A | Free, full, and open data; public catalog and preview access through Microsoft Planetary Computer | 10 m true colour and analysis-ready surface reflectance; frequent optical monitoring | Individual machines, fences, and small trenches are below or near the detection limit; clouds remain a constraint |
| Copernicus Sentinel-1 GRD | Free, full, and open data | Radar observations through clouds and at night | Change interpretation requires more processing and is easier to misclassify |
| IGN current orthophotography | Public WMS viewing; record the terms attached to the exact layer used | High-resolution French aerial baseline | Not satellite data and not refreshed every few days |
| IGN Remonter le temps | Free portal; downloadable historical products have product-specific reuse terms | Long historical aerial timeline | Acquisition dates and coverage vary by location |
| IGN Cadastre and RPG | Public APIs without an API key | Parcel and agricultural context | Context layers do not establish project ownership or a legal project footprint |

The Sentinel legal notice grants free, full, and open access, including reproduction, distribution,
and adaptation. Every exported observation must still retain the mission, acquisition date, item
identifier, access platform, and license URL. Microsoft Planetary Computer is a convenient anonymous
access path and may throttle requests; the Copernicus Data Space Ecosystem is the authoritative
fallback for catalog and full-product downloads.

References:

- [Copernicus Sentinel data license](https://cds.climate.copernicus.eu/licences/ec-sentinel)
- [Copernicus Data Space STAC API](https://documentation.dataspace.copernicus.eu/APIs/STAC.html)
- [Sentinel-2 product and resolution documentation](https://documentation.dataspace.copernicus.eu/Data/SentinelMissions/Sentinel2.html)
- [Microsoft Planetary Computer anonymous access](https://planetarycomputer.microsoft.com/docs)
- [Planetary Computer Data API](https://planetarycomputer.microsoft.com/docs/quickstarts/using-the-data-api/)
- [IGN Remonter le temps terms](https://remonterletemps.ign.fr/cgu)
- [IGN API Carto cadastre documentation](https://apicarto.ign.fr/api/doc/cadastre)

## Area-of-interest requirements

An AOI is one WGS84 GeoJSON Polygon with these non-empty properties:

- `target_id` and `target_name`;
- `geometry_source_url`;
- `geometry_method`;
- `geometry_accuracy`.

A manually georeferenced official plan is acceptable for catalog queries only when its uncertainty
is explicit. It is not a certified cadastral boundary. Prefer a published parcel annex or an
authoritative digital perimeter when one becomes available; preserve the older derived AOI rather
than overwriting it.

## Collection

The collector searches the public `sentinel-2-l2a` STAC collection and can download true-colour AOI
crops without an account or API key:

```bash
uv run fcw satellite collect \
  --aoi research/satellite/fouju/aoi.geojson \
  --output-root data/satellite \
  --start 2026-04-01 \
  --end 2026-07-30 \
  --max-cloud 20 \
  --limit 20 \
  --download-previews
```

Each run creates:

- an immutable raw STAC response under `data/satellite/raw/`;
- optional immutable PNG crops with SHA-256 hashes;
- a provenance manifest under `data/satellite/inbox/`;
- an explicit `canonical_status_changed: false` marker.

Raw manifests and previews are local quarantine and are ignored by Git. Any reviewed report that
depends on them must promote a small versionable evidence packet containing the AOI hash, query,
raw STAC hash, selected item URLs, preview URLs and hashes, and interpretation limitations. The
packet does not replace the raw snapshot or image; it makes the exact review inputs reacquirable and
verifiable after the local quarantine expires.

Catalog and preview downloads accept only explicitly allowlisted HTTPS hosts, validate redirects
before following them, bound response sizes, and cap retry delays. Evidence files are created once
and never overwritten. The configured output root must be a trusted, pre-created directory that is
not writable by untrusted users: the local file checks reject symlinks and collisions, but they are
not a sandbox for a hostile shared filesystem.

The scene-level cloud percentage is only a search filter. It is not cloud cover measured over the
AOI. A reviewer must inspect local visibility.

## Comparison protocol

1. Establish a same-season baseline before the suspected activity.
2. Select locally clear observations immediately before and after each known milestone.
3. Compare field boundaries, bare ground, access tracks, staging areas, excavation patterns,
   foundations, structural frames, roofs, and electrical infrastructure separately.
4. Label observations as fact, source-backed attribution, or inference.
5. Check an independent source before changing a lifecycle status.
6. Preserve a negative result: no visible change is still an observation, not proof of inactivity.

Satellite screening may support `site_preparation` when substantial project-area disturbance is
visible and an independent source identifies archaeology, remediation, demolition, or enabling
works. It cannot on its own establish `permitted`, `under_construction`, `commissioning`, or
`operational`.

## Fouju cadence

During active archaeology or an announced works window, query every five to ten days and retain the
best locally clear observation. After activity stabilizes, use a monthly cadence plus event-driven
checks for permits, electrical works, earthworks, foundations, structures, and roofs. The first
Fouju AOI is deliberately marked `monitoring_only_not_cadastral_approximate_outline`.
