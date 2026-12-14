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
| 16 | WP8 blocker: `run_dry` default previews on REVIEW (XR-3 v2 code review, confirmed) | Flip the default to strict, or forbid `run_dry` on any publication route; add a test that fails on a non-test caller | Decide and implement before WP8 (extends item 3, which stays open) | WP8 cannot start |
| 17 | WP8 blocker: self-asserted `independent_reanalysis` flag (XR-3 v2 code review) | Require the consuming stage to compare the reanalysis hash or record id against `previous["current_sha256"]` | Add as an explicit WP8 checklist item | WP8 cannot start; the flag must not release content |
| 18 | Technical decision: the `Release status: <label>` sentence as the only official source of `release_status` | Adopt as the sole official format, or keep it as one synthetic format only | Not adopted as the sole official format. It stays one synthetic format used by tests. Real source rules wait for WP8 after item 1 | Real sources mostly resolve to `unknown` and the gate stays REVIEW |
| 19 | Technical decision: AST guard for the Phase 1.1 independence check (`test_adp_wp72_i1_guard.py`) | Accept the static scan alone, or accept it with dynamic verification | Adopted only together with the dynamic tests (write recording, tree hashes, imported-module set). The static scan alone does not prove that no file is written | If the dynamic tests are removed or fail, the guard is not accepted |
| 20 | Technical decision: residual risks, resume and retry. (a) No blanket acceptance of residual risks; each one stays listed as open. (b) Re-scanning from the first page on Resume is allowed provisionally, only while no re-Request occurs. (c) The absence of an automatic Retry on GitHub is acceptable | Accept, or add implementation | (a) keep every risk individually open. (b) Provisional: re-check when a transport that can issue a re-Request is approved. (c) Acceptable for the synthetic scope | (b) loses its allowance as soon as a re-Request can occur |
| 21 | Prompt generation update: re-analysis path and binding of generation to Artifact Hash (closeout) | Keep Fail Closed, or implement the path | Architect recommendation, not a human approval: keep Fail Closed stop; do not delete old-generation Artifacts; on a Prompt generation update extract the affected Records, re-analyse under the new generation, generate Revision Provenance, bind Gate and approval to the new Artifact Hash, never reuse an old approval; do not treat independence as proven while the trust anchor is unapproved. Not implemented in WP7.2. Handle after the Phase 1.1 formal integration and before WP8 starts | WP8 cannot start; stale-generation Records stay refused |

Note: the XR-3 v2 independent re-review verdict is APPROVED. It is a code-review verdict only, not a human approval and not an Architect approval. It does not close item 13 or items 16 and 17.

Note on items 18 to 20: they record technical decisions taken during the final hardening, not human approvals. They do not approve H-1, H6, D18, D-004, the trust anchor, a new quality evaluation contract, a real Transport, formal integration or publication. All of these stay UNAPPROVED. WP7.2 awaits final acceptance. WP8 is not started.

Note on item 21: the closeout record is `CLOSEOUT_REPORT_JA.md` and `deferred-risk-register.md` in this directory. The Architect's evaluation is not a human approval. H-1 UNAPPROVED, WP8 NOT_APPROVED.
