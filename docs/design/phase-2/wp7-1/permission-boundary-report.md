# WP7.1-B Permission Gate and transport boundary report

Commits: `395649d` (implementation), `0e23de7` (backfill switched to `require_synthetic`, view bound to the scope registry), `6ac5255` (issue-table test, approver separation). The rights model is unchanged: `src/adp/permission_gate.py` has no diff, the four stages are decided independently and fail closed, quote republication still requires REDISTRIBUTE, and no source is permitted. All 10 real `kiro-*` sources are refused at every stage and call site.

## 1. Transport boundary (`src/adp/kiro_transport.py`)

- Only `synthetic_transport(fixtures, *, label)` issues an accepted transport. `require_synthetic` checks the exact type and identity against a private table of issued transports. Refused with `TRANSPORT_NOT_SYNTHETIC`: functions, lambdas, methods, partials, classes with `simulated = True`, copied attributes, proxies, objects that fake `__class__`, subclasses, copies, pickles, and an instance built with `__new__` and filled with `object.__setattr__` (test added after XR-2 v1).
- Fixture and request URLs must be on reserved hosts (RFC 2606 / RFC 6761: `*.example`, `*.invalid`, `*.test`, `example.com/net/org`). `localhost`, IP literals and userinfo are refused. GitHub API keys only as `repos/example*/...` (project convention).
- The module imports no network module (AST test and a subprocess `sys.modules` check). No real transport exists; adding one needs a reviewed change after the human decision (WP8, H-1).
- `kiro_backfill.run_backfill` and `_fetch_page` call `require_synthetic` at session start and before each request (`TRANSPORT_NOT_SIMULATED`). The dry-run runner uses only synthetic transports.

## 2. Decision bound to targets (`src/adp/kiro_feed.py`, `kiro_html.py`)

`plan_acquire` decides ACQUIRE and copies the endpoints from the same record. `request` is the only path to a transport. It refuses, before any request: a forged plan (`PLAN_NOT_ISSUED`), a different registry object (`REGISTRY_REPLACED`), a live re-check denial (`GATE_<code>`), a changed source record (`REGISTRY_CHANGED`), a non-synthetic transport, and a URL outside the captured endpoints (`TARGET_NOT_IN_ENDPOINTS`). `FeedAdapter.fetch`, `HtmlAdapter.fetch` and `github_entries` use this path.

## 3. Stage enforcement at run time

| Stage | Call sites (tests call these, not the gate directly) |
| --- | --- |
| ACQUIRE | `kiro_feed.plan_acquire` / `request`, adapters, `github_entries`, `kiro_backfill` per request, `kiro_approval.verify_budget_approval`, dry-run steps 2 and 4 |
| PROCESS | `kiro_analysis.build_input`, `kiro_view.build_view`, scope declaration, dry-run steps 5, 11, 12 |
| PUBLISH | `kiro_view.build_view`, scope declaration, dry-run steps 11 and 15 |
| REDISTRIBUTE | `kiro_analysis.render` and `check_consistency`, `kiro_view.build_view`, dry-run step 14 |

`kiro_view.evaluate_scope` adds a registry fingerprint; `build_view` refuses `VIEW_REGISTRY_MISMATCH` when its registry differs from the one used for the scope evaluation (XR-1 v2 Minor 1).

## 4. Test hook (`src/adp/kiro_scope.py`)

The module global `_TEST_PERMIT_HOOK` is removed. `_testing_permit(fn)` is a context manager that requires pytest to be imported and `PYTEST_CURRENT_TEST` to be set; otherwise `TestHookError` `TEST_HOOK_OUTSIDE_PYTEST`. A test checks that nothing in `src/`, `scripts/` or `site/` references it except its definition.

## 5. Refusal swallowing

A static test checks that no gate, plan, request or transport check in `src/adp/kiro_*.py` sits inside a broad `except`. `TransportError`, `AdapterError` and `TestHookError` are not `ValueError` subclasses. `AnalysisError` and `ViewError` remain `ValueError` subclasses; a caller that catches them still gets no data (tested). In `kiro_backfill`, a refusal inside the `analyze` callback becomes `ai_analysis = FAILED` with the keys kept pending (not a success).

## 6. Backfill approval

A budget alone no longer starts a run. `kiro_approval.verify_budget_approval` binds the approval to the budget digest, the source, the ACQUIRE gate result and the source's ACQUIRE evidence, checks the dates, and since XR-2 v1 refuses an approver equal to the budget author (`APPROVAL_SELF_ATTESTED`). See `docs/ops/kiro-operations-runbook.md` section 2.

## 7. Tests

`tests/adp/test_adp_wp71_permission.py` covers each stage unapproved at the real call sites, registry swap and mutation after the decision, malformed permission records (missing fields, wrong types, unknown state, expired, revoked, out of scope), test hook outside pytest, transport substitution, swallowed exceptions, and URL changes after the decision.

## 8. Residual risk

In-process Python can monkeypatch any of these checks or private tables; the measures stop accidental use, single assignment and duck-typed fakes, and are not a sandbox. Pytest detection can be faked by code that imports pytest and sets the variable; the source scan makes that visible in review. The registry fingerprint in `request` covers the source record only. The approver check compares labels, not identities (`synthetic_human` and `synthetic-human` differ); it is not a signature, and the runbook keeps the human review of who wrote the record.
