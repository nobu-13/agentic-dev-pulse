# Response to independent review, round 2

Inputs: `docs/evidence/phase-1.1/content-quality-hardening/independent-review-en-r2.md` (official 18, candidate 70) and `independent-review-ja-r2.md` (official 34, candidate 71). Both verdicts are NEEDS_CHANGES. The two review files and the round 1 files are unchanged. No new score is claimed: a new score needs a new independent session. No gate, threshold or scoring rule was relaxed (target 95 for each language is not met by this response; see "What is still open").

## Rules this response follows

- Approved records, `data/site-data`, `docs/approvals/registry.json` and past evidence are not edited. A finding that is only fixable by changing an approved record is answered with a REVIEW_REQUIRED candidate revision (status CANDIDATE) or with a written reason (JUSTIFIED).
- Renderer and shared-content fixes change every page the site builds, official included, once deployed. They are in code on this branch and need human approval before release (risk R6).
- New candidate text is machine drafted and not verified by a person. Each replacement restates claims of the same record. The list is `scripts/_wp9/round2.py` (merged into `round1.py`). No evidence was added or changed. The one non-text change is a judgment label: the v2.12.0 `intent delete` key point moves from NONE to RECOMMENDED.
- Status words: FIXED_RENDERER (code or shared content, applies to official and candidate pages), CANDIDATE (REVIEW_REQUIRED revision, official page unchanged until a person approves it), JUSTIFIED (not fixed, reason given), CONFIRMED (the finding is real; the cause and the fix are stated).

## JA-013 (priority): range hash of v2.11.5 r1

Adjudication: **CONFIRMED** as a reproducibility and documentation defect. It is not a content or evidence integrity error.

- `range_sha256` (`src/adp/pinning.py`) is the SHA-256 of the lines of the inclusive range, each stripped, with empty lines dropped, joined by one LF and no trailing LF. The JA reviewer joined lines L6 to L8 with LF. L7 of the pinned CHANGELOG is blank, so the two definitions differ.
- Recomputed at the pinned commit `30d674ed196c`: project definition `348f3469...79db3` equals the stored value; plain LF join `8048f124...91ec` does not; with a trailing LF `4bc228f7...6c426` does not. The file blob sha matches `b3c43106...`. `verify-refs` reports MATCH because it uses the project definition.
- Population: of 544 LINK references with a range hash in the 27 analyzed records, 543 give the same value under both definitions. v2.11.5 r1 is the only range with a blank line.
- The round 0 adjudication "NOT_REPRODUCED" was right about the stored value and wrong to stop there: it did not say why an independent reader gets a different number, and the definition was not written down for readers. It is replaced by CONFIRMED in `unified-findings.json` and `remediation-matrix.json` (RM-10).
- Fix: `range-sha256-definition.md` (definition, worked example, adjudication), `ja-013-reproduction-r2.json` (machine-readable), the clarified docstring in `pinning.py`, and `tests/adp/test_adp_phase11_range_hash_definition.py`. The approved record is not changed. Re-hashing it under the plain definition is not done, because it would change approved evidence.

## English review (33 issues)

