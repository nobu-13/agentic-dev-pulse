# Kiro operations runbook

Status: Phase 2 WP6. Covers the Kiro Backfill machinery and Kiro run state. Nothing described here has been run against a real source. The Kiro Scheduled Task definition (`docs/ops/scheduled-tasks/kiro.json`) is `NOT_REGISTERED` and `enabled: false`. Registering it is a human action after WP8. This runbook does not replace the AI-DLC runbooks and does not change them.

## 1. Rules that never change

- Every request passes the ACQUIRE gate (`src/adp/permission_gate.py`) first. The real Kiro sources in `sources.json` are `UNCONFIRMED`, so the gate refuses them.
- The Backfill code accepts only an injected transport marked `simulated = True`. A real transport needs a new reviewed change in WP8.
- Kiro state lives in its own root (name starts with `kiro-`), never in `data/`, never in `docs/evidence/phase-0/` or `docs/evidence/phase-1/`, and never in the AI-DLC state tree.
- Nothing is written to Phase 0 or Phase 1 evidence. New evidence goes to `docs/evidence/phase-2/<wpid>/` and is added to `ledger.json`.
- The Kiro run never runs `python3 -m adp.cli run` and never touches the AI-DLC Scheduled Task.

## 2. Before a session (human)

1. Approved fetch budget exists: budget id, source id, exact page URLs, `max_requests_total`, `max_requests_per_session`, `max_pages`, `batch_size`, `max_sessions`, `min_delay_seconds`, `max_retries`, `max_analysis_per_session`, approver, approval date, expiry, terms reference. A missing or unknown field refuses the run.
2. The source is `GRANTED` for ACQUIRE with evidence that has not expired, and the page URLs are in the registry endpoints.
3. No other run holds `kiro-run.lock` in the state root.

## 3. Run a session

One call of `kiro_backfill.run_backfill` is one session. It handles at most `batch_size` pages and then returns `BATCH_DONE`, or `COMPLETE` when all pages are done. Re-running a `COMPLETE` backfill makes no request.

## 4. Stop codes and what to do

| Status and code | Meaning | Action |
|---|---|---|
| `BLOCKED_ACCESS` `HTTP_403` or `HTTP_429` | The source refused. No retry, later pages untouched. `Retry-After` is in the state block | Stop. A human reviews the terms and the rate, then calls `acknowledge_block` with an approver name. The call is refused (`ACK_TOO_EARLY`) on the day of the block and before a parsable `Retry-After` has passed |
| `BLOCKED_GATE` `GATE_*` | The permission gate refused before a request | Fix the registry evidence or stop. The next session re-checks the gate |
| `BUDGET_EXHAUSTED` `REQUEST_LIMIT_TOTAL`, `REQUEST_LIMIT_SESSION`, `BUDGET_EXPIRED`, `MAX_SESSIONS` | A budget limit would be exceeded. The request was not sent | Approve a new budget (new budget id and a new state root) or stop |
| `FAILED` `TIMEOUT`, `HTTP_5xx` after retries, `HTTP_<other>`, `TRANSPORT_ERROR`, `PARSE_ERROR`, `HASH_MISMATCH`, `URL_NOT_IN_REGISTRY` | A page could not be taken | Read the block record, fix the cause, then `acknowledge_block` |
| `INTERRUPTED` | The session stopped (Ctrl-C, which also raises `KeyboardInterrupt` to the caller, or a crash). `in_flight` names the page | Start a new session. The page in flight is requested again and counted again |
| `DUPLICATE_RUN` | Another run holds the lock | Wait. Do not delete the lock while a run may be active |
| `STALE_LOCK` | The lock is older than 6 hours | A human checks that no run is active, then removes `kiro-run.lock` |
| `STATE_CORRUPT` | The state file is unreadable or its digest does not match | Do not delete it blindly. Restore from the last reviewed copy or start a new state root with a human decision |
| `HUMAN_DECISION_REQUIRED` | The state is `BLOCKED_ACCESS` or `FAILED` | See `acknowledge_block` above |

Entry keys found by a session that stopped, was interrupted or could not be analyzed stay in `pending_analysis` in the state and are offered to `analyze` in the next session that finishes a batch; a stop does not lose them.

Timeouts and 5xx are retried up to `max_retries`. Every attempt counts as a request against the budget and passes the gate again. 403 and 429 are never retried.

## 5. Resume and idempotency

The checkpoint is saved after each page and before the next request, with an atomic replace. A page that is `DONE` is never requested again. The page key is a hash of source id, URL and budget id. An entry that moves to another page is matched by entry key; a known entry with changed content stops the run with `HASH_MISMATCH`.

## 6. After a session

- `NO_UPDATES`: no new entry key. AI analysis is skipped and the injected `analyze` callable is not called.
- `UPDATES_FOUND`: at most `max_analysis_per_session` keys go to analysis, the rest stay pending. The existing analysis cap and review rules apply.
- `completeness` is always `NOT_ASSERTED`. Reaching the last page is evidence for the scope, not proof for the product.

## 7. What is not done here

- No real request, no registration of the Scheduled Task, no change to `kiro.json` or `aidlc.json`.
- The `run_state` block of `kiro.json` still points at `docs/ops/scheduled-run-state.md` (AI-DLC). Update it in WP8 when the definition is reviewed.
- Old runbooks and Phase 1 scripts that write to frozen evidence are listed in `docs/design/phase-2/wp6/script-audit.md`. Changes are deferred because of the possible Phase 1.1 conflict. `ruleset-recheck.md` tells the operator to write into `docs/evidence/phase-1/`; do not follow that line, use `docs/evidence/phase-2/<wpid>/`.
