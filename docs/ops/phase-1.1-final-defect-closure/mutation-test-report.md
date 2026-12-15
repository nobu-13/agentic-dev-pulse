# Mutation test report (C2)

Tool: `python scripts/receipt_mutation_check.py [--work DIR] [--json FILE]`. It copies the repository (without `site/`, `.agents/` and caches) to a scratch directory outside the working tree, checks that `tests/adp/test_adp_verification_receipt.py` passes there, applies each mutant by one exact text replacement (a replacement that does not match exactly once aborts), runs the tests, and restores the file. The working tree is not touched. Exit 0 only when every mutant is killed.

Result of the run for this commit: baseline 38 passed in the copy; 22 mutants, 22 killed (review iteration 1 added M13, M13b, M14), restored copy passes.

| Mutant | Required area | Killed by (first tests) |
|---|---|---|
| M1 receipt required in `dual-register-run` | receipt-required check | `test_p1`, `test_n1_n2`, `test_n3` (21 tests) |
| M1b `require()` accepts any bound directory | receipt-required check | `test_n1_n2`, `test_n3`, `test_n4` (16 tests) |
| M2 receipt decision hash vs binding | Decision binding | `test_n5`, `test_n7_n8[decision_sha256]` |
| M2b decision file given to the check | Decision binding | `test_n19_decision_changed_after_issue` |
| M3 run id vs binding | Run ID binding | `test_n5`, `test_n18` |
| M4 target Version | target Version binding | `test_n9_n10_n11[version]` |
| M4b target Source Commit and source id | target Commit binding | `test_n9_n10_n11[source_commit]` |
| M5 Prompt generation and fingerprint | Prompt generation check | `test_n13_prompt_generation_mismatch` |
| M6 cumulative cap (count of targets) | cumulative cap check | `test_n17_cumulative_cap_exceeded` |
| M6b cap equality receipt vs binding | cumulative cap check | `test_n17_cumulative_cap_exceeded` |
| M7 `dual-ingest` refusal | downstream refusal | `test_n1_n2` |
| M7b `dual-integration-prepare` refusal | downstream refusal | `test_n1_n2` |
| M7c `deliver` refusal | downstream refusal | `test_n1_n2`, `test_n23` |
| M7d `analyze-ingest` of a bound directory | downstream refusal | `test_n1_n2` |
| M8 single use of a receipt | reuse | `test_n18_receipt_reuse` |
| M9 receipt hash check | tamper | `test_n4_tampered_receipt` |
| M10 post-run binding names this receipt | output binding | `test_n21` |
| M11 no output key in the receipt | output binding | `test_n21` |
| M12 earlier receipt removed at the start of verify | failed verification | `test_n3`, `test_n17` |
| M13 marker deletion keeps the directory bound (the manifest names the binding) | marker bypass | `test_r1` |
| M13b the marker must be the one `dual-prepare` recorded | marker bypass | `test_r2` |
| M14 cap ceiling of the binding | cap | `test_r4` |

Survivors: none. Limits of the method: a mutant is killed by any failing test, including a test that fails because the mutation breaks setup (M1 fails 21 tests for that reason); the single-test kills (M2b, M4, M4b, M5, M8, M9) are the precise ones. Mutations that disable two redundant layers at once were not tried.

## Re-run at review iteration 2

`python scripts/receipt_mutation_check.py` was run in the foreground at commit `40ba285` (wall time 1 min 17 s). Output summary: `baseline: 38 passed in 3.04s`, every mutant M1 to M14 (including M1b, M2b, M4b, M6b, M7b to M7d, M13, M13b) reported KILLED, `restored copy: 38 passed in 3.00s`, final line `22 mutants, 22 killed`. The author's figure is now re-confirmed.
