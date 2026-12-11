# Recommendations — Amazon Ergo

No implementation was performed. These are proposals for the human/multi-model decision process.

## A. Agent Prompt changes

1. Add an **evidence-binding step**: select source line(s) first, write the claim from them, then re-read the claim and evidence together. Require the claim's key commands/numbers/conditions to be visible in the cited lines.
2. Add a **JA/EN parity step** with a structured checklist: technical meaning, condition, exception, certainty, numbers, commands, recommended action, claim kind, AWS scope. Block output on any actionable difference.
3. Add **AWS-impact rules**: direct relation only if the official source names it; otherwise explicit conditional inference or UNKNOWN. Forbid adding company/product ownership facts not present in the source.
4. Add **inference calibration**: INFERENCE must include a premise and possibility wording; no guarantees, no parity claims from bug lists. FACT must exclude recommendations and audience guesses.
5. Add a **Japanese technical glossary** and a banned-mistranslation list (同期的 CI, 決済, 建築, 空のフィクスチャ).
6. Add **style rules**: no per-claim attribution preamble; informative titles; concise Quick Summary; conditions next to claims.
7. Add **self-check examples** from this review: v2.12.0 compatibility-8, v2.1.6 synthetic CI, v2.11.2 use-cases-1, v2.11.5 aws-developer-impact-1.

## B. Deterministic validators to add

1. `claim_evidence_token_check`: extract commands, flags, paths, exit codes, version strings and numbers from each FACT and require their presence in cited line text (with approved synonyms). Flag v2.12.0-like mismatches before review.
2. `bilingual_parity_check`: backtick-span and number parity between EN and JA; fail if a span present in one language is absent in the other, unless on an approved list.
3. `glossary_check`: fail banned JA mappings and require the approved terms.
4. `duplicate_claim_check`: detect the same EN claim with different evidence refs or different JA, and route to a human.
5. `title_check`: reject version-plus-channel-only titles.
6. Keep the existing pinned-commit/blob/section/record-hash checks and extend the release/tag classification cross-check to all 34.
7. Store each independent reviewer's verdict per claim; require zero CONTRADICTED and zero unresolved HIGH before the publication gate.

## C. Quality Gate / Publication Gate changes

1. Add a **semantic acceptance stage** separate from structural/quote grounding. Passing structural gates must not be described as fact accuracy.
2. Require **both** EN and JA semantic review, with explicit JA/EN parity results, not only excerpt matching.
3. Treat any CONTRADICTED claim, wrong evidence binding, wrong release classification or dangerous recommendation as **publication-blocking regardless of score**.
4. Require correction and re-review for every required finding; recompute Record Hash and Review Digest after changes, and re-run the human approval marker checks.
5. Keep independent model reviews separate until a human compares them; do not use one model's APPROVED as another model's evidence.

## D. Human decisions required

1. **v2.12.0 compatibility-8**: choose the intended content (claim flow matching L125/JA, or catch-up matching L127), fix EN/JA/evidence consistently, remove the duplicate, then re-verify. Until then: NO-GO for this article.
2. **v2.1.6 synthetic CI**, **v2.11.2 use-cases-1**, **v2.11.5 aws-developer-impact-1**: approve the required wording corrections and re-verify JA/EN parity.
3. Confirm all 33 other candidates may proceed only after the project's own human fact-check process, not on the basis of this review alone.
4. Resolve the already-open Source enablement approver item before any publication.
5. Decide whether to adopt the proposed title style and glossary across the remaining site content.

## E. Overall recommendation

**NO-GO for the human publication approval step until the four required corrections are completed and independently re-verified.** After that, the corrected candidates can be brought back to the multi-model comparison/integration step. This review does not approve or publish any candidate.
