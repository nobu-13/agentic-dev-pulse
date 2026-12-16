# OPS Safety Regression Matrix

Each row is an OPS safety property of main's OPS Hotfix (#20) or of the Phase 1.1 branch that must still hold after the integration. "Tests" are the files that pin it; "Mutation" refers to `mutation-report.md` (runner `scripts/ops_integration_mutations.py`). Results are from the clean checkout of `df25312` (`clean-checkout-report.md`) and from the isolated Phase 2 integration (non-public report, see `README.md`).

| Property | Origin | Tests | Mutation | Clean checkout | Phase 2 isolated merge |
|---|---|---|---|---|---|
| Scheduled analyze-prepare needs a run decision; no latest-stable reselection | OPS #20 | ops044, ops integration negatives (1) | M01 killed | PASS | PASS |
| Decision outcome must be AI_ANALYSIS_NEEDED; tampered decisions refused | OPS #20 | run state, ops044 (2) | M02 killed | PASS | PASS |
| Only approved ids; vanished or changed candidate exits 2, nothing written | OPS #20 | ops044 (3, 4) | M03, M04 killed | PASS | PASS |
| Decision bound to its plan (plan_sha256) | OPS #20 | ops044 (5) | M05 killed | PASS | PASS |
| Prepared bundle hash equals the decision hash | OPS #20 | ops044 (6) | M06 killed | PASS | PASS |
| run-targets-verify exit codes 0, 1, 2 | OPS #20 | ops044 (7, 8) | M07 killed | PASS | PASS |
| AI role launch blocked by code when verification is absent or failed | none | (7, 8) pin that there is no such block | not applicable | OPEN RISK | OPEN RISK |
| Session cap from the definition; above the cap refused | OPS #20 | session cap, ops041 (9, 10) | M08, M09 killed; M09b survives (second layer) | PASS | PASS |
| Null or invalid cap refused (no fallback to 5) | OPS integration `fe67fd0` | ops041 (11) | M10 killed | PASS | PASS |
| Definition change without a new generation is stale | OPS integration | scheduled definition generations (11) | M11 killed | PASS | PASS |
| Legacy stamp cannot start new work | OPS integration | scheduled definition generations, negatives (12, 18) | M12 killed | PASS | PASS |
| Delivery binds the gate pass to the artifact and record | Phase 1.1 | delivery (13, 14) | M13, M14 killed; M13b survives (second layer) | PASS | PASS |
| One published item per version (metadata-only and analyzed) | Phase 1.1 | metadata-only publication (15) | M15, M15b killed | PASS | PASS |
| Closed legacy registry; unlisted or edited candidate refused | OPS integration | legacy verification (16, 17) | M16 killed | PASS | PASS |
| Git target swap and URL rewriting refused | OPS #20 | ops041, negatives, scheduled task (19) | M17, M17b, M17c killed | PASS | PASS |
| Unapproved candidate never published | Phase 1.1 | metadata-only publication, final closure gate (20) | M18 killed | PASS | PASS |
| Quality contract v2 Layer 1 forced FAIL | OPS integration | quality contract v2 | M19, M20 killed | PASS | PASS |
| Phase 0/1 evidence frozen, Phase 1.1 ledger append-only | Phase 1.1 | evidence integrity, write hardening | ledger mutation test | PASS | PASS (both validators) |
| Phase 2 evidence guard accepts Phase 1.1 only per H6 option A | Phase 2 integration | `test_adp_evidence_guard_phase11.py` (patch only) | 5 guard mutants killed | not in this branch | PASS |
| Approved data, Approval Registry, audit-row digest unchanged | all | tree identity | not applicable | PASS | PASS |
| GA4 off | Phase 1.1 TDC | vitest analytics suite (suspension) | not applicable | PASS | PASS |

Numbers in parentheses are the mandatory negative tests of `negative-test-map.md`.
