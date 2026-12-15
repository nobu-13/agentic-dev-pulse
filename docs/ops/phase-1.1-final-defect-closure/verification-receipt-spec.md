# Verification receipt specification (C1)

Status: implemented in `src/adp/verification_receipt.py`. Schema id `adp-verification-receipt/v1`. Prompt generation `prompt-contract-v3-u` (wire id `agentic-analysis-prompt/v3`, unchanged).

## Purpose

`run-targets-verify` used to return only an exit code. No later command could tell whether it had run or passed (execution-boundary-matrix.md, rows 4, 8, 10, 12). It now writes a verification receipt on exit 0 and nothing otherwise. The later stages of a run directory that is bound to a decision refuse to continue without a valid receipt.

## Files

| File | Written by | Content |
|---|---|---|
| `run-binding.json` | `analyze-prepare --run-decision` (ANALYZE directory and each RESUME directory) | Marks the directory as a scheduled-run directory. Holds a copy of the decision, `decision_sha256`, `plan_sha256`, `run_id`, the definition's `session_cap`, the selected ids, `created_at`, and `binding_sha256`. |
| `verification-receipt.json` | `run-targets-verify`, exit 0 only | The receipt (below). Written atomically (temp file, fsync, rename) into the analyze directory and into every RESUME directory. |
| `verification-receipt-consumption.jsonl` | `dual-register-run` | Append-only. One line per consumed key (`register:<ROLE>`, `register:<ROLE>:revision:<n>`). |
| `verification-postrun.jsonl` | `dual-register-run` | Append-only post-generation record. Holds the output hashes of a registered role and the `receipt_sha256` it belongs to. |

## Receipt fields

`receipt_schema_version`, `run_id`, `package`, `decision_sha256`, `plan_sha256`, `session_cap`, `prompt_generation_id`, `generator_contract` (sha256 of the canonical generation stamp), `result` (`PASS`), `order` (1 for the first receipt of a run, then previous plus 1), `issued_at`, `targets`, `receipt_sha256`.

Each target: `update_id`, `execution_mode` (`ANALYZE` or `RESUME`), `source_id`, `version`, `source_commit` (the bundle's `tag_commit_sha`), `expected_hash` (candidate content SHA-256 from the decision), `input_bundle_sha256` (`agentic.input_sha256` of the bundle), `run_state_sha256` (sha256 of the item's `state.json` for RESUME targets when `--state-root` is given, otherwise null).

`run_id` is `run-` plus the first 24 hex digits of sha256 over the canonical `{decision_sha256, plan_sha256}`. Another decision or another plan is therefore another run. `receipt_sha256` is sha256 of the canonical JSON (sorted keys, compact separators, UTF-8) of the receipt without that field.

The whole target set is fixed by the decision: ANALYZE and RESUME ids together, at most the cumulative cap (3 in both scheduled definitions). A receipt whose target set differs from the decision, or that has more targets than the cap, is refused.

## No AI output in the receipt

The receipt is issued before any role starts, so it cannot hold an AI output hash. A receipt that contains an `output`, `outputs`, `output_sha256`, `output_hash(es)`, `analysis_output`, `final_output` or `output_artifacts` key anywhere is refused (`RECEIPT_ILLEGAL_OUTPUT_BINDING`). Output hashes are bound afterwards, in `verification-postrun.jsonl`, which names the `receipt_sha256` and repeats the hashes that `dual-register-run` froze in the dual manifest. Revision and Gate contracts are unchanged.

## Issue (run-targets-verify)

1. Any earlier receipt in the analyze directory and in every directory under `--resume-root` is removed first. A failed, invalid or interrupted verification therefore leaves no receipt.
2. All existing checks run (package and plan hash, target hashes, no id in both modes, cap, bundles equal the approved ids and hashes).
3. Each directory that holds targets must carry a `run-binding.json` whose `decision_sha256` equals the decision given to the command.
4. Only then the receipt is built and written. An error while writing removes every receipt again and exits 2.

Exit codes are unchanged: 0 ok, 1 mismatch, 2 invalid input. A new option `--state-root` binds the RESUME state. The run prompt passes `--state-root evidence/runs` to `run-targets-verify` and to `run-receipt-check`.

## Check (every later stage)

`check()` never trusts a value because the receipt says so. It re-derives from independent inputs:

| Bound value | Re-derived from |
|---|---|
| `decision_sha256`, `run_id`, `plan_sha256` | the decision copy and plan hash in `run-binding.json` (whose own `binding_sha256` and `run_id` are recomputed), optionally the decision file and plan file given to `run-receipt-check` |
| targets, `execution_mode`, `expected_hash`, `session_cap` | `run_state.validate_decision` on the decision copy, with the cap from the binding |
| `input_bundle_sha256`, `version`, `source_id`, `source_commit`, `expected_hash` | the bundles in `analysis-input/` on disk |
| `run_state_sha256` | `state.json` under `--state-root`. Compared only when a state root is given, which the pre-run `run-receipt-check` does. The later stages (register, integration prepare, ingest, deliver) pass no state root and do not compare it, because the committed state advances during the run (role checkpoints). A bound state is therefore verified before the roles start, not afterwards |
| binding marker | `run-binding.json`. `dual-prepare` records its `binding_sha256` in `dual-run-manifest.json` (`run_binding_sha256`). From then on a directory is bound when the marker exists or the manifest names a binding; a missing marker is `RECEIPT_BINDING_UNREADABLE` and a different marker is `RECEIPT_BINDING_CHANGED` |
| session cap | the binding's cap must be an integer from 1 to 5 (system maximum), else `RECEIPT_CAP_MISMATCH`. `run-receipt-check --scheduled-definition` also compares it with the definition's `session_cap` |
| `prompt_generation_id`, `generator_contract` | `generator_contracts.current_prompt_contract()`, which itself checks the pinned file hashes |
| freshness | `issued_at` must not precede the binding's `created_at`; `order` is a positive integer |

