# Remaining Finding Matrix (final defect closure, C6.1)

Builds on `docs/ops/phase-1.1-ops-integration/hd-items-and-remaining-findings.md` and `remaining-findings-final.md` (both stay as they are). Rules applied: nothing is CLOSED (CLOSED needs an independent verification that no agent of this task performed); no safety MEDIUM is downgraded; P0/P1 fixes only with the full finding text and the original source; non-critical LOW goes to the P2 backlog.

Sources read for this matrix: the repository, and (read only, nothing copied) the private audit repository `nobu-13/agentic-dev-pulse-private` at `cd658ef` (`audit-input-recovery.md`). Private finding text is not quoted here.

## Summary

| Group | Findings | Status after this task |
|---|---|---|
| Fix candidate, awaiting independent verification | SA-002, SC-010, SC-014, SC-036, NA-013 | FIXED_IN_CANDIDATE, UNVERIFIED. No independent verification exists, so none is CLOSED. The four safety MEDIUM items still count as open safety MEDIUM triggers (Quality Contract v2 Layer 1) |
| Unresolved or on hold | A-017, B-004, A-019, SD-002 | OPEN or ON_HOLD, with a concrete blocker each (below) |
| Other | SA-008, ND-001, ND-002, ND-003, ND-007, HD-CVE-SOURCE, HD-NA008-RULE | P2 backlog or human decision (below) |

## Per finding

| Finding | Severity (as recorded) | Source found in the repository | Full finding text obtainable | Status | What this task did | Blocker or next step |
|---|---|---|---|---|---|---|
| SA-002 | MEDIUM, safety | `phase-1.1-closure-revision-candidates/aidlc-release-v1.0.0/` (r1) and r2 candidate | Yes, in the private audit; the candidate carries the repository wording | FIXED_IN_CANDIDATE, UNVERIFIED | No new fix. The candidate for v1.0.0 is the canonical candidate of its update (`canonical-candidate-registry.md`); its independent verification is NONE | Independent check by a reviewer who did not write the fix |
| SC-010 | MEDIUM, safety | closure r1 `aidlc-release-v2.11.1`, r2 candidate | same | FIXED_IN_CANDIDATE, UNVERIFIED | none beyond the above | same |
| SC-014 | MEDIUM, safety | closure r1 `aidlc-release-v2.11.4` | same | FIXED_IN_CANDIDATE, UNVERIFIED | none beyond the above | same |
| SC-036 | MEDIUM, safety | closure r1 `aidlc-tag-v2.1.4` | same | FIXED_IN_CANDIDATE, UNVERIFIED | none beyond the above | same |
| NA-013 | per audit | the seven r2 Metadata-only candidates carry `finding_ids` NA-013 and a pinned `follow_up_changelog` (the older doc says five; seven exist, see `candidate-lineage-correction.md`) | Final 39 findings (NA/NB/NC) are MISSING (`audit-input-recovery.md`); the finding id and the candidate wording exist, the audit text does not | FIXED_IN_CANDIDATE, UNVERIFIED | Confirmed that all seven canonical Metadata-only candidates carry the finding id | Independent verification; the final-39 source is missing |
| A-017 | MEDIUM, safety | `docs/handoff/phase-1.1-crew/claim-work-packages/open-findings.json`: status NEEDS_INDEPENDENT; scope: safety-weakening changes in v2.11.5, v2.11.0 and v1.0.0 that no claim states yet | Scope only in the repository | OPEN (UNRESOLVED) | No fix. The v1.0.0 portion is a residual (SA-001 LOW) in the private incremental audit | Needs an independent reading of the v1.0.0 source for the semgrep exclusion statement, which this task did not do. Not downgraded |
| B-004 | MEDIUM, safety | same file: status HANDED_OFF_KIRO_CREW, `needs_source_decision` true; scope: v0.1.8 summary wording is in scope, README and release note caveats need a source decision | Scope only | OPEN (UNRESOLVED) | No fix | The source scope (README and release body) is a human decision recorded as not made |
| A-019 | LOW | same file: DEFERRED; "Fixed wording of the metadata-only page; belongs to the site rendering work" | Only the one-line scope in the repository and a short description in the private incremental audit (7 stored summaries of the approved Metadata-only records v0.1.0 to v0.1.6 say that only release metadata is available, while the page detail says a later CHANGELOG has a section) | ON_HOLD, resolution attempted, not completed | Human approval to fix this time was given. The page detail side is already covered by the canonical Metadata-only candidates (`display_text`, NA-013). The stored `record.summary` side was not changed | Concrete blockers: (1) the stored summary lives in the approved records under `data/`, which is frozen and must not change here; (2) a revised summary needs a new candidate, but the Metadata-only candidate schema (`adp-metadata-only-record/v1`, `additionalProperties: false`) has no summary field and HD-MO-SCHEMA (a schema change) is undecided; (3) the exact original finding text is not in the repository. Next step: decide HD-MO-SCHEMA, then create a candidate through the reviewed Revision path |
| SD-002 | MEDIUM | the private audit only; governance | Not in the repository | OPEN, human decision | No change | Branch protection, CODEOWNERS and required checks are human settings. This task does not change GitHub settings. The same-principal identity limitation is not treated as solved |
| SA-008 | LOW | the private audit only (a residual of A-015: a label that is inexact for one commit) | Not in the repository | P2 BACKLOG | Recorded in the P2 backlog below | none |
| ND-001, ND-002, ND-003, ND-007 | not in the repository | none | No | NOT_EXECUTED, P2 BACKLOG | none | No source material exists. Not guessed |
| HD-CVE-SOURCE | human decision | `hd-items-and-remaining-findings.md` (one CHANGELOG source read, blob SHA recomputed) | n/a | HUMAN DECISION OPEN | none | Whether to correct the published v2.8.1 caveat is a reviewed-candidate and human decision |
| HD-NA008-RULE | human decision | NA-008 appears only as a finding id in v2.7.0 candidates | n/a | HUMAN DECISION OPEN (provisional) | none | No rule text exists in the repository |

## P2 backlog (non-critical LOW and unexecuted items)

| Item | Reason it is P2 | Note |
|---|---|---|
| SA-008 | LOW, no safety effect | label wording residual of A-015 |
| A-019 (stored summary side) | LOW | after the HD-MO-SCHEMA decision |
| ND-001, ND-002, ND-003, ND-007 | no source material | cannot be rated until the source exists |
| Phase 1 finding labels (INT-\*, TAG-ONLY, WP4 ids) not carried by the Crew regeneration of 27 updates | human review item recorded by FEAT-003 | not claimed verified |

## What this task did not do

It did not fix any P0 or P1 item beyond the candidates that already exist, because for A-017 and B-004 the full original text and a source decision are not in the repository. It did not move any finding to CLOSED. It did not run an independent verification.
