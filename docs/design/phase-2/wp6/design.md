# WP6 design: Kiro run state and Backfill execution mechanism

Status: implemented on synthetic data only. Nothing was run against a real source. The mechanism follows `../wp1-1/backfill-design.md` (sections 2 to 7) and `../wp1/operational-design.md`.

## Separation from AI-DLC

The AI-DLC run state (`src/adp/run_state.py`, `backfill.py`, `scheduled.py`) is not imported, called or edited. The Kiro modules write only below a caller supplied state root, in the files `kiro-run-state.json`, `kiro-run.lock` and nothing else. The AI-DLC file names (`state.json`, `backfill-state.json`) are never produced. A Kiro state root is refused when it is inside `data/`, inside `docs/evidence/phase-0/` or `docs/evidence/phase-1/`, or when its last path component is not prefixed `kiro-`. The Kiro modules therefore cannot write the AI-DLC state tree by construction, and a test proves it by diffing the tree.

## State (`kiro_run_state.py`)

`adp-kiro-run-state/v1`: package `kiro`, budget id, source id, status, session counter, requests used (total and in this session), per-page records (index, url, status, body sha256, entry keys), `in_flight` page index, seen entry map (key to content sha256), block record. A `state_sha256` over the canonical content detects corruption; a corrupt, foreign-schema or wrong-package file stops the run (`STATE_CORRUPT`). `pending_analysis` (list of entry keys) is absent in states written before review round 1 and then loads as empty. A root that already holds a `state.json` or `backfill-state.json` (an AI-DLC state tree) is refused (`STATE_ROOT_FOREIGN`). Writes are atomic (temp file in the same directory, then `os.replace`).

Statuses: `PENDING`, `IN_PROGRESS`, `BATCH_DONE`, `COMPLETE`, `INTERRUPTED`, `BLOCKED_ACCESS`, `BLOCKED_GATE`, `BUDGET_EXHAUSTED`, `FAILED`.

Duplicate run prevention: `acquire_lock` creates `kiro-run.lock` with `O_EXCL`. A second run gets `DUPLICATE_RUN`. A lock older than its TTL is reported as `STALE_LOCK` and also refuses; only a human removal clears it (fail closed). The lock is released in a `finally`.

Idempotency: a page that is `DONE` in the state is never requested again; the key is `sha256(source_id, endpoint url, budget id)`. Re-running a complete backfill makes zero requests.

## Backfill engine (`kiro_backfill.py`)

Budget (human approved record, validated, unknown or malformed fields refuse): budget id, source id, exact page URLs in order (newest first), `max_requests_total`, `max_requests_per_session`, `max_pages`, `batch_size` (pages per session), `max_sessions`, `min_delay_seconds`, `max_retries`, `max_analysis_per_session`, approver, approval date, expiry, terms reference.

Per session, once: expiry, then the maximum session count. Per request, in this order: total and per session request limits, the ACQUIRE gate (`permission_gate.acquire_allowed`, called for every request, never cached), the URL being in the registry endpoints, the minimum delay (injected clock and sleep), then the state is saved with `in_flight`, then the transport is called. (Review round 1 corrected this paragraph to match the code; the order was not changed.) A refusal before the transport call never touches the transport.

Transport: injected callable `transport(url) -> Response(status, body, headers)` that must carry `simulated = True`. A transport without the marker is refused (`TRANSPORT_NOT_SIMULATED`). There is no default transport and the module imports no network library.

Outcomes of a response: 200 parse and checkpoint; 403 and 429 stop the whole backfill at once, no retry, status `BLOCKED_ACCESS`, `Retry-After` recorded; timeout and 5xx retry up to `max_retries`, each attempt counted as a request against the budget; any other status is `FAILED` for that page and stops; a changed content hash for an already seen entry key stops (`HASH_MISMATCH`). A restart after `BLOCKED_ACCESS` needs `acknowledge_block` with an approver (a human decision). `acknowledge_block` is refused (`ACK_TOO_EARLY`) for a 403 or 429 on the same UTC day as the block and before a parsable `Retry-After` (seconds or HTTP date) has passed; an unparsable value is ignored and the same-day rule still applies.

Interrupt and resume: the checkpoint is saved after each page and before the next request. The simulated `Interrupted` saves status `INTERRUPTED`, keeps `in_flight`, releases the lock and returns. A real `KeyboardInterrupt` does the same and then propagates, so a calling loop stops. Resume starts at the first page that is not `DONE`; the interrupted page is requested again and counts again.

Batch control: one call is one session and processes at most `batch_size` pages; session count is bounded by `max_sessions`.

No update, no AI: after a session the new entry keys are computed. With none, the result is `NO_UPDATES` and the injected `analyze` callable is not called. With some, at most `max_analysis_per_session` keys are passed. New keys are also written to `pending_analysis` in the state and leave that list only after `analyze` returned for them, so keys over the cap, keys of a stopped or interrupted session and keys whose `analyze` call raised (result `ai_analysis` `FAILED`, `analyze_error` set) are offered again in the next session, also in a session that requests nothing. `seen` is still written when a page is accepted; it decides what is new, `pending_analysis` decides what is still owed to analysis. No model call exists in this module.

## Scheduled Task definition

`docs/ops/scheduled-tasks/kiro.json` stays `NOT_REGISTERED`, `enabled: false`. A test pins this. Its `run_state` block still points at the AI-DLC document; that is recorded as a WP8 item in the runbook and not edited here.

## Script and runbook migration

See `script-audit.md` and, for the corrected classification, `script-audit-r2.md`. No script is changed.
