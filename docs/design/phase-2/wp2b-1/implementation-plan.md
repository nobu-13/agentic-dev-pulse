# WP2b.1 implementation plan: fail-closed evidence guard

Start HEAD: `70dfe5bd599c0b9cf85fa58b1f1aeb90005d732c` (equal to `origin/feat/phase2-kiro-information-pipeline`, clean tree).
Baseline: `python3 -m pytest -q` gives 1876 passed, 2 skipped, 789 subtests passed.

## Files to change (fixed before implementation)

| File | Change | Reason |
|---|---|---|
| `.github/workflows/build.yml` | `fetch-depth: 0` on `actions/checkout` of the `python` job only | CI run 48971211379 checked out with depth 1, so the ledger history and base comparison only produced warnings. The `site` job, triggers, `permissions` and deploy settings stay as they are. |
| `src/adp/evidence_guard.py` | Strict mode, Phase 0/1 freeze, ledger history over the whole commit graph, direct comparison with the base tip ledger, read errors and manifest validation | Sections 3 to 5 of the WP2b.1 brief. |
| `tests/adp/test_adp_evidence_guard_strict.py` (new) | Negative tests S01 to S32 and S34 to S38, limit test S33, positive tests P01 to P07 (95 cases); S32 is the static workflow test | New tests are kept in a separate file so the WP2b file changes as little as possible. |
| `tests/adp/test_adp_evidence_guard.py` | (1) the helper `check()` and the shallow-clone test pass `strict=False`; (2) two legacy-tolerance expectations are reversed; (3) the frozen ledger pin gets the new WP2b.1 entries (append only); (4) the meta test of the phase-0/1 diff against `origin/main` asserts instead of warning when strict mode is on | (1) keeps the unit tests on the behaviour they describe when CI turns strict mode on; (2) is the bypass the brief orders closed, see below; (3) protects the new evidence without history; (4) missing history must fail in CI. The extended manifest cross-check against `c86e76ae` keeps its warning, see design.md section 2. |
| `docs/evidence/phase-2/ledger.json` | New entries for `wp2b-1/` (append only) | Registration of the WP2b.1 verification evidence. |
| `docs/evidence/phase-2/wp2b-1/` (new) | Verification summary (`.json`, `.md`) | WP2b.1 evidence in the Phase 2 store. |
| `docs/design/phase-2/wp2b-1/` (new) | This plan, `design.md`, `governance.md`, `final-report.md` | Design, governance proposal, report. |
| `docs/design/phase-2/wp1-1/work-packages-v2.md` | One row for WP2b.1 | Keep the WP table current. |

Not changed: `tests/adp/test_adp_technical_evidence_audit.py` (its pinned call now runs strict in CI through the environment), `docs/evidence/phase-0`, `docs/evidence/phase-1`, both phase-1 manifests, `data/`, `sources.json`, `schemas/`, `site/`, `docs/ops/`, the other workflows, repository settings.

## Expectations reversed on purpose

These two WP2b assertions described the legacy allow-list bypass that WP2b.1 section 4 removes. They are reversed, not deleted:

| Test | WP2b expectation | WP2b.1 expectation |
|---|---|---|
| `test_bypass_phase1_allowed_prefixes_stay_allowed` (renamed `..._no_longer_allow_additions`) | a new file under each of the twelve legacy prefixes gives no violation | each one gives `UNEXPECTED_FILE` |
| `test_bypass_porcelain_pure_rules`, line `legacy tolerance` | ` M` on a non-manifest phase-1 path gives no violation | it gives `PORCELAIN_PHASE1` |

No other existing assertion changes.

## Found during implementation

* An untracked `__pycache__/revise_candidates.py.cpython-311.pyc` under `docs/evidence/phase-1/integrated-content-improvement/` (written when
  `scripts/approved_content_register.py` loads `revise_candidates.py.txt`). The freeze would have rejected it. The guard now skips only an
  untracked file matching `__pycache__/<name>.cpython-<n>.pyc`, which mirrors the existing `"__pycache__" not in rel` exclusion of the
  Phase 1 audit test. Reported in `design.md` section 3 for the Architect to confirm.
* An extended manifest without `baseline_commit` skipped the baseline check in the first version (found by S08). Fixed before commit.
