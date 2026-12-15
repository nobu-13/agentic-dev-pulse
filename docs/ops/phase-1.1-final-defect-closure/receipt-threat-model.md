# Receipt threat model (C1.3, C1.4)

## Principle

The receipt is a record, not a permit. A sha256 that the writer computes over its own file proves nothing against a writer who also edits the file. There is no signing key and no secret in this design (no new GitHub Secret). Trust comes from re-deriving every bound value at consumption time from inputs the receipt writer does not control alone: the decision copy and plan hash in the run binding, the bundles on disk, the committed run state, and the code's CURRENT prompt contract. A receipt value that cannot be re-derived is not a trusted value (`run_state_sha256` is only checked when the state root is given, and a bound state without a root is refused).

## Threats and handling

| Threat | Handling | Test |
|---|---|---|
| No receipt, verification not run | `RECEIPT_MISSING` at register, integration prepare, ingest, deliver | N1, N2 |
| Verification failed | no receipt is written and an older one is removed first | N3 |
| Receipt edited without its hash | `RECEIPT_TAMPERED` | N4 |
| Receipt of another run | `RECEIPT_OTHER_RUN`, `RECEIPT_DECISION_MISMATCH` | N5 |
| Receipt of an earlier run in the same directory | binding again removes it; `issued_at` before the binding is `RECEIPT_STALE` | N6 |
| Decision or plan hash edited together with the receipt hash | compared with the binding's decision copy | N7, N8, N24 |
| Version, commit, expected hash edited together with the hash | compared with the bundle on disk and with the decision | N9 to N11 |
| Bundle swapped after verification | `RECEIPT_INPUT_MISMATCH` | N12 |
| Prompt generation changed or forged | compared with the CURRENT generation and its fingerprint | N13 |
| Candidate that is not a target (legacy id) | `RECEIPT_TARGET_SET_MISMATCH`, `RECEIPT_TARGET_NOT_APPROVED` | N14 |
| Legacy verification used as a bypass | legacy modules are isolated and a legacy context does not open the check | N15 |
| ANALYZE changed to RESUME | `RECEIPT_MODE_MISMATCH` | N16 |
| More than the cumulative cap | `RECEIPT_CAP_EXCEEDED`, cap of the binding, decision with another cap refused by verify | N17 |
| Receipt reused | `RECEIPT_REUSED` per stage key | N18 |
| Decision changed after issue | `RECEIPT_DECISION_CHANGED`, binding hash | N19 |
| Run state changed after issue | `RECEIPT_RUN_STATE_CHANGED`, detected by the pre-run `run-receipt-check --state-root`. The later stages do not compare the state (it advances during the run) | N20, R3 |
| `run-binding.json` deleted after `dual-prepare` | the manifest names the binding hash, so the directory stays bound and every stage refuses (`RECEIPT_BINDING_UNREADABLE`); a replaced marker is `RECEIPT_BINDING_CHANGED` | R1, R2 |
| Cap in the marker larger than the definition | the marker cap must be 1 to 5; `run-receipt-check --scheduled-definition` compares it with the definition | R4 |
| Crash between manifest, post-run and consumption writes | post-run record first, then manifest, then consumption; every intermediate state is retryable or harmless | R5 |
| Output hash bound into the receipt, or post-run record naming another receipt | `RECEIPT_ILLEGAL_OUTPUT_BINDING`, `RECEIPT_POSTRUN_OTHER_RECEIPT` | N21 |
| Registration or delivery of an artifact outside the receipt | `RECEIPT_TARGET_NOT_APPROVED`, `RECEIPT_POSTRUN_MISSING` | N22, N23 |
| Verification killed midway | atomic write, earlier receipt removed first | N25 |

## Limits (stated, not hidden)

1. One actor who can write the whole run directory can rewrite the receipt, its hash, `run-binding.json` and its hash, the bundles and the state consistently. Every check then passes. The design stops accidents, omissions and partial edits, not a coordinated rewrite. A signing key would change that and was excluded by the task.
2. A directory that `dual-prepare` already bound stays bound when `run-binding.json` is deleted (the manifest names the binding). Not closed: a directory that never had a marker (`analyze-prepare` without `--run-decision`, the documented manual flow), and a writer who deletes marker and manifest together or rewrites both consistently (limit 1). The decision is also not signed: a hand written decision of the right shape passes `validate_decision`, as before. Downstream stages take the cap from the marker (bounded to 1 to 5); only `run-receipt-check --scheduled-definition` compares it with the definition. Accepted limit: if the marker is deleted between `analyze-prepare` and `dual-prepare`, `dual-prepare` writes an unbound manifest without refusing (the two commands run back to back in the scheduled flow, and the RESUME restore calls `dual-prepare` itself), and the non-dual `AG.ingest` path has no second witness. `register_run`, `dual-integration-prepare`, `dual-ingest` and delivery trust a marker cap within 1 to 5; a hand-edited marker with a larger cap also needs a consistent decision and receipt rewrite, which is limit 1. Code change not made: it would need the definition passed to every stage and would not stop a coordinated rewrite.
3. Python does not start the AI. A receipt cannot stop an Agent from starting a role before or after the check, or after a failed verification. Test 8 stays NOT_ENFORCED (negative-test-report.md).
4. The cumulative cap is checked as a count of targets and of bundles. It does not count agent runs that happen later (unchanged from the OPS Hotfix).
5. `dual-prepare` runs before the receipt exists, so it is not covered. `session_ref` and the separation of roles stay operator labels.
6. The consumption and post-run files are append-only by convention (`O_APPEND`, no rewrite in code). A writer with file access can truncate them. That removes evidence of reuse and of the output binding, and a missing post-run entry is itself refused at ingest and delivery.
7. The receipt covers files only, not what an Agent later reads or writes outside the directory.
