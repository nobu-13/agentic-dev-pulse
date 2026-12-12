# WP7 final regression

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED. All runs VERIFIED on commit `da62e90` (2026-12-11 23:55Z to 23:58Z), local sandbox, Python 3.11, Node 22. The final evidence commit adds only documents and `artifact-sha256.txt`; Python was re-run after it (last row).

| Check | Result | Earlier baseline | Note |
|---|---|---|---|
| `python3 -m pytest -q` | 1752 passed, 2 skipped, 789 subtests | 1715 passed, 1 skipped | +37 passing tests from the new `test_adp_approved_content_registration.py` (38 tests, 1 skipped until the artifact list exists); skips: `test_adp_backfill_wp6_evidence` (input bundles not committed, pre-existing) and the artifact-hash test (file written in the final commit) |
| `npx vitest --run` | 26 files, 381 passed | 370 passed | +10 `approved-contract.test.ts`, +1 `build.test.ts` |
| `npx astro check` | 0 errors, 0 warnings, 0 hints | 0 errors | `ASTRO_TELEMETRY_DISABLED=1 HOME=/tmp` (telemetry config path not writable otherwise) |
| `npm run build` (default data) | 19 pages, exit 0 | success | |
| Official build (`ADP_REQUIRE_PUBLISHED=1`) | 83 pages, exit 0, twice | n/a | `production-build-results.md` |
| `publish-check` on `data/` | PASSED | refused all 34 (`NO_HUMAN_REVIEW`) | expected change: 34 approved records registered |
| Publication Gate verification and 21 negative cases | all refused as expected | n/a | `publication-gate-results.json` |
| `integrated_review_package.py --check` | stale files: none | none | |
| `integrated_wp7_verify.py --check`, `final_publication_verify.py --check` | unchanged, no problems | same | |
| `approved_content_bind/register/gate_verify.py --check` | up to date, BOUND, byte-equal | n/a | |
| `git diff --check cbbaa0a HEAD` | clean | clean | |
| Past evidence | `git diff --name-status cbbaa0a HEAD -- docs/evidence`: only `A` (added) files, all in `approved-content-registration/` | | `test_past_evidence_is_byte_identical_to_the_baseline_commit` PASS |

## Existing tests whose assertion changed (reviewed, intent kept)

The earlier phase asserted "nothing is approved, `data/site-data` does not exist". That state ended with this registration. Each assertion now reads "absent, or exactly the PR #16 approved registration" (`registered_approval_only()` in `tests/adp/adp_helpers.py`: every item carries the PR #16 `approval_ref` and the set equals the approval manifest). Any other content still fails.

- `tests/adp/test_adp_candidate_r2.py::test_nothing_in_r2_is_approved_and_no_site_data_exists`
- `tests/adp/test_adp_closure_review_package.py::test_nothing_is_approved_and_no_em_dash_and_no_site_data`
- `tests/adp/test_adp_source_registry_reingest.py::test_nothing_was_written_to_site_data_and_no_human_approval`
- `tests/adp/test_adp_technical_evidence_audit.py::test_nothing_is_approved_or_published`
- `tests/adp/test_adp_metadata_only_publication.py::test_cli_publish_check_rejects_unapproved_and_accepts_nothing_for_the_repo` (repository `publish-check` now 0 for exactly the approved registration, else 1)
- `tests/adp/test_adp_publish_check.py::test_cli_exit_codes` (same)
- `site/tests/build.test.ts` "ADP_REQUIRE_PUBLISHED=1 refuses preview data": now names the preview data explicitly (it passed before only because `data/site-data` was missing); a new case keeps the missing-directory refusal.

No test was deleted. The earlier PUBLISHED-contract tests are unchanged and pass.

## New evidence directory and existing evidence checks

- `scripts/integrated_wp7_verify.py` `earlier_hashes()` skips `approved-content-registration/` like `final-publication-readiness/` (later evidence repeats the approved digests by design; the check asks whether a digest appeared in *earlier* evidence).
- `test_past_evidence_is_byte_identical_to_the_baseline_commit` allows new files in this directory (additions only; pinned past files are still compared).
- The new directory itself is checked by `test_adp_approved_content_registration.py`: reproducibility of manifest, registration and gate results (`--check`), per-record proofs, approval comment body hash and marker equality, data set equal to the manifest, and `artifact-sha256.txt` over every file of the directory.
