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
| EVIDENCE_RECHECK claims promoted from the deterministic set | 178 | 100 percent check of every statement and reference (technical meaning, FACT / INFERENCE / UNKNOWN, evidence refs, applicability, safety, hand-written technical claims). Includes register-only edits to safety and applicability claims. No sampling. See `deterministic-classification.json` |
| FOCUSED_RECHECK claims | 325 | 100 percent check of the edited or appended statements; for 25 percent (deterministic sample by claim ID hash, at least 3 per update) the whole claim is reviewed |
| EVIDENCE_RECHECK claims | 3 | 100 percent check of each reference |
| Deterministic style items not packaged | 16 of the 194 | Seeded 20 percent sample per update (8 items, at least 1 per update, `deterministic-classification.json` `sampled`): confirm the change is pure register or notation by comparing with the approved record. If the sample finds a technical defect, that style class (`STYLE_REGISTER` or `STYLE_NOTATION`) switches to a check of every item (`adp.crew_classification.escalate`). Sample state: NOT_VERIFIED |
| Open findings in `claim-work-packages/open-findings.json` | 46 NEEDS_INDEPENDENT, 10 HANDED_OFF, 1 DEFERRED (see file) | Each needs a recorded verdict per finding ID |

The 392 independent claims were not reduced, and 178 of the 194 earlier deterministic fixes are now packages too (570 packages: 64 full, 325 focused, 181 evidence). The tiers only bound how much of each claim is reanalyzed. If a tier check fails, the claim moves to FULL_REANALYSIS.

## Verdicts

PASS, PASS_WITH_NOTE, FAIL, SOURCE_DECISION_NEEDED. Any FAIL goes back to the analysis agent once. A second FAIL goes to the human reviewer.

## Score

The 95 point audit target is not measured by this plan. The score stays NOT_EXECUTED until an independent re-audit with the original method is run by a human-approved party. Do not estimate it.

## Record

Per claim: package ID, verdict, reviewer run ID, evidence refs checked. No audit original text.
