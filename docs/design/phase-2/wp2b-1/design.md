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
`main-human-gate` restricts (`governance.md`). VERIFIED for the ruleset content (read-only `gh api`), INFERENCE for the trust argument.

Review fixes to the trust in git itself:

* The base is looked up with `git show-ref --verify` on the exact name `refs/remotes/origin/main`. For a short name, a tag or branch called
  `origin/main` takes precedence over the remote tracking ref (VERIFIED, S34). For a missing full name, `rev-parse` would still try
  `refs/tags/refs/remotes/origin/main` (VERIFIED, S34 lookalike case, review v2 finding 1). With `fetch-depth: 0` the checkout fetches
  `+refs/tags/*:refs/tags/*`, so a pushed tag does reach CI (VERIFIED in the log of run 48982693550).
* Every git call runs with `GIT_NO_REPLACE_OBJECTS=1`, `GIT_GRAFT_FILE=/dev/null` and `GIT_NO_LAZY_FETCH=1`, and without inherited
  `GIT_OBJECT_DIRECTORY`, `GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_REPLACE_REF_BASE`, `GIT_NAMESPACE`. Replace refs and grafts no longer
  hide a commit from the graph walk (VERIFIED, S35). That a partial clone fetches nothing over the network is INFERENCE from
  `GIT_NO_LAZY_FETCH`; review v2 observed `GIT_COMMAND_FAILED` on a `blob:none` clone, which S36 does not cover.
* A missing object is not read as "no ledger": every `missing` answer of `cat-file --batch-check` is resolved with `ls-tree`, and a
  missing commit, tree or ledger blob is `GIT_COMMAND_FAILED` (VERIFIED, S36 for a deleted loose blob).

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
| required base ref missing | `STRICT_BASE_REF_MISSING` | warning, LIMITED; a fallback to the next ref (local `main`) is also LIMITED (S38) |
| no merge base | `STRICT_HISTORY_INCOMPLETE` | warning, LIMITED |
| the two manifests together differ from the phase-0/1 tree of the merge base (path missing, extra path, other blob) | `PHASE1_COVERAGE_MISMATCH` | same |
| extended manifest file absent | `PHASE1_EXT_MISSING` (also `UNEXPECTED_FILE` for every uncovered file) | `UNEXPECTED_FILE` for every uncovered file |
| a git command fails (`rev-parse`, `merge-base`, `diff`, `rev-list`, `cat-file`, `ls-tree`, `ls-files`, `status`), or an object is missing | `GIT_COMMAND_FAILED` | same |
| a ledger anywhere in the graph or at the base tip is invalid | `LEDGER_HISTORY_INVALID` | same (WP2b: warning) |
| manifest empty, not an object, bad path or bad sha | `MANIFEST_INVALID` | same |
| `lstat`, `os.walk` or read error | `FS_READ_ERROR` | same (WP2b: `os.walk` errors and `lstat` errors were skipped silently) |

`Result.mode` is `FULL` or `LIMITED`, `Result.ci_acceptable` is true only for strict, FULL and no violation. A LIMITED local run is never
a CI acceptance (S17). Test P07 asserts `ci_acceptable` on the real tree whenever `strict_required()` is true.

The baseline commit named in the extended manifest (`c86e76ae`, branch only) is no longer required (review v1 finding 5). The guard
instead checks that both manifests together equal the phase-0/1 tree of the merge base (S08). That needs only the merge base, so a squash
or rebase merge of PR #18 does not break strict CI. The meta test that compares with `c86e76ae` itself still warns when that commit is gone.

Strict mode reads `os.environ` inside the pytest process, so code in the same process could switch it off. S37 is a text scan: it fails
if a `conftest.py` exists on the test paths, and it catches the direct forms (`os.environ.pop`, `del os.environ[...]`,
`os.environ[...] =`, `putenv`, `unsetenv`, `patch.dict(os.environ ...)`, a literal strict variable in `setenv`/`delenv` outside the
strict test file). It does not catch indirect forms (`from os import environ`, `__delitem__`, `|=`, a variable key, rebinding
`strict_required`), as review v2 showed. Those remain a review matter. A separate workflow step that runs the guard outside pytest would
remove the dependency on the test process; it is proposed, not implemented, because it is more than the minimal `build.yml` change of
this WP.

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
| `_blob_at` returned None both for "absent" and "git failed" | A failing `cat-file` or a missing object looked like "no ledger" | `cat-file --batch-check` failures are `GIT_COMMAND_FAILED` (S11). It prints `missing` for an absent path and for a missing object alike, so each `missing` is resolved with `ls-tree` (S36). `_blob_at` was removed |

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
| Manifests cover exactly the phase-0/1 tree of the merge base | Implementation, independent of the branch-only commit `c86e76ae` | S08 |
| Git answers are not altered by replace refs, grafts, a shadowing tag or branch, or missing objects | Implementation | S34, S35, S36 |
| No code in the pytest process switches strict mode off | Partly: S37 catches direct forms only; indirect forms and a combined edit of S37 are a review matter | S37, `governance.md` |
| A pull request re-run after `main` gained a ledger entry | Fails with `LEDGER_BASE_ENTRY_MISSING` until the merge ref is rebuilt (update the branch). An invalid ledger that reaches `main` fails every later run until an Architect decides a recovery. Both are fail-closed by design | INFERENCE (follows from S29 and S10) |

## 5. Tests

* WP2b tests kept: N1 to N24 (37 cases), bypass, positive and meta tests. Changes: `check()` pins `strict=False`; the shallow test passes
  `strict=False`; two expectations are reversed (implementation plan); one meta test (phase-0/1 diff against `origin/main`) fails instead
  of warning when strict mode is on.
* New: `tests/adp/test_adp_evidence_guard_strict.py`, S01 to S38 negative and limit tests and P01 to P07 positive tests (95 cases after review v2).
* Mutation probe (not committed, results in `docs/evidence/phase-2/wp2b-1/`): 16 mutants, each weakening one protection. 15 were killed.
  The survivor removes the strict-only restriction to `origin/main`; it survives because S06 and S05 now also fail through the
  non-strict fallback being LIMITED, which strict mode turns into the same `STRICT_BASE_REF_MISSING` code. The protection holds either
  way; the restriction is kept as defence in depth. VERIFIED locally.
