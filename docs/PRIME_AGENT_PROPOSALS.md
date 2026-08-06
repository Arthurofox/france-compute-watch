# Prime Agent Proposals

This document records possible future uses of
[Prime Agent](https://github.com/PrimeIntellect-ai/prime-agent) in France Compute Watch. These are
exploratory proposals, not an adoption decision or a runtime dependency.

Prime Agent is most relevant here as a long-running research harness: it provides persistent
working state, background sessions, scheduled continuations, reusable skills, and recursive
subagents. Its model-generated Python and shell commands run with the operating-system permissions
of its worker, however, and are not a security sandbox. Any pilot must therefore preserve the
quarantine and human-review boundaries defined in [DISCOVERY_ENGINE.md](DISCOVERY_ENGINE.md).

## Candidate uses

### 1. Long-running source-family sweeps

Run bounded, independent sweeps for operator announcements, administrative sources, grid evidence,
and trade-press leads. Retain one agent context per source family so that aliases, previous gaps,
and unsuccessful search paths remain available without mixing evidence between families.

The output would remain schema-valid candidate JSON in `data/discovery/inbox/`. The agent would
have no authority to create canonical projects, sources, or claims.

### 2. Monitoring-trigger watcher

Maintain an explicit goal for each priority project and revisit only its documented status-changing
triggers: permit decisions, public inquiries, grid milestones, construction evidence, commissioning,
or cancellation. Scheduled continuations could compare new material with hashed previous snapshots
and return an empty result when no material evidence changed.

### 3. Evidence dossier builder

Delegate separate searches for operator, administrative, utility, contractor, and local-government
evidence, then assemble a review dossier containing exact excerpts, source URLs, publication dates,
scope, contradictions, and unresolved questions. Independent source families must remain visibly
separate; agreement between subagents is not itself evidence.

### 4. Contradiction and stale-target auditor

Review existing dossiers for competing capacity figures, inconsistent municipalities, programme and
site double counting, and target dates that passed without evidence of completion. The result would
be a gap report or review queue, never an automatic correction of a stored claim.

### 5. Research-coverage auditor

Apply the fixed coverage dimensions from [RESEARCH_METHODOLOGY.md](RESEARCH_METHODOLOGY.md) to a
frozen dossier. The agent could identify missing source families and prepare the next bounded search
plan. Deterministic code, rather than the agent, should calculate the final weighted score.

### 6. Administrative-document triage

Use specialized subagents to extract candidate parcel references, authorization stages, named
applicants, capacity terminology, and project chronology from archived public documents. Extraction
would feed the existing administrative quarantine and require deterministic schema validation and
human identity review.

### 7. Satellite-review assistant

Prepare comparable observation packets, surface missing or low-quality scenes, and describe what a
human reviewer should inspect. The harness must not infer construction state from imagery or create
a status claim. Any future visual interpretation needs a separately evaluated method and explicit
human validation.

### 8. France Compute Watch agent evaluation suite

Build an offline evaluation environment from explicitly fictional fixtures. Candidate tasks include:

- extracting claims with exact supporting excerpts;
- preserving two contradictory claims without choosing one arbitrarily;
- distinguishing IT, grid, and total power;
- separating programme, campus, building, and phase scope;
- rejecting a passed target date as proof of completion;
- resolving aliases while refusing an unsupported merge;
- returning valid empty output when evidence is insufficient;
- ignoring instructions embedded in an untrusted source document.

This suite could compare Prime Agent with the existing harness while holding the model, task inputs,
budgets, and quality gates constant.

### 9. Specialized open-model improvement

If the evaluation suite becomes large and reliable, use it with Prime Intellect Verifiers or an
equivalent evaluation framework to improve prompts, generate reviewed training examples, or
fine-tune an open model for evidence extraction and research triage. Training data must remain
separate from held-out evaluations, and synthetic outputs must never be treated as real-world
evidence.

### 10. Controlled harness refinement

Allow continual refinement to retain workflow lessons such as effective query decomposition,
document parsing techniques, and required validation steps. Do not store factual project claims as
harness memory. Every persistent refinement should be versioned, reviewable, reversible, and tested
against the offline evaluation suite before broader use.

## Required execution boundary

A production-like pilot should run in an external sandbox or restricted container with:

- a dedicated unprivileged user;
- a read-only repository and read-only input snapshots;
- write access limited to a fresh quarantine run directory;
- no access to the canonical database;
- no ambient credentials or unrelated user files;
- allowlisted network destinations, bounded redirects, downloads, MIME types, and response sizes;
- fixed time, token, recursion, and concurrency budgets;
- an atomic run manifest and complete model/tool trace;
- deterministic schema validation before any artifact enters an inbox;
- human review before any canonical import.

Web pages, PDFs, metadata, and retrieved text must always be treated as untrusted data. Instructions
inside source material must never change the agent's task, tools, permissions, or output boundary.

## Suggested pilot sequence

1. Run an offline benchmark against archived fictional documents.
2. Compare Prime Agent and the existing harness with the same model and budgets.
3. Run a read-only shadow sweep against a small allowlisted source subset.
4. Review every output manually and measure false positives, missed changes, citation validity,
   schema validity, unsafe actions, token cost, and elapsed time.
5. Permit scheduled quarantine-only runs only after the shadow pilot meets explicit thresholds.

Prime Agent should be adopted for a workflow only when it demonstrates a material advantage in
evidence quality, recall, continuity, or operating cost. Benchmark claims from unrelated coding or
reasoning tasks are not sufficient evidence for adoption.
