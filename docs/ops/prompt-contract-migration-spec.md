# Prompt Contract Migration Spec

Status: implemented in FEAT-002 of the ops integration. Wire identifier: `agentic-analysis-prompt/v3` (unchanged, Option A, human approved).

## Why a new generation

The OPS Hotfix (PR #20) changed `docs/ops/scheduled-tasks/run-prompt.md`, `aidlc.json` and `kiro.json`. The CURRENT generation `prompt-contract-v3-s`
pinned the old run prompt hash (`cc1ca518...`), so `current_prompt_contract()` raised `PROMPT_CONTRACT_STALE`. That check is the control that
detects a prompt text change without a new generation. It stays enabled. The change is registered as a new generation, `prompt-contract-v3-t`,
and no old hash is re-pinned.

## Rules

1. `prompt-contract-v3` and `prompt-contract-v3-s` keep their hashes, schema fields and history. Only the `status` of v3-s changes
   (CURRENT to LEGACY), which is recorded in `PROMPT_CONTRACT_TRANSITIONS`. A test compares the old entries with PR #19.
2. A historical generation is verified against its pinned commit and Blob SHAs (`verify_historical_generation`), never against the prompt on disk.
   If the git object or fixture cannot be read, verification fails (`HISTORICAL_UNAVAILABLE`). A changed byte fails (`HISTORICAL_MISMATCH`).
3. Verification of a legacy generation never makes it CURRENT. `historical_verification` is a scoped context for tools and tests that reproduce
   stored artifacts. `current_prompt_contract`, `require_current_prompt_contract` and `stamp_problem` ignore it.
4. The CURRENT generation is required by new generation (`adp.agentic.prepare`, `run_package`), analyze-ingest (`adp.agentic.ingest`), the scheduled
   run preflight (`scheduled-check`) and delivery (`run_delivery`, which also rejects a record with a non-current stamp as `PROMPT_CONTRACT_STAMP`).
5. A stamp is current only if it equals the CURRENT stamp exactly. Unknown generations, older generations, altered hashes, extra or missing keys and
   a missing stamp are rejected with distinct reasons.
6. Scheduled definition pins are kept per generation. The CURRENT generation is stale when either definition file changes without a new generation.
7. Old evidence and old stamps are never rewritten. Candidates written under v3-s stay as they are.

## What a stamp migration changes

Measured by `scripts/legacy_candidate_revalidation.py` on in-memory copies (`docs/ops/phase-1.1-legacy-revalidation/current-contract-gate.json`): for the
66 analyzed candidates the current stamp changes the Record Hash, the Review Digest and the Revision Hash. It does not change the Content SHA-256.
Any human review bound to an old Review Digest therefore does not carry over to a restamped artifact.

## Transition v3-t to v3-u (verification receipt)

Reason: the run prompt and both scheduled task definitions now describe `run-receipt-check` and the receipt, a semantic change of the contract. Steps taken, following the v3-s to v3-t pattern: `prompt-contract-v3-u` added as CURRENT, `prompt-contract-v3-t` set to LEGACY, a `PROMPT_CONTRACT_TRANSITIONS` entry added, `HISTORICAL_PINS` for v3-t (commit `849cdd2842a850ae269c9a38e62f84200c0996c9`, git blob SHAs in `scheduled_definition_pins.json`), pins for v3-u added next to the old ones. Artifacts stamped v3-s or v3-t are not restamped. The Scheduled Task settings in the platform are not changed by this repository change; a human has to paste the new prompt.
