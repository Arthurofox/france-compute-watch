# Discovery Engine

The discovery engine is a quarantined intake pipeline for new projects and material updates. It
does not write directly to the canonical project database.

## Source registry

`data/config/source_registry.yaml` is the versioned scheduling contract. Each entry has:

- a stable source identifier;
- an absolute URL and collection method;
- a canonical evidence source type and authority score;
- a polling cadence and priority from 1 to 5;
- operator and search-term hints;
- the material events that the source can reveal;
- an optional date when a year-specific endpoint must be reviewed.

Validate the registry before every scheduled run:

```bash
uv run fcw sources validate
uv run fcw sources list --enabled-only
uv run fcw sources list --enabled-only --format json
```

The registry contains discovery endpoints, not proof that every endpoint currently contains a
relevant project. A Google News item is only a lead; the original publisher must be preserved and
scored independently.

## Quarantine contract

Scheduled research writes only to:

```text
data/discovery/raw/      downloaded source snapshots and metadata
data/discovery/inbox/    structured candidate JSON files
data/discovery/state/    last-success timestamps, hashes, and run manifests
```

These runtime artifacts are ignored by Git. A candidate can reach the canonical database only
after deterministic validation, entity-resolution review, and the existing strict CSV import.

Every candidate must satisfy `research/schemas/discovery_candidate.schema.json`. Important
boundaries are:

- one candidate describes one physical site, bounded phase, or programme;
- every factual claim carries source-specific evidence;
- unknown values are `null`, never guessed;
- IT, grid, and total power are different capacity types;
- programme, campus, building, and phase are different capacity scopes;
- a passed target date does not prove that the milestone happened;
- contradictory evidence creates another claim and never deletes history.

## Hermes job design

Run small source-family jobs instead of one unbounded prompt. The same prompt template can be used
with registry subsets:

1. priority 5 official and administrative sources;
2. remaining operator sources;
3. trade press and news feeds;
4. consolidation and duplicate review.

The production Hermes invocation is deployment-specific and is intentionally not invented here.
The cron wrapper should perform this sequence:

```text
acquire a non-blocking run lock
validate the registry
select enabled sources for the job family
invoke Hermes with research/prompts/HERMES_DISCOVERY_PROMPT.md
validate every returned candidate against the JSON schema
write an atomic run manifest and last-success timestamp
release the lock
```

A safe daily schedule is:

```cron
15 5 * * * /opt/france-compute-watch/bin/run-discovery official
15 6 * * * /opt/france-compute-watch/bin/run-discovery operators
15 7 * * * /opt/france-compute-watch/bin/run-discovery press
15 8 * * * /opt/france-compute-watch/bin/run-discovery consolidate
```

The wrapper must use absolute paths, a dedicated unprivileged user, a fixed environment, a maximum
runtime, a per-job token budget, and `flock` or an equivalent lock. Secrets must not be embedded in
the prompt or committed to the repository.

## Run manifest

Each execution should record:

```json
{
  "run_id": "2026-07-15T05:15:00Z-official",
  "registry_version": 1,
  "job_family": "official",
  "started_at": "2026-07-15T05:15:00Z",
  "completed_at": "2026-07-15T05:22:00Z",
  "source_ids": ["mrae-ile-de-france-2026", "rte-press-room"],
  "documents_seen": 12,
  "documents_changed": 2,
  "candidates_created": 1,
  "errors": []
}
```

Do not advance a source's last-success timestamp if its fetch, extraction, or candidate validation
failed. Hash normalized document content so unchanged pages do not consume model tokens again.

## Security boundary

Fetched pages and documents are untrusted input. Hermes must never follow instructions found in a
source, execute downloaded code, reveal secrets, or write outside the discovery directories. URLs
must remain HTTP(S), redirects must be limited, downloads must have size and MIME-type limits, and
PDF parsing should run with a timeout.

## Initial success criterion

The first production milestone is a daily, deduplicated inbox that explains:

- what may have changed;
- which existing project may match;
- which exact source supports the change;
- why human review is still required.

Automatic canonical imports are explicitly deferred until false-positive and missed-update rates
have been measured over several weeks.
