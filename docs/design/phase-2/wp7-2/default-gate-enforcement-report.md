# Default Gate Enforcement Report (WP7.2 completion, Track A)

Status: implemented and tested locally on `feat/phase2-kiro-information-pipeline`. H-1 is UNAPPROVED, WP8 is NOT_APPROVED, PR #18 is Draft. Nothing here is a publication or an approval.

## 1. Audit of the preview paths

| Path | Before | After |
| --- | --- | --- |
| `kiro_dryrun._step15` | the only writer of `preview/<run_id>/kiro-view.synthetic.json`; with `strict_preview` off it accepted a REVIEW verdict if the binding held | calls `_write_preview`, which runs `_authorize_preview` right before the write |
| `run_dry` | `strict_preview=False` by default: REVIEW continued to analysis and wrote a preview | strict always; `strict_preview=False` raises `DryRunError STRICT_PREVIEW_REQUIRED`; `True` is accepted and changes nothing |
| `run_publication_candidate` | forced `strict_preview=True` | thin alias of `run_dry` |
| CLI `main` | `--strict-preview` was an opt-in flag | the flag is accepted for compatibility and has no effect; there is no flag that skips the gate; exit code 1 and no preview on REVIEW |
| `kiro_view.build_view` | pure, no file write | unchanged |
| `_Run.write` | wrote any relative path | refuses a `preview/` path unless `_write_preview` has authorized it (`PREVIEW_WRITE_UNAUTHORIZED`) |

## 2. The enforcement mechanism

Two functions in `src/adp/kiro_dryrun.py`, kept separate from the step bodies so later features can edit the steps without touching them.

- `_enforce_gate(r, res, files, step)` is called at step 11 right after the real gate ran. It uses `kiro_review.preview_eligibility`: only the verdict PASS continues. REVIEW is `GATE_REVIEW_REFUSED`, BLOCK is `GATE_BLOCK`, any other verdict string is `GATE_VERDICT_UNKNOWN`, a missing or malformed result is `GATE_MISSING`. `PARTIAL_SCOPE_DECLARED` is not read, so it never exempts. A refusal writes a private Human Review Package and raises `_Stop` (no analysis, no preview).
- `_authorize_preview(r)` runs inside `_write_preview`, the only preview writer, immediately before the write. It re-reads the gate artifacts from disk and checks, through `KR.authorize_preview`: PASS verdict; artifact hashes of the gate run directory (`ARTIFACT_HASH_MISMATCH`); the manifest hash read back from `runs/<run_id>/input-manifest.json` after `verify_manifest` (`EVIDENCE_MISMATCH`); the prompt generation (`PROMPT_GENERATION_MISMATCH`); registry fingerprint and permission state; validity window (`GATE_STALE`); and that `runs/<run_id>/gate-result.json` on disk equals the result held in memory (`GATE_RESULT_MISMATCH`). A missing gate is `GATE_MISSING`. `authorize_preview` already turns any exception inside the binding check into `BINDING_MALFORMED`, so an error never becomes a preview, and no `except` block in the new code ignores a refusal.

On REVIEW or BLOCK the run still writes `runs/<run_id>/gate-result.json`, the gate-run directory, `evidence/<run_id>.<n>.json` and `private-review/<run_id>/human-review-package.json` (schema `adp-kiro-human-review-package/v1`, state `PENDING_HUMAN_REVIEW`, `private: true`, `publishable: false`, no approval fields). The package is a different directory, schema and state from the preview (`adp-kiro-view/v1`, SYNTHETIC) and is never site data. A PASS run also writes the package as the human review checklist (verdict PASS, no refusal codes), which keeps the WP7.2 test 01 expectation.

## 3. Changed WP7.1 / WP7.2 test expectations

No test was deleted, skipped or weakened. Each test below asserted the old contract that a REVIEW verdict still produced a preview from `run_dry`. The shared fixture now reaches PASS through the real gate (see `release-status-verification.md`), so REVIEW inputs use the fixture variant `review_fx` (same fixture, release statements removed; `tests/adp/kiro_release_fx.py`).