| # | Finding | Status | Response |
|---|---|---|---|
| 1, 2 | v0.1.7 and v0.1.8 badge says Direct | CANDIDATE | Fixed in round 1 candidates (`UPSTREAM_REPO_CI_CD`). The approved records keep `DIRECT_IMPACT`, so the official pages change only after approval. |
| 3 | v2.7.0 omits the quiescent condition | CANDIDATE | Candidate says "in one operation while nothing else is running" (round 1). Official text unchanged until approval. |
| 4, 5, 6 | v2.10.0, v2.9.0, v2.11.4 badge says Direct | CANDIDATE | Round 1 candidates (`PRODUCT_AWS_DEPENDENCY`, `NOT_STATED`). |
| 7 | v2.1.6 key points lack subject, exemptions, bypass | CANDIDATE | Round 1 candidate key point names the HUMAN_TURN entry and the exemptions; key point 4 carries the bypass variable. |
| 8, 9 | v2.11.0 install.ps1 and Guard Policy downgrade | CANDIDATE | Round 1 candidates. |
| 10 | v2.11.5 purge wording | CANDIDATE | Round 1 candidate (pass the value with the flag name). |
| 11 | "bundle" in v2.8.0 | CANDIDATE | Round 1. |
| 12 | 27 identical titles | CANDIDATE | Round 1: 27 distinct titles. |
| 13 | Informal wording | CANDIDATE | Round 1 replacements. Residual "dead" is item 32. |
| 14 | Home "Direct impact: 9" | n/a | Derived. The candidate build shows 4. |
| 15 | Methodology box jargon | FIXED_RENDERER | `analysisNoteLines` (`site/src/lib/localize.ts`) now shows plain sentences in EN and JA and drops the sentences that only point at internal records. "Model: UNKNOWN (not recorded)" is now "Not recorded". The stored note keeps the internal names as evidence. Test: `round2-review.test.ts` checks the methodology box of all 54 analyzed pages (27 articles, EN and JA). |
| 16 | Metadata-only overstates | FIXED_RENDERER | The stored summary is generic. The loader (`load.ts`, `analysis.ts`) now shows text chosen by the recorded reason code `NO_CHANGELOG_SECTION`: the CHANGELOG pinned at the version's tag has no section for the version, a later CHANGELOG may describe it, later CHANGELOGs were not analyzed, and the page does not say the version has no changes. The data files are not changed. |
| 17 | Kiro package status terms | FIXED_RENDERER + shared content | One vocabulary: package "Not published yet" (JA 未掲載), product "Collection tested" or "Not covered", counted as "Collection tested: 1 of 5". The legend sentence says what Collection tested means. "Kiro Crew" is explained in the repository note (`packages/kiro/package.json`). "(H-1)" is no longer shown (display text only; `sources.json` is unchanged). |
| 18 | Privacy first paragraph vs analytics | FIXED_RENDERER | The first paragraph now says the project keeps no visitor data itself, that third parties still process some data, and that Google collects usage data on the project's behalf if analytics is on and the visitor accepts. Matches both the off and on texts. |
| 19 | v2.8.1 lumps Copilot and Cursor | CANDIDATE | Round 2: Copilot hooks failed on every event; the Cursor `failClosed` hook blocked every tool call, a different failure. The basis line is aligned. |
| 20 | Metadata-only "None recorded" | FIXED_RENDERER | Shows "Not analyzed" in the Facts, Inferences and Unknown groups. |
| 21 | "Only the divisions marked verified" with no divisions | FIXED_RENDERER | A package without divisions says it covers only the repository named below. |
| 22 | v2.1.6 contradiction-like wording | CANDIDATE | Round 2: "The check applies only after the first HUMAN_TURN is recorded. While the ledger is empty, nothing is refused." |
| 23 | AIDA undefined | JUSTIFIED (partly CANDIDATE) | The CHANGELOG never expands AIDA, and a glossary entry needs an official definition. The v2.10.0 summary now says so ("the CHANGELOG does not say what AIDA stands for"). Remains risk R22. |
| 24 | State Version undefined | CANDIDATE | The v2.12.0 key point 1 glosses it as the version number of a piece of work's state record. There is no official glossary row for it, so no glossary entry. |
| 25 | v2.9.0 wrong antecedent, fragment | CANDIDATE | Round 2: names Kiro CLI and Kiro IDE; "you choose Amazon Bedrock or `unchanged` (keep the current provider)". |
| 26 | Raw Markdown in v2.11.4 prose | JUSTIFIED | The text is the literal line a reader must write in `team.md` (`- **Integration branch**: <name>`), shown in a code span in all five sentences. Rewriting it would misstate the line the engine reads. |
| 27 | v2.11.4 deny regression has no remedy in the key point | CANDIDATE | Round 2 adds the `--deny-tool` remedy to the key point (EN and JA). |
| 28, 29 | v2.11.3 key points, fragment | CANDIDATE | Round 2: collector condition, default HTTPS-only input, CISA, copy channel; the three cases are now complete clauses. |
| 30 | "According to / Per the CHANGELOG" on 128 fact lines | JUSTIFIED | The prefix is the in-text marker that a FACT is the source's statement. Removing it from 128 lines is a rewrite of claim text across many records and needs a reader. Remains risk R27. |
| 31 | Tag-only "Unknown" date | FIXED_RENDERER | Shows "Not recorded (tag only, no release date)" (JA 記録なし(タグのみで、リリース日がない)) on cards, lists and article headers. |
| 32 | Residual "dead" in v2.8.1 | CANDIDATE | Round 2 replaces the three remaining places. |
| 33 | v2.1.7 title starts lowercase; metadata-only "Approved" under a preview banner | CANDIDATE + FIXED_RENDERER | Title now "Run-stage directive ...". The banner says that a page marked Metadata only shows release metadata that was already approved. |

## Japanese review

