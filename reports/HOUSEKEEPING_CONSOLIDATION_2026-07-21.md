# Housekeeping Consolidation — 2026-07-21

## Outcome

The four housekeeping workstreams are complete:

1. all 22 DRIEAT records labelled as project/construction priorities were reviewed;
2. all 138 records in the national gap queue were cross-deduplicated;
3. established manual and DRIEAT decisions were converted into source-backed canonical evidence
   and hash-bound candidate-review decisions;
4. the repository was formatted and passed the complete verification gate.

No project, source, claim, alias, candidate, or candidate snapshot was deleted. Discovery records
remain source-scoped and no proximity or inventory record triggered an automatic merge.

## Database change

| Entity | Before | After | Change |
| --- | ---: | ---: | ---: |
| Canonical projects | 68 | 104 | +36 |
| Source documents | 99 | 173 | +74 |
| Immutable claims | 1,220 | 1,800 | +580 |
| Project aliases | 84 | 135 | +51 |
| Discovery candidates | 1,212 | 1,212 | 0 |
| Candidate snapshots | 1,224 | 1,224 | 0 |

The 36 projects comprise 28 manual-review promotions and eight additional DRIEAT scopes. The two
evidence CSV files replay idempotently: their final strict dry-runs created zero projects, sources,
aliases, or claims and produced zero materialized-field changes.

## Candidate review state

| Review status | Final count |
| --- | ---: |
| `new` | 1,143 |
| `validated` | 36 |
| `probable_duplicate` | 18 |
| `needs_research` | 4 |
| `rejected` | 11 |

The manual 50-candidate manifest and the DRIEAT 22-candidate manifest both replay with zero
updates. Their three overlapping decisions use identical final status, target, and notes.

## Review artifacts

- `DRIEAT_PROJECT_CONSTRUCTION_REVIEW_2026-07-21.md` records the evidence and scope decision for
  each of the 22 DRIEAT priorities. Twenty-one identities are resolved; Ticolore/Tricolore
  Coupvray remains unconfirmed.
- `NATIONAL_GAP_DEDUPLICATION_REVIEW_2026-07-21.md` and
  `france_data_center_national_deduplication_review.json` cover exactly 138/138 source records in
  126 deterministic review groups: 12 multi-record groups, 45 linked singletons, and 69 distinct
  quarantine singletons. Every group retains `automatic_merge: false`.
- `MANUAL_50_CANDIDATE_PROMOTION_MANIFEST_2026-07-21.md`, the associated 66-row CSV, and its
  50-decision manifest preserve the earlier manual review as an executable, hash-bound package.
- `France DRIEAT Priority Review Promotions 2026-07.csv` contains 23 evidence rows for the eight
  new DRIEAT scopes and 15 existing targets. Its 22-decision manifest is bound to the exact DRIEAT
  review report bytes.

PAR15 is represented as a building within the separately retained Dugny Digital Hub campus.
PA12x/PA16, PA14 phases, PAR02 A/B, PAR13 scopes, and CloudHQ CDG building/campus values remain
separate to avoid scope inflation and capacity double counting.

## Safety and reproducibility changes

- Batch candidate decisions now verify the SHA-256 of their source report, resolve stable source
  and unambiguous project identities, validate the complete batch before mutation, and support
  atomic dry-run rehearsal.
- Automated candidate-match refresh processes only `new` candidates, so reviewed status, target,
  score, and notes cannot be overwritten. Interactive rejection clears any automatic target and
  score.
- CSV imports preserve every claim while deterministically refreshing materialized navigational
  fields. Exact source-scoped historical identities support idempotent replay without partial or
  cross-source merges, and every materialized change is reported as a before/after audit item.
- CSV exports use LF line endings, keeping generated reports clean under `git diff --check`.

## Verification

The final gate completed successfully:

```text
uv sync
uv run pytest                         134 passed
uv run ruff check .                   passed
uv run ruff format --check .          52 files already formatted
uv run fcw init                       passed
git diff --check                      passed
```

Additional checks validated both review-manifest decision counts, exact 138-record national-review
coverage, 126 groups, 138 group members, and the absence of any automatic-merge authorization.
