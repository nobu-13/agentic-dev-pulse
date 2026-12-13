# H6: ledger v2 analyzer, design and recommendation

Status: DESIGN, NOT_IMPLEMENTED, needs a human decision. Nothing here was approved.

## Problem

`2b78fb6` has `evidence_guard.parse_ledger`, which accepts only `adp-evidence-ledger/v1` (keys `schema`, `entries`) at `docs/evidence/phase-2/ledger.json`. The Phase 1.1 ledger `docs/evidence/ledgers/phase-1.1.json` is `adp-evidence-ledger/v2` (keys `schema`, `phase`, `root`, `registration`, `entries`). The Phase 2 design (`evidence-governance-design.md` section 5.2) wants `registration.main_commit` to be 40 hex, but the Phase 1.1 ledger has `main_commit: null` until a human approves the registration (`CANDIDATE_UNAPPROVED`).

## Current state on the merged tree (measured)

- Phase 1.1 already has a v2 parser: `src/adp/evidence_integrity.py` `parse_ledger(data, path)`. It checks exact keys, schema bound to path (v2 only at the Phase 1.1 path, v1 only at the Phase 2 path, no downgrade), `phase` and `root`, 40-hex `source_commit` and `tree`, `main_commit` null or 40 hex, disjoint `registration.entries` and `entries`. CI runs it in the `evidence-integrity` job.
- Phase 2 `evidence_guard` does not parse v2. The r3 patch only exempts the two Phase 1.1 ledger files from `UNEXPECTED_FILE` (`P11_LEDGER_FILES`) and refuses deleting or renaming them. Their append-only content rule is left to `evidence_integrity`.
- On the merged tree both validators pass for `--base-ref e2aea21` and `--base-ref 2b78fb6`.

## Options

| Option | What it is | Cost | Risk |
|---|---|---|---|
| A. Keep one parser (recommended) | `evidence_integrity.parse_ledger` is the only v2 authority. `evidence_guard` keeps exempting the two files and never reads them. A test in the Phase 2 suite asserts that both CI jobs exist and that the exemption list equals the ledger plus anchor paths | Almost nothing. One test | Two guards with separate scopes. A change to the exemption without the other job would leave the ledger unchecked. The test covers this |
| B. Port a v2 parser into `evidence_guard` | Second parser, same rules, plus `LEDGERS = [(v1, phase-2 root), (v2, phase-1.1 root)]` in `_history_checks` as in design 7.1 | Large: history walk per ledger, new violation codes, mutation tests (design C3, C6, C7) | Two parsers can drift. A difference between them is itself a bypass |
| C. Make `evidence_guard` import the Phase 1.1 parser | Single implementation, called from both | Medium. Couples the Phase 2 guard to a Phase 1.1 module that the Phase 2 owner does not control | A change to the shared parser silently changes the Phase 2 guard |

## Recommendation

Option A for the integration PR. The Phase 1.1 validator already enforces every rule of design sections 5.2 and 6 (`LEDGER_REGISTRATION_CHANGED`, tree id recomputation, union merge rule, history walk) and passed on the merged tree. A second parser adds drift risk without adding a check. Revisit option C only if the Phase 2 owner wants one CI job instead of two.

Decisions that stay with a human:

1. `registration.main_commit`: keep `null` until the Phase 1.1 tree is approved and merged, then fill it only by the approval procedure. The Phase 1.1 parser already accepts null as the candidate state. Design 5.2 should be edited to say so ("null while CANDIDATE, 40 hex after approval") rather than the Phase 1.1 ledger being forced to a value that does not exist yet.
2. Trust anchor approval (D-002): not touched. The `ANCHOR_UNAPPROVED` notice remains.
3. Whether the single exemption test of option A is enough, or the Phase 2 owner prefers option B for defense in depth.

## Test sketch for option A (not implemented)

- The exemption tuple `P11_LEDGER_FILES` equals `{evidence_integrity.P11_LEDGER, evidence_integrity.ANCHOR_PATH}`.
- `.github/workflows/build.yml` has an `evidence-integrity` job that runs `scripts/evidence_integrity_check.py`.
- A merged tree with a modified registered Phase 1.1 file fails `evidence_integrity_check` (already covered by the Phase 1.1 mutation tests).

## Not done

No code change was made for H6. No parser was written. The recommendation was not reviewed by a human.
