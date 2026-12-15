# Phase 2 isolated integration report (C7.2)

PR #18 was only read: `git fetch origin refs/pull/18/head` into a scratch clone outside this repository. Nothing was committed or pushed to PR #18 and it was not edited. The scratch merge commit exists only in the scratch clone.

## Inputs

| Item | Value |
|---|---|
| PR #18 head (re-read with `gh api` and `git ls-remote`) | `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001`, state open |
| Merge base | `e2aea21c420b76867e6718f86115508d95a11359` |
| Phase 1.1 side of this trial | `68cc24c` (the last commit that changed code in this task; later commits are documents and one script) |
| Integrated tree of this trial | `4c8fe1534e058d8a9415d1572677ea38ab0892e5`. The tree for `23908c31ac32` (documents and one script added) is `3dae1e6533ae86277b2002b0b6ede66d757ade84`, see `regression-report.md` |
| Previous integration patch | retrievable in the repository (`docs/ops/phase-2-integration/phase2-integration-r3-r8-combined-r2.patch.txt`, SHA-256 `92e8be49f4cb2352fdb1ab1535ac24a49c22793a1cf614cdb9940535a9aa983c`), but **it does not apply to the current HEAD** (`git apply --check` fails at `tests/adp/test_adp_semantic_claim.py:154`). The private working area `adp-p11-ops-integration-impl/` is absent, so no other earlier patch exists. The integration was rebuilt from the PR #18 head and this branch |
| Conflict | one, `tests/adp/test_adp_technical_evidence_audit.py`, resolved to the Phase 2 side as in the earlier trial |

Compensating patch: **none was applied.** The 16 failures below need reviewed changes (a re-measurement and an allowlist per H6 plan A), and pins were not simply updated. The merge is reproducible with the steps in `h8-crew-handoff.md`. No patch file is added to the repository because nothing was created; the scratch tree is not committed.

## Results on the integrated tree (Linux, Python 3.11.15, Node 22.24.0)

| Check | Result |
|---|---|
| Python, full | **4834 passed, 16 failed, 2 skipped**, 789 subtests passed (the 2 skips are the allowed local ones; no new unconditional skip) |
| Vitest | 43 files, 756 passed, 8 skipped (GA4 checks, suspended) |
| Astro Check | 107 files, 0 errors, 0 warnings, 0 hints |
| Official build | OK, 19 pages |
| Tree identity inside the merge | `data`, `docs/approvals`, `docs/evidence/phase-0`, `docs/evidence/phase-1`, `docs/evidence/phase-1.1`, `docs/evidence/ledgers` have the same tree hashes as `baseline.json` |

The Phase 1.1 only test counts are in `regression-report.md`.

## The 16 failures (all pin, allowlist or baseline-diff tests; no behavior test of the new code failed)

