# PR #19 description update (draft, final defect closure)

Draft only. The real PR description was not edited. A human copies what is useful. Nothing here declares acceptance.

---

## Final defect closure (Phase 1.1)

- **Verification receipt.** `analyze-prepare --run-decision` writes `run-binding.json`; `run-targets-verify` writes `verification-receipt.json` only on exit 0. Register, integration-prepare, dual-ingest, analyze-ingest and deliver refuse a bound directory without a valid receipt. 25 negative tests and 19 receipt mutants (all killed). New prompt contract generation `prompt-contract-v3-u`; `v3-t` is LEGACY and byte-identical.
- **Limits stay.** AI launch is not prevented by code (no Python module starts the AI roles). Test 7 is PARTIALLY_ENFORCED, Test 8 is NOT_ENFORCED. Acceptance of unverified artifacts is rejected for receipt bound directories only.
- **Canonical candidate line.** All 34 updates have exactly one canonical review candidate (17 Crew, 2 closure r1, 8 closure r2, 7 Metadata-only). 27 technical canonical candidates are REVALIDATION_REQUIRED. No candidate is approved or published.
- **Quality Contract v2.** Layers 1 to 3 implemented in code; `ADOPTION["approved"]` stays False because the repository has no Ledger record of the human approval.
- **Remaining findings.** SA-002, SC-010, SC-014, SC-036 and NA-013 are fix candidates awaiting independent verification; none is CLOSED. A-017, B-004, A-019 and SD-002 are open or on hold with blockers (`remaining-finding-matrix.md`).
- **Audit unit reuse.** The earlier 1425 reusable value is not reproduced. Against the canonical line: REUSABLE_VERIFICATION 0, UNVERIFIED 1926, REVALIDATION_REQUIRED 56, NEW_UNIT 5 (`audit-unit-reuse-manifest.md`).
- **Phase 2 (PR #18 `2fcc4ecf`).** Isolated trial only: Vitest 756 passed, Astro Check 0 errors, build OK; 16 Python pin and allowlist tests fail until a reviewed compensating patch exists. PR #18 was not changed. H8 browser acceptance is NOT_EXECUTED (`h8-crew-handoff.md`).
- **Unchanged.** Approved data (34), Approval Registry, Phase 0/1 evidence, Ledger, trust anchor (CANDIDATE_UNAPPROVED), audit row digest, old prompt contracts. GA4 stays suspended. No Scheduled Task registered.

## Open

Verdicts and the exact numbers are in `final-defect-closure-report.md`. The independent review, the push and the remote CI are pending (`independent-review-report.md`, `remote-ci-report.md`). The execution boundary acceptance criterion (Test 8) needs a human decision.
