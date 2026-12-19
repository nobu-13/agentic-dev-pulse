# WP7.2 Remaining Gap Analysis

Status: analysis only. H-1 UNAPPROVED. WP8 NOT_APPROVED. Nothing here approves anything.

Sources read: `wp7-1/xr2-review.md`, `integration-readiness/wp8-readiness-checklist.md`, `integration-readiness/phase1-1-current-state.md`, `wp8-prep/*`, and, from `cdfc918`, `docs/ops/phase-2-integration/phase2-acceptance-conditions.md` and `h6-ledger-v2-analyzer-design.md`.

## 1. Already done (do not reimplement)

| Area | Where |
|---|---|
| Permission gate, stages ACQUIRE/PROCESS/PUBLISH/REDISTRIBUTE | `src/adp/permission_gate.py`, `schemas/sources.schema.json` |
| Kiro pipeline modules (feed, html, identity, scope, pinning, run state, view, transport, dryrun, approval, backfill) | `src/adp/kiro_*.py` |
| Synthetic E2E and synthetic registry | `kiro_dryrun.py`, `tests/adp/kiro_synth_registry.py` |
| Evidence guard and append-only ledger v1 | `src/adp/evidence_guard.py`, `docs/evidence/phase-2/ledger.json` |
| XR-2 findings v1 and v2 fixes | `wp7-1/xr2-review.md` |

## 2. Remaining technical gaps (from the WP8 readiness checklist)

| Gap | Checklist | WP7.2 scope |
|---|---|---|
| Phase 1.1 integration of the 10 patch files, verified in an isolated worktree | T7, H11 | Yes (later feature, worktree only, patch never applied in this repo) |
| Evidence guard treatment of Phase 1.1 files and ledger v2 (H6 option A: one parser in `evidence_integrity`) | T8, H6 of Phase 1.1 | Design and synthetic check in worktree. Decision stays human |
| Real transport (`kiro_net`) | T1, T4, T5 | No. Design only, forbidden in this task |
| GitHub adapter in the dry run | T2 | Candidate, synthetic transport only |
| REVIEW refusal at step 15 | T3 | Candidate |
| Budget accepts GitHub relative paths | T16 | Candidate |
| Dry-run limits (`min_delay_seconds`, identity map save on refusal) | T15 | Candidate |
| XR-2 v2 open Minor 1 to 3 | T9 to T11 | Record; accept or fix by a human |
| Scheduled task definition | T6 | No (stays NOT_REGISTERED) |

## 3. Gaps that only a human can close

H-1 rights basis, per-source permission evidence, registry enablement, transport approval, budget approval, scope approval, publication approval, repository governance, reviewer naming, H6 ledger decision, trust anchor D-002, browser acceptance H8. No agent output closes any of these. Status stays UNAPPROVED or NOT_APPROVED.

## 4. Integration risks found in the Phase 1.1 comparison

- 54 files under `src`, `schemas`, `.github`, `conftest.py` differ between `cdfc918` and HEAD. Phase 1.1 adds modules Phase 2 does not have (`revision_contract`, `quality`, `candidate_gate`, `evidence_integrity`, `generator_contracts`, `semantic_claim`, `ja_register`, `lang_residue`, and others). Phase 2 adds `kiro_*`, `permission_gate`, `evidence_guard`, and the Kiro schemas.
- Shared files edited on both sides: `delivery.py`, `agentic.py`, `analysis.py`, `pinning.py`, `pipeline.py`, `registry.py`, `schemas/sources.schema.json`, `build.yml`, `conftest.py`. Phase 1.1 moves the gate to `candidate_gate` and adds gate result binding in `delivery.py`; Phase 2 keeps `G.run_gate`.
- Pins in Phase 2 tests (S32 `build.yml` blob, S37 root `conftest.py` blob, script counts) break against Phase 1.1. The r2 patch re-pins by rule, not by weakening.
- r2 patch evidence: 3750 passed, 1 skipped on the patched tree (claimed in the acceptance conditions, to be reproduced in the later feature).