| ID | Finding | Status | Response |
|---|---|---|---|
| O-H1 | Official AWS badge contradicts text (5 articles) | CANDIDATE | Round 1 candidates. Official pages change only after approval. |
| O-H2 | 120 English basis lines on official pages | CANDIDATE | Round 1: 120 Japanese drafts in the candidates. Official `basis` is English only and cannot change. |
| O-M1 | 27 identical titles | CANDIDATE | Round 1. |
| O-M2, O-M3 | v2.11.0 summary, v2.11.5 purge | CANDIDATE | Round 1. |
| O-M4 | 壊れた for "missing or changed" (v2.12.0) | CANDIDATE | Round 1 fixed the summary; round 2 fixes the key point (JA and EN "Damaged or modified" -> "Missing or changed") and the summary. |
| O-L1 | Spaced hiragana numerals (v2.11.0) | CANDIDATE | Fixed in round 1 (no stray space remains in the candidate). |
| O-L2 | v2.1.6 first claim omits exemptions | CANDIDATE | Round 1. |
| O-L3 | 「preToolUse 下限」 | CANDIDATE | Round 2 removes the meaningless "(enforcement floor)" and the English "floor" wording. |
| F-M1 | Glossary lacks Claim, Board, Fence, Lead's project | FIXED_RENDERER (shared content) | `packages/aidlc/glossary.json` now has 18 verified terms. Added as verbatim quotes of `docs/guide/glossary.md` at commit `a278ff752ef0`, with a line anchor: Claim (L16), Board (L13), Fence (first two sentences, L33, marked as an excerpt), Lead's project (L43), and also Space (L80) and Walking skeleton (L87). Japanese is a machine translation labelled unreviewed. Landing, pin, preload, doctor and ref have no row in the official glossary, so they stay undefined (JUSTIFIED: no invented definitions). |
| F-M2 | `intent delete` labelled "no action needed" | CANDIDATE | Round 2: RECOMMENDED. This is a safety label; the text already says work git does not hold is lost for good. The official page keeps NONE until approval. |
| F-M3 | Metadata-only reason | FIXED_RENDERER | Same as EN 16. |
| F-M4 | "Kiro 利用不可" | FIXED_RENDERER | 未掲載. |
| F-M5 | v2.1.1, v2.1.3, v2.1.7 jargon | CANDIDATE | Round 2 explains compile, stage-graph.json, the Stop hook, dangling consume, `consumes`, `consumes_absent` and `(if exists)`. Other tag articles may have similar jargon; the reviewer did not read them all. Remains risk R22. |
| F-L1 | v2.11.5 r1 range hash | CONFIRMED | See JA-013 above. |
| F-L2 | Register and spacing mix | JUSTIFIED | Needs a Japanese reader to unify. Remains risk R25. |
| F-L3 | 壊れた in key point | CANDIDATE | Round 2. |
| F-L4 | Internal location names (`section-line-32`) | FIXED_RENDERER | `readerLocator` shows `CHANGELOG.md:L36`, the line the link opens. |
| F-L5 | Date format differs | FIXED_RENDERER | Article "Last verified" uses the home format (`2026-12-11 22:39 UTC`). |
| F-L6 | "H-1" undefined | FIXED_RENDERER | Not shown. |
| F-L7 | v2.11.3 collector condition | CANDIDATE | Round 2. |
| C-L1 | "引用された行" over a link-only reference | CANDIDATE | Round 2 replaces the three occurrences with 参照された行. |
| C-L2 | Odd glossary Japanese (ガードがどこまで引くか, 柵) | FIXED_RENDERER (shared content) | Guard Policy translation reworded (Fence is kept as a term). Still unreviewed by a person. |
| 5.1 | canonical and hreflang point to localhost | FIXED_RENDERER | `Base.astro` writes canonical and hreflang only when `ADP_SITE_URL` is a non-local origin, and writes `noindex` when there is none, when the data is not published, or for a preview deploy. The official deploy sets `ADP_SITE_URL` and `ADP_REQUIRE_PUBLISHED=1` (tested). `phase1_1_review_build.py` clears `ADP_SITE_URL`. One existing test (`preview.test.ts`) was updated: an unpublished-data build now carries the plain `noindex` meta, not the preview-deploy one. |
| 1.3 (8) | `phase1_1_review_build.py --help` builds | FIXED | argparse; `--help` prints usage and exits, unknown options exit 2 without building. |
| Suggestions | "Preview" not explained; two senses of 承認 | JUSTIFIED | Not scored by the reviewers; a design decision. |

## Browser acceptance (candidate review build, real Chrome, 7 widths)

`site/tests/browser/phase11-acceptance.playwright.mjs`, Chrome 151.0.7922.10 headless (`/usr/local/bin/chrome`), Playwright from `/projects/sandbox/_pw`. 581 page loads per build (34 articles and 8 pages, EN and JA, 360 to 1440 px). Results in `ui/phase11-acceptance/*-r2.json`.

| Build | Overflow | Console errors | HTTP status | Tap targets under 44 px | JA residue |
|---|---|---|---|---|---|
| Candidate review | 0 | 0 | 0 wrong | 0 (was 224 pages) | 7 (one quoted UI label) |
| Official, public URL | 0 | 0 | 0 wrong | 0 | 7 (same) |
| Official, banner on (dummy ID) | 0 | 0 | 0 wrong | 0 | 7 (same) |

The two tap-target groups from the earlier run were fixed in CSS: the breadcrumb `Home` link (36 px wide, now `min-width: var(--tap)`) and the featured title link (29 px high, now padded to 44 px with the layout unchanged). The consent banner still covers a control in the first viewport on 457 of 581 loads (unchanged, recorded, human decision).

## What is still open

- The official build stays at the review scores until a person approves the candidates (R5). The renderer fixes need approval too (R6).
- Neither language reaches 95 in this response and none is claimed. A new independent session must re-score the round 2 state.
- JUSTIFIED items: EN 23 (AIDA), 26, 30; JA F-L2 and the two suggestions; undefined terms without an official glossary row. See `remaining-risks.md` (R22, R25, R27).
- All round 2 candidate text is machine drafted.
