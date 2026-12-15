# Scheduled run state: Reproducible Input Manifest in future runs

Status: implemented in code and tests; no Scheduled Task is registered. Code: `src/adp/run_state.py`, CLI `run-state-decide`, `run-state-persist`, `run-state-restore`, `run-state-verify`, and `deliver --state-dir`. Tests: `tests/adp/test_adp_run_state.py`. Prompt: `docs/ops/scheduled-tasks/run-prompt.md` (RUN STATE block and steps 4, 6, 7, 8, 9, 11, 12, 14).

## Why

The 27 recovered analyses could only be ingested after their inputs were reproduced from a manifest, because the temp work directories of the first backfill were gone. A scheduled run has the same property: every run is a fresh clone. The run therefore keeps what it needs as committed files and decides from them.

## Persisted files

`evidence/runs/<package>/<update_id>/<content8>/` (`content8` is the first 8 hex digits of the candidate content hash, so changed source content opens a new directory):

| File | Content |
|---|---|
| `input-manifest.json` | Reproducible Input Manifest, verified offline before storing. An unbound manifest may be replaced once by the same manifest with outputs bound. |
| `agent-A-output.json`, `agent-B-output.json`, `integration-output.json` | Role outputs. Never overwritten with different bytes. |
| `record.json`, `gate-result.json` | The record of `dual-ingest` (REVIEW_REQUIRED, no `human_review`) and the Quality Gate result. |
| `review-digest.json` | Record content hash and Review Digest, computed from `record.json` by the code. |
| `state.json` | `adp-run-state/v1`: stage, candidate content hash, input bundle hash, dual run id, session labels, `human_approved: false`, sha256 of every file. |

Bundles are not persisted (they hold source excerpts). They are rebuilt with `manifest-rebuild` from the manifest and the official source at the pinned commit.

## Decision (`run-state-decide`)

Per candidate of `plan.json`: `SKIP_PUBLISHED` (same content hash on main), `SKIP_OPEN_PR` (open PR branch, also an open PR of the same update_id with another hash), `SKIP_ORPHAN_BRANCH`, `SKIP_NOT_PLANNED` (excluded or over the session cap), `DELIVER_ONLY` (state complete), `RESUME` (roles still missing), `ANALYZE` (nothing stored), `STOP_STATE_CORRUPT`, `STOP_STATE_STALE` (the bundle built now differs from the stored manifest at the same content hash). Outcome `NO_AI_ANALYSIS` when no candidate needs a role. A failed collection or a stopped item never becomes NO_AI_ANALYSIS and never triggers a silent re-analysis.

## Target integrity

The decision is the only source of the targets. `analyze-prepare --scheduled-definition` requires `--run-decision` (no `--latest-stable`), prepares the ANALYZE ids (or the `--select` ids that are in `analyze_or_resume`) and fails before writing a bundle when a candidate changed or vanished since the decision. `run-state-decide` records `plan_sha256`. Before any role starts, `run-targets-verify` checks that the ANALYZE bundles and RESUME directories equal the decision (ids, `candidate.content_sha256`, cap, plan hash). Exit 1 or 2 stops the run; the set is never widened or reselected.

## Resume

After a partial failure, `run-state-persist` (run after each registered role) leaves the stage and `next_actions` in `state.json`. A later run restores the dual run directory with `run-state-restore` (same dual run id, stored outputs registered with their session labels) and starts only the missing roles. A and B stay independent; the Integration role needs both.

## Limits (stated, not hidden)

- The run cannot push. A checkpoint after a failure reaches the repository only when a human commits it through a reviewed PR. Complete runs travel in the encrypted handoff archive (`handoff-pack --state-dir`, paths under `evidence/runs/`, inside the existing allowlist); the run opens no PR, and a human commits them on the Mac through a reviewed Draft PR. The run state itself lives in `<WORK>/state`, outside the clone, so `CLEAN_TREE` stays true. Whether a Kiro Web Scheduled Task may write a state branch is UNKNOWN and NOT_EXECUTED.
- `DELIVER_ONLY` is reported; delivery of a complete committed state without a run directory is not automated.
- Whether sub-agent delegation works in a Scheduled Task stays UNVERIFIED. Nothing here relaxes a hash check or the Publication Gate; all records stay REVIEW_REQUIRED.
