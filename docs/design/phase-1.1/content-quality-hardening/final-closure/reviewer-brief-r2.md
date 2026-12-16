# Reviewer brief: Japanese basis strings and re-adjudication (final closure, FEAT-005)

Author of the inputs: the implementer. Nothing in this brief or in the files it points to has been reviewed by a person or by a separate reviewer. No separate reviewer was available to the implementer in this run, so every statement below is **implementer-reviewed only**. A reviewer who did not write these inputs must do the work in sections 1 and 2 before any of it is relied on.

## 1. Japanese basis strings (127 strings, REVIEW_REQUIRED)

Input: `docs/evidence/phase-1.1/content-quality-hardening-r2/basis-ja-desumasu-candidates-r2.json` (`items[]`: `update_id`, `claim_id`, `en`, `ja_before`, `ja_after`).
The registered candidate records under `candidates/` are unchanged. The 120 strings of `basis-ja-review.json` plus 7 added strings are all covered (127 strings found in the candidate records).

What changed: only sentence-final tails, by rule (`src/adp/ja_register.py`), from the plain form (である, ている, ない) to desu/masu. Nothing else was rewritten, and no claim was reanalysed (claim-level reanalysis count: 0).

For each item, check and record PASS or a defect:

| Check | Question |
|---|---|
| Technical meaning | Does `ja_after` say what `en` says, with the same hedges (derived, not observed, assumption, not stated)? |
| Evidence match | Does it match the cited CHANGELOG lines at the pinned commit (the claim's `evidence_refs` in the candidate record)? |
| Applicability conditions | Are the limits and conditions (only when, unless, for whom) kept? |
| Safety | Does the polite form make a suggestion sound like an instruction, or an inference sound like a stated fact? |
| Natural Japanese | Is the sentence natural? Known rule artifacts to look for: `する可能性があります` replaces `しうる`; `ありません` after a particle; a quoted clause such as `〜べきだ、というのは` keeps the plain form inside the clause on purpose. |
| EN/JA parity | Same facts, same limits, no added or dropped sentence. |

Reject any string where the rule produced an unnatural or meaning-changing sentence, and write the corrected string next to it. Corrections go to a new file (`basis-ja-reviewer-result-r3.json` or similar); registered files are not edited.

## 2. Re-adjudication of the 530 findings

Input: `finding-verdicts-530-r2.json` and `.md`, `open-classification-r2.json`, `aws-impact-evidence-r2.json` in the same r2 directory.
Method and limits are in the `limits` array of the JSON. Points that need a person:

1. The 346 OPEN rows are still OPEN. The shared fixes of this round (glossary readings and four new official terms, desu/masu translations, product overview, scope note) are recorded as `FIX_IMPLEMENTED_AWAITING_REAUDIT`, not as fixed, because the audit originals are absent and no re-measurement is possible.
2. The 165 fixed findings were re-derived from stored measurements and the repository (`independent_verification`). 55 of them pass only through a stored probe result that was not re-measured (`CONSISTENT_BY_STORED_PROBE_NOT_REMEASURED`).
3. The 42 findings judged from the finding text only are the `TEXT_ONLY` tier. The "44 read by the implementer" set could not be matched to a stored field; `WORDING_ONLY` (117 rows) is the closest stored set. Please say which 44 you mean if the set matters.
4. The 19 `HUMAN_DECISION_REQUIRED` rows (18 need text outside the enabled CHANGELOG source, 1 is the cookie consent banner) were not changed and no source was enabled.
5. The three undecided AWS impact items (v0.1.8, v2.11.4, tag v2.1.5) have their evidence and options in `aws-impact-evidence-r2.json`. The choice is a human one.

## 3. Not covered

GA4 with the real Google tag is unverified (a stub run is not proof). Cookie consent method change, source activation and official sitemap publication are human decisions. The 34 approved records are unchanged.
