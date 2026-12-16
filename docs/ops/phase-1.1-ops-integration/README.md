# OPS integration deliverables

Index of the deliverables of the OPS integration (main OPS Hotfix #20 into the Phase 1.1 branch). Public documents are in this repository. Non-public ones are kept outside the repository in the implementation workspace (`adp-p11-ops-integration-impl/`) and are not committed, because they are derived from private audit records or contain a patch for another pull request.

| Deliverable | Location | Public |
|---|---|---|
| OPS Integration Final Report (Japanese) | `final-report-ja.md` | yes |
| Prompt Contract Migration Specification | `../prompt-contract-migration-spec.md` | yes |
| Prompt Generation Registry | `../prompt-contract-generation-registry.md`, code `src/adp/generator_contracts.py` | yes |
| Scheduled Definition Contract | `scheduled-definition-contract.md`, pins `src/adp/scheduled_definition_pins.json` | yes |
| Legacy Candidate Verification Registry | `src/adp/legacy_verification_registry.json`, described in `../prompt-contract-generation-registry.md` | yes |
| Candidate Migration Matrix | `../phase-1.1-legacy-revalidation/candidate-migration-matrix.json` (with `legacy-verification.json`, `current-contract-gate.json`) | yes |
| OPS Safety Regression Matrix | `ops-safety-regression-matrix.md` | yes |
| Negative Test and Mutation Test Report | `negative-test-map.md`, `mutation-report.md` | yes |
| Evidence Governance Report | `evidence-governance-report.md` | yes |
| Clean Checkout Reproducibility Report | `clean-checkout-report.md` | yes |
| Remaining Finding Matrix | `hd-items-and-remaining-findings.md`, `remaining-findings-final.md` | yes |
| Phase 2 Integration Patch | `adp-p11-ops-integration-impl/phase2-integration/` | no |
| Phase 2 Integration Report | `adp-p11-ops-integration-impl/phase2-integration/` | no |
| Independent Review Report | `independent-review-report.md` (placeholder for the reviewer) | yes |
| Remote CI Report | `remote-ci-report.md` (placeholder, filled after the push) | yes |
| Incremental Audit Handoff | `adp-p11-ops-integration-impl/incremental-audit-handoff/` | no |
| Human Acceptance Checklist | `human-acceptance-checklist.md` | yes |
| PR Description Update Draft | `pr-description-draft.md` (the real PR description was not edited) | yes |
| Final defect closure: Remaining Finding Matrix | `../phase-1.1-final-defect-closure/remaining-finding-matrix.md` | yes |
| Final defect closure: Audit Unit Reuse Manifest (summary counts only) | `../phase-1.1-final-defect-closure/audit-unit-reuse-manifest.md`, `audit-unit-reuse-summary.json` | yes |
| Final defect closure: H8 Crew handoff | `../phase-1.1-final-defect-closure/h8-crew-handoff.md` | yes |
| Final defect closure: Phase 2 isolated integration report (no patch created, nothing non-public committed) | `../phase-1.1-final-defect-closure/phase2-integration-report.md` | yes |
| Final defect closure: Regression report | `../phase-1.1-final-defect-closure/regression-report.md` | yes |
| Final defect closure: PR description update draft | `../phase-1.1-final-defect-closure/pr-description-update-draft.md` | yes |
| Final defect closure: Independent Review Report (placeholder) | `../phase-1.1-final-defect-closure/independent-review-report.md` | yes |
| Final defect closure: Final report (Japanese) | `../phase-1.1-final-defect-closure/final-defect-closure-report.md` | yes |
| Final defect closure: audit originals, per-unit audit rows | private repository `nobu-13/agentic-dev-pulse-private`, not copied | no |

The generator contract record is appended in `../generator-contracts.md`; the Phase 2 handover notes are in `../phase2-integration-handover.md`.
