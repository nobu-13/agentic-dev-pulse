# Audit Unit Reuse Manifest (C6.3, public summary)

Counts and classifications only. No private audit original and no per-unit row is in this repository. The summary file is `audit-unit-reuse-summary.json`; it is produced by `scripts/audit_unit_reuse_summary.py` from the non-public `units.json` of the private incremental audit (read only, never written here).

## Input

| Item | Value |
|---|---|
| Source | private repository `nobu-13/agentic-dev-pulse-private` at `cd658ef556f1d330857010f81e036d2e3a9190b5`, `audits/phase-1.1/incremental-acceptance-45f7323/units.json` |
| Bytes, SHA-256 | 4849779, `1813909ff29d7c3a584910c351629874fb74cd56f30c0ae0daed1c21f92f4722` |
| Also read | `reuse-recalc.json` (2442 bytes, SHA-256 `3de0e80c0e5c7f1826a2d3704f9914ac26cbb921e19c81b31e1c52b7178de4bc`) |
| Audit target of the units | the Crew candidate set at the audited commit `45f7323` (unit generation is Crew candidates plus 14 Metadata-only units from approved data and 4 site template units) |
| Line compared against | the 34 canonical candidates of `canonical-candidate-registry.json` (FEAT-003) |

## What the earlier numbers are

| Earlier statement | Result here |
|---|---|
| 1975 units in total | 1982 unit rows, 1975 unique (update, text) pairs; the 7 extra rows are duplicates. The count of 1975 is a pair count, not a row count |
| 1479 independently confirmed | **Not reproduced.** No per-unit verification record exists in the repository or in the private audit folders read. The private `reuse-recalc.json` records that the earlier class 1 results of the prior audit (1677 of 1711 pairs) are subagent estimates or deterministic comparisons without a per-unit reading record, and that independent reading records total about 53 (34 findings plus about 19 manual checks) |
| 1425 reusable | **Not reproduced and not a confirmed value.** The private recalculation also marks the similar instruction figure (about 1470) NOT_REPRODUCED |
| 496 unconfirmed | follows from the two above; not used |

## Rule applied

A unit is REUSABLE_VERIFICATION only if an individual verification record exists and body (JA and EN hash), evidence, applicability conditions and verification meaning are unchanged. A changed commit SHA alone does not invalidate a unit. Identity is never decided by body hash alone. A unit with no individual record is UNVERIFIED.

Fields checked per unit, and what could be checked:

| Field | Checked? |
|---|---|
| unit_id, update_id, claim_id | yes (claim_id matches the canonical claim; the unit index is not used for claims) |
| JA and EN body hash | yes, SHA-256 of the canonical candidate text against `ja_sha256` and `en_sha256` |
| Applicability conditions | yes where they are separate units (`contextual.applicability_conditions[]`, 45 units): same body comparison |
| Evidence hash | **not recomputed.** The derivation of the audit's `evidence_sha256` is not documented in the repository, so it is not compared. This cannot make a unit REUSABLE because no verification record exists anyway |
| Verification contract, generation, Reviewer, result, verified commit | **no per-unit record exists**; absent for every unit |

## Result (against the canonical line)

| Class | Units | Meaning |
|---|---|---|
| REUSABLE_VERIFICATION | **0** | no unit has an individual verification record |
| UNVERIFIED | 1926 | body identical in the canonical candidate (JA and EN hash), but no individual verification record. Reuse is not claimed |
| REVALIDATION_REQUIRED | 56 | 38 units whose body changed in the canonical candidate (closure edits), plus 18 Metadata-only or site template units whose canonical candidate has a different schema (identity is not decided by body hash alone) |
| NEW_UNIT | 5 | claims in the canonical candidates that no audit unit names |
| SUPERSEDED | 0 | no audited claim is absent from the canonical candidate |
| MISSING_EVIDENCE | 0 | every update has a canonical record. Units that depend on the missing final 39 findings or on missing independent verification are not counted here, they are covered by UNVERIFIED |

Totals: 1982 audited unit rows plus 5 new units = 1987.

Notes:

- 36 audited units equal a pair of the earlier audit in the same article (`reuse-recalc.json`). None of them was a finding path of the earlier audit, so none carries independent verification.
- The two candidate lines are not mixed: counting is by the canonical candidate per update, with historical revisions not counted a second time.
- This manifest does not say any unit is verified. The next independent audit starts every unit as PENDING; UNVERIFIED units with identical bodies are the cheapest to verify, not exempt.
