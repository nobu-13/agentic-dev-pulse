# WP2b.1 final report

Status: COMPLETE_PENDING_ARCHITECT_REVIEW. WP2 not started. H-1 UNAPPROVED.

## 1. Start HEAD

`70dfe5bd599c0b9cf85fa58b1f1aeb90005d732c`, equal to `origin/feat/phase2-kiro-information-pipeline`, clean tree. `origin/main`:
`e2aea21c420b76867e6718f86115508d95a11359`. Baseline: 1876 passed, 2 skipped, 789 subtests passed.

## 2. Changed files and reasons

| File | Reason |
|---|---|
| `.github/workflows/build.yml` | `fetch-depth: 0` on the `python` job checkout only (2 lines) |
| `src/adp/evidence_guard.py` | strict mode, Phase 0/1 freeze, whole-graph ledger history, base tip comparison, coverage against the merge base, read errors, manifest validation, exact base ref lookup, git environment hardening |
| `tests/adp/test_adp_evidence_guard_strict.py` (new) | S01 to S38, P01 to P07 (95 cases) |
| `tests/adp/test_adp_evidence_guard.py` | `strict=False` pinned for the non-strict unit tests; two WP2b expectations reversed (legacy prefixes, porcelain tolerance); frozen pin extended with 4 new entries; one meta test fails instead of warning in strict mode |
| `docs/evidence/phase-2/ledger.json` | 4 entries appended |
| `docs/evidence/phase-2/wp2b-1/verification-summary{,-r2}.{json,md}` (new) | WP2b.1 evidence, round 1 and round 2 |
| `docs/design/phase-2/wp2b-1/{implementation-plan,design,governance,final-report}.md` (new) | plan, design, governance proposal, this report |
| `docs/design/phase-2/wp1-1/work-packages-v2.md` | WP2b.1 row and dependency line |

Not changed: `tests/adp/test_adp_technical_evidence_audit.py`, `docs/evidence/phase-0/`, `docs/evidence/phase-1/`, both manifests, `data/`,
`sources.json`, `schemas/`, `site/`, `docs/ops/`, `packages/`, `.kiro/`, the other workflows, repository settings.

## 3. CI change

`python` job: `actions/checkout@v6` with `fetch-depth: 0`. `site` job, triggers (`pull_request`, `push`), `permissions: contents: read`
and the deploy workflows are unchanged (S32 pins the rest of the file to the pre-change blob `ea69f4a7`).

## 4. Fail-closed method

`strict_required()` is true for `GITHUB_ACTIONS=true`, `CI=true`/`1` or `ADP_EVIDENCE_STRICT=1`; nothing turns it off. In strict mode,
missing git, `use_git=False`, missing HEAD, a shallow clone, a missing `refs/remotes/origin/main` (exact name, no fallback) and a missing
merge base are violations (`STRICT_*`). In both modes a failing git command or missing object, an invalid ledger anywhere in the graph or
at the base tip, an invalid manifest, a manifest set that differs from the phase-0/1 tree of the merge base, and a file system read error
are violations. Non-strict results that skipped a check are `LIMITED` and never `ci_acceptable`. Details: `design.md` section 2.

## 5. Phase 0/1 freeze

Outside `docs/evidence/phase-2/` only the 1540 manifest-listed files may exist; the twelve legacy prefixes grant nothing. Git status lines
and the diff against the merge base for phase-0/1 must be empty. The only skip is an untracked, git-ignored
`__pycache__/<name>.cpython-<n>.pyc`, mirroring the existing audit-test exclusion (Architect to confirm).
Result: 1540 tracked phase-0/1 files, 0 changed against `70dfe5bd` and against `origin/main`, both manifests and baseline commits unchanged.

## 6. Ledger history

Every parent-to-child edge of `rev-list --parents HEAD <base tip>` is compared, so side-branch changes hidden by a merge are found (the
WP2b first-parent walk missed them). The working ledger must keep every entry of HEAD, the merge base and the base tip
(`LEDGER_BASE_ENTRY_MISSING`). Replace refs, grafts and lazy fetch are disabled for every git call. What remains a repository rule:
history rewritten before the check, the honesty of `main` itself, and combined edits of guard and tests (`design.md` section 4).

## 7. New negative tests (local, default and `GITHUB_ACTIONS=true`)

All pass (95 of 95 cases, 0 failed).

| Group | Tests | Cases |
|---|---|---|
| Fail closed | S01 no git, S02 no git binary, S03 no HEAD, S04 shallow, S05 base missing, S06 no local-main fallback, S07 no merge base, S08 coverage vs merge base (+ baseline not required), S09 invalid past ledger, S10 invalid base-tip ledger, S11 failing git commands, S12 invalid manifest, S13 extended manifest missing, S14 read errors, S15 git disabled, S16 strict env, S17 LIMITED never CI-acceptable | 49 |
| Freeze | S18 committed addition under each legacy prefix, S19 later edit of a post-baseline file, S20 move, S21 untracked file, S22 tracked bytecode, S23 committed edit seen by git | 18 |
| History and base | S24 change and restore, S25 delete and recreate, S26 recreate smaller, S27 side branch hidden by merge, S28 merge drops base entry, S29 stale branch, S30 base-tip sha differs, S31 ledger missing vs base, S34 ref shadowing (4), S35 replace and grafts (2), S36 missing object, S37 no strict downgrade in repo code, S38 fallback is LIMITED | 17 |
| Workflow and limit | S32 workflow pin, S33 rewritten history needs the frozen pin | 2 |
| Positive | P01 to P07 | 9 |

