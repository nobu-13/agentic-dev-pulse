# WP6 verification summary

Status: IMPLEMENTED_PENDING_REVIEW (not approved). Baseline commit d81bc63. Synthetic data only, no network.

- Tests: 2344 passed, 2 skipped, 789 subtests passed (baseline 2283 passed). 61 new tests in `tests/adp/test_adp_wp6_backfill.py` and `tests/adp/test_adp_wp6_audit.py`.
- Interrupt and resume: pass. The page in flight is requested again and counted again; no finished page is requested twice.
- Over-budget request refused: pass (total, per session, expiry, max sessions).
- HTTP 403 and 429: stop 2 of 2, no retry, a human decision is required to continue.
- Timeout and 5xx: retried within `max_retries`, each attempt counted and gated.
- Kiro run writes zero AI-DLC state files: pass (only `kiro-run-state.json`; `data/` and `evidence/` unchanged).
- ACQUIRE gate per request: pass. Every real Kiro source in `sources.json` is refused with zero transport calls. No socket is opened.
- `docs/ops/scheduled-tasks/kiro.json` stays `NOT_REGISTERED` and disabled (tested). `aidlc.json` unchanged.
- Script audit: `docs/design/phase-2/wp6/script-audit.md`. No script changed; migration deferred because of a possible Phase 1.1 conflict.
- Runbook: `docs/ops/kiro-operations-runbook.md` (new).
- Shared files touched: `tests/adp/test_adp_extensibility.py` (allow-list), `docs/design/phase-2/overnight/wp-progress.json`.

Residual risks: static script classification; the mission's 28 writers not reconciled with 30 candidates; `kiro.json` `run_state` block still points at the AI-DLC document (WP8); HASH_MISMATCH covers entry content only; review pending.

Strict evidence guard (`ADP_EVIDENCE_STRICT=1`): 177 passed.
