# Final report: publication integrity closure

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED. The earlier round's files in `..` are not modified; this directory adds the closure round.

## Start and end

- Start: HEAD `696de677d6ff128a133f0cf3657c963c1f95f2f4`, main `25e9e171dc111db499603301dde4073ccf5a2826`, PR #16 Draft, Open, not merged (VERIFIED, all equal to the expected values).
- Commits of this round: `f2f27e2`, `874dff7`, `867bbcd`, `2d39b94`, then the final evidence commit (its SHA cannot be written into itself; read `git rev-parse origin/feat/phase1-autonomous-mvp`).
- main unchanged; nothing merged, marked ready, deployed or scheduled; no GitHub setting, variable, ruleset or source changed; no real Google Analytics traffic.

## WP1 Contract approval

PR #16 comment 7640231883 by `nobu-13` (OWNER, User, not an app) at `2026-12-12T00:37:43Z`, not edited, body hash recorded, 9 scope checks true (VERIFIED, `contract-approval-comment.json`, `contract-approval-record.md`). Scope: the Publication State Contract v2 only; not content, merge, deployment or Scheduled Task approval. It is not in the approval registry and `approval-check` refuses it as a content approval reference (VERIFIED).

## WP2 Deployment approval integrity

`adp approval-check --live` (`src/adp/approval_check.py`) is a new step in `deploy-pages.yml` after `publish-check` and before `npm ci`, the build and the artifact upload; permissions read only (`contents`, `pull-requests`). It binds every item of `data/site-data` to a registered human approval (`docs/approvals/registry.json`): live owner comment with pinned body hash, time and scope; the approval target commit fetched by SHA in a shallow checkout (fail closed); manifest pinned by hash and checked against the records and the review package at that commit; each item's record, markers and every reader-visible site field equal to the approved record. Future approvals add registry entries; unapproved items are refused. Details, detection range and limits: `deployment-approval-integrity.md`.

## WP3 Negative tests (VERIFIED, `tamper-detection-results.json`, 41 tests in `tests/adp/test_adp_approval_check.py`)

1. The 34 approved items pass (`approval-check` offline and live, `publish-check`).
2. Body and all marker digests changed together: refused (`APPROVED_CONTENT_MISMATCH`), while `publish-check` alone passes.
3. Items outside the approval: refused (`APPROVAL_NOT_REGISTERED`, `NOT_IN_APPROVAL_MANIFEST`).
4. Missing approval evidence (registry, manifest, comment evidence, API failure): refused, fail closed.
5. Workflow order and absence of `if:`/`continue-on-error` checked statically; the CLI exits 1 on failure. A real deploy-pages run: NOT_EXECUTED (forbidden); "a failed step stops later steps" is GitHub Actions behavior (REPORTED).
6. Synthetic future approvals (two Metadata-only-shaped approvals and one real v2 analyzed record) pass; additions outside them are refused; shallow clones fetch the target or fail closed.
7. `test_past_evidence_is_byte_identical_to_the_baseline_commit` still passes; `docs/evidence` has only additions since `cbbaa0a`.

## WP4 Independent re-review

Three rounds by a separate agent (model UNKNOWN): round 1 CHANGES_REQUIRED (1 blocking, fixed); rounds 2 and 3 verdict APPROVED on the reviewer's scale, APPROVED_WITH_ISSUES on the requested scale, **0 blocking**. Remaining non-blocking: Metadata-only "last verified" accepts any past timestamp (stated limit); the closure state and artifact list, written in the final commit. `independent-re-review.md`.

## WP5 Final regression (VERIFIED, `regression-results.md`)

pytest 1794 passed, 2 skipped (one skip resolves with the final commit); Vitest 381 passed; astro check 0 errors; production build 83 pages with and without the fake ID; browser acceptance 605 of 605; `publish-check`, `approval-check` offline and live, evidence `--check` scripts, `git diff --check`: all pass. CI success on `874dff7`, `867bbcd`, `2d39b94`.

## Residual risks

- Someone who can merge changes to the registry, manifests, `data/`, `approval_check.py` and the workflow together can defeat the check; branch protection and the human PR review remain the authority. No signature system.
- The approver account is proven, not the person operating it.
- Offline mode (CI pytest, local) trusts the committed comment evidence; only the deploy workflow reads the live comment.
- The approval target `cbbaa0a` must stay fetchable on GitHub after merge (keep the branch or use a merge commit; `refs/pull/16/head` also keeps it, INFERENCE from GitHub behavior).
- A Metadata-only "last verified" time can be set to any past timestamp.
- The deploy workflow with the new step has never run (deployment forbidden); the first real run is the evidence. The `pull-requests: read` permission is sufficient for reading PR comments per GitHub documentation (REPORTED); the sandbox run used an unauthenticated read of the public API.
- `approval-check` depends on the runner clock for the "not in the future" rule (fails closed when slow).
- Earlier known items kept: Featured card 3.5 px over budget, no sitemap, `scheduled-tasks/run-prompt.md` source statement to fix before any Scheduled Task, GA admin settings REPORTED only, Privacy Notice legal review UNKNOWN.

## Human steps before merge

1. Review the PR #16 diff of this round: `src/adp/approval_check.py`, `.github/workflows/deploy-pages.yml`, `docs/approvals/registry.json`, `tests/adp/test_adp_approval_check.py`.
2. Run the release delta just before merge: `python3 scripts/approved_content_delta.py --out <new file>` (without `--out` it would rewrite the earlier evidence file); decide on any new Release.
3. Confirm CI green on the final head.
4. Merge with a merge commit (not squash) so `cbbaa0a` stays in `main` history, or keep the branch.
5. Confirm GA4 Enhanced measurement settings and `PUBLIC_GA_MEASUREMENT_ID`.
6. Merge, then deploy by the Runbook (steps 10 to 13), each by your separate explicit decision. On the first deploy run, check that the `approval-check --live` step passes before the build.

## GO / NO-GO

GO for merge on the integrity work, conditional on steps 2 and 3 above. Deployment remains a separate decision after merge.

Time: this round 2026-12-12 about 00:45Z to 01:40Z (VERIFIED wall clock). Kiro credits: NOT_MEASURED.
