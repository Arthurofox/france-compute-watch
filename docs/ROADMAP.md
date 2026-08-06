# Roadmap

Status reviewed: 2026-08-06. Phase labels describe repository capability, not completeness of the
French market dataset.

## Phase 0 — Local foundation

**Operational.** Maintain local persistence, provenance and claims, CSV import, deterministic
resolution, source-backed scope relationships, scope-aware aggregation, inspection, exports,
reports, and offline tests.

## Phase 1 — Initial French corpus

**Baseline complete; editorial maintenance continues.** The local snapshot now exceeds the original
20-to-50-project target. Continue taxonomy review, operator and municipality verification, source
preservation, and contradiction handling as new evidence arrives.

## Phase 2 — Automated discovery

- **Foundation operational.** Public inventories, operator sources, and research outputs feed a
  persistent human-validation queue without automatic canonical import.
- Continue monitoring RSS and announcements and detecting changed pages.
- Make scheduled-run health and freshness visible from repository artifacts.
- Evaluate the quarantine-only Prime Agent experiments described in
  [PRIME_AGENT_PROPOSALS.md](PRIME_AGENT_PROPOSALS.md).

## Phase 3 — French public data

**Administrative evidence pipeline operational.** API Carto, RNB/cadastre, Géorisques ICPE, and
SITADEL produce hash-bound quarantine artifacts and unified casefiles.

- Define an explicit human-reviewed casefile-to-claim promotion workflow.
- Expand public-inquiry and local-government document coverage.
- Track grid connections and electrical infrastructure without converting grid power to IT power.
- Maintain cautious cadastral and geocoding enrichment.

## Phase 4 — Temporal tracking

**Partial.** Strategic timelines exist as an interim JSON artifact, but the canonical database has
no event table.

- Design and document events, status changes, delays, and delivery dates in the data model.
- Collect regular, comparable observations and preserve negative-search dates.

## Phase 5 — Satellite

**Pilot implemented.** A free Sentinel-2 STAC and AOI-preview collector exists for Fouju and keeps
all outputs in evidence quarantine.

- Define a repeatable human-review packet and comparison workflow.
- Evaluate legally available imagery with better revisit or resolution where justified.
- Require explicit human validation and corroborating sources for every progress assessment.
- Keep automated visual status interpretation out of scope until separately evaluated.

## Phase 6 — Product

**Future.** Expand reviewed relationship coverage and stabilize editorial freshness before
exposing a public product surface.

- Add an API, map, project pages, dashboard, reports, and alerts.
- Expand to additional European countries after French editorial quality is established.
