# Implemented architecture after Stage 1 (Option B)

This describes what the code does now. The design intent is in the study report `TARGET_ARCHITECTURE.md` (outside the repository). Stage 2 (deploy workflow) and Stage 3 (second source adapter sharing) are not part of this description.

## Flow

1. Scheduled Task (`docs/ops/scheduled-tasks/run-prompt.md` and one definition per package). Prompt and definitions are plain Git-tracked text.
2. `plan` detects new or changed updates through source adapters and dedupe.
3. `run-state-decide` writes `run-decision.json` (ANALYZE and RESUME ids, content hashes, cap 3, cumulative cap). NO_UPDATES and NO_AI_ANALYSIS stop early with exit 0.
4. `analyze-prepare --run-decision` builds bundles for the fixed targets only. It writes no run binding.
5. `run-targets-verify` compares bundles with the decision: ids, content hashes, ANALYZE and RESUME disjoint, no duplicates, at most 3 targets. It writes nothing (exit 0 ok, 1 mismatch, 2 invalid input).
6. Agents A, B and Integration run; `dual-register-run`, `dual-integration-prepare`, `dual-ingest` and `deliver` work on the run directory without a receipt.
7. Quality Gate and Candidate Gate, `deliver` opens the PR.
8. `build.yml`: `publication-check` (protected history unchanged, `publish-check`, `approval-check`), `python` (pytest), `site` (build, astro check, Vitest).
9. Human PR review and merge is the approval.

## Components

| Kept | Simplified | Legacy read-only | Removed |
|---|---|---|---|
| sources, adapters, plan, dedupe, `run_state`, `limits`, analysis, ingest, delivery, Quality Gate, Candidate Gate, `publish_check`, `approval_check`, site | `generator_contracts` (CURRENT prompt contract is a frozen stamp, no disk hash pins), `run-targets-verify` (no receipt), `approval_check` (no registry entry for new items), `publish_check` (secret and PII scan), `build.yml` | `revision_contract`, `candidate_lineage`, `legacy_verification` and its 73 entry registry, historical prompt generations, `docs/evidence/**`, `docs/approvals/registry.json`, `docs/governance/trust-anchor-policy.json`, one-time `scripts/*` | `verification_receipt`, `run-receipt-check`, `receipt_mutation_check`, `anchor_approval`, `evidence_integrity`, `scripts/evidence_integrity_check.py`, `scripts/evidence_ledger.py`, the `evidence-integrity` CI job, the `run_prompt_sha256` and scheduled definition disk pins of the CURRENT generation |

## Not done in Stage 1

No new schema, CLI command, registry, ledger or fixed hash was added. The shared `validate` command and the `validation-result.json` of the study design were not built (YAGNI for this stage): the existing `publish-check`, `approval-check`, Gate and `verify-refs` stay as separate commands that share the secret pattern list. A mega-module was not created.
