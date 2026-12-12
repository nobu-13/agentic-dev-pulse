# Requirements: Phase 1 MVP (Agentic Dev Pulse)

Status: `IMPLEMENTED_PENDING_HUMAN_REVIEW` (M1). Not human-approved.

Source of truth for full text: `docs/design/phase-1/m1/requirements.md` (Japanese). This file lists the requirement IDs in EARS-style form so that `design.md` and `tasks.md` can reference them. Metrics are defined in `docs/design/phase-1/m1/quality-metrics.md`.

## Scope

Two packages (`kiro`, `aidlc`). One update, one run, one PR. A human merges. Static bilingual site (Astro and TypeScript) on GitHub Pages.

## Requirements

### Collection and planning

- PR-01: The system SHALL manage sources in `sources.json`, each source belonging to exactly one package.
- PR-02: WHEN a source is not `enabled`, not ELIGIBLE, lacks `automation_permission` GRANTED, is past `reeval_due`, or the URL is outside `endpoints`, the system SHALL NOT fetch it and SHALL record it as disabled, not failed.
- PR-03: The system SHALL fetch through per-source Adapters that return a common candidate-update shape.
- PR-04: The system SHALL build a Source Inventory and pass a Source Completeness Gate before planning.
- PR-05: The system SHALL record package state as `COMPLETE`, `COLLECTION_PARTIAL` or `COLLECTION_FAILED`, separate from per-update publishability.
- PR-06: The system SHALL write `plan.json` and SHALL decide `NO_UPDATES` only when all required sources are healthy, the Completeness Gate passed and new plus changed updates equal zero.
- PR-07: The Quality Gate SHALL fail IF candidate count, `plan.json`, Evidence `sources` and run artifacts disagree.
- PR-08 to PR-12: Duplicate prevention, `supersedes`, `supersedes_content_sha256`, `canonical_key`, `also_relevant_to`, `relations` as in the design document.
- PR-13: The system SHALL accept manual registration as an input path and label it distinctly.

### Analysis and quality

- PR-20: Each update SHALL carry Japanese and English titles and summaries and technical analysis, with fact, AI summary and AI inference distinguished.
- PR-21: Each update SHOULD carry `usage_guidance` as AI inference with evidence references.
- PR-22: Unsupported or contradicted claims SHALL go to `flagged_claims` and SHALL NOT be published.
- PR-23: Severity (BLOCK, REVIEW, INFO) SHALL be read from configuration.
- PR-24: The Quality Gate SHALL extend C-5 as listed in the design document.
- PR-25: Each stage (collect, analyze, publish) SHALL check its own permission per `source_id`.
- PR-26: A copied-expression check is P1.

### Delivery and operations

- OP-01: Delivery SHALL use the GitHub REST API: branch, write, read-back, labelled PR. It SHALL NOT write to `main` or force-update.
- OP-02: State SHALL live in GitHub, not in local files.
- OP-03: WHEN the Quality Gate fails, the system SHALL NOT create a PR and SHALL record an Issue.
- OP-04: The system SHALL post an operational log without source text, secrets or personal data.
- OP-05 to OP-08: Failure issues, scheduled bootstrap (M6 only), orphan branch report, expiry notice.

### Copyright and transparency

- CP-01: The system SHALL NOT store raw source text or HTML in the repository.
- CP-02: Quotes SHALL be at most 200 characters with a source URL.
- CP-03 to CP-07: Source and AI labels, unofficial notice, correction and removal channel, privacy notice, re-evaluation cycle.

### UI

- UI-01 to UI-13: As in `docs/design/phase-1/m1/requirements.md` section 4.

## Acceptance separation

MVP development complete (M1 to M6), Public Beta start (start of M7) and 14-day operational stability (end of M7) are separate. See section 5 of the Japanese requirements. Meeting one never implies another.

## Prohibitions in this phase

No push by agents to `main`, no edits to `docs/evidence/phase-0/**`, no enabling Pages, Discussions, giscus or Scheduled Tasks, no collection from sources without confirmed permission, no raw source storage, no secrets in commits.
