# WP7.2-D: preview eligibility, Gate-Artifact binding, Human Review Package

Status labels: VERIFIED / INFERENCE / UNKNOWN / NOT_EXECUTED. Synthetic only. The AI-DLC Quality Gate (`gate.py`) and `kiro_scope.run_gate_scoped` are not changed. AI-DLC prompt pins and the golden hashes of the 34 approved records are not touched.

Module: `src/adp/kiro_review.py`. Wiring: `src/adp/kiro_dryrun.py` (step 11 and step 15). Tests: `tests/adp/test_adp_wp72_review.py`.

## 1. Preview eligibility

`preview_eligibility(gate_result)` allows a preview only for verdict PASS.

| Gate result | Code |
|---|---|
| PASS | allowed |
| REVIEW | `GATE_REVIEW_REFUSED` |
| BLOCK | `GATE_BLOCK` |
| other verdict string (UNKNOWN, lower case pass, WAIVED) | `GATE_VERDICT_UNKNOWN` |
| missing, not an object, no verdict | `GATE_MISSING` |

`PARTIAL_SCOPE_DECLARED` is not read. It can waive the two package completeness checks inside `run_gate_scoped`; it never turns REVIEW or BLOCK into an allowed preview. (VERIFIED: tests for REVIEW and BLOCK carrying a waiver)

### Finding that needs a decision (VERIFIED)
The dry run runs the gate before analysis on collection level records whose `release_status` is `unknown`. The gate therefore returns REVIEW (`review.unknown_status`) on every synthetic run, and WP7.1 tests (`test_adp_wp71_e2e.py`) expect those runs to complete with a preview. Existing tests must not change, so the strict rule is a switch:

- `run_dry(..., strict_preview=True)` and CLI `--strict-preview`: REVIEW stops at step 11 with `GATE_REVIEW_REFUSED`. No analysis, no preview. (VERIFIED)
- Default (`strict_preview=False`): WP7.1 behaviour is kept for REVIEW only. BLOCK, UNKNOWN and a missing verdict always stop. The binding check at step 15 still applies. A private package is written in both modes.

Making strict the default needs either a post-analysis gate over analysed records or a change to the WP7.1 expectations. Both are outside this feature. The default dry run therefore does NOT yet give "zero preview for REVIEW" (UNKNOWN: owner decision).

## 2. Gate-Artifact binding

`bind_gate` records: gate result sha256, verdict and reason codes, artifact sha256 (over per-file digests of the gate run directory), prompt generation, evidence digest (the input manifest sha256), registry fingerprint, PROCESS/PUBLISH/REDISTRIBUTE decision codes plus the ACQUIRE evidence reference of each scope source, approval digests, and a validity window (`bound_on`, `valid_until`, default 1 day), sealed with its own sha256.

`verify_binding` returns refusal codes. Tests (VERIFIED):

| Situation | Code |
|---|---|
| file changed, added or removed after the gate | ARTIFACT_HASH_MISMATCH |
| gate result swapped or edited | GATE_RESULT_MISMATCH |
| binding record edited | BINDING_SELF_HASH_MISMATCH |
| outside validity window | GATE_STALE |
| prompt generation differs | PROMPT_GENERATION_MISMATCH |
| evidence digest differs | EVIDENCE_MISMATCH |
| registry document differs | REGISTRY_MISMATCH |
| permission revoked, stage no longer PERMITTED, source gone | PERMISSION_REVOKED |
| permission evidence changed | PERMISSION_STATE_CHANGED |
| approval expired, budget changed, approver equals author, approval missing | APPROVAL_STALE |

Same hash is never approval: a binding over identical bytes with a REVIEW gate is still refused, and the binding contains no approval field. At step 15 the dry run re-reads the gate run files and calls `authorize_preview`; failure stops with `PREVIEW_BINDING_REFUSED`. A revoked PUBLISH permission is refused earlier by the existing permission gate (`PUBLISH_NOT_PERMITTED`).

Limit: the prompt generation in the dry run is the constant `kiro-analysis/v1|kiro-analysis-input/v1`, not a hash of the prompts (INFERENCE: a prompt text change without a schema change is not detected there). `bind_gate` takes any string.

## 3. Human Review Package

`build_package` and `write_package` produce `private-review/<run_id>/human-review-package.json` under the dry run output directory, for every verdict that is not PASS (and, in default mode, for a REVIEW run that continues; in that case the package carries no refusal code and a note that the run continues to a synthetic preview, XR-3 review fix 2026-12-14). Fields: schema version, run id, state `PENDING_HUMAN_REVIEW`, `private: true`, `publishable: false`, `approval: null`, data origin SYNTHETIC, gate verdict, reason codes, scope state and waived checks, gate result sha256, preview refusal codes, failed or waived check diagnostics, artifact sha256, binding, items, availability decisions, revision compatibility results, parity result, source ids, permission state, reviewer checklist, notes and a statement that same hash does not imply approval.

`validate_package` refuses any state other than PENDING_HUMAN_REVIEW, a non-null approval, `publishable` true, and the keys `approval_token`, `approved_by`, `approved_at`, `approved_record`, `approval_id`, `human_approved`, `site_data`, `site_record` at any depth. `write_package` (not called by the dry run; the dry run writes through `_Run.write`, whose output directory is confined by `check_out_dir` to a location under the system temp directory and outside the repository) refuses a path inside the repository (so never under `site/` or `data/`) and a run id that is not a plain name. There is no function that converts a package into site data. (VERIFIED: tests)

Existing review package code (`scripts/backfill_review_package.py`) is a Phase 1 generator over committed evidence and was not reused (INFERENCE: its inputs are Phase 1 records).

## 4. Mutation check

`docs/evidence/phase-2/wp7-2/feat003-mutation-results.json`: 19 controls, one textual mutation each, run in a temporary copy outside the repository: 19 KILLED, 0 SURVIVED. Controls: REVIEW, BLOCK, UNKNOWN and missing gate refusal, strict stop in the dry run, artifact hash, evidence (manifest digest), prompt generation, registry, stale gate, swapped gate, permission (binding and dry run PUBLISH), stale approval, binding self hash, binding check at preview time, package state, package forbidden keys, package path. (VERIFIED) The harness is kept as `kiro_mutation_check.py.txt` next to the result, because a new file under `scripts/` would change the script classification counts asserted by `test_adp_wp6_review_r1.py`.

## 5. Not done

- Real model analysis and real sources: NOT_EXECUTED (forbidden).
- Human review of any package: NOT_EXECUTED. H-1 stays UNAPPROVED and WP8 NOT_APPROVED.
