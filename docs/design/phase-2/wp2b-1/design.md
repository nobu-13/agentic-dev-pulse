# WP2b.1 design: fail-closed evidence guard, Phase 0/1 freeze, ledger history

Status: IMPLEMENTED_PENDING_ARCHITECT_REVIEW. H-1 stays UNAPPROVED. No source, task or setting changed.

Labels: VERIFIED (observed in code, a test or a CI log), INFERENCE (reasoned, not observed), UNKNOWN, NOT_EXECUTED.

## 1. CI checkout

| Item | Before | After | Label |
|---|---|---|---|
| `python` job checkout | `actions/checkout@v6`, default depth 1 | `with: fetch-depth: 0` | VERIFIED (`.github/workflows/build.yml`, test S32) |
| `site` job, triggers, `permissions: contents: read`, other workflows | unchanged | unchanged | VERIFIED (S32 pins the pre-change blob `ea69f4a7` minus the two added lines; `test_adp_automation.py` passes) |
| Guard result in CI | warnings: shallow, base ref missing, baseline history missing (run 48971211379) | strict mode, those become violations | VERIFIED for the old run log; the new run is reported in `final-report.md` |

Execution shapes of `build.yml` (`on: pull_request` and `on: push`, no branch filter):

| Shape | HEAD in CI | Trusted base | Notes |
|---|---|---|---|
| `pull_request` | `refs/remotes/pull/<n>/merge`, a merge commit whose first parent is the base tip | `origin/main`, fetched from GitHub by the checkout (with depth 0 it fetches `refs/heads/*`) | The whole graph walk covers both parents, so the PR commits are checked edge by edge. |
| `push` of a branch | the pushed branch tip | `origin/main` | A branch behind `origin/main` whose ledger lacks a newer base entry fails with `LEDGER_BASE_ENTRY_MISSING` until it takes the base (S29). |
| `push` to `main` after a merge | `main` = `origin/main` | `origin/main` | The merge base equals HEAD, the graph walk still checks every edge (P05). |

Strict mode trusts only `base_refs[0]` (`origin/main`). A local `main` is not a fallback in strict mode (S06), because nothing proves a local
branch matches GitHub. In CI `origin/main` comes from GitHub at checkout time, so moving it needs a push to `main`, which the ruleset
`main-human-gate` restricts (section 6). VERIFIED for the ruleset content (read-only `gh api`), INFERENCE for the trust argument.

## 2. Strict mode (fail closed)

`check_evidence(..., strict=None)` resolves through `strict_required()`: on when `GITHUB_ACTIONS=true`, `CI=true`/`1` or
`ADP_EVIDENCE_STRICT=1`. No value switches it off (S16). The pinned call in `test_adp_technical_evidence_audit.py` is unchanged and runs
strict in CI through the environment.

| Condition | Strict mode | Non-strict (local) |
|---|---|---|
| git missing, or `root` is not a work tree top | `STRICT_GIT_UNAVAILABLE` | warning, `mode = LIMITED` |
| caller passes `use_git=False` | `STRICT_GIT_DISABLED` | warning, LIMITED |
| HEAD missing | `STRICT_HEAD_UNAVAILABLE` | warning, LIMITED |
| shallow repository | `STRICT_SHALLOW_REPOSITORY` | warning, LIMITED |
| required base ref missing | `STRICT_BASE_REF_MISSING` | warning, LIMITED (falls back to the next ref) |
| no merge base, or the extended manifest baseline commit missing, empty or not a sha | `STRICT_HISTORY_INCOMPLETE` | warning, LIMITED |
| extended manifest file absent | `PHASE1_EXT_MISSING` (also `UNEXPECTED_FILE` for every uncovered file) | `UNEXPECTED_FILE` for every uncovered file |
| a git command fails (`rev-parse`, `merge-base`, `diff`, `rev-list`, `cat-file`, `ls-files`, `status`) | `GIT_COMMAND_FAILED` | same |
| a ledger anywhere in the graph or at the base tip is invalid | `LEDGER_HISTORY_INVALID` | same (WP2b: warning) |
| manifest empty, not an object, bad path or bad sha | `MANIFEST_INVALID` | same |
| `lstat`, `os.walk` or read error | `FS_READ_ERROR` | same (WP2b: `os.walk` errors and `lstat` errors were skipped silently) |

`Result.mode` is `FULL` or `LIMITED`, `Result.ci_acceptable` is true only for strict, FULL and no violation. A LIMITED local run is never
a CI acceptance (S17). Test P07 asserts `ci_acceptable` on the real tree whenever `strict_required()` is true.

## 3. Phase 0/1 freeze

WP2b allowed new files under the twelve legacy prefixes of `PHASE1_PREFIXES`, and a file added there after the baseline could be edited
later. WP2b.1 closes this:

* Outside `docs/evidence/phase-2/`, only files listed in `past-evidence-manifest.json` (194) or `phase1-extended-manifest.json` (1346) may
  exist. Anything else is `UNEXPECTED_FILE`, tracked or not (S18, S19, S21). `phase1_prefixes` grants nothing.
* `git status` lines for any path outside phase-2 are `PORCELAIN_PHASE1` (S21, reversed WP2b expectation in `test_bypass_porcelain_pure_rules`).
* `git diff --name-status --no-renames <merge base> -- docs/evidence/phase-0 docs/evidence/phase-1` must be empty, so committed
  additions, edits, deletions, moves and mode changes are seen by git as well (`FROZEN_CHANGED_VS_BASE`, S18, S20, S23).
