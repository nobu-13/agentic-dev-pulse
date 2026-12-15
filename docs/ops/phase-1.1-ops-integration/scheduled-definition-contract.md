# Scheduled Definition Contract

Scope: the two Scheduled Task definitions `docs/ops/scheduled-tasks/aidlc.json` and `docs/ops/scheduled-tasks/kiro.json` and the paste-ready prompt `docs/ops/scheduled-tasks/run-prompt.md`, as they are after the OPS Hotfix (main #20) and the OPS integration. This file states the contract; it changes nothing. No Scheduled Task was registered, enabled or started.

## State

| Field | aidlc.json | kiro.json |
|---|---|---|
| `schema_version` | `adp-scheduled-task-definition/v2` | same |
| `status` | `NOT_REGISTERED` | `NOT_REGISTERED` |
| `enabled` | `false` | `false` |
| `package` | `aidlc` | `kiro` |
| `session.session_cap` | 3 | 3 |
| content SHA-256 (bound to `prompt-contract-v3-t`) | `d14f2c7ecb96...` | `5c42e03f8629...` |
| content SHA-256 bound to `prompt-contract-v3-s` (PR #19, kept) | `2821a058de1e...` | `e16d429ffbb0...` |

Registering a task is a human action after the Ruleset recheck (the `note` field of both files). An agent never registers, enables or starts it.

## Binding to the prompt contract generation

* `src/adp/scheduled_definition_pins.json` holds the content SHA-256 of both definitions per generation. The values of `prompt-contract-v3-s` stay as they were at `34fbe617` and are verified against that commit (git blob SHAs in `historical_blobs`), never against the disk.
* A change of either definition, or of `run-prompt.md`, without a new generation entry makes the CURRENT generation stale (`PROMPT_CONTRACT_STALE`); prepare, ingest, the run package, `scheduled-check` and delivery then refuse new work. Tests: `tests/adp/test_adp_scheduled_definition_generations.py`, mutation M11.
* A new generation is required for any later edit; moving a pin alone is refused by the tests (see `docs/ops/prompt-contract-migration-spec.md`).

## Runtime rules the definitions carry (OPS Hotfix #20, unchanged here)

1. `scheduled-check --definition <file> --repo <owner/name> [--origin-url ...]`: the repository and the real `git remote get-url origin` (fetch and every push URL) must be the tracker repository of the definition. A claimed `--origin-url` must equal the real origin. Failure: `FAILED_REPO_MISMATCH`, exit 2. URL rewriting (`insteadOf`) is seen, not trusted.
2. The session cap is read from the definition (`session.session_cap`), never from the prompt. `plan`, `run-state-decide` and `analyze-prepare` receive `--scheduled-definition`. A missing, unreadable or mismatching definition, a null or out of range cap, or a plan above the cap is exit 2 (`FAILED_PREFLIGHT`). There is no fallback to the system maximum 5 (the null cap fallback was a defect, fixed in `fe67fd0`).
3. `run-state-decide` decides `NO_AI_ANALYSIS`, `STOPPED` or `AI_ANALYSIS_NEEDED` and lists `analyze_or_resume`. Remaining candidates are carried over (`limits.carried_over`), not analyzed.
4. `analyze-prepare --run-decision` prepares exactly the ANALYZE ids of the decision, with the content hash approved by the decision. A changed or vanished candidate is exit 2 and writes nothing; it never substitutes another candidate.
5. `run-targets-verify --decision --plan --scheduled-definition --analyze-dir --resume-root` runs after every preparation and before the delegation check and before any role. Exit 0 continues; exit 1 is `FAILED_VALIDATION`, exit 2 is `FAILED_PREFLIGHT`.
6. Agent A, Agent B and the Integration Agent run only for the ids of `analyze_or_resume`.

## Open risk (human decision item)

No Python code starts the AI roles. They are started by the scheduled-task agent that follows `run-prompt.md`. Rules 5 and 6 are therefore enforced by the exit codes of `run-targets-verify` and by the order of the prompt, not by runtime code at the point where a role starts. `dual-register-run`, `dual-integration-prepare` and `analyze-ingest` do not require a passed verification (no receipt is checked). Negative tests 7 and 8 pin these facts (`tests/adp/test_adp_ops_integration_negatives.py`) and do not claim a code level block. Closing the gap needs a contract change, for example a verification receipt that `dual-register-run` requires. It is listed as HD-AI-LAUNCH-GATE in `remaining-findings-final.md` and in `human-acceptance-checklist.md`.

## Verification in this feature

`scheduled-check` passed for both definitions in a clean clone with the real GitHub origin, and was refused with the sandbox gateway origin and with a foreign `--repo` (`clean-checkout-report.md`). The definitions were read only.

## Update: verification receipt (prompt-contract-v3-u)

Rules 5 and 6 above were enforced only by the exit codes of `run-targets-verify`. Since `prompt-contract-v3-u`, `run-targets-verify` also writes `verification-receipt.json`, `analyze-prepare --run-decision` writes `run-binding.json`, and `dual-register-run`, `dual-integration-prepare`, `dual-ingest`, `analyze-ingest` and `deliver` refuse a bound directory without a valid receipt. The step list gains `run-receipt-check` before the delegation check. The session cap of 3 and both definitions' settings are unchanged. The AI launch is still not controlled by Python. See `docs/ops/phase-1.1-final-defect-closure/verification-receipt-spec.md`.
