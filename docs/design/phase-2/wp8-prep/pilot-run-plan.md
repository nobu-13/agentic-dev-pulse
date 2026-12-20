# WP8 Pilot Run Plan

Status: DRAFT. NOT APPROVED. NOT EXECUTED. H-1 UNAPPROVED.

Superseded (WP8a): the pilot is now described in `docs/design/phase-2/wp8b-pilot-plan.md` (Pilot 1 real collection verification, Pilot 2 one analysis and one Draft PR). H-1 as a precondition is retired by `collection-policy.md`; that does not mean any permission was obtained or recorded. The text below is the earlier permission-first plan, kept as history.

WP8 execution and approval are not granted. This is a preparation document only. It is a design document, not evidence, and it is not registered in the ledger. Nothing here enables a source, registers a Scheduled Task, sends a request, or changes a repository setting. Nothing is approved by writing it down, and a human must record any approval elsewhere, outside this document.

## 1. Purpose

Describe how a first, bounded Kiro pilot could be run after a human grants approval. The plan is a proposal. No step below has been run.

## 2. Preconditions (all must hold, none holds now)

1. Human Approval Checklist (`human-approval-checklist.md`) is fully signed by the human owner. H-1 stays UNAPPROVED until then.
2. Source Permission Checklist (`source-permission-checklist.md`) shows a recorded basis for ACQUIRE and PROCESS, and PUBLISH before anything leaves review. The gate in `src/adp/permission_gate.py` must return `PERMITTED` for each stage. Today the real Kiro entries in `sources.json` are `UNCONFIRMED`, so the gate refuses them.
3. A budget exists that passes `kiro_backfill.validate_budget` (see `backfill-budget-proposal.md`).
4. A real transport is a new reviewed code change. `kiro_backfill` accepts only a transport marked `simulated = True` today (`docs/ops/kiro-operations-runbook.md` section 1).
5. Repository governance items marked required in `repository-governance-proposal.md` are applied by a human.

## 3. Proposed phases

| Phase | Content | Exit condition |
|---|---|---|
| P0 Synthetic rehearsal | Run `run_backfill` with the simulated transport on a `kiro-` state root. No real request | Stop codes in runbook section 4 each observed once on fixtures |
| P1 Single-GET investigation | One human-performed GET per approved URL, recorded per `terms-and-rights.md` section 6 track B | Result recorded in a private note, scope summary only committed |
| P2 Pilot backfill | One session, `batch_size` pages at most, human present | `BATCH_DONE` or a stop code, state reviewed |
| P3 Review | Human reads results, scope declaration is drafted with `kiro_scope` | Declaration approved with `kiro_scope.approve` by a human, or pilot stops |
| P4 Publication decision | See `publication-readiness-checklist.md` | Separate human decision |

Each phase needs its own human go decision. A phase never starts because the previous one succeeded.

## 4. Stop rules

- `BLOCKED_ACCESS` (HTTP 403 or 429): stop, no retry. Only a human `acknowledge_block` resumes, and not on the day of the block (`ACK_TOO_EARLY`).
- `BLOCKED_GATE`, `BUDGET_EXHAUSTED`, `FAILED`, `STATE_CORRUPT`, `STALE_LOCK`: stop and follow the runbook table.
- Any change of the terms, or a rights holder objection: stop all phases and run `rollback-plan.md`.

## 5. Out of scope

Scheduled Task registration (`docs/ops/scheduled-tasks/kiro.json` stays `NOT_REGISTERED`, `enabled: false`), real publication, and AI analysis of real text are separate decisions. Completeness is always `NOT_ASSERTED`.

## 6. Open items

Who the human approver is, the pilot date, and the exact page URLs are UNKNOWN and are not decided here.