Problem codes: `RECEIPT_MISSING`, `RECEIPT_UNREADABLE`, `RECEIPT_SCHEMA`, `RECEIPT_TAMPERED`, `RECEIPT_RESULT_NOT_PASS`, `RECEIPT_BINDING_INVALID`, `RECEIPT_BINDING_UNREADABLE`, `RECEIPT_BINDING_CHANGED`, `RECEIPT_OTHER_RUN`, `RECEIPT_DECISION_MISMATCH`, `RECEIPT_DECISION_CHANGED`, `RECEIPT_PLAN_MISMATCH`, `RECEIPT_DECISION_INVALID`, `RECEIPT_CAP_MISMATCH`, `RECEIPT_CAP_EXCEEDED`, `RECEIPT_PROMPT_GENERATION_MISMATCH`, `RECEIPT_PROMPT_GENERATION_STALE`, `RECEIPT_ORDER`, `RECEIPT_STALE`, `RECEIPT_TARGET_SET_MISMATCH`, `RECEIPT_MODE_MISMATCH`, `RECEIPT_EXPECTED_HASH_MISMATCH`, `RECEIPT_TARGET_NOT_APPROVED`, `RECEIPT_INPUT_MISSING`, `RECEIPT_INPUT_MISMATCH`, `RECEIPT_VERSION_MISMATCH`, `RECEIPT_SOURCE_MISMATCH`, `RECEIPT_RUN_STATE_CHANGED`, `RECEIPT_ILLEGAL_OUTPUT_BINDING`, `RECEIPT_REUSED`, `RECEIPT_POSTRUN_*`.

## Enforcement points

| Stage | Behaviour in a bound directory | Not bound (manual flow) |
|---|---|---|
| `run-receipt-check --out DIR` | exit 0 valid, 1 missing, invalid, mismatched or not bound, 2 unreadable input | n/a |
| `dual-register-run` (COMPLETED, FAILED, revision) | valid receipt, key unused, every update of the manifest is a receipt target; afterwards post-run record and consumption line | unchanged |
| `dual-integration-prepare` | valid receipt | unchanged |
| `dual-ingest` | valid receipt and, for every COMPLETED role, a post-run entry that names this receipt and equals the frozen output hashes | unchanged |
| `analyze-ingest` | valid receipt; a single-agent ingest of a bound directory is refused | unchanged |
| `deliver` | `RECEIPT_*` reason code when the receipt is invalid, the update is not a target, or the post-run binding is missing | unchanged |

`dual-prepare` is not enforced: the prompt runs it before `run-targets-verify`, so no receipt can exist yet.

## Use

Single use is per stage key. Registering a role consumes `register:<ROLE>` (a revision `register:<ROLE>:revision:<n>`). A second use of the same key is `RECEIPT_REUSED`, even when the manifest was reset. Ingest and delivery validate and do not consume, so they can be repeated.

## Legacy paths

`legacy_verification.py` and `legacy_candidate_revalidation.py` do not import or call this module, and no `src/adp` module other than them imports them (pinned by tests). A legacy verification, also inside `generator_contracts.historical_verification`, cannot issue, satisfy or skip a receipt. `current_prompt_contract` ignores that context, so the receipt is always judged against the CURRENT generation.

## What the receipt does and does not enforce

* AI_LAUNCH_PREVENTION: NOT_ENFORCED. Python never starts or observes an AI. `run-receipt-check` is a command the Agent runs; the sentence in `run-prompt.md` that tells the Agent to run it is prompt text and is not counted as enforcement.
* UNVERIFIED_ARTIFACT_ACCEPTANCE_PREVENTION: ENFORCED for directories bound by `analyze-prepare --run-decision`. PARTIALLY_ENFORCED overall: a directory without `run-binding.json` is treated as a manual run, and `dual-prepare` is not covered.

## Manual flows

`analyze-prepare` without `--run-decision` (a human, `--session-cap`, `--latest-stable`) writes no binding and is accepted as before. It cannot be mistaken for a scheduled run by code: a scheduled definition makes `--run-decision` mandatory, and that command writes the binding. A scheduled run whose Agent removes `run-binding.json` is indistinguishable from a manual run (see receipt-threat-model.md).

## Prompt generation

The receipt step changes `run-prompt.md`, `aidlc.json` and `kiro.json`. That is a semantic contract change, so `prompt-contract-v3-u` is CURRENT and `prompt-contract-v3-t` is LEGACY, pinned at commit `849cdd2842a850ae269c9a38e62f84200c0996c9`. No hash of v3, v3-s or v3-t changed. The Scheduled Task settings themselves are not changed.

## Registration write order (review iteration 1)

`dual-register-run` writes the post-run record first, then `dual-run-manifest.json`, then the consumption record. A crash after the post-run record leaves the role PLANNED with the key unused, so the registration is repeated and the post-run check reads the last entry of a role. A crash after the manifest write leaves the key unused, which is harmless because a second registration of the role is refused. No state exists in which a COMPLETED role lacks its post-run entry (`test_r5_registration_write_order_leaves_a_recoverable_state`).
