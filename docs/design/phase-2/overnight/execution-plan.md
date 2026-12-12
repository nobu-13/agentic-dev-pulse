# Phase 2 Overnight Execution Plan

Branch: feat/phase2-kiro-information-pipeline (start HEAD bb2325c7d52d974e1d72d1b4e1eef6531e6fd649).
Scope: WP2 to WP7 of the Kiro Information Pipeline, WP8 preparation docs, XR-1. Synthetic fixtures only.

## Hard constraints

- No real source access, no network, no kiro.dev fetch.
- No push, no merge, no deploy, no Scheduled Task registration, no repository settings change.
- No change to Phase 0 or Phase 1 evidence, AI-DLC production data, or any Phase 1.1 artifact.
- Real Kiro entries in sources.json stay UNCONFIRMED and disabled.
- H-1 (human approval of real source access) is UNAPPROVED and is not exercised.
- Evidence goes under docs/evidence/phase-2/<wpid>/ and every file is registered in ledger.json by git blob sha. The ledger is append only.
- Changes are additive and live in Phase 2 specific modules to limit Phase 1.1 conflicts.

## Baseline

- python3 -m pytest -q: 1971 passed, 2 skipped, 789 subtests passed (about 59 s).

## Start HEADs (after git fetch origin, read only)

| Ref | SHA |
| --- | --- |
| origin/main | e2aea21c420b76867e6718f86115508d95a11359 |
| origin/chore/preview-workflow-bootstrap | 53a38ce9910c624addfe554febbfdc341a19f658 |
| origin/docs/phase1-m1-wp1-source-eligibility | 80f7f6c962e9e6ff8968302962cf7dc9acc7cac8 |
| origin/review/phase1-content-ergo | f2051fd3e6888bf73ab8192523a5b551589248e2 |
| origin/feat/phase1-autonomous-mvp | 570091c912cd054adf022e96baea3a013694222e |
| origin/feat/phase2-kiro-information-pipeline | bb2325c7d52d974e1d72d1b4e1eef6531e6fd649 |

Per-branch `git diff --name-only origin/main...origin/<branch>`:

- chore/preview-workflow-bootstrap, docs/phase1-m1-wp1-source-eligibility, feat/phase1-autonomous-mvp: empty (already contained in main).
- review/phase1-content-ergo: only docs/evidence/phase-1/independent-content-review-ergo/ (review evidence, no overlap with Phase 2 paths).
- feat/phase2-kiro-information-pipeline: Phase 2 design and evidence docs, ledger.json, build.yml (47 files).

No Phase 1.1 branch or PR was identified. Phase 1.1 status is UNKNOWN.

## Work packages

Order: WP2, WP3, WP4, WP5, WP6, WP7, WP8 prep docs, XR-1. Each WP must pass its internal quality gate (full pytest, strict evidence guard tests, git diff --check, no change to frozen paths) before it is committed locally. Progress is tracked in wp-progress.json.

## Outcome (updated in XR-1)

- Final test run: 2398 passed, 1 skipped, 789 subtests passed (start 1971 passed, 2 skipped, 789 subtests). The skip count fell by one because `test_preview_artifact.py:155` skips only when `site/node_modules` is missing.
- Re-check of origin heads (read only `git fetch`): all six heads are identical to the table above. Phase 1.1 status remains UNKNOWN.
- WP2 to WP7 implemented with synthetic fixtures; WP8 preparation drafts only (not executed); XR-1 done with open items, see `cross-cutting-review.md` and `remaining-work.md`.
- Nothing was pushed. CI has not run on the new commits.
