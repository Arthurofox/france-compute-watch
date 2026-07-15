# Data Model

## Relationships

```mermaid
erDiagram
    PROJECT ||--o{ PROJECT_ALIAS : has
    PROJECT ||--o{ CLAIM : receives
    SOURCE_DOCUMENT ||--o{ CLAIM : supports
    PROJECT ||--o{ OBSERVATION : receives
    SOURCE_DOCUMENT o|--o{ OBSERVATION : supports
    CLAIM o|--o{ CLAIM : supersedes
```

`Project` stores the current navigational summary of a campus, building, expansion, retrofit, or
phase. `ProjectAlias` stores alternate names and may link to the source document that used the
alias. `SourceDocument` stores provenance, source class,
publication and retrieval dates, primacy, authority, a normalized URL, and a stable identity hash.
URLs and hashes are unique when represented in the database.

`Claim` is the central immutable assertion. It belongs to one project and one source, identifies a
field, and stores a text, number, or date value. Confidence is constrained to 0 through 1. A new
claim may point to a superseded claim, but supersession does not delete history. Exact duplicate
claims are ignored by the importer; contradictory claims are retained.

`Observation` prepares the database for manual, official, photographic, planning, grid, or future
satellite updates. Progress is optional and constrained to 0 through 100. Confidence is constrained
to 0 through 1.

SQLite stores UUIDs as 36-character strings. Enumerations are validated string columns. Foreign
keys are enabled for every application connection.

## Deterministic resolution

Resolution is read-only and runs independently for each field. The exact score is:

```text
score = source_type_component
      + authority_score
      + primary_source_bonus
      + claim_confidence_component
      + recency_component
      + precision_component
```

- `source_type_component`: planning document 30; regulator or grid 28; government open data 26;
  operator press release 22; company document 20; trade press 14; local press 10; general press 6;
  satellite observation 5; social media 1; other 0.
- `authority_score`: the source's validated 0–100 score.
- `primary_source_bonus`: 15 when the source is primary, otherwise 0.
- `claim_confidence_component`: claim confidence multiplied by 20.
- `recency_component`: 10 for a current source, decreasing linearly to 0 after 1,826 days. The
  publication date is used first, then retrieval date, then claim creation date.
- `precision_component`: 5 for a structured numeric or date value, otherwise 0.

Status claims receive an additional temporal component because they describe project evolution:
0.05 points per day after the earliest competing status claim, capped at 50 points. `valid_from`
is used first, then source publication date, retrieval date, and claim creation date. This lets a
credible later cancellation or construction update supersede an earlier planning state without
deleting either claim. The import summary logs every change to the materialized `current_status`.

This ordering makes precise administrative and regulatory sources strongest by default while
still allowing source-specific authority, primacy, confidence, and date to affect the result.
Source type alone never determines the winner.

Competing distinct values are returned with the selected candidate. Numeric differences of at
least 5 percent are marked as material conflicts; any different text or date is a material
conflict. Smaller numeric differences remain visible as competitors without a conflict flag.
Resolution never modifies claims and never describes the selected value as certain.

The current schema does not attach an explicit campus-versus-phase dimension to each claim. Editors
must use separate project scopes and evidence notes. Parent-child project relationships and
scope-aware aggregation are planned schema additions; until then, reports count one selected value
per project and must be reviewed before publication.

## Deduplication

An exact candidate key combines normalized operator, municipality, and project name. Accents,
punctuation, whitespace, case, and common company suffixes are normalized. Approximate review
candidates use 55% name similarity, 25% operator similarity, and 20% municipality equality. A score
of 0.78 or above is reported. No approximate match causes an automatic merge.

CSV rows may use `claimed_municipality` when the source's location wording differs from the
canonical project municipality. Semicolon-separated `project_aliases` are stored independently and
linked to that row's source document.

Schema or scoring changes must be documented here and accompanied by offline tests.
