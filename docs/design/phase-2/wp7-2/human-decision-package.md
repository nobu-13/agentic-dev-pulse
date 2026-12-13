# Human Decision Package (WP7.2)

Status: awaiting decisions. This file records no decision and approves nothing. H-1 UNAPPROVED. WP8 NOT_APPROVED. Items from the Phase 1.1 handoff (D18 and others) stay in their own package at `docs/handoff/phase-1.1-crew/human-decision-package.md`.

| # | Decision | Options | Recommendation (not a decision) | Effect if undecided |
|---|---|---|---|---|
| 1 | H-1 rights basis and per-source permission evidence | Grant, narrow, refuse | Out of scope for an agent | WP8 cannot start |
| 2 | Registry enablement, transport approval, budget approval, scope approval, publication approval | Per item | Out of scope for an agent | No real collection |
| 3 | `run_dry` default on REVIEW | Keep (previews on REVIEW), or switch to strict (changes WP7.1 test expectations) | Use `run_publication_candidate` for any publication path; decide the `run_dry` default before WP8 | Residual risk stays: a preview can be written on REVIEW |
| 4 | Source of `release_status` (gate is always REVIEW on collection records) | Source field, reviewer entry | A reviewer entry bound to the record | Candidate path writes no preview on synthetic data |
| 5 | Treatment of METADATA_CHANGED in update detection | Trigger agents or only record | Record only until a human sets the rule | Status UNKNOWN |
| 6 | RSS or HTML only change (record text comes from the Atom copy) | Re-analyse, or accept manifest only detection | Decide before real sources | A change visible only in RSS or HTML gives NO_UPDATES for analysis |
| 7 | `kiro_collect` as input of `run_dry` | Wire in WP8, or keep separate | Wire after item 2 | Collection and dry run stay separate paths |
| 8 | H6 ledger v2 parser | A (one parser in `evidence_integrity`), B (second parser), C (import) | A | Open notice |
| 9 | Trust anchor D-002 | Approve or keep CANDIDATE | Human with repository admin rights | `ANCHOR_UNAPPROVED` notice remains |
| 10 | D18 (`artifact-hashes.json` blob) | Accept or revert | See the Phase 1.1 package | Ledger stays `CANDIDATE_UNAPPROVED` |
| 11 | H3 review of the `build.yml` diff in the patch | Review and accept | A reader other than the agent | Patch not accepted |
| 12 | H8 browser acceptance | Run on a machine with a browser | Crew or human | NOT_EXECUTED |
| 13 | XR-3 independent review | Name a reviewer | Reviewer who did not write the code | Pending |
| 14 | Repository governance and reviewer naming | See `wp8-prep/repository-governance-proposal.md` | Follow the proposal | Open |
| 15 | Reintegration into PR #18 | Follow `reintegration-runbook.md` | After items 8, 9, 11 | Phase 1.1 stays unintegrated |
