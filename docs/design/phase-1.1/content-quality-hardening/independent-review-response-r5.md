# Response to independent review, round 5

Inputs: `docs/evidence/phase-1.1/content-quality-hardening/independent-review-en-r5.md` (official 34, candidate 71) and `independent-review-ja-r5.md` (official 25, candidate 66). Both verdicts are NEEDS_CHANGES. The review files and the files of rounds 1 to 4 are unchanged. No new score is claimed: a new score needs a new independent session. No gate, threshold or scoring rule was relaxed. The target of 95 per language is not met by this response (see "What is still open").

## Rules this response follows

- Approved records, `data/site-data`, `docs/approvals/registry.json` and past evidence are not edited. A finding that is only fixable by changing an approved record is answered with a REVIEW_REQUIRED candidate revision (status CANDIDATE) or with a written reason (JUSTIFIED).
- Renderer and shared-content fixes change every page the site builds, official included, once deployed. They are in code on this branch and need human approval before release (risk R6).
- New candidate text is machine drafted and not verified by a person. The fixes are in `scripts/_wp9/round5.py` (merged into `round1.py`): 46 literal replacements (English and Japanese lines counted separately), 2 regex rules, 1 changed action label, 1 claim kind change (v1.0.1), 3 added claims (v2.11.0 twice, v2.7.0 once) and 1 added key point (v2.11.0). 18 of the 27 changed candidates carry round 5 fixes (`phase1_1_revision.round5_fixes`). Every added sentence restates a claim of the same record or a line of the pinned CHANGELOG that the claim names (line numbers were checked against the pinned file). No evidence reference was added to any evidence list. Two claims cite existing references (`r13`; `r22` and `e25` of v2.11.0).
- Status words: FIXED_RENDERER (code or shared content, applies to official and candidate pages), CANDIDATE (REVIEW_REQUIRED revision, the official page is unchanged until a person approves it), JUSTIFIED (not fixed, reason given), CONFIRMED (the finding is real; cause and fix stated), VERIFIED_OK (checked against the source; the finding does not hold as stated, with the source facts).

## Two defects found while fixing

1. The round 3 candidate claim `aws-developer-impact-4` of v2.11.1 (the UNKNOWN that holds the "not verified in an AWS environment" hedge) was appended to the claims but not to the record's section list, and the page renders from the section list. No candidate page showed it. The apply step now adds every added claim to its section list, and a test checks that every claim of every candidate is listed in a section (`test_r5_added_claims_are_listed_in_their_section_so_the_page_renders_them`).
2. The "Details" link of every key point showed the internal claim id as text (`specific-changes-10`). This is the "10" the Japanese reviewer could not find in the v0.1.7 CHANGELOG: it is the id of the claim, not a number in the text. See C7 below.

## Priority findings from the briefing

### EN C1 (HIGH): v0.1.5 "a CHANGELOG at a later commit has a section"

NOT_CONFIRMED as a factual error, FIXED_RENDERER for reproducibility. Checked again with `gh api repos/awslabs/aidlc-workflows/contents/CHANGELOG.md?ref=<commit>`, every file hashed (`v0.1.5-changelog-evidence.json`):

| Commit | What it is | `## [0.1.5]` |
|---|---|---|
| `4e3f7a06930a9e1766d1530212c764d17372c576` | tag commit of v0.1.6 (the tag ref points at it) | yes, line 4: `## [0.1.5] - 2026-02-24` |
| `c86b663f3b5fa82d342577704897691a3ccc0744` | tag commit of v0.1.5 | no, the first section is `## [0.1.4] - 2026-02-24` |
| `2556c507...` (v0.1.7), `9491deae...` (v0.1.8), `31edd162...` (v1.0.0), `e49341db...` (v1.0.1) | pinned commits | no |

The reviewer checked only the pinned commits of analyzed records and the v0.1.7 and later commits, and did not look at the tag commit of the metadata-only record v0.1.6. The recorded reason is true for exactly one commit. A reader could not tell which, so the page now says it. `packages/aidlc/metadata-only-evidence.json` (shared content, one entry, keyed by update id) holds the verified commit, line, heading, the v0.1.5 tag commit and the pinned commits that lack the section. The metadata-only page shows one extra sentence with a link to the CHANGELOG at `4e3f7a0` line 4: "Where the section is: the CHANGELOG at the tag commit of v0.1.6 (4e3f7a0) has "## [0.1.5] - 2026-02-24" on line 4 ... Checked on 2026-12-12 by this project, not by the analysis pipeline." The loader (`site/src/lib/metadata-evidence.ts`) drops an entry with a bad commit, a bad line, a non-https url or a url for another commit. The other six metadata-only pages are unchanged (their records were not re-verified in this round). The approved record's `reason_not_analyzable.detail` is not edited; the correction candidate (`correction-candidate-v0.1.5-reason.md`) now says the page names the commit and keeps the optional record revision as REVIEW_REQUIRED.