| Test group | Cause measured | Compensation needed, not a pin update |
|---|---|---|
| `test_adp_wp5_analysis.py` (2 tests: `test_aidlc_prompt_contract_files_are_byte_identical`, `test_hardcoding_audit_is_deterministic_and_pinned`) | the test pins `agentic.py` blob `8f440921...`, `analysis.py` `93d6a7f3...`, `dual.py` `50313ae7...`. Current blobs on this branch: `agentic.py` `b41eb61e...`, `dual.py` `859a7605...` (measured with `git hash-object` at commit `40ba285`; it was `965c8da3...` at `23908c3`; review iteration 1 changed it. Later commits do not touch `src/adp/dual.py`, so the value stays valid; re-measure before the compensation patch), `analysis.py` `aacdbf17...` (unchanged since before Phase 1.1; the earlier table swapped the names and listed `965c8da3` under `analysis.py` and `547cbf56` under `dual.py`, both wrong, corrected after review). The blobs were re-measured with `git hash-object`; the pin table must be measured again when the compensation patch is written Phase 1.1 changed these files (generation stamp, receipt, run binding) | Review the diff of each file against the pinned blob. The prompt-contract meaning must stay as the golden output shows; then re-measure with the reviewed reason. The pinned `agentic.py` SHA is not edited blindly |
| `test_adp_wp6_audit.py`, `test_adp_wp6_review_r1.py` (4 tests) | script classification: counts differ (`(78, 64, 42, 2)` against `(43, 42, 31, 2)`), because Phase 1.1 added scripts (including `receipt_mutation_check.py`, `canonical_candidate_lineage.py`; `audit_unit_reuse_summary.py` adds one more after the measured commit) that the Phase 2 audit has not classified | classify each new script (write construct, frozen paths) in a script-audit addendum, as in the earlier trial |
| `test_adp_wp71_ops.py` (2 tests: Kiro task unchanged, aidlc run state references) | content hash of `docs/ops/scheduled-tasks/*` differs (`6eabd940...` against `e16d429f...`) and the run-state references moved, because the run prompt and definitions changed after the Phase 2 pin (main OPS Hotfix and the generation `prompt-contract-v3-u`) | A reviewed update of the Kiro task fixture through the generation registry; the old generation definitions stay byte-identical |
| `test_adp_evidence_guard.py::test_meta_real_tree_has_no_violations`, `test_adp_evidence_guard_strict.py` (`test_P07`, `test_S32`, `test_S37`) | `UNEXPECTED_FILE` for `docs/evidence/ledgers/phase-1.1.json`, the trust anchor files and Phase 1.1 evidence; `build.yml` differs beyond the fetch-depth lines; the root `conftest.py` is not allowed | This is H6 plan A: the evidence guard needs the Phase 1.1 allowlist, the `build.yml` and `conftest.py` rule from the earlier patch, reviewed again against the current files. Without that, Phase 2's guard rejects Phase 1.1's own evidence |
| `test_adp_technical_evidence_audit.py::test_past_evidence_is_byte_identical_to_the_baseline_commit` | "unexpected new file under docs/evidence: docs/evidence/ledgers/phase-1.1.json" | same allowlist as the evidence guard |
| `test_adp_candidate_lineage.py::test_approved_data_and_registered_evidence_are_unchanged` (a Phase 1.1 test) | the `docs/evidence` tree hash differs from `baseline.json` because PR #18 adds files under `docs/evidence`. The subtrees `phase-0`, `phase-1`, `phase-1.1` and `ledgers` match | expected on the merge; the check needs a Phase 2 aware form (compare the frozen subtrees), a reviewed change |
| `test_adp_semantic_claim.py::test_approved_records_untouched` | same cause (new evidence files) | same |
| `test_adp_ops_integration_negatives.py::test_no_python_module_launches_an_ai_run_so_the_launch_gate_is_the_prompt_order_and_the_exit_codes` | `evidence_guard.py` (new in PR #18) starts git processes through `subprocess`; the allowlist of that test does not list it | a reviewed allowlist entry. The assertion "every call starts git" must stay, so the test does not weaken |

## Impact on the items asked for (C7.2)

| Item | Impact on the integrated tree |
|---|---|
| Receipt, `run-binding.json`, `verification-receipt.json` | PR #18 does not touch `cli.py`, `dual.py`, `run_state.py`, `agentic.py`, `delivery*.py`, `scheduled.py` or `generator_contracts.py` (checked with `git diff --name-only <base> <pr18> -- src`). The 30 receipt tests pass on the merged tree. No conflict |
| `dual-register-run`, Decision-driven flow, `run-targets-verify`, Run State | unchanged by PR #18, receipt enforcement unchanged. Kiro-side `kiro_run_state.py` is separate and does not use the receipt: a Phase 2 run of a Kiro role is **not** receipt bound. This is a gap to decide in Phase 2 |
| `agentic.py` pinned blob SHA | `agentic.py` differs from the Phase 2 pin (table above); needs review, not a pin edit |
| Prompt Contract, Generator Contract | `prompt-contract-v3-u` is CURRENT here; Phase 2 pins from the earlier generations fail (table above). Old generation definitions stay byte-identical |
| Candidate Gate, Revision Provenance, Quality Contract v2 | their tests pass; the candidate lineage test fails only for the `docs/evidence` hash |
| H6, Ledger v2, `evidence_guard` | H6 plan A needs the allowlist (table above). Ledger v2 tests pass |
| H8 browser acceptance | NOT_EXECUTED (`h8-crew-handoff.md`) |

## Limits

- This is a trial and not an integration decision. PR #18 stays unchanged and unmerged.
- The Phase 2 Python test count is 4834 passed with 16 failed; the earlier trial reported all passed with its compensating patch. That is not comparable until the patch is rebuilt.
- Same-principal identity limitation of the branch protection is not solved by anything here.
