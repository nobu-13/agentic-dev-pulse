# WP7.2-C: analysis and revision compatibility, JA/EN parity, availability (XR-2)

Status labels: VERIFIED / INFERENCE / UNKNOWN / NOT_EXECUTED. All data is synthetic. No model was called and no article was generated.

## 1. Revision compatibility adapter

Module: `src/adp/kiro_revision_compat.py` (Phase 2 only). Tests: `tests/adp/test_adp_wp72_review.py`.

- The Phase 1.1 contract (`docs/handoff/phase-1.1-crew/revision-generation-contract.md` at cdfc918, read with `git show` only) was studied for the scenarios it names: new analysis versus edit, claim removal, independent reanalysis, hand edits, and the rule that output is always `CANDIDATE_UNAPPROVED`. (VERIFIED: read)
- `adp-revision/1` is NOT adopted. The adapter defines its own input `adp-kiro-revision-compat-input/v1` and result `adp-kiro-revision-compat/v1`. (VERIFIED: source and tests)
- Phase 1.1 candidates are NOT ingested. An input with the Phase 1.1 schema marker, or with `content_revision`, `is_new_analysis` or `prompt_contract_stamp`, is refused with `PHASE11_CANDIDATE_NOT_INGESTED`. Inputs must say `synthetic: true`. (VERIFIED: test)

| Scenario | Detected when |
|---|---|
| NEW | no previous state |
| UNCHANGED | same claims, scope, evidence, prompt generation, origin |
| CLAIM_ADDED / CLAIM_REMOVED | claim ids differ |
| CLAIM_TYPE_CHANGED | same id, different type |
| CLAIM_TEXT_CHANGED | same id and type, different text |
| SCOPE_CHANGED / EVIDENCE_CHANGED / PROMPT_CHANGED | the matching digest or generation differs |
| HAND_EDIT | origin is HAND_EDIT |
| CORRECTION_CANDIDATE | any claim change, evidence change or hand edit |

Every scenario except NEW and UNCHANGED sets `awaiting_independent_reanalysis`. It clears only when `independent_reanalysis` is the boolean `true` and the origin is `AGENT_ANALYSIS`; any non-boolean value is refused with `INPUT_MALFORMED` (XR-3 review fix, 2026-12-14). A hand edit never clears it, and a first analysis with origin HAND_EDIT yields `NEW` plus `HAND_EDIT` and awaits reanalysis. The flag is self-asserted by the input: the adapter does not tie it to a distinct analysis hash or record id, so a later stage must verify it (open limit, NOT_EXECUTED). The result carries `state: CANDIDATE_UNAPPROVED` and `approval: null`. Nothing here approves content.

Update (WP7.2 completion, Track D): the boolean no longer clears the wait. It is ignored, and a hash bound reanalysis record replaces it; see `revision-provenance-hardening.md`.

## 2. JA/EN contract checks (STRUCTURAL_STUB)

`check_claim_parity` compares numbers, versions, product names, plan words, regions, negation, the UNKNOWN type and the fact versus insight type of one claim pair. Codes: NUMBER_MISMATCH, VERSION_MISMATCH, PRODUCT_MISMATCH, PLAN_MISMATCH, REGION_MISMATCH, NEGATION_MISMATCH, TYPE_MISMATCH, UNKNOWN_MISMATCH, FACT_INSIGHT_MISMATCH. (VERIFIED: 11 mismatch cases and one clean pair)

This is a stub. It cannot judge translation faithfulness. A bilingual human review is NOT_EXECUTED. The word lists (plans, regions) are small and fixed (INFERENCE: other plans or regions are not detected). The Japanese negation detector is a regular expression and will miss unusual phrasing (INFERENCE).

## 3. Availability inference (XR-2) changes in `kiro_analysis.py`

The quality contract and the 95 threshold are unchanged. Insufficient evidence yields UNKNOWN; the aim is fewer false GA claims. The enum `AVAILABILITY` is unchanged.

| Case | Before | After |
|---|---|---|
| `Tokyo: Kiro is generally available.` | GA | UNKNOWN (label prefix is a scope cue) |
| qualifier on the next physical line (`...available\nfor Pro users.`) | GA (sentence split on newline) | UNKNOWN (single line wraps are joined) |
| `Kiro is generally available.\nFor Pro users only.` | GA | UNKNOWN (a following sentence that starts with a qualifier narrows the claim) |
| region, plan, product limits, future, deprecated, retired, quoted GA | UNKNOWN | UNKNOWN (unchanged, now covered by tests) |
| `Kiro CLI is generally available.` with `product="Kiro"` | GA | UNKNOWN, reason SUBJECT_MISMATCH |

Line joining keeps a break after end punctuation, a colon, a blank line, a list marker or a heading. (VERIFIED: tests)

Known limits:
- Subject checking is opt-in (`assess_availability(..., product="Kiro")`). It is not wired into `_check_availability`, so the pipeline still accepts a GA claim about a component when no product is passed. (VERIFIED: source) Wiring it changes golden synthetic analysis output and needs its own decision.
- The label prefix rule also demotes harmless labels such as `Update: Kiro is generally available.` to UNKNOWN. This is deliberate (INFERENCE: fewer false GA over more GA).
- A following sentence starting with `In`, `For`, `On` and similar words demotes the claim, except `In addition`.
- Real source wording is UNKNOWN: only synthetic sentences were tested.
