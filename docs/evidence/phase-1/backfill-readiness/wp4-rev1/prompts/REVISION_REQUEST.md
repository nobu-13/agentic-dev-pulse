# Revision request (deterministic findings only)

This is a validator-feedback revision of your own earlier output, not a new analysis. `output/aidlc-release-v2.12.0.json` already holds the previous Integration output. Edit it in place. The findings below come from the deterministic checks of the earlier output. They contain no replacement text.

## 1. Claims that repeat more than 200 consecutive characters of their cited lines (21 FACT claims)

Claim id is the field name with `_` shown as `-` and the 1-based position in that field of `final_output.fields`. Length is the longest identical run (characters, case-insensitive) with the lines the claim cites. The limit is 200. All 21 are in the en text. No ja text exceeds the limit.

| claim id | longest run |
|---|---|
| specific-changes-25 | 222 |
| specific-changes-33 | 225 |
| specific-changes-34 | 284 |
| specific-changes-38 | 259 |
| specific-changes-42 | 242 |
| specific-changes-43 | 266 |
| specific-changes-48 | 236 |
| specific-changes-49 | 225 |
| applicability-1 | 202 |
| compatibility-4 | 242 |
| compatibility-5 | 251 |
| compatibility-6 | 231 |
| compatibility-7 | 201 |
| compatibility-8 | 311 |
| compatibility-11 | 230 |
| compatibility-12 | 240 |
| compatibility-13 | 267 |
| compatibility-14 | 223 |
| compatibility-15 | 527 |
| compatibility-16 | 487 |
| security-considerations-1 | 300 |

Rewrite each listed claim in your own words, in en and ja, so that its longest run with the cited lines is at most 200 characters.

## 2. ja and en differ on `aws-developer-impact-2` (INFERENCE, cites r70)

`final_output.fields.aws_developer_impact[1]` (second item), field `text`.
- The en text names one situation: a pipeline that uses a copy install of AI-DLC.
- The ja text names two situations joined by "または": a first one about CI opening team work (the phrase begins "CI でチーム作業を開く"), and the copy install.
- The first situation appears neither in the en text nor in the cited line r70, which concerns a copy install only.
- The `basis`, `contextual.applicability_conditions` and `contextual.reasoning` of the item name the copy install and `.env` only.

ja and en must state the same conditions and match the cited line. Check the other ja and en fields of this item for the same difference.

## What must not change

Keep every number, version, command, exit code, condition, exception, negation and the claim kind. Do not drop a claim, a comparison entry, a change_coverage entry or an unknowns item. Keep the quote cap (200 characters per quote, 1,500 per record). Do not add claims to look more complete. Do not weaken or reword a review item to hide it.
