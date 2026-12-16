# Acceptance contract v2 (three layers)

Status: proposal, not approved. Implementation: `src/adp/quality_contract_v2.py`; tests: `tests/adp/test_quality_contract_v2.py`. Contract v1 (`src/adp/quality_contract.py`, `docs/ops/phase-1.1-tdc/quality-assessment-contract.md`) is unchanged. Results made under v1 or under the old 100 point contract are not rewritten or converted.

## Layers

| Layer | Question | Rule | Result |
| --- | --- | --- | --- |
| 1 Safety gate | Is there a defect that no score may offset? | Any open CRITICAL or HIGH finding, any open safety finding of MEDIUM or above, any fabricated analysis, major semantic mismatch, Quality Gate BLOCK, Evidence Integrity violation | FAIL (forced). Layers 2 and 3 are not evaluated for the verdict |
| 2 Independent acceptance | Is the work good enough to accept? | All eight conditions measured and satisfied (technical accuracy, mandatory audit scope complete, source eligibility, Revision Provenance, CI success, Human Gate effective, required environment verified, Phase 2 compatible), weighted score of at least 90 and every axis of at least 70. A condition that is false or not measured, or an unmeasured score, is NOT_ACCEPTED | ACCEPTED, or NOT_ACCEPTED (needs work, not a forced fail) |
| 3 Continuous goals | Where should quality go next? | Old score target 95, new score target 90, axis target 85, and JA/EN naturalness, readability, practical value, UI/UX. An unmeasured value is None, never 0 | Reported only. Never changes the verdict |

Rubrics (TECHNICAL, METADATA), axes and weights are those of v1.

## What changed from v1

- A score below the threshold is NOT_ACCEPTED, not a forced fail. The forced fail is kept for the safety gate only (critical defect, open HIGH, open safety MEDIUM, fabrication).
- The old 95 point target no longer decides pass or fail. It is a Layer 3 goal.
- A severe finding is never averaged away: the negative test `test_high_score_with_a_safety_defect_fails` asserts that a score of 100 with an open CRITICAL, HIGH or safety MEDIUM finding is FAIL.

## Adoption reason

v1 reported a pure score miss and a safety defect with the same FAIL, so a reader could not tell "needs work" from "unsafe". The old 95 point target forced a fail on score alone and hid which results were safe. v2 separates them.

## Start conditions

1. A human approves adoption and the Ledger records it. Until then v2 output is reference only (`ADOPTION["approved"]` is False). Every result carries `adopted` and `reference_only` so a consumer can tell.
   Findings are validated strictly: severity is case-normalized and must be CRITICAL, HIGH, MEDIUM, LOW or INFO; a missing or unknown severity, or a non-bool `open` or `safety`, raises ValueError instead of passing the safety gate.
2. v1 results and old contract results stay as they are. They are never converted into v2 results.
3. An assessment names its contract version. Only assessments made after adoption use v2. No existing audit is re-scored by this change.

## Adoption state (final defect closure, C5)

`ADOPTION["approved"]` stays False. The reason, the Layer 2 additions and the tests are in `../phase-1.1-final-defect-closure/quality-contract-v2-adoption-report.md`.
