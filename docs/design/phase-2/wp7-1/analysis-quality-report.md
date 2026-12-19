# WP7.1-C Analysis quality report

Commits: `3151443` (allowlist design), `6ac5255` (XR-2 v1 Major: qualifiers inside the claiming sentence). Synthetic data only; no model call, no real source text. AI-DLC prompt contract files are unchanged (pinned tests pass). `site/tests/fixtures/kiro-synthetic/view.json` is unchanged.

## Before

GA or Preview was accepted when a marker (`generally available`, bare `\bGA\b`, `preview`, `一般提供`) appeared in an anchor sentence without a cue from `NEGATION_RE` or `FUTURE_RE`. Negation was per sentence and there was no scope. "Atlanta, GA" and "GA only for enterprise customers" counted as GA.

## After: `assess_availability(anchor_text, item_text)` returns status, claim, scope, conflict, reasons

1. Claim: an allowlisted present-tense statement in a cited verbatim anchor, outside quotation marks, without negation, future or reported speech. Bare "GA" never counts; "is (now) GA" in upper case does.
2. Product-wide only when nothing qualifies it in the claiming sentence: after the predicate only end punctuation, `now`, `today`, `as of <date>`, `since <date>` or a universal phrase ("to all users", "worldwide", "in all regions") may follow; a leading qualifier (for, to, in, on, if, when, from, except, only, ...; JA で, 向け, のみ, 限定, において, に対して, ...) before the predicate scopes the claim (XR-2 v1 Major fix).
3. Item-wide vetoes across sentences: retraction ("does not apply", "is not true"), "not yet", availability unknown or unconfirmed, not GA, pre-GA, future GA, lifecycle words.
4. Conflict: GA claim plus an affirmative preview mention, or the reverse, gives UNKNOWN.
5. Scope: NONE, REGION, PLAN, VERSION, AUDIENCE, or UNKNOWN (qualified without a known cue, several kinds, or a generic cue).
6. Lifecycle: DEPRECATED and RETIRED are recorded as a claim with status UNKNOWN. Never GA.
7. Status is GA or PREVIEW only for an unscoped claim; a scoped claim keeps status UNKNOWN, so the site never shows it as GA.

The validator recomputes this from verified anchors only and compares it with the document. New codes: AVAILABILITY_SCOPED_NOT_PRODUCT_WIDE, AVAILABILITY_CLAIM_NOT_SUPPORTED, AVAILABILITY_CLAIM_MISMATCH, AVAILABILITY_SCOPE_MISMATCH, UNKNOWN_KEY availability.*, INFERENCE_ASSERTS_AVAILABILITY, INFERENCE_ASSERTS_SPECIFIC. Schema change (additive): optional `availability.claim` and `availability.scope`, with an `allOf` rule that requires status UNKNOWN for a non-NONE scope or a non-GA/Preview claim.

## Decision table (from `tests/adp/fixtures/kiro_synthetic/analysis/availability_cases.json`, 66 cases)

| Case | Status | Claim | Scope |
| --- | --- | --- | --- |
| Kiro is generally available. / now generally available to all users. / today. / worldwide. (regressions) | GA | GA | NONE |
| 機能は一般提供されています。 | GA | GA | NONE |
| The release is in preview. / available as a public preview. | PREVIEW | PREVIEW | NONE |
| GA only for enterprise customers | UNKNOWN | GA | AUDIENCE |
| Atlanta, GA / exports events to GA4 | UNKNOWN | NONE | NONE |
| pre-GA | UNKNOWN | NONE | NONE |
| deprecated / retired | UNKNOWN | DEPRECATED / RETIRED | NONE |
| Availability unknown / not yet confirmed | UNKNOWN | NONE | NONE |
| generally available in us-east-1 only | UNKNOWN | GA | REGION |
| for the Pro plan | UNKNOWN | GA | PLAN |
| from version 1.4 | UNKNOWN | GA | VERSION |
| for Pro users / to Pro customers / in Tokyo / on macOS / to early adopters / if on the beta channel / Kiroは東京で一般提供 (XR-2) | UNKNOWN | GA | specific kind or UNKNOWN |
| For Pro users, Kiro is generally available. / In Tokyo, ... (leading qualifier, XR-2) | UNKNOWN | GA | specific kind or UNKNOWN |
| GA. That statement does not apply to the CLI. (cross-sentence) | UNKNOWN | NONE | NONE |
| Kiro will be GA. Not yet. / will be generally available next month | UNKNOWN | NONE | NONE |
| Kiro is generally available. The CLI will become GA. (item-wide future veto, XR-2) | UNKNOWN | NONE | NONE |
| GA inside a quotation of another product | UNKNOWN | NONE | NONE |
| GA only in an Interpretation or Insight | UNKNOWN (INFERENCE_ASSERTS_AVAILABILITY) | NONE | NONE |
| GA claim without an anchor / anchor not in source | refused (UNANCHORED_FACT, QUOTE_NOT_IN_SOURCE) | | |
| Insufficient evidence | UNKNOWN | NONE | NONE |

JA and EN views carry the same `availability` and `availability_detail`; `check_rendered_pair` reports AVAILABILITY_DIFFERS on disagreement.

## Fact, Interpretation, Insight, Unknown

SOURCE_FACT needs an Evidence Anchor (UNANCHORED_FACT). Only verbatim anchors support availability. TECHNICAL_INTERPRETATION and ORIGINAL_INSIGHT may not state availability or lifecycle, or a version, region or performance figure. The availability axis accepts only SOURCE_FACT or UNKNOWN.

## 200 character quote limit

Automatic: each quote at most 200 characters; verbatim (whitespace normalised) in its named source; no analysis text contains a verbatim source run over 200 characters; quote total at most 1500 and no quote stored twice; a quote covering most of a long source is flagged for review. Human review: whether a short quote is still the essential part of the work; whether quotes together reassemble a substantial part; whether a paraphrase or translation is too close; fairness under the source terms; any legal conclusion (200 is an operating standard, not a safe harbour).

## Open limits (XR-2 v2 Minor items and earlier)

- Labels before the claim are not qualifiers: "Tokyo: Kiro is generally available.", "Kiro (Enterprise) is generally available." still give product-wide GA (XR-2 v2 Minor 1).
- `build_input` splits sentences on a single newline, so raw text "Kiro is generally available\nfor Enterprise." gives GA; the dry run is not affected because it normalises whitespace first (XR-2 v2 Minor 2).
- The rules fail closed, so common product-wide wording becomes UNKNOWN: "We are excited to announce that Kiro is generally available.", "Starting today, ...", "(GA)", "Kiroは2026年3月1日に一般提供を開始しました。" (XR-2 v2 Minor 3). This will hide real GA announcements once real sources exist; tuning needs real data shapes (WP8).
- The subject is not matched to the item name ("The Kiro Teams add-on is generally available." is product-wide GA).
- Only availability sentences are checked for scope cues: "It requires a paid plan." does not scope a claim (keeps the committed view unchanged).
- JA patterns are a small allowlist; JA coverage is thinner than EN. The DEPRECATED/RETIRED decision needs reviewer sign-off.
