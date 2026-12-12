# WP8: scheduled operation with the Reproducible Input Manifest

Design note. Full description: `docs/ops/scheduled-run-state.md`. No Scheduled Task is registered, no source was enabled, nothing under `data/` or site-data was written, no model was called.

## What changed

| Area | Change |
|---|---|
| `src/adp/run_state.py` (new) | Committed run state (`adp-run-state/v1`): `persist`, `read_state`, `verify_item`, `restore`, `delivery_files`, `decide`. |
| `src/adp/cli.py` | New commands `run-state-decide`, `run-state-persist`, `run-state-restore`, `run-state-verify`; `deliver --state-dir`. |
| `src/adp/delivery_run.py` | `run_delivery(..., state_dir, package)`: with a state dir the PR also carries the persisted state under `evidence/runs/`; without it behavior is unchanged (tested). |
| `docs/ops/scheduled-tasks/run-prompt.md`, `aidlc.json`, `kiro.json` | RUN STATE block and steps 4, 6, 7, 8, 9, 11, 12, 14 (kept in sync, pinned by the existing tests). No failure code added. |
| `docs/ops/agentic-analysis-instructions.md` | Additive section Q. |
| `docs/ops/scheduled-run-state.md`, `docs/ops/scheduled-tasks/README.md` | Operations note. |
| `tests/adp/test_adp_run_state.py` | 28 tests. |

## Requirements and how they are met

1. **No AI analysis when nothing is new or changed.** `run-state-decide` (prompt step 6) compares the plan (published content hash, open PR and orphan branch names) with the committed state. Outcome `NO_AI_ANALYSIS` ends the run before `analyze-prepare`. An open PR for the same update_id with another hash also skips. A bundle hash different from the stored manifest at the same content hash is `STOP_STATE_STALE`, not a silent re-analysis.
2. **Required artifacts persisted.** Manifest, Agent A, Agent B and Integration outputs, record, gate result, review digest and state are files under `evidence/runs/<package>/<update_id>/<content8>/`, each with its sha256 in `state.json`. The digest is computed by the code.
3. **No reliance on a temp workspace.** `<WORK>` is scratch only. Bundles are rebuilt from the manifest (`manifest-rebuild`), the hash must equal the manifest.
4. **Resume after partial failure.** `state.json` holds the stage and `next_actions`; `run-state-restore` rebuilds the dual run directory with the original dual run id and registers the stored outputs, so only missing roles run. A corrupt or stale state fails closed (`STOP_STATE_CORRUPT`, `STOP_STATE_STALE`).
5. **No duplicates.** Published content hash, open PR, orphan branch and complete committed state all skip; persisted files are never overwritten with different bytes; a changed content hash uses a new directory.

## Limits

- The run cannot push. After a failure a checkpoint reaches the repository only when a human commits it through a reviewed PR; a complete run travels in the delivery PR. Whether a Scheduled Task may write a state branch is UNKNOWN, NOT_EXECUTED.
- `DELIVER_ONLY` is reported but not automated. Sub-agent delegation stays UNVERIFIED. Restore with real sub-agents is NOT_EXECUTED (tests use synthetic runs only).
- No hash check and no Publication Gate rule was relaxed. Records stay REVIEW_REQUIRED, `human_approved` is always false.
