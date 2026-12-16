# Phase 2 isolated integration trial on closure/phase1.1-final

Status: trial result. Nothing was pushed to PR #18. The integration commits exist only in a detached local worktree, on no branch.

## Inputs

| Item | Value |
| --- | --- |
| Phase 1.1 side | `closure/phase1.1-final` at `73c213d` (PR #19 head `45f7323` plus the closure commits) |
| Phase 2 side (fixed, read only) | PR #18 `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001` (re-read through the REST API: open, draft, not merged) |
| Merge conflict | `tests/adp/test_adp_technical_evidence_audit.py`, the Phase 2 side is taken (same as the TDC trial) |
| Tree after the merge | `9d79282bdaf0d5ce05930ea6c90bae9fa2fa1e97` |
| Patch 1 | `docs/ops/phase-2-integration/phase2-integration-tdc.patch.txt` (sha256 `b9705f3e8701cee5bd72745c0cb3e49f13cbf1cba091be51220e3fe03ec206db`), applies cleanly |
| Tree after patch 1 | `9584a4dc0a2c814ce378e9a5eeac1e18876ae4f8` |
| Patch 2 | `phase2-integration-closure.patch.txt` in this directory (sha256 `efb6b22b4728ecb3e1d556dc781bbbd10a281290ae53c7c7f71646c4c666284e`, 3 files, written without context lines so that it carries no whitespace-only lines; apply it with `--unidiff-zero`) |
| Tree after patch 2 | `d742cee8e472e3036f4d3104e467dcef3a2c13b3` |

Reproduction:

```
git worktree add --detach ../trial 73c213d && cd ../trial
git merge --no-commit --no-ff 2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001
git checkout --theirs tests/adp/test_adp_technical_evidence_audit.py && git add -A   # write-tree: 9d79282b...
git apply docs/ops/phase-2-integration/phase2-integration-tdc.patch.txt && git add -A  # write-tree: 9584a4dc...
git show closure/phase1.1-final:docs/ops/phase-1.1-closure/phase2-integration-closure.patch.txt | git apply --unidiff-zero && git add -A  # write-tree: d742cee8...
```

The trial base is `73c213d`, the commit before this document and patch 2 were added. On a later commit of the branch the tree ids differ by these two files only.

## Why patch 2 is needed

With patch 1 alone, 3 tests fail: `test_adp_wp6_audit.py::test_every_script_is_classified_exactly_once`, `test_adp_wp6_review_r1.py::test_every_script_is_classified_once_and_matches_the_static_scan` and `test_adp_wp6_review_r1.py::test_audit_counts_follow_the_stated_rule`. The Phase 2 WP6 script audit lists every `scripts/*.py` and pins the counts. The closure branch added `scripts/closure_content_revisions.py`, which the audit does not list.

Patch 2 files the new script under `C_caller_chosen_destination`. The scan computes class C for it: 6 write sinks, all with an `--out` path only (`option_only`), no fixed or option-default frozen destination, no `data/` hit. The pinned counts move by the one script: scripts 73 to 74, with a write construct 60 to 61, not frozen 39 to 40. Direct, indirect and total frozen counts stay 31, 2 and 33. No test is removed and no assertion is relaxed; only the expected numbers follow the new script, the same kind of re-pin that patch 1 already carries for the earlier Phase 1.1 scripts.

## Results on the tree after patch 2 (Linux, Python 3.11, Node 22.24.0)

| Check | Result |
| --- | --- |
| `ADP_FAIL_ON_SKIP=1 pytest` | 4479 passed, 1 skipped (local-only backfill work tree variant), 0 failed |
| `test_preview_artifact.py` with `ADP_REQUIRE_PREVIEW_BUILD=1` | 16 passed |
| H6, Ledger v2, prompt contract, source registry, revision contract, quality contract, evidence guard and preview workflow tests | 347 passed |
| npm ci, build, astro check | OK, 19 pages, 0 errors 0 warnings 0 hints |
| Vitest | 43 files, 756 passed, 8 skipped (GA4-enabled checks, suspended) |
| Evidence Integrity `--base-ref 2fcc4ec` | PASSED, 0 violations, 2 notices (ANCHOR_UNAPPROVED, VALIDATOR_CHANGED_VS_BASE) |
| Evidence Integrity `--base-ref origin/main` | PASSED, 0 violations, 2 notices |
| publish-check | PASSED |
| H8 (`kiro-acceptance.playwright.mjs`, ready and empty builds) | Chromium 158 203/203, Firefox 162 203/203, WebKit WPE 27.2 203/203, 0 external requests |

## Limits

- This is an isolated trial, not an integration decision. The order of PR #19 and PR #18 and the prompt contract generation after main `28a5a86` are human decisions.
- Merging `origin/main` `28a5a86` into this branch is a separate risk: the prompt contract pin of this branch does not match the run prompt on main (PROMPT_CONTRACT_STALE). It was measured in a throwaway worktree and is not part of this trial.
