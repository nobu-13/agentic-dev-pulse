# Dual-agent engine verification (FEAT-002)

Branch `feat/phase1-autonomous-mvp`. Labels: VERIFIED, NOT_EXECUTED.

| Item | Result | Status |
|---|---|---|
| `python3 -m pytest tests/adp/test_adp_dual.py -q` | 55 passed | VERIFIED |
| `python3 -m pytest -q` | 1129 passed (baseline 1073 passed, 1 skipped, plus 55 new tests and one test that no longer skips) | VERIFIED |
| `git diff --stat ab21536 -- docs/evidence` | only additions (`dual-agent/`) | VERIFIED |
| Real Agent A, Agent B and Integration runs | none. Fixtures in the tests are written by the test code, not by a model | NOT_EXECUTED |
| Process independence of any real run | not established by this feature; the engine records an operator attestation only | NOT_EXECUTED |
| Model independence | not guaranteed; model names are UNKNOWN unless an agent writes one | UNKNOWN |

Abnormal cases with a rejecting test: A missing, B missing, input hash mismatch (output and bundle), different target versions, invalid evidence, invalid or non-bundle URL, integration missing, integration hash mismatch (four hashes), unresolved SEVERE contradiction, unlicensed source, mid-analysis failure (truncated file, FAILED run), copy of one output as A and B, output edited after registration, shared session reference, majority-vote rationale, unverified new FACT, undisposed claim, unresolved ja/en issue, incomplete checklist. Delivery refusal: independence not attested, evidence changed after ingest, dual block without manifest, forged summary, single-agent record in a dual directory.

One existing test (`test_past_evidence_is_byte_identical_to_the_baseline_commit`) lists the directories where new evidence files are allowed. `docs/evidence/phase-1/dual-agent/` was added to that list. No past evidence file was changed.