* The 1540 protected files, both manifests and the baseline commits are unchanged (VERIFIED: `git diff 70dfe5bd -- docs/evidence/phase-0 docs/evidence/phase-1` is empty).

The existing audit test still allows the twelve prefixes in its own loop. It is not edited; the guard it calls is stricter, so the test
fails on such a file through its `assert guard.violations == []` (VERIFIED: the guard rejects such files in S18 and in the reversed
WP2b test; INFERENCE that the audit test then fails, since it asserts no guard violation).

### Conflicts with existing operation (reported, no exception created except the one below)

| Finding | Effect of the freeze | Label | Needed decision |
|---|---|---|---|
| `scripts/approved_content_register.py:74` loads `revise_candidates.py.txt` from `docs/evidence/phase-1/integrated-content-improvement/`, and CPython writes `__pycache__/*.pyc` next to it | Without handling, the local test run fails on that untracked cache file | VERIFIED (file found in this clone) | The guard skips a file only if it matches `__pycache__/<name>.cpython-<n>.pyc` and is untracked (git-ignored by `.gitignore`). A tracked one is `UNEXPECTED_FILE` (S22). This mirrors the existing `"__pycache__" not in rel` exclusion of the Phase 1 audit test; it is not a new allowance for evidence. Architect to confirm. |
| `docs/ops/ruleset-recheck.md` says to record the recheck results "in `docs/evidence/phase-1/`" | A new record there now fails CI | VERIFIED (text) | Change the runbook to `docs/evidence/phase-2/<wp>/` with a ledger entry. `docs/ops/` is outside the WP2b.1 scope, so it is not edited. |
| 28 scripts under `scripts/` reference phase-0/1 evidence paths and contain file writes (for example `approved_content_*.py`, `integrated_review_package.py`, `recovery_*.py`) | Re-running one that writes into phase-0/1 now fails CI | INFERENCE (grep heuristic, not each script traced) | Treat them as frozen Phase 1 tools, or retarget outputs to phase-2. |
| Daily AI-DLC delivery (`adp.cli deliver`) | None: it writes only `data/` and top-level `evidence/` (`src/adp/delivery.py:16`), not `docs/evidence` | VERIFIED | None |

## 4. Ledger history

### Audit of the WP2b `_history_checks`

| Gap | Effect | Fixed by |
|---|---|---|
| History walk was `rev-list --first-parent HEAD -- ledger` | Commits reached only through a second parent were never compared. In a PR merge ref the PR commits are all second-parent commits. | Walk of the whole graph `rev-list --parents HEAD <base tip>`, every parent to child edge (S27) |
| Base comparison only against the merge base | An entry added on the base after the branch point could be dropped by a merge resolution without a finding | Direct comparison with the base tip ledger, `LEDGER_BASE_ENTRY_MISSING` and `LEDGER_ENTRY_CHANGED (base tip ...)` (S28, S29, S30, S31) |
| Unparseable ledger at HEAD, base or in history was a warning | A broken past ledger passed | `LEDGER_HISTORY_INVALID` in both modes (S09, S10) |
| Shallow clone, missing base, missing HEAD were warnings | CI passed without history | Strict mode (section 2) |
| `_blob_at` returned None both for "absent" and "git failed" | A failing `cat-file` looked like "no ledger" | `cat-file --batch-check` gives absent and failure apart; failure is `GIT_COMMAND_FAILED` (S11) |

### What the implementation guarantees and what it does not

| Property | Guarantee | Where |
|---|---|---|
| No ledger entry removed or changed on any commit edge reachable from HEAD and the base tip | Implementation | S24, S26, S27 |
| No ledger deleted and recreated across commits | Implementation | S25 |
| Every ledger version in that graph parses | Implementation | S09, S10 |
| Working ledger keeps every entry of HEAD, the merge base and the base tip | Implementation | S28 to S31, N11, N14 |
| Phase-0/1 unchanged against the merge base and against both manifests | Implementation | S18 to S23, N1 to N5 |
| CI has full history and a base ref | Implementation (strict) plus the workflow file | S04, S05, S32 |
| History rewritten or force pushed before the check | Not detectable from git alone. Pinned frozen entries still catch removals of pinned entries (S33). | Repository rules: block force push and deletion on `main` (active today) |
| The base ref itself is honest | Trusted only because CI fetches it from GitHub and `main` needs a reviewed PR | Repository rules |
| Guard, tests, pins, manifests and workflow edited together in one PR | Not detectable by the code it edits | Review, CODEOWNERS, required checks (`governance.md`) |
| Merge method keeps the extended manifest baseline commit `c86e76ae` reachable | Strict CI fails (`STRICT_HISTORY_INCOMPLETE`) once the commit is gone, for example after a squash or rebase merge and deletion of the branch | Repository rule: allow merge commits only for this PR (INFERENCE; human decision) |

## 5. Tests

* WP2b tests kept: N1 to N24 (37 cases), bypass, positive and meta tests. Changes: `check()` pins `strict=False`; the shallow test passes
  `strict=False`; the fixture baseline is a real commit; two expectations are reversed (implementation plan); two meta tests fail instead
  of warning when strict mode is on.
* New: `tests/adp/test_adp_evidence_guard_strict.py`, S01 to S33 negative and limit tests and P01 to P07 positive tests (87 cases).
* Mutation probe (not committed): 12 mutants, each weakening one protection (strict escalation, freeze, graph walk, base tip, invalid
  ledger, read errors, local-main fallback, frozen diff, empty manifest, missing baseline, porcelain tolerance, strict opt-out). All 12
  were killed by at least one test. VERIFIED locally.