The WP2b tests N1 to N24 (37 cases) and the other 82 WP2b tests still pass. Mutation probe (round 2): 16 mutants, 15 killed; the survivor
is explained in `docs/evidence/phase-2/wp2b-1/verification-summary-r2.md`. The review v2 lookup fix was also checked by a mutant (old lookup:
2 of the 4 S34 cases fail).

## 8. Full regression (local)

| Environment | Result |
|---|---|
| default | 1971 passed, 2 skipped, 789 subtests passed, 0 failed |
| `GITHUB_ACTIONS=true` (strict) | 1971 passed, 2 skipped, 789 subtests passed, 0 failed |

1971 = 1876 existing + 95 new. Existing tests: 0 regressions. Subtests: 789 of 789. Local CI-shape simulations at `f5482a33`: a depth-1
clone fails in strict mode (`STRICT_SHALLOW_REPOSITORY`, `STRICT_BASE_REF_MISSING`); a full clone, a pull-request merge-ref shape and a
push-to-main shape pass.

## 9. GitHub Actions (VERIFIED from the run logs)

Commit `17cc190d27e5a80cc99ea85db240b4a15994e065`:

| Run | Event | Jobs | Checkout | python job result |
|---|---|---|---|---|
| 48982697538 | pull_request | python success, site success | `fetch-depth: 0`, `+refs/heads/*:refs/remotes/origin/*`, tags, merge ref `refs/remotes/pull/18/merge` | 1971 passed, 2 skipped, 789 subtests passed, no warnings |
| 48982693550 | push | python success, site success | `fetch-depth: 0`, same refspecs, branch checkout | 1971 passed, 2 skipped, 789 subtests passed, no warnings |

`GITHUB_ACTIONS=true` in both, so the pinned audit call and P07 ran in strict mode and reached FULL. Before WP2b.1 (run 48971211379) the
same job printed 6 warnings (shallow, base ref, missing history). The run for the commit that adds this report is listed in the PR comment.

## 10. Repository governance

Proposal in `governance.md`, nothing applied. Recommended: required status check `build / python` on `main`; CODEOWNERS for the guard,
its tests, `docs/evidence/` and `.github/` with code-owner review (works for bot-authored PRs; an owner-authored PR would need a bypass,
because a single owner cannot approve their own PR); keep the active `deletion` and `non_fast_forward` rules; optionally a separate CI
step that runs the guard outside pytest.

## 11. Independent review

| Round | Commit | Verdict | Findings |
|---|---|---|---|
| v1 | `f5482a33` | NEEDS_CHANGES | 1 MAJOR (ref shadowing), 5 MINOR, 4 NOTE |
| v2 | `f46241f1` | APPROVED | 0 CRITICAL, 0 MAJOR, 2 MINOR (full-name ref fallback; S37 scan limits), 6 NOTE |
| v3 | `17cc190d` | APPROVED | 0 CRITICAL, 0 MAJOR, 0 MINOR, NOTEs only |

All MAJOR and MINOR findings were fixed in code or, for the S37 limits, stated as a residual risk. Review files are outside the repository
in `.agents/tasks/task-kiro-phase2-wp2b-1/`. This report and the label change in `design.md` section 1 came after v3 and are documentation only.

## 12. Residual risks

1. Combined edits of the guard, its tests, the pins and the workflow are stopped only by review (`governance.md`).
2. S37 catches direct changes of the strict variables only; indirect forms in the pytest process are a review matter.
3. History rewritten before the check, and a symbolic ref or `update-ref` written inside the CI job, are not detectable by the guard.
4. Stale branches and PR re-runs fail with `LEDGER_BASE_ENTRY_MISSING` after `main` gains evidence; an invalid ledger that reaches `main`
   fails every later run until an Architect decides a recovery. Both are fail-closed by design.
5. Operational conflicts with the freeze (`design.md` section 3): `docs/ops/ruleset-recheck.md` still says to record in
   `docs/evidence/phase-1/`; 28 Phase 1 scripts would write into phase-0/1 if re-run (INFERENCE from a grep).
6. Review NOTEs left open: the meta test uses the short name `origin/main`; SHA-1-only object ids (a SHA-256 repository fails closed
   with an unclear message); `full_ref` maps any name with a slash to `refs/remotes/`; the mutation probe script is not committed.
7. The 200-character quote limit is still a review gate, not code. Site tests and the Astro build ran in CI (`site` job success) but not
   locally (`site/node_modules` absent, no package install).

## 13. Final HEAD

The commit that adds this report on top of `17cc190d27e5a80cc99ea85db240b4a15994e065`; its SHA is given in the PR comment, because a
commit cannot name its own hash.

## 14. Production impact

None. `main` was not pushed, merged or deployed. `data/`, AI-DLC IDs and URLs, `sources.json`, the scheduled task definitions and the
repository settings are unchanged. The daily AI-DLC delivery writes only `data/` and `evidence/` (`src/adp/delivery.py:16`), so the
freeze does not affect it. No source was enabled or fetched; network use was limited to read-only `gh api` calls and the branch push.

## 15. WP2 start

Technically possible: the strict guard runs and passes in CI on this branch. Human decisions before WP2:

1. Accept the `__pycache__` bytecode skip, or require `PYTHONDONTWRITEBYTECODE` instead.
2. Retarget `docs/ops/ruleset-recheck.md` (and any re-run of Phase 1 scripts) to `docs/evidence/phase-2/<wp>/`.
3. Apply, or not, the governance proposal (required check, CODEOWNERS with code-owner review).
4. Decide whether a separate CI step should run the guard outside pytest (one more `build.yml` change).
