# OPS integration: Human Acceptance Checklist

For the human reviewer of PR #19 after the OPS integration. An agent cannot tick these boxes; every item is a human decision or a human check. Nothing here was approved by an agent.

## Decisions

- [ ] HD-AI-LAUNCH-GATE: accept that run-targets-verify gates the AI role launch only through exit codes and the prompt order, or require a code level receipt (for example `dual-register-run` refuses a role run without a passed verification) before any Scheduled Task is registered.
- [ ] HD-CANDIDATE-LINE: choose the publication line for the 27 technical articles (Crew candidates, or the revision and closure candidates). The Candidate Migration Matrix assumes the second; the reuse of prior verification depends on this choice.
- [ ] Accept the new prompt contract generation `prompt-contract-v3-t` and the CURRENT to LEGACY transition of `prompt-contract-v3-s` (`docs/ops/prompt-contract-migration-spec.md`).
- [ ] HD-V2-ADOPTION, HD-MO-SCHEMA, HD-CVE-SOURCE, HD-NA008-RULE (`hd-items-and-remaining-findings.md`).
- [ ] Phase 2: whether the isolated integration patch (evidence_guard per H6 option A, WP6 audit addendum, reviewed re-pins) goes to the Phase 2 owner. PR #18 was not changed.
- [ ] Trust anchor (D-002/D-004): still a CANDIDATE; approving it is a separate human procedure.

## Checks

- [ ] Remote CI for the pushed HEAD is green, including the `evidence-integrity` job (`remote-ci-report.md`).
- [ ] The diff of this PR leaves `data/`, `docs/approvals/`, `docs/evidence/phase-0/`, `docs/evidence/phase-1/` and `docs/handoff/phase-1.1-crew/audit-line-digests.json` unchanged (`clean-checkout-report.md`, tree identity).
- [ ] No Scheduled Task is registered or enabled (`aidlc.json` and `kiro.json`: `NOT_REGISTERED`, `enabled: false`).
- [ ] GA4 stays suspended (`site/src/config/analytics-suspension.json`).
- [ ] Open safety MEDIUM findings SA-002, SC-010, SC-014, SC-036 remain open until an independent check; nothing was relabeled.
- [ ] H8 browser acceptance on Chromium, Firefox and WebKit, run by a human or the Crew (NOT_EXECUTED here). macOS Tab behavior is not resolved by this work.
- [ ] Independent review (`independent-review-report.md`) is filled by the reviewer.
- [ ] The PR description is updated from `pr-description-draft.md` by a human.

## Final defect closure additions

Appended by the final defect closure task (`../phase-1.1-final-defect-closure/`). Every box is a human decision or check; an agent cannot tick them.

- [ ] Execution boundary: AI launch is not controlled by code (verdict AI_LAUNCH_NOT_ENFORCED, Test 8 NOT_ENFORCED, Test 7 PARTIALLY_ENFORCED). Decide whether to re-define the acceptance criterion or to add an enforcement point outside Python (`execution-boundary-matrix.md`).
- [ ] Prompt contract generation `prompt-contract-v3-u` replaces `v3-t` as CURRENT (`verification-receipt-spec.md`).
- [ ] HD-CANDIDATE-LINE: confirm the canonical line (Crew as base, closure heads on top) recorded in `canonical-candidate-registry.md`, including the 10 hand edited closure heads that have no independent verification.
- [ ] Human review of the Phase 1 finding labels (INT-\*, TAG-ONLY, WP4 ids) that the Crew regeneration of 27 updates does not carry.
- [ ] Quality Contract v2 adoption: record the approval in the Ledger yourself; the repository holds none (`quality-contract-v2-adoption-report.md`).
- [ ] Independent verification of SA-002, SC-010, SC-014, SC-036, NA-013, and decisions on A-017, B-004, A-019 (needs HD-MO-SCHEMA), SD-002 (`remaining-finding-matrix.md`).
- [ ] The missing audit inputs (final 39 findings, independent verification of the 12 FAIL) are supplied or the scope is re-decided (`audit-input-recovery.md`).
- [ ] Audit unit reuse: the earlier 1425 is not confirmed; the next audit starts from `audit-unit-reuse-manifest.md` (REUSABLE_VERIFICATION 0).
- [ ] Phase 2: order of PR #18 and PR #19, and the reviewed compensating patch for the 16 failing pin tests (`phase2-integration-report.md`).
- [ ] H8 on Chromium, Firefox, WebKit and the macOS Tab check on the integrated tree (`h8-crew-handoff.md`, NOT_EXECUTED).
- [ ] Independent review (`../phase-1.1-final-defect-closure/independent-review-report.md`), push and Remote CI are pending.
- [ ] Trust anchor stays CANDIDATE_UNAPPROVED; branch protection, CODEOWNERS and required checks are not set by this work (SD-002). The same-principal identity limitation is not solved.
