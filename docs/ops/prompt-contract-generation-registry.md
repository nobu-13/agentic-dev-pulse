# Prompt Contract Generation Registry and Legacy Verification Registry

## Generation registry

Source: `PROMPT_CONTRACTS` in `src/adp/generator_contracts.py`. Exactly one entry is CURRENT. An entry binds the wire identifier, the SHA-256 of the
instructions, run prompt and output schema, and the publication contract it maps to. Historical pins (`HISTORICAL_PINS`) hold the commit and, where
known, the Blob SHAs used to verify a legacy generation. Scheduled definition pins: `src/adp/scheduled_definition_pins.json`.

| Generation | Status | Commit used for verification |
|---|---|---|
| `prompt-contract-v3` | LEGACY | `e2aea21c420b76867e6718f86115508d95a11359` |
| `prompt-contract-v3-s` | LEGACY | `34fbe617a8ed9fa690ea4e610ebc39aaf19c7032` (last commit where it was CURRENT) |
| `prompt-contract-v3-t` | CURRENT | none, verified against the working tree by `current_prompt_contract` |

## Closed legacy verification registry

Data: `src/adp/legacy_verification_registry.json`. Code: `src/adp/legacy_verification.py`. 73 entries: 27 crew candidates, 27 revision candidates,
4 closure r1 revisions, 8 closure r2 revisions, 7 Metadata-only candidates.

An entry binds `update_id`, `source_commit`, `generation_id`, `record_hash`, `content_sha256`, `review_digest`, `revision_hash` and `evidence_hash`.
All eight values must equal the values measured from the artifact. There are no wildcards, no prefixes and no entry for the CURRENT generation.
`NOT_APPLICABLE` is allowed only for the generation, Review Digest and Revision Hash of Metadata-only candidates, which carry no analysis stamp.
The registry is isolated: no prepare, new generation, analyze-ingest, run-targets-verify, scheduled run or delivery module imports it (tested).

## Revalidation under the current contract

`python3 scripts/legacy_candidate_revalidation.py` writes new artifacts to `docs/ops/phase-1.1-legacy-revalidation/` and refuses a non-empty directory.
It records the verification generation separately from the stamped generation. No candidate is rewritten and no article is regenerated.

| Class | Meaning | Count |
|---|---|---|
| APPROVED_RECORD | The 34 approved records under `data/`, untouched (aggregate row) | 34 |
| IMMUTABLE_HISTORICAL_EVIDENCE | Phase 0/1 and registered evidence, frozen (aggregate row) | n/a |
| LEGACY_CANDIDATE_REUSABLE | Metadata-only candidates, not analyzed, unaffected by the prompt contract | 7 |
| REVALIDATION_REQUIRED | Latest candidate of its chain. Clean under the current Gate once restamped. Needs a new current-generation artifact and a new human review | 27 |
| MIGRATION_REQUIRED | The stamp would change the Content SHA-256 | 0 |
| REGENERATION_REQUIRED | BLOCK under the current Gate even with the current stamp | 0 |
| SUPERSEDED | A later revision exists in a later set | 39 |

Gate result under the current contract for the 66 analyzed candidates as stored: BLOCK, with `candidate.prompt_contract` as the only BLOCK check. The
cause is the stored `prompt-contract-v3-s` stamp, which is not the current generation. No exception was added. With the current stamp on an in-memory
copy, the verdict is REVIEW for all 66.

## prompt-contract-v3-u (verification receipt, Phase 1.1 final defect closure)

`prompt-contract-v3-u` is the CURRENT generation. `prompt-contract-v3-t` moved to LEGACY by the transition recorded in `PROMPT_CONTRACT_TRANSITIONS`. Only the run prompt and the two scheduled definitions changed (receipt step); instructions and output schema equal v3-s and v3-t. The wire identifier stays `agentic-analysis-prompt/v3`.

| Generation | Status | Pinned at | Run prompt SHA-256 |
|---|---|---|---|
| `prompt-contract-v3-t` | LEGACY | `849cdd2842a850ae269c9a38e62f84200c0996c9` (content SHA-256 and git blob SHAs of instructions, run prompt, schema, `aidlc.json`, `kiro.json`) | `d6d5d3eb...` |
| `prompt-contract-v3-u` | CURRENT | files on disk, `scheduled_definition_pins.json` | see `src/adp/generator_contracts.py` |

No value of v3, v3-s or v3-t was changed. The stored legacy revalidation artifact `current-contract-gate.json` still names v3-t as the CURRENT generation of the time it was produced. Details: `docs/ops/phase-1.1-final-defect-closure/verification-receipt-spec.md`.

Review iteration 1 (unpushed): the run prompt of `prompt-contract-v3-u` gained `--state-root evidence/runs` on `run-targets-verify` and `run-receipt-check`, and `--scheduled-definition` on `run-receipt-check`. `v3-u` was never pushed, so its entry and pins (run prompt, `aidlc.json`, `kiro.json`) were updated in place. The `v3-t` pin at `849cdd2842a850ae269c9a38e62f84200c0996c9` and its blobs are untouched.
