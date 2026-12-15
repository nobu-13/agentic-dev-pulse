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
