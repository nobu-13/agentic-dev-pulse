# WP8 Rollback Plan

Status: DRAFT. NOT APPROVED. NOT EXECUTED. H-1 UNAPPROVED.

WP8 execution and approval are not granted. This is a preparation document only. It is a design document, not evidence, and it is not registered in the ledger. Nothing here enables a source, registers a Scheduled Task, sends a request, or changes a repository setting. Nothing is approved by writing it down, and a human must record any approval elsewhere, outside this document.

Grounding: `docs/ops/kiro-operations-runbook.md`, `src/adp/kiro_backfill.py`, `docs/ops/publication-runbook.md`. Rollback rules never delete evidence or rewrite history.

## 1. Triggers

Any of: HTTP 403 or 429; a rights holder objection or a terms change; a gate result other than `PERMITTED` for a stage in use; `STATE_CORRUPT`; a published record found to exceed the granted scope; a human decision to stop.

## 2. Steps by stage

| Stage reached | Rollback |
|---|---|
| Fetch only | Stop sessions. Leave the `kiro-` state root unchanged for review. Do not call `acknowledge_block`. Set the source back to `UNCONFIRMED` and `enabled: false` through a reviewed edit |
| Fetched data held | Keep it out of `data/`. Human decides on deletion of fetched content if the rights holder asks. State and hashes stay as a record |
| Scope declared | Withdraw the declaration. The view then refuses items (`ITEMS_WITHOUT_VALID_DECLARED_SCOPE`) |
| Published | A human reverts the publishing commit with a new revert commit (no force push, `main` is protected from it) and redeploys. Correction channel: the correction request issue template |
| Scheduled Task registered | A human disables or deletes it. `kiro.json` returns to `NOT_REGISTERED`, `enabled: false` |

## 3. Locks and state

Do not delete `kiro-run.lock` while a run may be active. A lock older than 6 hours is removed only by a human after checking no run is active. A corrupt state is restored from a reviewed copy or replaced by a new state root with a human decision.

## 4. Evidence

Phase 0 and Phase 1 evidence is frozen and never edited. Phase 2 evidence is append only: add a new entry that records the rollback, do not modify an existing ledger entry.

## 5. After rollback

Record cause, time, who decided, and what data remains. Re-approval needs the full Human Approval Checklist again.

## 6. Not decided

Whether fetched content must be deleted on request, and notification duties to the rights holder, are UNKNOWN.
