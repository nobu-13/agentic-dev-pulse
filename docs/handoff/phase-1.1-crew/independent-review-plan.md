# Independent review plan

Purpose: make sure the revised claims were not checked only by the party that wrote them. Mechanical edits and the earlier hand edits (`revision-summary.json` reason: hand-edited, not output of an Agent run) are not independent reanalysis, and nothing here counts them as such.

## Roles

- Analysis agent: receives the claim work packages and the pinned source only. It does not receive the earlier fix proposals as truth and does not receive finding notes.
- Review agent: a different run with no access to the analysis agent's reasoning. Receives the analysis result and the pinned source.
- Human reviewer: decides all items in `human-decision-package.md`. Only a human closes a finding.

## Review scope

| Group | Count | Review |
|---|---|---|
| FULL_REANALYSIS claims | 64 | 100 percent second-agent review against the pinned lines |
| FOCUSED_RECHECK claims | 325 | 100 percent check of the edited or appended statements; for 25 percent (deterministic sample by claim ID hash, at least 3 per update) the whole claim is reviewed |
| EVIDENCE_RECHECK claims | 3 | 100 percent check of each reference |
| Deterministic items not packaged | 194 | Sample of 20 percent (at least 1 per update): confirm the triage reason is true (metadata only, Japanese only, or removal justified) by comparing with the approved record |
| Open findings in `claim-work-packages/open-findings.json` | 46 NEEDS_INDEPENDENT, 10 HANDED_OFF, 1 DEFERRED (see file) | Each needs a recorded verdict per finding ID |

The 392 claims were not reduced. The tiers only bound how much of each claim is reanalyzed. If a tier check fails, the claim moves to FULL_REANALYSIS.

## Verdicts

PASS, PASS_WITH_NOTE, FAIL, SOURCE_DECISION_NEEDED. Any FAIL goes back to the analysis agent once. A second FAIL goes to the human reviewer.

## Score

The 95 point audit target is not measured by this plan. The score stays NOT_EXECUTED until an independent re-audit with the original method is run by a human-approved party. Do not estimate it.

## Record

Per claim: package ID, verdict, reviewer run ID, evidence refs checked. No audit original text.
