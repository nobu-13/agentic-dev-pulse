# Integration readiness: Phase 1.1 and Phase 2 conflict resolution plan

Status: documents only. No branch was merged, no commit was pushed, no file outside this directory was changed. The trial merges below ran in a detached throwaway worktree at `/projects/sandbox/.ir-trial` (outside the repository directory), with merge commits that are on no branch and were never pushed. The worktree was removed with `git worktree remove --force` and `git worktree prune` (both succeeded, `git worktree list` shows only the Phase 2 work tree). The detached trial commits remain as unreferenced objects in the local object store until `git gc`.

Labels: **VERIFIED** (run or read in this session), **INFERENCE** (reasoned, not run), **UNKNOWN**, **NOT_EXECUTED**.

Refs: Phase 2 `c22d28e` (Draft PR #18), Phase 1.1 `8c82fd2` (Draft PR #19), `origin/main` `e2aea21` (merge base of both).

Related documents in this directory: `phase1-1-current-state.md`, `evidence-governance-design.md`, `integration-test-plan.md`, and from another engineer `prompt-contract-migration.md` (step 7) and `script-classification.md` (step 8).

## 1. Trial merges

Each trial started from `git worktree add --detach /projects/sandbox/.ir-trial c22d28e` and `git merge --no-commit --no-ff origin/feat/phase1.1-content-quality-hardening`. The merge stops with one textual conflict, in `tests/adp/test_adp_technical_evidence_audit.py` (VERIFIED).

| Trial | Resolution of the conflict | State | Collected | Result | Label |
| --- | --- | --- | --- | --- | --- |
| A-uncommitted | "union" as in WP7.1: Phase 2 side plus `"docs/evidence/phase-1.1/"` appended to the `PHASE1_PREFIXES` constant | staged, not committed | 3384 | 11 failed, 3371 passed, 2 skipped, 789 subtests | VERIFIED |
| A-committed | same | detached merge commit `cadcb79` | 3384 | 10 failed, 3372 passed, 2 skipped | VERIFIED |
| B-committed | Phase 2 side verbatim (`git checkout c22d28e -- <file>`) | detached commit `cf065f4` | 3383 | evidence tests only: 3 failed, 187 passed (full suite not run for B; the rest of the tree is identical to C) | VERIFIED (3 files), INFERENCE (full suite = C) |
| C-committed | Phase 2 side plus a `continue` for `docs/evidence/phase-1.1/` in the file loop (trial only, to see what fails when only the guard decides) | detached commit `a2a1c78` | 3383 | 8 failed, 3373 passed, 2 skipped, 789 subtests | VERIFIED |

The 2 skips in every trial are `test_preview_artifact.py` (`site/node_modules` missing in the throwaway tree) and `test_adp_backfill_wp6_evidence.py` (bundles not committed). With `site/node_modules` present the first one runs (INFERENCE, consistent with WP7.1's "1 skipped").

Site checks on trial C (VERIFIED): `site/node_modules` was copied into the throwaway tree (package files are identical on both branches). `npm run build` built 19 pages, `ADP_REQUIRE_PUBLISHED=1 npm run build` built 83 pages and has no `dist/kiro` or `dist/ja/kiro`, `npx astro check` gave 0 errors, 0 warnings and 0 hints, and `npm test` (Vitest) passed 38 files with 658 tests, including `kiro-a11y.test.ts` (pressed filter contrast 4.64, sample badge 4.55) and `kiro-page.test.ts`. Astro telemetry needed `ASTRO_TELEMETRY_DISABLED=1` and a writable `HOME` in the sandbox. That is an environment matter, not a defect.

Golden checks on trial C (VERIFIED): `test_adp_wp3_dedupe.py::test_aidlc_34_ids_urls_and_hashes_unchanged`, `test_adp_wp71_identity.py::test_aidlc_34_records_unchanged_by_wp71` and the WP5 golden bundle and record tests pass. `git diff e2aea21 HEAD -- data docs/approvals .github sources.json` shows only the two `fetch-depth` lines of `build.yml` from Phase 2.

## 2. The 12 failures, one by one

The 12 come from the WP7.1 matrix (`docs/design/phase-2/wp7-1/phase1-1-conflict-matrix.md`), measured at `d1f2100` with the union resolution and an uncommitted merge. A fix is a change that makes the post-integration contract true. **Changing an expected value so that the test passes is not a fix** unless the new value is the reviewed result of that contract. Several pins hide a second problem behind the first failing assertion (rows 6 and 11).

| # | Test | Assertion message observed (trial) | Phase 1.1 change | Phase 2 assumption | Correct post-integration contract | What must change | How to verify after the fix | Label |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `test_adp_evidence_guard.py::test_meta_phase1_prefixes_and_manifest_are_pinned` | `assert (...) == (...)`, "Left contains one more item: 'docs/evidence/phase-1.1/'" (A only; passes in B and C) | added `docs/evidence/phase-1.1/` to the prefix tuple in the audit test | `PHASE1_PREFIXES` is the pinned tuple of the 12 legacy Phase 1 prefixes and grants nothing (WP2b.1) | `PHASE1_PREFIXES` stays exactly the 12 legacy prefixes. Phase 1.1 is not a Phase 1 prefix | Nothing in code or pins. Resolve the textual conflict without adding to the tuple (section 3). This failure is an artifact of the union resolution | passes on B and C | VERIFIED |
| 2 | `test_adp_evidence_guard.py::test_meta_real_tree_has_no_violations` | "Left contains 374 more items, first extra item: ('UNEXPECTED_FILE', 'docs/evidence/phase-1.1/content-quality-hardening/article-revision-manifest.json')" uncommitted; 187 items committed | 187 new files under `docs/evidence/phase-1.1/` | outside `docs/evidence/phase-2/` only the 1540 manifest files may exist (Phase 0/1 freeze) | Phase 0/1 stays frozen; a Phase 1.1 file is accepted only if the Phase 1.1 ledger lists it with the same blob; nothing else is accepted | Guard code (Phase 1.1 regime), a new ledger generated from the approved commit, new pins and tests (`evidence-governance-design.md` sections 3 to 9). Not a manifest edit, not an exclusion | `violations == []` on the integration branch, plus the negative tests of `integration-test-plan.md` section 6 | VERIFIED (failure), INFERENCE (fix) |
| 3 | `test_adp_evidence_guard_strict.py::test_S18_committed_addition_under_a_legacy_prefix[docs/evidence/phase-1.1/]` | `assert any(c == "FROZEN_CHANGED_VS_BASE" and d.endswith(rel) ...)` is False; `UNEXPECTED_FILE` was reported | the prefix added to the tuple creates this parametrization | every prefix in `PHASE1_PREFIXES` is under `docs/evidence/phase-0` or `phase-1`, so a committed addition also shows in the frozen diff | Only the 12 legacy prefixes are parametrized. Phase 1.1 additions are legal appends and get their own tests | Nothing (artifact of row 1). The guard behaves correctly: the frozen diff uses the pathspecs `docs/evidence/phase-0` and `docs/evidence/phase-1`, which match whole path components and not `phase-1.1` | the test id is gone (3383 collected instead of 3384); the new Phase 1.1 tests exist | VERIFIED (no `FROZEN_CHANGED_VS_BASE` for 187 committed Phase 1.1 additions in A-committed) |
| 4 | `test_adp_evidence_guard_strict.py::test_P07_real_tree_strict_check` | same 374 / 187 list as row 2; strict mode, mode FULL, no `STRICT_*` code | same as row 2 | same as row 2 | `ci_acceptable` is true in CI on the integration branch | same as row 2 | `CI=true` and `ADP_EVIDENCE_STRICT=1` runs (`integration-test-plan.md` section 3) | VERIFIED |
| 5 | `test_adp_technical_evidence_audit.py::test_past_evidence_is_byte_identical_to_the_baseline_commit` | A: "evidence guard violations: [('UNEXPECTED_FILE', 'docs/evidence/phase-1.1/...article-revision-manifest.json'), ...]". B: "unexpected new file under docs/evidence: docs/evidence/phase-1.1/content-quality-hardening/article-revision-manifest.json" (the file loop fails before the guard call). C: the guard assertion again | Phase 1.1 allowed its prefix in this test | Phase 2 delegates everything that is not legacy Phase 1 to the guard and pins the guard call (`test_meta_audit_test_keeps_its_checks`) | The audit test skips Phase 1.1 paths and the Phase 1.1 ledger path in both loops, like Phase 2 paths, and the pinned guard call has no violations | Conflict resolution (section 3) and the guard change of row 2 | passes; `test_meta_audit_test_keeps_its_checks` and `test_meta_audit_test_still_exists_and_is_not_skipped` still pass (VERIFIED in trial C with the extra `continue`) | VERIFIED |
| 6 | `test_adp_wp5_analysis.py::test_aidlc_prompt_contract_files_are_byte_identical` | "AssertionError: docs/ops/agentic-analysis-instructions.md", `'d6e3fee37a52...' == 'f3717b5718f9...'` | appended section S (37 lines) to `agentic-analysis-instructions.md`; also changed `docs/ops/scheduled-tasks/run-prompt.md` | the AI-DLC prompt contract is frozen while Phase 2 is developed | The pins equal the Architect-accepted Phase 1.1 versions after a semantic review; `PROMPT_VERSION` stays `agentic-analysis-prompt/v3` or is bumped by a human decision; the AI-DLC golden bundle and record stay unchanged | Pin update of **both** entries of `AIDLC_DOCS`, only after the review in `prompt-contract-migration.md`. Hidden second failure: the loop stops at the first file, and `run-prompt.md` also differs (pinned `46d6077b...`, merged `cc1ca518...`). Updating only the first hash leaves the test red | the test passes; golden tests pass; the review record names both new hashes | VERIFIED (both sha256 values computed on the merged tree) |
| 7 | `test_adp_wp6_audit.py::test_every_script_is_classified_exactly_once` | "At index 26 diff: 'phase1_candidate_r2' != 'phase1_1_artifact_hashes'", "Right contains 7 more items" | 7 new top-level scripts (`scripts/*.py` now 50) | the script set is the audited 43 | Every `scripts/*.py` is classified exactly once in the audit document; the 8 `scripts/_wp9/*.py` are covered by an explicit rule | New audit revision and count, per `script-classification.md` section 5. Raising 43 to 50 without classifying is not a fix | test passes; each new name has a reviewed class | VERIFIED |
| 8 | `test_adp_wp6_audit.py::test_scripts_dir_unchanged_by_wp6` | `assert 'scripts/_wp9...candidates.py' == ''` (output of `git diff --name-only HEAD -- scripts`) | new scripts | WP6 does not edit `scripts/` | unchanged | Nothing. Artifact of the uncommitted merge: it passes when the merge is committed (A-committed, C-committed) | passes on the committed integration branch | VERIFIED |
| 9 | `test_adp_wp6_review_r1.py::test_every_script_is_classified_once_and_matches_the_static_scan` | same list difference as row 7 (`== 43`) | same as row 7 | same as row 7 | classes match the static scan for all 50 | same as row 7, and the scanner rule of row 11 | passes | VERIFIED |
| 10 | `test_adp_wp6_review_r1.py::test_no_script_writes_to_phase_0_and_data_writers_are_known` | "Left contains one more item: 'phase1_1_review_build'" | `phase1_1_review_build.py` reads `data/site-data` and writes to a caller-chosen `--out` | `data_scan_hits` lists every script the data heuristic flags | the scan hit is listed with its reason; `data_writers_verified` stays `["approved_content_register"]` only if review confirms the script never writes `data/` (it refuses `ROOT/data` and `ROOT/docs` in code) | audit meta block; also `script-classification.md` blocker B-1 (`--out .` makes `shutil.rmtree` delete a non-data directory) | passes; B-1 decided | VERIFIED (scan), INFERENCE (review result) |
| 11 | `test_adp_wp6_review_r1.py::test_audit_counts_follow_the_stated_rule` | `(50, 47, 35, 2) == (43, 42, 31, 2)` | 7 scripts, 4 of which write under `docs/evidence/phase-1.1/` | the scanner's `FROZEN` pattern `phase-[01]\b` means Phase 0/1 | Phase 1.1 is append-only, not frozen. With a narrowed pattern the counts are `(50, 47, 31, 2)` | Narrow `FROZEN` in `tests/adp/wp6_script_scan.py` (the `\b` matches between `1` and `.`, so `phase-1.1` counts as frozen) and add a Phase 1.1 class. Writing `(50, 47, 35, 2)` into the test would record 4 Phase 1.1 writers as frozen Phase 0/1 writers, which is false | counts `(50, 47, 31, 2)`; a scanner fixture shows a `phase-1.1` write is not frozen | VERIFIED (scanner output `fixed: [(32, 'phase-1.1')]` for `phase1_1_artifact_hashes`) |
| 12 | `test_adp_wp71_ops.py::test_kiro_task_stays_not_registered_disabled_and_unchanged` | not reproduced: it passes in every trial on `c22d28e`, including the uncommitted one | `run-prompt.md` changed in the same directory | (old) nothing in `docs/ops/scheduled-tasks/` changes | `kiro.json` is unchanged (sha256 and `git status` of that one file) | Nothing more. Fixed on Phase 2 in `0e23de7` | passes | VERIFIED (absent from all failure lists) |

Summary of the attribution (VERIFIED from the trials):

- Artifacts of the uncommitted merge: row 8 (and the 187 `PORCELAIN_PHASE1` items, section 4).
- Artifacts of the union resolution: rows 1 and 3.
- Already fixed on Phase 2: row 12.
- Real integration work: rows 2, 4, 5 (evidence governance), row 6 (prompt contract), rows 7, 9, 10, 11 (script audit). These are the 8 failures of trial C.

None of the 8 comes from a runtime defect in Phase 1.1 or Phase 2 code (INFERENCE: every failing assertion is a pin, a count or the guard's freeze rule; all behavioural tests pass).

## 3. The textual conflict and its resolution

The conflict (VERIFIED, `git diff` of the conflicted file) is one hunk inside `test_past_evidence_is_byte_identical_to_the_baseline_commit`:

- Phase 2 side (`c22d28e`): skips `docs/evidence/phase-2/`, asserts `rel.startswith(PHASE1_PREFIXES)` with the module constant, then calls `evidence_guard.check_evidence(ROOT, manifest["files"], PHASE1_PREFIXES)` and asserts `guard.violations == []`.
- Phase 1.1 side (`8c82fd2`): keeps the old inline tuple of 12 prefixes and appends `"docs/evidence/phase-1.1/"`.

Correct resolution, in two commits on the integration branch:

1. Step 5 (merge commit): take the Phase 2 side verbatim (`git checkout --ours`, because the integration branch starts from Phase 2). Drop Phase 1.1's prefix addition. Do not touch `PHASE1_PREFIXES`. Expected state after the commit: the 8 failures of trial C (INFERENCE from B and C: B fails the audit test in the file loop, C in the guard call; the same 8 tests fail).
2. Step 6 (guard integration commit, together with the guard change and never without it): add a skip for the Phase 1.1 root and the Phase 1.1 ledger path in both loops of the test:

```python
            if rel.startswith("docs/evidence/phase-2/"):
                continue  # governed by evidence_guard (ledger rules), checked once below
            if rel.startswith("docs/evidence/phase-1.1/") or rel == "docs/evidence/ledgers/phase-1.1.json":
                continue  # governed by evidence_guard (phase-1.1 ledger), checked once below
```

and the same two conditions in the `git status --porcelain` loop. The skip alone is not a fix. It is safe only because the guard then checks every Phase 1.1 file (`evidence-governance-design.md`). Committing the skip without the guard change would leave Phase 1.1 evidence unprotected and green.

Why not the union: it puts Phase 1.1 into the list of legacy Phase 1 prefixes, which breaks the pinned constant (row 1), creates a wrong strict test case (row 3) and still fails, because the guard ignores prefixes by design (rows 2, 4, 5). VERIFIED by trial A.

## 4. Why 374 and not 187

The guard reports two different violations for each Phase 1.1 file in an uncommitted merge (VERIFIED by running `check_evidence` with the pinned manifest and frozen entries on the trial tree, both modes):

| State | `UNEXPECTED_FILE` | `PORCELAIN_PHASE1` | Total |
| --- | --- | --- | --- |
| merge staged, not committed | 187 (file walk: not in a manifest, not under phase-2) | 187 (`git status` shows `A ` for each staged Phase 1.1 path, and any status line outside phase-2 is a Phase 1 porcelain violation) | 374 |
| merge committed | 187 | 0 | 187 |

The same 187 paths appear in both lists. No other code appears, no `FROZEN_CHANGED_VS_BASE`, no `PHASE1_COVERAGE_MISMATCH`, mode FULL. The WP7.1 matrix described all 374 as `UNEXPECTED_FILE`. INFERENCE about the cause: pytest prints only "Left contains 374 more items, first extra item: ('UNEXPECTED_FILE', ...)", so the second code is not visible in the summary. Phase 1.1's own document says 159 because it had fewer evidence files at its trial time (VERIFIED, `phase2-compatibility.md`).

Consequence for testing: a trial that is not committed overstates the failures. Every acceptance run of the integration must be on a committed state (`integration-test-plan.md` section 1).

## 5. Formal integration order

Placeholders: `P11_APPROVED` = the Architect-approved Phase 1.1 commit (not assumed to be `8c82fd2`), `M1` = the `main` commit that contains the merged Phase 1.1, `P2_HEAD` = the Phase 2 head accepted for integration (today `c22d28e`), `T11` = `git rev-parse P11_APPROVED:docs/evidence/phase-1.1` (at `8c82fd2` this is `fbc87ef3325470edf9315510c27964e4e98e2514`, VERIFIED).

Roles: **Owner** = the human repository owner (the only person who merges into `main`, ruleset `main-human-gate`). **Architect** = the program's architect role. **Implementer** = the agent or developer doing the step. **Reviewer** = an independent reviewer who did not implement the step. No agent merges into `main`, changes rulesets or pushes a protected branch.

None of the commands below was run. They are for later.

### Step 1. Phase 1.1 development complete

- Entry: Phase 1.1's documents state completion; `final-report.md` section 11 items are resolved or explicitly deferred by the Owner; the Phase 1.1 prerequisites of `evidence-governance-design.md` section 10 are done (no test or script rewrites a committed evidence file; no `.log` entries in the hash list, or the logs are committed in an allowed form).
- Commands:
  ```bash
  git fetch origin
  P11_APPROVED=$(git rev-parse origin/feat/phase1.1-content-quality-hardening)
  git rev-parse "$P11_APPROVED:docs/evidence/phase-1.1"          # T11
  git ls-tree -r "$P11_APPROVED" -- docs/evidence/phase-1.1 | wc -l
  gh api "repos/nobu-13/agentic-dev-pulse/commits/$P11_APPROVED/check-runs" --jq '.check_runs[]|[.name,.conclusion]|@tsv'
  ```
- Exit: `P11_APPROVED`, `T11` and the file count recorded; CI success on `P11_APPROVED`.
- Rollback: none needed (nothing changes).
- Approves: Phase 1.1 owner, confirmed by the Owner.

### Step 2. Architect acceptance of Phase 1.1

- Entry: step 1 exit.
- Commands: read only (`git diff e2aea21 "$P11_APPROVED" --stat`, `git diff e2aea21 "$P11_APPROVED" -- docs/evidence/phase-0 docs/evidence/phase-1` must be empty).
- Exit: an acceptance record (PR #19 comment or review) naming `P11_APPROVED` and `T11`.
- Rollback: withdraw the acceptance before step 3.
- Approves: Architect.

### Step 3. Owner-approved merge of Phase 1.1 into `main`

- Entry: step 2 exit; PR #19 head equals `P11_APPROVED`; PR #19 marked ready for review.
- Commands (Owner, through the GitHub UI or):
  ```bash
  gh api -X PUT repos/nobu-13/agentic-dev-pulse/pulls/19/merge -f merge_method=merge -f sha="$P11_APPROVED"
  git fetch origin && M1=$(git rev-parse origin/main)
  test "$(git rev-parse "$M1:docs/evidence/phase-1.1")" = "$T11"
  git diff --quiet e2aea21 "$M1" -- docs/evidence/phase-0 docs/evidence/phase-1
  ```
- Exit: `origin/main` = `M1`; Phase 1.1 evidence tree id on `main` equals `T11`; Phase 0/1 unchanged; `main` CI green. The `sha` parameter refuses the merge if the head moved. A squash merge also keeps `T11` (tree ids do not depend on the merge method), but a merge commit keeps the reviewed commits (`governance.md`).
- Rollback: `git revert -m 1 "$M1"` on a new branch and a reviewed PR. No force push (the ruleset blocks it).
- Approves: Owner (one approving review is required by the ruleset).
- From here until step 11, Phase 1.1 evidence on `main` has no guard. Interim measures: `evidence-governance-design.md` section 11.

### Step 4. Create the integration branch from the Phase 2 head

- Entry: step 3 exit; PR #18 head equals `P2_HEAD` and its CI is green.
- Commands:
  ```bash
  git fetch origin
  git switch -c integ/phase2-on-main "$P2_HEAD"
  git push -u origin integ/phase2-on-main
  ```
- Exit: branch exists on origin at `P2_HEAD`.
- Rollback: delete the branch (`git push origin --delete integ/phase2-on-main`), with Owner consent.
- Approves: Architect (no Owner approval needed for a non-default branch).

### Step 5. Merge the latest `main`

- Entry: step 4 exit; `origin/main` still `M1` (if it moved, use the new tip and repeat the step 3 checks).
- Commands:
  ```bash
  git merge --no-ff --no-commit origin/main
  git checkout --ours tests/adp/test_adp_technical_evidence_audit.py     # Phase 2 side, section 3
  git add tests/adp/test_adp_technical_evidence_audit.py
  git diff --cached --name-only --diff-filter=U                          # must be empty
  git commit -m "Merge origin/main (Phase 1.1) into integ/phase2-on-main"
  python3 -m pytest -q -rf
  ```
- Exit: the merge commit adds nothing beyond `main`: `git diff "$P2_HEAD" HEAD --name-only` equals `git diff e2aea21 origin/main --name-only` without `tests/adp/test_adp_technical_evidence_audit.py`; pytest fails with exactly the 8 tests of trial C and nothing else. A different failure set stops the procedure.
- Rollback: before push `git merge --abort`; after push `git revert -m 1 HEAD` on the integration branch.
- Approves: Architect reviews the merge commit.

### Step 6. Evidence guard integration

- Entry: step 5 exit; the Owner has chosen the Phase 1.1 regime (append-only ledger, recommended) and the ledger path.
- Work: guard and test changes of `evidence-governance-design.md` section 9; ledger registration of section 5 (generated from `M1`, compared with `T11`); the audit test skip of section 3 above.
- Commands (after implementation):
  ```bash
  python3 scripts/evidence_ledger_register.py --phase phase-1.1 --commit "$M1" --expect-tree "$T11" --out docs/evidence/ledgers/phase-1.1.json
  python3 scripts/evidence_ledger_register.py --verify --phase phase-1.1 --commit "$M1" docs/evidence/ledgers/phase-1.1.json
  ADP_EVIDENCE_STRICT=1 python3 -m pytest -q tests/adp/test_adp_evidence_guard.py tests/adp/test_adp_evidence_guard_strict.py tests/adp/test_adp_technical_evidence_audit.py
  ```
  (`evidence_ledger_register.py` does not exist yet; its name is a proposal.)
- Exit: rows 2, 4 and 5 pass; all new negative tests pass; the strict guard is `ci_acceptable` in CI; the remaining failures are exactly rows 6, 7, 9, 10, 11.
- Rollback: `git revert` of the step 6 commits. Never edit or shorten a ledger in a later commit: the history check would report it, which is intended.
- Approves: Reviewer recomputes the ledger independently; Architect signs the registration; Owner approves because protected paths change (`governance.md`).

### Step 7. Prompt contract update

- Entry: step 6 exit; semantic review of `prompt-contract-migration.md` section 5.1 filled in.
- Work: update both `AIDLC_DOCS` hashes in `tests/adp/test_adp_wp5_analysis.py` to the accepted versions; decide `PROMPT_VERSION`.
- Commands: `sha256sum docs/ops/agentic-analysis-instructions.md docs/ops/scheduled-tasks/run-prompt.md`; `python3 -m pytest -q tests/adp/test_adp_wp5_analysis.py tests/adp/test_adp_wp3_dedupe.py tests/adp/test_adp_wp71_identity.py`.
- Exit: row 6 passes; AI-DLC 34-record golden passes; the review record names both hashes.
- Rollback: `git revert` of the step 7 commit.
- Approves: Architect, plus Owner for a `PROMPT_VERSION` change.

### Step 8. Script audit update

- Entry: step 7 exit; decisions B-1 to B-3 of `script-classification.md` taken.
- Work: new audit revision with the 7 scripts, `_wp9` rule, narrowed `FROZEN` pattern, new counts.
- Commands: `python3 -m pytest -q tests/adp/test_adp_wp6_audit.py tests/adp/test_adp_wp6_review_r1.py`.
- Exit: rows 7, 9, 10, 11 pass with counts `(50, 47, 31, 2)` (INFERENCE from the scan numbers) and the full suite has no failure.
- Rollback: `git revert` of the step 8 commit.
- Approves: Architect.

### Step 9. Full regression

- Entry: step 8 exit, committed and pushed (CI runs on the push).
- Work: `integration-test-plan.md` in full.
- Exit: every acceptance criterion of `integration-test-plan.md` section 10 met, with evidence stored under `docs/evidence/phase-2/<wp>/` and ledger entries.
- Rollback: fix forward on the integration branch; a regression found here sends the work back to the step that owns it.
- Approves: Implementer reports; Reviewer checks the logs.

### Step 10. Independent review

- Entry: step 9 exit.
- Scope: `integration-test-plan.md` section 11.
- Exit: verdict APPROVED, or NEEDS_CHANGES with findings fixed and re-reviewed.
- Approves: Reviewer (not the implementer of steps 5 to 8).

### Step 11. Phase 2 integration acceptance

- Entry: step 10 APPROVED.
- Commands (Owner decides one option):
  ```bash
  # Option 1: fast-forward the PR #18 branch to the integration result (no force: integ is a descendant of P2_HEAD)
  git merge-base --is-ancestor "$P2_HEAD" integ/phase2-on-main && git push origin integ/phase2-on-main:feat/phase2-kiro-information-pipeline
  # Option 2: open a new PR from the integration branch and close PR #18
  gh api repos/nobu-13/agentic-dev-pulse/pulls -f title="Phase 2 integration on main" -f head=integ/phase2-on-main -f base=main -f body="..."
  ```
- Exit: one PR targets `main` with the integrated head and green CI; Architect acceptance recorded. Merging that PR into `main` is a separate Owner action.
- Rollback: Option 1 can be undone only by a force push of the PR #18 branch (Owner only); Option 2 by closing the new PR.
- Approves: Architect accepts; Owner chooses the option and merges.

## 6. Human decisions needed (blockers)

| # | Decision | Blocks | Label |
| --- | --- | --- | --- |
| D1 | Phase 1.1 evidence regime: append-only under its own ledger (recommended) or full freeze with a third manifest | step 6 | open |
| D2 | Ledger path (`docs/evidence/ledgers/phase-1.1.json` recommended) and format (`adp-evidence-ledger/v2`) | step 6 | open |
| D3 | Interim protection of Phase 1.1 evidence on `main` between steps 3 and 11 | step 3 | open |
| D4 | Phase 1.1 prerequisites: the report-only test writes elsewhere; the `.log` entries leave the hash list; no script rewrites registered files | step 1 | open, owned by Phase 1.1 |
| D5 | `PROMPT_VERSION` bump or not for section S | step 7 | open (`prompt-contract-migration.md`) |
| D6 | Script audit rule for Phase 1.1 writers and `_wp9` (B-1 to B-3) | step 8 | open (`script-classification.md`) |
| D7 | Which Phase 1.1 commit is approved (Phase 1.1 is not declared complete) | step 1 | UNKNOWN today |
| D8 | How PR #18 is updated (step 11 option) | step 11 | open |
