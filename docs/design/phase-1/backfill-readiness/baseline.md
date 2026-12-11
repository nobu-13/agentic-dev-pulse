# Backfill readiness: baseline (FEAT-001)

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

## 1. Workspace state

- Branch `feat/phase1-autonomous-mvp`, HEAD `8fe8137` (VERIFIED by `git rev-parse` and `git branch --show-current`). It matches the expected HEAD.
- Working tree clean before this file was added (VERIFIED, `git status`).

## 2. Test baseline

| Check | Result | Label |
|---|---|---|
| `python3 -m pip install pytest` | pytest installed (pyenv rehash warning only) | VERIFIED |
| `python3 -m pytest -q` | 1241 passed, 1 skipped, 789 subtests passed (about 15 s) | VERIFIED |
| `git diff --check` | exit 0, no whitespace errors | VERIFIED |
| Site baseline (`cd site && npm ci && npm test`) | Not run. No site change is planned in this feature | NOT_EXECUTED |

Difference from the previous report (1242 passed): this run shows 1241 passed plus 1 skipped, 1242 collected in total. The skipped test is `tests/adp/test_preview_artifact.py:155`, skipped because `site/node_modules` is missing (VERIFIED, `-rs`). It runs once `npm ci` has been done in `site/`. So the earlier 1242 count most likely included it as passed (INFERENCE). No failure exists.

## 3. Documents and code read

Read for this task (VERIFIED that they exist and were read; contents summarized in section 4):

- `docs/design/phase-1/dual-agent-optimization/final-report.md`, `publication-targets.md` (design, pilot-report, credits-procedure present, size checked)
- `docs/ops/agentic-analysis-instructions.md` (251 lines), `docs/ops/scheduled-tasks/run-prompt.md` (94 lines, hard rules read)
- `docs/design/phase-1/technical-evidence-audit-r2/source-terms-review.md`
- `src/adp/backfill.py` (334 lines), `src/adp/inventory.py` (288 lines), `src/adp/dual.py` (803 lines): function lists and the state machine reviewed

## 4. Facts carried forward

- Full backfill decision in the previous report: **NO-GO** (credits NOT_MEASURED, review load not shown to fall, Integration improvement not shown, two pilot versions only). Nothing in this baseline changes that.
- Publication targets: 34 candidates (24 formal Releases, 10 tag-only with status unknown), 27 analyzable (DETAILED 16, STANDARD 11), 7 metadata-only (v0.1.0 to v0.1.6). Prereleases (76) are out of scope (VERIFIED in the previous report).
- Estimate for a full backfill: 81 agent runs, about 8,500 s of agent time without orchestration (INFERENCE from two pilot points).
- Source terms: `aidlc-git-files`, `aidlc-tags` and `aidlc-release-meta` `GRANTED` entries are agent proposals with no human approval. `aidlc-release-notes` stays CONDITIONAL and unused.
- Scheduled Task prompt: definition only, not registered. Rules include no `HUMAN_APPROVED`, three separate sub-agent runs, and `FAILED_SUBAGENT_UNAVAILABLE` when sub-agents cannot be started.
- Backfill state machine (`backfill.py`): PENDING, IN_PROGRESS, DONE, FAILED; `backfill-init` refuses an existing state; DONE keys are never reselected.
- Dual flow (`dual.py`): `dual_prepare`, `register_run`, `verify_agents`, `dual_integration_prepare`, `verify_dual`, `dual_ingest`, `delivery_problems`.

## 5. Constraints for later features

No external LLM API, no new AWS resource, no `HUMAN_APPROVED`, no write to `data/site-data/`, no change to past evidence under `docs/evidence`, no push or PR from sub-agents, no em dashes in written content.
