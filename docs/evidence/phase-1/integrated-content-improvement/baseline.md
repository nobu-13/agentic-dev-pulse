# Integrated Content Improvement: baseline (FEAT-001 / WP1 start)

Base commit: 4fbc8ef (branch feat/phase1-autonomous-mvp). Python 3.11, pytest 9.

## Test baseline

Command: `python3 -m pytest -q` (pytest.ini: testpaths scripts/poc-04d/tests tests, pythonpath src).

| Measure | Before this change | After the allowlist fix below |
|---|---|---|
| Passed | 1630 | 1631 |
| Failed | 1 | 0 |
| Skipped | 2 | 2 |
| Subtests passed | 789 | 789 |
| Duration | 27.5 s | about 28 s |

The one failure at 4fbc8ef was `tests/adp/test_adp_technical_evidence_audit.py::test_past_evidence_is_byte_identical_to_the_baseline_commit`.
Cause: the test allows new files under docs/evidence only in a fixed list of directories, and the earlier commit that added
`docs/evidence/phase-1/independent-content-review/` did not extend the list. No past evidence file changed.
Fix: the list now also contains `independent-content-review/` and `integrated-content-improvement/`. The manifest check of the existing
past-evidence blobs is untouched, so modification or deletion of past evidence is still detected.

## Start conditions

- Past evidence is immutable; all new output goes to docs/evidence/phase-1/integrated-content-improvement/.
- No external LLM API, no AWS resources, no push, no HUMAN_APPROVED, no data/site-data registration, no Publication Gate relaxation.
- 34 candidates are retained (10 Tag-only, 7 Metadata-only, 27 analyzed as counted by the planner). No unconditional re-analysis.

## Extension points noted (read-only review)

| File | Extension point |
|---|---|
| docs/ops/agentic-analysis-instructions.md | Prompt v3. Sections A (mechanical vs semantic), F (semantic checklist), H (three layers, size, writing rules), K/N (Integration agent), M (coverage, quote budget). Quality fixes should be added as new rules here (additive) rather than changing verdict semantics. |
| src/adp/quality.py | Pure functions: `parity_flags`, `semantic_parity_flags`, `condition_record_flags`, `coverage_record_problems`, `analysis_size`. New heuristics can be added as new flags at REVIEW severity. Word lists (HEDGE_*, NEG_*, CONDITION_*) are the tuning surface. |
| src/adp/gate.py | `DEFAULT_SEVERITY` and `LOCKED_BLOCK`; `_strict_quality`, `_parity`. New checks need a new severity key. LOCKED_BLOCK must not be weakened. |
| src/adp/dual.py | `check_agent_output`, `verify_agents`, `build_integration_input`, `validate_integration`, `_check_comparison`, `_check_checklist`, `dual_ingest`. Revision path: `_revise_run` / `register_run(revision=True)`. |
| src/adp/division.py | `validate_divisions`, `evaluate`, `apply`: splitting of large inputs into divisions. |
| src/adp/input_manifest.py | `build_manifest`, `verify_manifest`, `seal`, `generator_info`, `integration_generator_info`. Hash checks must not be bypassed. |

## Notes

- `.agents/` is git-ignored and stays out of commits.
- Fixed-commit official sources may be unavailable offline; such items are labeled UNVERIFIABLE or NOT_EXECUTED, never guessed.