| Test | Before | After | Reason | Alternate verification |
| --- | --- | --- | --- | --- |
| `test_adp_wp72_e2e.py::test_22_...` | candidate path on the shared fixture expected REVIEW and refusal | same assertions, input is `review_fx` | the shared fixture is PASS now | `test_adp_wp72_completion.py` e2 and a1 |
| `test_adp_wp72_e2e.py::test_22b_the_legacy_default_of_run_dry_is_unchanged_and_documented` (renamed `test_22b_run_dry_default_now_refuses_review_like_the_candidate_path`) | `run_dry` default on a REVIEW gate completed with a preview (recorded as residual risk) | outcome REFUSED, code GATE_REVIEW_REFUSED, no preview | the residual risk is closed | a1, a11 |
| `test_adp_wp72_e2e.py::test_26_...` | package from the candidate path on the shared fixture | same assertions on `review_fx` | shared fixture is PASS | a8 |
| `test_adp_wp72_review.py::test_strict_preview_refuses_review_...` | shared fixture produced REVIEW | same assertions on `review_fx` | as above | e2 |
| `test_adp_wp72_review.py::test_default_run_keeps_the_legacy_review_behaviour_and_still_writes_a_package` (renamed `test_default_run_refuses_review_and_still_writes_a_private_package`) | default run COMPLETED with a preview and a package | default run REFUSED, no preview, package still private and pending | strict default | a1, a8 |
| `test_adp_wp72_review_fixes.py::test_default_mode_package_note_does_not_claim_the_preview_was_refused` (renamed `test_default_run_package_note_states_the_refusal`) | note said `strict_preview is off`, no refusal | note states that no analysis and no preview were produced | the default is strict | a8 |
| `test_adp_wp72_review_fixes.py::test_default_mode_package_lists_no_refusal_code_and_strict_mode_does` (renamed `test_default_and_strict_mode_package_list_the_refusal_code`) | default listed no refusal code | default and strict list `GATE_REVIEW_REFUSED` | as above | a8 |
| `test_adp_wp72_review_fixes.py::test_strict_mode_package_note_still_states_the_refusal` | shared fixture | `review_fx`, same assertion | shared fixture is PASS | e2 |
| `test_adp_extensibility.py::test_kiro_name_appears_only_in_the_reviewed_files` | allow list without `kiro_release.py` | allow list includes it | new reviewed Kiro module | the same test |

Fixture change: every entry of `tests/adp/fixtures/kiro_synthetic/e2e/bodies/{base,updated,added}/*` now ends with the sentence `Release status: stable.` (an invented statement in invented data). All 17-step WP7.1 E2E tests pass unchanged on it.

## 4. New tests

`tests/adp/test_adp_wp72_completion.py` (45 cases), no gate substitution for the PASS path: a1 (REVIEW, BLOCK, UNKNOWN, wrong case, empty, None and list verdicts on both entry points; these patch the gate to a verdict it cannot produce here, which proves the refusal only), a2 missing gate, a3 missing, forged and stale binding, a4 gate result file changed, a5 exception in the binding check, a6 the preview writer cannot be reached without authorization, a7 `PARTIAL_SCOPE_DECLARED` never exempts, a8 diagnostics and private package on refusal, a9 no reuse of an earlier run's gate, a10 no opt-out, a11 CLI (exit 0 with preview on PASS, exit 1 and no preview on REVIEW, with and without `--strict-preview`, no `--publish`), a12 gate severity and `prerelease_policy` unchanged.

## 5. Mutation check (this feature)

Each mutation was applied to `kiro_dryrun.py` alone and the three WP7.2 test files were run; all were detected, then the file was restored.

| Mutation | Result |
| --- | --- |
| `_enforce_gate` never refuses | 34 failed |
| `_authorize_preview` does not raise on a binding code | 14 failed |
| `strict_preview=False` accepted | 2 failed |
| contradiction overlay removed | 1 failed |
| gate result on disk not compared | 1 failed |

The existing 19 mutations in `docs/evidence/phase-2/wp7-2/kiro_mutation_check.py.txt` are registered evidence and were not edited.

## 6. Limits

The PASS path is proven on synthetic fixtures with the real gate. It is not an approval, H-1 and WP8 are unchanged, and the preview stays SYNTHETIC. The 95 point criterion and the AI-DLC gate semantics are untouched (`gate.py` and `kiro_scope.run_gate_scoped` are not edited).
