# Kiro operations runbook

Status: Phase 2 WP6, hardened in WP7.1-D. Covers the Kiro Backfill machinery, the backfill approval record and the Kiro run state. Nothing described here has been run against a real source. The Kiro Scheduled Task definition (`docs/ops/scheduled-tasks/kiro.json`) is `NOT_REGISTERED` and `enabled: false`. Registering it is a human action after WP8. This runbook contains no registration step, does not replace the AI-DLC runbooks and does not change them.

Update 2026-12-19: the repository owner enabled `kiro-crew-git-tags` and `kiro-crew-git-files` in `sources.json` (approval comment [PR 18 issuecomment-7860922052](https://github.com/nobu-13/agentic-dev-pulse/pull/18#issuecomment-7860922052)) and approved the Crew-only `packages/kiro/scope-policy.json` and `packages/kiro/scope-declaration.json`. `kiro-crew-release-meta` and the other Kiro sources stay disabled. This is an owner decision on the source-use policy, not a formal permission from GitHub or the source owner, and it does not override applicable restrictions. Nothing has been run against a real source. `scripts/wp8b_pilot1.py` refuses with `PRODUCTION_KIRO_ENABLED` from now on (expected). To undo the enablement, set `enabled` back to `false` and clear the enablement record of the two sources in `sources.json`.

## 1. Rules that never change

- Every request passes the ACQUIRE gate (`src/adp/permission_gate.py`) first. The real Kiro sources in `sources.json` are `UNCONFIRMED`, so the gate refuses them.
- The Backfill code accepts only an injected transport marked `simulated = True`. A real transport needs a new reviewed change in WP8.
- No session starts without a verified approval record (section 2). A budget that only names its own approver is not enough.
- Kiro state lives in its own root (name starts with `kiro-`), never in `data/`, never in `docs/evidence/phase-0/` or `docs/evidence/phase-1/`, and never in the AI-DLC state tree.
- Nothing is written to Phase 0 or Phase 1 evidence. New evidence goes to `docs/evidence/phase-2/<wpid>/` and is added to `ledger.json`.
- The Kiro run never runs `python3 -m adp.cli run` and never touches the AI-DLC Scheduled Task.

## 2. Before a session (human)

1. Fetch budget: budget id, source id, exact page URLs, `max_requests_total`, `max_requests_per_session`, `max_pages`, `batch_size`, `max_sessions`, `min_delay_seconds`, `max_retries`, `max_analysis_per_session`, approver, approval date, expiry, terms reference. A missing or unknown field refuses the run (`BUDGET_INVALID`).
2. The source is `GRANTED` for ACQUIRE with evidence that has not expired, and the page URLs are in the registry endpoints.
3. Approval record (`adp-kiro-backfill-approval/v1`, schema `schemas/kiro-backfill-approval.schema.json`, code `src/adp/kiro_approval.py`). Human action: a human who did not write the budget reviews the budget and the registry evidence, then writes the record:

   | Field | Value |
   |---|---|
   | `schema_version` | `adp-kiro-backfill-approval/v1` |
   | `approval_id` | lower case id, 3 to 80 characters |
   | `budget_id`, `source_id` | the same as in the budget |
   | `budget_digest` | `kiro_approval.budget_digest(budget)`: sha256 of the canonical JSON of the budget without `approver`, `approved_on`, `expires_on` |
   | `approved_by` | the reviewing human |
   | `approved_at` | UTC time `YYYY-MM-DDTHH:MM:SSZ`; the approval is not valid before it |
   | `expires_on` | UTC date; valid through the end of that day |
   | `permission_evidence_ref` | `kiro_approval.permission_evidence_ref(registry, source_id)`: digest of the ACQUIRE permission state and ACQUIRE evidence record of the source |

   `run_backfill(..., approval=<record or path>)` calls `verify_budget_approval(budget, approval, registry, now)` before the lock and before any request. Any change to the budget other than the three excluded fields (pages, limits, ids, terms reference) invalidates the approval. A renewed, revoked or otherwise changed ACQUIRE evidence record also invalidates it. The budget dates still apply as well; the effective window is the overlap of the budget window and the approval window.

   The record is not a signature. Whoever can write files can write a matching record, so the review of the record (who wrote it, in which reviewed PR) stays a human step.
4. No other run holds `kiro-run.lock` in the state root.

Approval refusal codes (raised as `BackfillError`, nothing is requested and no state is written):

| Code | Meaning | Action |
|---|---|---|
| `APPROVAL_MISSING` | No record given, or the file does not exist | Write and review a record |
| `APPROVAL_MALFORMED` | Shape, id, digest format, date format or date order is wrong | Fix the record |
| `APPROVAL_SOURCE_MISMATCH` | The record is for another source | Use the record of this source |
| `APPROVAL_DIGEST_MISMATCH` | Budget id or budget content differs from what was approved | Approve the changed budget again |
| `APPROVAL_NOT_YET_VALID` | Before `approved_at` | Wait |
| `APPROVAL_EXPIRED` | After `expires_on` (also between sessions of one backfill) | New approval |
| `APPROVAL_GATE_DENIED` | The ACQUIRE gate does not return `PERMITTED`; the detail is the gate code | Fix the registry evidence or stop |
| `APPROVAL_EVIDENCE_MISMATCH` | The registry ACQUIRE evidence is not the evidence that was approved | Review the new evidence and approve again |
| `APPROVAL_SELF_ATTESTED` | `approved_by` equals the budget `approver` (trimmed, case-insensitive), or the budget names no approver | A different human reviews and writes the record |

## 3. Run a session

One call of `kiro_backfill.run_backfill` is one session. It handles at most `batch_size` pages and then returns `BATCH_DONE`, or `COMPLETE` when all pages are done. Re-running a `COMPLETE` backfill makes no request. The verified approval id, digest and time are kept in the state (`approval`).

## 4. Stop codes and what to do

| Status and code | Meaning | Action |
|---|---|---|
| `BLOCKED_ACCESS` `HTTP_403` or `HTTP_429` | The source refused. No retry, later pages untouched. `Retry-After` is in the state block | Stop. A human reviews the terms and the rate, then calls `acknowledge_block` with an approver name. The call is refused (`ACK_TOO_EARLY`) on the UTC day of the block and before `Retry-After` has passed (section 4.1) |
| `BLOCKED_GATE` `GATE_*` | The permission gate refused before a request (a permission change during a session) | Fix the registry evidence or stop. The next session re-checks the approval and the gate |
| `BUDGET_EXHAUSTED` `REQUEST_LIMIT_TOTAL`, `REQUEST_LIMIT_SESSION`, `BUDGET_EXPIRED`, `MAX_SESSIONS` | A budget limit would be exceeded. The request was not sent | Approve a new budget (new budget id, new approval record and a new state root) or stop |
| `FAILED` `TIMEOUT`, `HTTP_5xx` after retries, `HTTP_<other>`, `TRANSPORT_ERROR`, `PARSE_ERROR`, `HASH_MISMATCH`, `URL_NOT_IN_REGISTRY` | A page could not be taken | Read the block record, fix the cause, then `acknowledge_block` |
| `INTERRUPTED` | The session stopped (Ctrl-C, which also raises `KeyboardInterrupt` to the caller, or a crash). `in_flight` names the page | Start a new session. The page in flight is requested again and counted again |
| `DUPLICATE_RUN` | Another run holds the lock | Wait. Do not delete the lock while a run may be active |
| `STALE_LOCK` | The lock is older than 6 hours | A human checks that no run is active, then removes `kiro-run.lock` |
| `STATE_CORRUPT` | The state file is unreadable or its digest does not match | Do not delete it blindly. Restore from the last reviewed copy or start a new state root with a human decision |
| `HUMAN_DECISION_REQUIRED` | The state is `BLOCKED_ACCESS` or `FAILED` | See `acknowledge_block` above |

Entry keys found by a session that stopped, was interrupted or could not be analyzed stay in `pending_analysis` in the state and are offered to `analyze` in the next session that finishes a batch; a stop does not lose them.

Timeouts and 5xx are retried up to `max_retries`. Every attempt counts as a request against the budget and passes the gate again. After the last retry the run stops (`FAILED` `TIMEOUT`). 403 and 429 are never retried.

### 4.1 Retry-After policy

`kiro_backfill.parse_retry_after(value, blocked_at)` follows RFC 9110 section 10.2.3. Only leading and trailing space and tab are trimmed.

| Header value | Kind | Earliest acknowledgement |
|---|---|---|
| absent | `ABSENT` | next UTC day (same-day rule only) |
| ASCII digits, for example `120` | `DELAY_SECONDS` | block time plus the seconds, and not on the block day |
| more than 11 significant digits, or a value that overflows | `DELAY_SECONDS` | never (far future, 9999-12-31) |
| IMF-fixdate, for example `Fri, 11 Dec 2026 00:00:00 GMT` (case sensitive, weekday must match) | `IMF_FIXDATE` | that time, and not on the block day |
| obsolete RFC 850 (`Friday, 11-Dec-26 00:00:00 GMT`) or asctime (`Fri Dec 11 00:00:00 2026`) | `RFC850_DATE`, `ASCTIME_DATE` | as IMF-fixdate. RFC 9110 section 5.6.7 requires recipients to accept them. A two digit year more than 50 years after the block year is read as the previous century |
| a date in the past | as above | the constraint is already satisfied; the same-day rule still applies |
| anything else: empty, `soon`, `-5`, `+5`, `1.5`, non ASCII digits, inner or other whitespace, a wrong weekday or calendar date, a non string value | `INVALID` | never (far future) |

A present value that is not valid is never read as "no constraint". When `acknowledge_block` is refused for an invalid or huge value it will keep refusing. Human action: decide whether to wait or to end this backfill. Ending it means a new budget id, a new approval record and a new state root; the old state is kept as evidence and its `pending_analysis` keys are carried over by hand only after review.

## 5. Resume and idempotency

The checkpoint is saved after each page and before the next request, with an atomic replace. A page that is `DONE` is never requested again. The page key is a hash of source id, URL and budget id. An entry that moves to another page is matched by entry key; a known entry with changed content stops the run with `HASH_MISMATCH`.

## 6. After a session

- `NO_UPDATES`: no new entry key. AI analysis is skipped and the injected `analyze` callable is not called.
- `UPDATES_FOUND`: at most `max_analysis_per_session` keys go to analysis, the rest stay pending. When `analyze` returns, the keys move from `pending_analysis` to `analysed` (key to the content sha256 that was analysed). The existing analysis cap and review rules apply.
- `completeness` is always `NOT_ASSERTED`. Reaching the last page is evidence for the scope, not proof for the product.

## 7. Seen and analysed consistency, recovery

`kiro_run_state.check_consistency(state)` returns findings. It never changes anything.

| Code | Meaning | Auto recovery |
|---|---|---|
| `SEEN_NOT_ANALYSED` | Key in `seen`, not pending, not analysed (for example a state written before review round 1, whose capped keys were never analysed; or a state written before WP7.1-D, which has no `analysed` record) | re-queue |
| `DIGEST_MISMATCH` | `analysed` holds another content hash than `seen` | re-queue |
| `ANALYSED_NOT_SEEN`, `PENDING_NOT_SEEN`, `PENDING_DUPLICATE`, `PAGE_KEY_NOT_SEEN` | The records contradict each other | refused, human |
| `STATE_DIGEST_INVALID`, `STATE_SHAPE_INVALID` | The state was changed outside the code or is damaged | refused, human |

Procedure (human action at each step):

1. No run is active. Load the state (`kiro_run_state.load`) and read `check_consistency`.
2. Read `plan_recovery(state)`: the sorted keys that would be re-queued. It raises `RECOVERY_REQUIRES_HUMAN` for any finding that re-queuing cannot fix, including an invalid digest. For a state without an `analysed` record (detail `legacy state without analysed record`), keys that were analysed before WP7.1-D are listed too; decide whether a second analysis of them is acceptable.
3. Run `apply_recovery(root, state, now)` with the state you reviewed. It takes the run lock (`DUPLICATE_RUN` if a run is active), reloads the state, refuses when it differs from the reviewed one (`RECOVERY_STATE_CHANGED`) or is corrupt (`RECOVERY_REQUIRES_HUMAN`), appends the keys to `pending_analysis`, appends a `recovery_log` entry (time, run id, keys, finding codes, digest before) and saves atomically. It never removes `seen`, `pages`, `analysed`, `block_history` or the log. A second call with nothing to do writes nothing.
4. The next session analyses the re-queued keys (also when it requests nothing because the backfill is `COMPLETE`). A no-update run after that still skips analysis.

## 8. Audit of `kiro.json` (read only, WP7.1-D)

`kiro.json` was not edited. It stays `NOT_REGISTERED` and `enabled: false` (checked by property in `tests/adp/test_adp_wp71_ops.py`; the file itself changed on main after the Phase 2 baseline, re-audited at the integration, see `docs/design/phase-2/integration/test-contract-mapping.md`). The following values refer to the AI-DLC run state, its state tree or AI-DLC documents. None of them runs today because the task is not registered. Each one is unsafe for a registered Kiro task, because it would put Kiro state in the AI-DLC tree (`evidence/runs`, `adp-run-state/v1`), which the Kiro run state forbids by design. The fixes are for WP8 and are not made here.

| Path | Reference | Safe now | Proposed WP8 fix |
|---|---|---|---|
| `$.steps[3].action` | `run-state-verify --state-root evidence/runs --package kiro` | yes, dormant | verify the Kiro state with `kiro_run_state.load` and `check_consistency` on a `kiro-` root |
| `$.session.cap_rule` | `run-state-decide` receives the definition via `--scheduled-definition` | yes, dormant | none beyond the Kiro decision entry point |
| `$.steps[5].action` | `run-state-decide --plan <work>/plan/plan...` | yes, dormant | decide from the Kiro state (`pending_analysis`, `NO_UPDATES`) instead of the AI-DLC decision |
| `$.steps[6].action` | `run-state-decide` (changed-candidate check), `manifest-build`, `run-state-persist`, `manifest-rebuild`, `manifest-bind`, `run-state-restore`, `--state-root <work>/state` | yes, dormant | use the Kiro input manifest (`schemas/kiro-input-manifest.schema.json`) and the Kiro state root |
| `$.steps[7].action` | `run-state-persist` | yes, dormant | Kiro checkpoint only |
| `$.steps[8].action` | `run-state-persist` | yes, dormant | Kiro checkpoint only |
| `$.steps[10].action` | `manifest-bind`, `run-state-persist` | yes, dormant | Kiro manifest and Kiro checkpoint |
| `$.steps[11].action` | `run-state-persist` | yes, dormant | Kiro checkpoint only |
| `$.steps[13].action` | `--state-dir <work>/state` | yes, dormant | deliver without the AI-DLC state tree |
| `$.run_state.schema_version` | `adp-run-state/v1` | yes, dormant | `adp-kiro-run-state/v1` |
| `$.run_state.state_root` | `evidence/runs` | yes, dormant | a reviewed `kiro-` root outside `data/` and the frozen evidence |
| `$.run_state.decision_command` | `adp.cli run-state-decide` | yes, dormant | the Kiro decision entry point |
| `$.run_state.rules[4]` | complete runs travel in the delivery PR (`--state-dir`) | yes, dormant | restate for the Kiro state |
| `$.run_state.work_state_note` | the run state lives in `<work>/state`, seeded from `evidence/runs` of the clone | yes, dormant | a reviewed `kiro-` root, seeded from the Kiro state tree only |
| `$.run_state.doc` | `docs/ops/scheduled-run-state.md` (AI-DLC) | yes, dormant | this runbook |
| `$.dual_agent.role_prompts.agent` | title `AI-DLC vX.Y.Z: Main technical changes`, AI-DLC analysis instructions | yes, dormant | a Kiro title and the Kiro analysis schema (`schemas/kiro-analysis.schema.json`) |

Related but not run state: steps `collect` and `analyze_prepare` use the AI-DLC plan pipeline (`adp.cli plan --data-dir data`, `--latest-stable 3`). They also need a Kiro replacement in WP8.

## 8a. Pilot 1 re-run on the GitHub path (WP8-B)

Since the Pilot 2 readiness change the normal Kiro commands (`plan`, `analyze-prepare`, `kiro-run`, the commit-pinned CHANGELOG read) use this same `gh` path for the
`kiro-crew-*` GitHub REST sources (`--launch-cap N` per command). The launch cap and the request budget are observed-count thresholds, not a hard bound on HTTP requests.
Kiro collection sends no conditional GET. A bundle whose pinned CHANGELOG could not be read (`provenance.pin_status` `UNPINNED`, for example `REQUEST_BUDGET_EXHAUSTED` or
`LAUNCH_CAP_REACHED`) is an INSUFFICIENT_SOURCES bundle: check `pin_status` is `PINNED` in `<WORK>/kiro-out/analyze/analysis-input/<update_id>.json` before any agent is started.

Background: `docs/design/phase-2/wp8b-github-transport-decision.md`. The three Crew sources are read through `gh api --method GET` (the Pilot 1 script allows at most 5 gh launches, `--launch-cap`, default 5, range 1 to 5 and `LAUNCH_CAP_INVALID` above 5; the sixth launch is refused with `LAUNCH_CAP_REACHED`, reported INCOMPLETE only when the cap was the reason). The cause of the earlier direct HTTPS 403 is still UNKNOWN on this path, and the authenticity of the Gateway to
GitHub is UNVERIFIED. This is not a bypass of that 403.

Directories: the new run uses `/projects/sandbox/wp8b-pilot1-run2` (new or empty, outside the repository). The earlier `/projects/sandbox/wp8b-pilot1-run` is
read-only evidence and is never written.

Prepared command (not run; a human starts it). `--expect-head` must be the exact HEAD of the repository; replace `<FINAL_SHA>` with the full 40 hex commit id:

```
python3 scripts/wp8b_pilot1.py /projects/sandbox/wp8b-pilot1-run2 --expect-head <FINAL_SHA> --previous-pilot-dir /projects/sandbox/wp8b-pilot1-run --approval-ref https://github.com/nobu-13/agentic-dev-pulse/pull/18#issuecomment-7825520229 --confirm-pilot1
```

`--state-check` is not used in Pilot 1: the script refuses it (`STATE_CHECK_NOT_ALLOWED`) because `gh api rate_limit` would bypass hop detection, the budget
and the persisted stop.

Budget contract (also the report field `budget_guarantee`):

- `gh api` launches: capped by the caller per command (Pilot 1 script: `--launch-cap` 1 to 5, default 5, `LAUNCH_CAP_INVALID` above 5; product commands `plan`, `analyze-prepare`, `kiro-run`: `--launch-cap` 1 to 9; Pilot 2 proposal: 8 in all), refused before the launch.
- Intended source requests: one per launch (Pilot 2 proposal: about 7 launches in `plan` and `kiro-run` together).
- HTTP requests are counted as observed client→gateway hops (`GH_DEBUG=api` request lines).
- HTTP request stop threshold: the request budget of the run (Pilot 1: 10; Pilot 2 proposal: 20). No new launch starts when the remaining budget is below the reservation of 3. The count behind it is the source-acquisition count of the Run State alone: `state_check` and `delivery` requests are recorded apart and never reduce it. When it is spent, `kiro-run` stops with `BUNDLE_BUILD_FAILED` and prints `REQUEST_BUDGET_EXHAUSTED`.
- Pilot 2 target: `plan` (session cap 1) chooses the latest update that has a CHANGELOG section (a stable tag without one is skipped for that run only, `CHANGELOG_SECTION_NOT_FOUND`); `kiro-run` analyzes exactly the plan's `this_run` and stops when that candidate changed or is no longer NEW. Run each long command in the foreground with tool timeout 1800000 ms and `timeout 1800`, not in the background.
- Redirect detected: immediate stop (`REDIRECT_OBSERVED`, persisted in the Run State).
- Automatic retry: none by the wrapper/client; gh 2.95.0 showed no retry in local probes against a fake server (observed, not verified on the real gateway). A 403 or 429 stops the run as before.
- Gateway-internal traffic: UNVERIFIED and not counted.
- The wrapper's local telemetry ping (curl POST to 127.0.0.1:8083 per gh launch) is not a source request and is not counted.
- A strict hard upper bound on HTTP requests is NOT guaranteed: a redirect race could add hops before the kill lands (hop 2 may already be on the wire when
  the process is killed, and each further hop needs one more round trip before the kill). This is a risk, not a guarantee.

The report counts gh launches (not observed hops); endpoints are logical GitHub endpoints, the transport is gh via the Kiro gateway (the actual host is the
gateway). `GH_DEBUG=api` stderr is read line by line in memory and discarded; only a scrubbed line of at most 300 characters and allow-listed diagnostic headers
are kept, and counting does not depend on Authorization masking.

Reading the result: the access-scope confirmation is the first source request returning 200 or 304 (no 403, no 404); the report shows it as
`transport.access_scope_confirmation`. A 403, 404, 429 or any observed redirect stops the run at once and is reported as an access-scope or limit result.
Do not retry, do not use another route. The report is metadata only and holds no raw text and no token.

## 9. What is not done here

- No real request, no registration of the Scheduled Task, no change to `kiro.json` or `aidlc.json`.
- Old runbooks and Phase 1 scripts that write to frozen evidence are listed in `docs/design/phase-2/wp6/script-audit.md`. Changes are deferred because of the possible Phase 1.1 conflict. `ruleset-recheck.md` tells the operator to write into `docs/evidence/phase-1/`; do not follow that line, use `docs/evidence/phase-2/<wpid>/`.

## 10. Coverage and per-article publication

Package coverage, Division coverage, the evidence of one article, the Quality Gate and the PUBLISH conditions are separate. `COLLECTION_PARTIAL` (`ide`, `cli`, `web`, `powers` have no source) is a UI and operations state. For package `kiro`, `per_update_publishability` is `EVIDENCE_BASED` in `package.json`: `update_review.publishable` in the plan summary depends only on the update's own sources (collected, verified), not on the other divisions. For example, an update whose `CHANGELOG.md` entry names the technical change can be a candidate while other sources are incomplete. This adds no gate and grants no permission: the Quality Gate (including its package level completeness check and the reviewed scope declaration, none committed), Candidate Gate, Delivery Gate and Human Gate decide each article. A publication date or GA state that no source verifies is never inferred. AI-DLC does not set the key and keeps `PACKAGE_COMPLETE`.

In the Quality Gate (`adp.gate.run_gate`), `EVIDENCE_BASED` (copied into the gate config by `load_package` only for packages that set it) changes only the `COLLECTION_PARTIAL` handling. `completeness.partial` is still reported as REVIEW, so the Human Gate sees the partial state. The package level `completeness.failed` ("records present although package_state=...") is no longer raised for the whole package. Each record raises `completeness.failed` (BLOCK) only when its update is not publishable under `division.update_review`, recomputed from the division report in `prepare-summary.json` next to the run directory after `division.bound_run_report` binds it to the plan (same sources with the same status, same package state, no failed package wide REQUIRED source). A missing, malformed or unbound report makes every record unpublishable. `COLLECTION_FAILED` and every other state still block, every other Quality Gate check still applies to each record, and the default (`PACKAGE_COMPLETE`, AI-DLC) still blocks records while the package is partial. With a reviewed scope declaration only `completeness.partial` is left to waive. The gate rule set hash (`quality_gate_ruleset_sha256`) covers gate version, severities, locked checks and content rules, none of which changed. The two source pins of `src/adp/gate.py` (`GATE_BLOB_SHA` in `tests/adp/test_adp_wp4_scope.py` and the blob in `tests/adp/test_adp_final_closure_candidate_gate.py`) were updated from `24cdebeb` to `07596fc8`.