## English review (official 34, candidate 71)

| ID | Sev | Finding | Status | Response |
|---|---|---|---|---|
| C1 | HIGH | v0.1.5 later CHANGELOG | NOT_CONFIRMED, FIXED_RENDERER | See above. |
| C2 | MEDIUM | v2.8.0 says provenance steps are not in the CHANGELOG | CONFIRMED, CANDIDATE | The pinned file holds a 2.7.2 section (lines 13 to 20: tag binding, rejection of a tag that does not match `AIDLC_VERSION`, attestation verification with the optional GitHub CLI). The 2.8.0 key point and Security UNKNOWN now say the 2.8.0 section does not describe the steps, that the 2.7.2 section of the same file does, and that this analysis did not read it. The UNKNOWN keeps "no verification command, no signature method name" (true of those lines). JA the same. |
| C3 | MEDIUM | v2.6.18 "a route with reviewers" | CONFIRMED, CANDIDATE | "The new `express` scope is a lightweight route. In it, reviewers, Unit DAGs, skeleton ceremony and swarm dispatch are disabled, and it uses stage-level artifacts." The key point label changes from No action needed to Check recommended (JA C-L10). |
| C4 | MEDIUM | v1.0.1 absence reading labeled FACT | CONFIRMED, CANDIDATE | `applicability-2` is now an INFERENCE ("a reading of what the two lines say, not a statement that nothing breaks") with a basis that points at the compatibility UNKNOWN. EN and JA basis. |
| C5 | MEDIUM | Scope definition attached to "Scope and details cannot be determined" (v0.1.8) | CONFIRMED, FIXED_RENDERER | `articleTerms` matched the common word "Scope" by capitalization alone. Words with an ordinary sense (Scope, Phase) now need product context in the text: a scope name next to the word (`express scope`, `scope \`classic\``), the flag `--scope`, a `/xxx-scope` command, "scope file", "default scope", or the Japanese forms. Case does not decide. Explicit term tags were not chosen: they would need a field in every approved record. Tests: `round5-review.test.ts` (unit cases for the ordinary and the product sense; v0.1.8 has no Scope entry, v2.6.18 has one). |
| C6 | LOW | Undefined jargon (wave, ledger, shard, preToolUse, failClosed, Stop hook, park, land, pin ...) | JUSTIFIED | The terms box already lists these words per article with "Not defined in the AI-DLC glossary. This article uses them as the CHANGELOG does". Defining them needs an official source; none exists (R22, R33). Inventing a definition would break the glossary rule. |
| C7 | LOW | Internal claim ids as reader text | CONFIRMED, FIXED_RENDERER and CANDIDATE | The "Details" links show "Specific changes 10" (section name and number from the page's own section labels, EN and JA) instead of `specific-changes-10`. In text: v2.8.0 "(condition in applicability-2)", v2.2.0 "(see applicability-4 ...)", v2.1.7 basis "(see specific-changes-1)" and v2.11.1 "(... in specific_changes)" now name the section in words (EN and JA). A test fails on any claim id or field name in the visible text of any page, both languages. |
| C8 | LOW | Glossary Unit entry says "stage 2.7" on a 2.7.0 page | JUSTIFIED (partly mitigated) | The entry is a verbatim official quote and stays. The terms box now says "a number such as 2.7 inside a definition is a lifecycle stage number, not a version of AI-DLC" (FIXED_RENDERER, EN and JA). |
| C9 | LOW | v2.1.3 "at most 2 nudges" and "released after one nudge" | CONFIRMED, CANDIDATE | The key point says the no-progress cap is 2, down from 8, and that the CHANGELOG says a chatting or pausing human is released after one nudge. JA the same. |
| C10 | LOW | "bundle", "supplement file" in reader text | CONFIRMED, CANDIDATE | v2.1.2, v2.11.3, v2.12.0 now say "the CHANGELOG" or "no other source was read". JA the same (バンドル). |
| C11 | LOW | Related updates mix bare labels and full titles | CONFIRMED, FIXED_RENDERER | Related rows use `displayTitle` like the page header ("AI-DLC v0.1.1"). |
| C12 | LOW | Loose phrasing (v0.1.8, v2.11.3, v2.9.0) | CONFIRMED, CANDIDATE | v0.1.8: "the restored detection of the PR head branch, and a changed tag creation process in the tag-on-merge workflow". v2.11.3: "includes fixes to ...", "includes the user-visible changes". v2.9.0: the CHANGELOG says the new ceremony defaults apply "where noted below" and does not list where; the text now says so and that this analysis does not say which. |
| C13 | LOW | v2.10.0 "Bolts are scoped per intent" | CONFIRMED, CANDIDATE | "Bolt branches, refs and worktrees are scoped by intent" (the CHANGELOG's words). JA the same. |
| K1 | LOW | v2.1.3 dry-run warning lost | CONFIRMED, CANDIDATE | The key point and the later claim say "Both skip the artifact guard, so they are not for a real run" (EN and JA). |
| O1 to O9 | HIGH, MEDIUM | Official build only: AWS badge, v2.8.1 direction, v2.1.6, v2.11.0 summary and UAC, "this repository", voice, wording, titles | CANDIDATE | The candidate fixes them (rounds 1 to 4, the reviewer confirms). The official pages change after a person approves the candidates (R5). Approved records are not edited. |
| O10 | LOW | British spelling, lower-case "changelog" in the official text | CANDIDATE and JUSTIFIED | The candidates carry "honor", "summarize" and "CHANGELOG" (round 3). A test now fails on "honour", "summarise" or "the changelog" in any candidate page. The approved text is not edited. |

## Japanese review (official 25, candidate 66)

| ID | Sev | Finding | Status | Response |
|---|---|---|---|---|
| C-M1 | MEDIUM | v2.11.0 `[y/N]` removal and Windows administrator change buried | CONFIRMED, CANDIDATE | Both now appear in the summary, in a new key point ("Two confirmations changed", RECOMMENDED) and in two new Security claims (`security-considerations-5` cites `r13`; `-6` cites `r22` and `e25`). One FACT per change, each with its own reference. EN and JA. The UAC change also stays in the script-break key point and compatibility claim. |
| C-M2 | MEDIUM | v2.12.0 "aidlc/repos.json を読むこと" | CONFIRMED, CANDIDATE | The key point says to add a `url` to each repo that needs cloning (in `aidlc/repos.local.json` for your own copy) and to change scripts that read `./repos.json` to read `aidlc/repos.json`. The CHANGELOG says both things. EN and JA. |
| C-M3 | MEDIUM | Glossary "Construction" quotes the Phase definition; Harness truncated | CONFIRMED, FIXED_RENDERER (shared content) | The official glossary at the pinned commit has no entry named Construction. `packages/aidlc/glossary.json`: Construction is now UNVERIFIED_DEFINITION (no definition text, never rendered); a Phase entry quotes the official Phase definition verbatim (including the sentence on stage counts); Harness quotes the complete first sentence. Each entry quotes only the term it defines. `validate` keeps "Phase" required and allows the unverified Construction row. Tests: `glossary.test.ts`, `test_adp_phase11_glossary_reader.py::test_R5_...`. The Japanese Phase text is a translation, labeled unreviewed. |
| C-M4 | MEDIUM | Many independent statements in one FACT (v2.11.0 to v2.12.0) | PARTLY FIXED_RENDERER and CANDIDATE, rest JUSTIFIED | Display: a long claim with no semicolons but three or more sentences now shows one sentence per line (`splitIntoSentences`, EN and JA; code spans, quotes, parentheses and "e.g." do not split; words unchanged). The Japanese v2.12.0 "who is affected" list is separated with full-width semicolons in the candidate so it renders as 12 lines like the English. Not done: splitting the FACTs into separate claims. Each part needs its own evidence line and a new analysis revision, and the 27 records are approved; splitting in a candidate would invent evidence bindings that no one has checked (R32). |
| C-M5 | MEDIUM | 「決定的」 for "deterministic" | CONFIRMED, CANDIDATE | 決定論的 in every candidate text (regex rule, all records). A test fails on 「決定的」 in any candidate. |
| C-M6 | MEDIUM | 「NEW の入力不足」 | CONFIRMED, CANDIDATE | The CHANGELOG writes "strict-validated against NEW starvation" and never defines it. The candidate quotes the phrase, gives the reading (a required input that the flip newly leaves with no stage that produces it) and says the CHANGELOG does not define the phrase. The circular "入力が得られない必須入力" is "必須入力を作るステージがなくなった状態(starved)の必須入力". |
| C-L1 | LOW | v2.8.1 summary drops "Copilot and Cursor" | CONFIRMED, CANDIDATE | EN and JA summary say "Copilot and Cursor projects configured by 2.8.0". |
| C-L2 | LOW | Register mix; missing spaces | PARTLY CANDIDATE, rest JUSTIFIED | The v2.2.0 space is added. です・ます and である stay mixed in machine drafts; unifying needs a Japanese reader (R25). The missing spaces between Japanese and Latin in v2.8.0 and v2.8.1 are a style choice that the other records do not share; the round 3 rule removes only stray spaces between two Japanese characters. |
| C-L3 | LOW | 「複数選択式」 | CONFIRMED, CANDIDATE | 「選択式の質問の選択肢」 (v1.0.0). |
| C-L4 | LOW | v0.1.0 and v0.1.1 say the section is missing, not the file | VERIFIED_OK | Both pages are NO_CHANGELOG_FILE records. The built pages (official and candidate) say "このバージョンのタグ時点には CHANGELOG のファイルがありません" and "There is no CHANGELOG file at this version's tag". A test now checks it. (The v0.1.2 to v0.1.6 pages use the section wording, correctly.) |
| C-L5 | LOW | Internal ids as text | FIXED_RENDERER and CANDIDATE | See EN C7. |
| C-L6 | LOW | "リリース" for a tag with no GitHub Release (v2.2.0) | CONFIRMED, CANDIDATE | 「このタグのバージョンは GA を宣言しない」. |
| C-L7 | LOW | `AIDLC_UNATTENDED=1` effect not stated nor listed as unknown (v2.7.0) | CONFIRMED, CANDIDATE | The effect is in the pinned CHANGELOG at lines 167 to 170 (an older 2.6.x section outside the analyzed range): it withholds human-presence authority, so scheduled prompts cannot satisfy approval and interview gates. The candidate adds an UNKNOWN (`unknowns-3`) that says the analyzed section names the variable without its effect and points at those lines. EN and JA. |
| C-L8 | LOW | "掲載中" in preview | CONFIRMED, FIXED_RENDERER | Home note: "Claims in all updates in the list" (JA 「一覧にある更新に含まれる主張」). |
| C-L9 | LOW | v2.10.0 and v2.9.0 AWS sections | VERIFIED_OK | v2.10.0: the main point and the AWS claim `aws-developer-impact-1` are both FACT ("configuration keeps the current provider and switches to Amazon Bedrock only when it is explicitly selected"). The inference `aws-developer-impact-3` is a different statement (rerunning `aidlc config --yes` for Bedrock teams). v2.9.0: `aws-developer-impact-1` already names Bedrock as a provider choice and the `aws-mcp` region kept in `.kiro/settings/mcp.json`. |
| C-L10 | LOW | v2.6.18 "No action needed" next to a Security note | CONFIRMED, CANDIDATE | See EN C3. |
| Harness (LOW in C-M3) | LOW | Truncated | FIXED_RENDERER | See C-M3. |
| O-H1, O-H2, O-M1 to O-M4, O-L | HIGH, MEDIUM, LOW | Official-only findings (English basis lines, AWS badge, titles, 「シェル」, Guard Policy) | CANDIDATE | Fixed in the candidates (rounds 1 to 4, the reviewer confirms). The official pages change after approval (R5). |
| v0.1.7 "10" | n/a | Number "10" not found in the CHANGELOG | CONFIRMED, FIXED_RENDERER | The "10" is the claim id `specific-changes-10` shown as link text. No "10" stands alone in the page text. Fixed with C7. |

## Renderer and shared-content changes (all pages, including official)

- `site/src/lib/analysis.ts`: `articleTerms` product-context rule for Scope and Phase; `claimLabel`.
- `site/src/lib/extract.ts`: `splitIntoSentences`. `site/src/components/ClaimItem.astro`: semicolon split first, sentence split second.
- `site/src/lib/metadata-evidence.ts` (new), `DetailPage.astro` (later-section sentence, related titles, "Details" labels), `packages/aidlc/metadata-only-evidence.json` (new shared content).
- `site/src/lib/i18n-ui.ts`: later-section strings, terms box note on stage numbers, home note wording (EN and JA).
- `packages/aidlc/glossary.json`: Construction UNVERIFIED_DEFINITION, Phase added, Harness complete first sentence (`glossary_version` 2026-12-12.3). `src/adp/glossary.py`: Phase required.

Tests: `site/tests/round5-review.test.ts` (32 tests: units for term context, sentence splitting, claim labels and the evidence loader; the rendered candidate build for each of the findings above), `site/tests/glossary.test.ts` (Construction, Phase, Harness), `tests/adp/test_wp9_candidates.py` (13 new round 5 tests; the review round is `independent-review-round-5`), `tests/adp/test_adp_phase11_glossary_reader.py` (1 new test; the shipped-glossary test skips the unverified Construction row). No check was loosened. The one changed expectation: the shipped glossary must contain Phase instead of Construction.

## What is still open

- The official build stays at the review scores until a person approves the candidates (R5). The renderer and glossary fixes need approval too (R6).
- Neither language reaches 95 in this response and none is claimed. A new independent session must re-score the round 5 state.
- Splitting FACT claims into one change each (R32), a Japanese register pass (R25), and official definitions for pin, park, land, publish, wave, ledger and similar words (R22, R33) need a person.
- The six other metadata-only pages do not name the commit that holds their section. Only v0.1.5 was re-verified in this round (R35).
