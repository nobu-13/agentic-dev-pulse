# Deferred Risk Register (WP7.2 closeout)

Status: records decisions of the Architect recommendation and open items. It is not a human approval. H-1 UNAPPROVED. WP8 NOT_APPROVED. Nothing here is implemented in WP7.2.

| ID | Risk | Disposition | Required before | Status |
|---|---|---|---|---|
| R1 | Availability check can produce a false BLOCK | Provisionally tolerated (fail closed side) | Re-check with real data | OPEN, tolerated |
| R2 | No re-analysis path after a Prompt generation update | Mandatory fix. See human decision item 21 | WP8 start | OPEN, required |
| R3 | Prompt generation value is not bound to the Artifact Hash | Mandatory fix | WP8 start | OPEN, required |
| R4 | Trust anchor for independent re-analysis is unapproved | Awaits human approval. Independence is not treated as proven | WP8 start | OPEN, human decision |
| R5 | Browser acceptance not re-run after the final code | Accepted for this synthetic acceptance only. Repeat in the final integrated environment | Formal acceptance | OPEN, tolerated now |
| R6 | macOS and Windows not verified | Stays NOT_EXECUTED | Formal acceptance | NOT_EXECUTED |
| R7 | A verification script wrote tracked Phase 1 Evidence (procedure violation) | Run write-capable verification only in an isolated worktree | WP8 start | OPEN, required |

Unchanged states: H-1, H6, D18 and D-004 stay UNAPPROVED. Phase 1.1 formal acceptance NO-GO. Formal integration NOT_APPROVED.
