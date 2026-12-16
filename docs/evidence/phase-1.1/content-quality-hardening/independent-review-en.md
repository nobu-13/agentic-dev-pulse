# Independent review (English)

Status: EXECUTED

## Header

- Reviewer: Session B, English independent audit. Session id: not available to the reviewer.
- Same model as the implementer: UNKNOWN.
- Date: 2026-12-12 (UTC). Repository HEAD: 80e6a3a on branch feat/phase1.1-content-quality-hardening.
- Scope: English reader-facing content only, all 34 articles, the Overview, Updates list, AI-DLC and Kiro package pages, About, Privacy, Corrections, and the English strings in `site/src/lib/i18n.ts` and `i18n-ui.ts`. Two targets are reported separately: (1) the official published data build, (2) the candidate revision.
- Independence: I did not read Japanese reader text, Japanese audit results, `docs/design/phase-1.1/**`, final-report.md, remaining-risks.md, unified-findings.json or any other review file. Some Japanese strings appeared incidentally in one grep and in raw JSON diffs. I did not use them.
- No repository file was edited except this one. Build outputs and working copies are outside the repo (`/projects/sandbox/_distb`, `_distc`, `_enb`).

## Method

1. Built the official site with `ADP_REQUIRE_PUBLISHED=1` into a separate directory (83 pages, `ADP_OUT_DIR=/projects/sandbox/_distb`). Converted every page outside `/ja/` to text and read the pages. A second build with a dummy `PUBLIC_GA_MEASUREMENT_ID` (`_distc`) was used only to read the Privacy Notice and consent bar in the analytics-on state.
2. Fetched each pinned `CHANGELOG.md` from GitHub at the commit recorded in `data/updates/**/data.json` (27 files). Checked: blob SHA-1 of every file against `blob_sha`; every one of 116 QUOTE excerpts is present at its stated line; quote hashes match; no claim references a missing evidence id. All passed. Compared the CHANGELOG sections with the article text for v2.1.3, v2.1.6, v2.1.7, v2.2.0, v2.7.0, v2.8.0, v2.8.1, v2.9.0, v2.10.0, v2.11.0, v2.11.3, v2.11.4, v2.11.5, v2.12.0.
3. Read the English side of the 33 candidate `record.candidate.json` and `diff.json` files, restricted to English fields. Checked `artifact-hashes.json`: all 188 listed files match their SHA-256.
4. Read `site/src/lib/analytics.ts`, `site/src/scripts/analytics-client.ts`, `StaticPage.astro`, `ClaimItem.astro`, `analysis.ts` and compared them with the Privacy Notice text.
5. Checked list-page and article-page counts against each other for all 27 analyzed articles, and the Overview totals (9 direct, 30 contextual, 20 unknown) against the card values (they add up).

Scoring rubric (not relaxed): start at 100; HIGH costs 8, MEDIUM 3, LOW 1, CRITICAL 25, SUGGESTION 0. Confidence labels: confirmed (verified in code, data or source), likely, possible.

---

## Part 1. Official published data build

### Score: 48 / 100. Verdict for this target: NEEDS_CHANGES

No CRITICAL finding. Three HIGH, seven MEDIUM, seven LOW, one SUGGESTION.

### HIGH

**O-H1. AWS impact badge says "Direct impact stated" while the text says no effect is stated (v0.1.7, v0.1.8). Confirmed.**
The badge help text on every page reads "The official source states an effect on the user's own AWS resources or environment". The v0.1.7 AWS section says "The CHANGELOG states no effect on cloud accounts or resources" and concerns the project's own CodeBuild workflow. The v0.1.8 AWS section says the CHANGELOG "does not say how these affect a user's environment. No behavior was run or tested." Both articles still carry the card and sidebar badge "Direct impact stated" and "Direct impact claims 1". Cause: the claim is classified `DIRECT_IMPACT` and `awsImpactKey` in `lib/analysis.ts` counts only `classification`.

**O-H2. v2.11.4 is badged "Direct impact stated" but the pinned CHANGELOG section names no AWS service. Confirmed.**
The only AWS-related claim says the `infra` plan writes "the Terraform or CDK" and applies it in Environment Provisioning. A grep for aws, amazon and bedrock inside the 2.11.4 section returns nothing. Terraform is not AWS specific. The badge therefore asserts something the source does not say. The same claim also leaves out that Environment Provisioning applies changes to real infrastructure after plan approval; the article only says "applies what you approved".

**O-H3. The FACT legend is false for most FACT claims. Confirmed.**
The legend on every analyzed article reads "FACT: Stated in the source, with a quoted excerpt". Of 906 FACT claims, 745 (82.2%) cite only "Reference link (no quotation)". For v2.11.1 to v2.12.0 the share is 80 to 94 percent (v2.11.2: 80 of 85; v2.11.4: 107 of 120; v2.12.0: 85 of 91). The links are pinned, hashed and correct where spot checked, so this is a labeling and verifiability gap rather than fabrication. A reader cannot check a long claim without opening a one-line CHANGELOG bullet that often holds 800 to 1,500 characters.

### MEDIUM

**O-M1. "Direct impact" for Bedrock mentions without an effect (v2.9.0, v2.10.0). Confirmed.** v2.9.0: "Amazon Bedrock is named as a provider choice". v2.10.0: "updating alone does not move a project to Bedrock". Neither states an effect on the reader's AWS resources. v2.1.5 (1M window needs Bedrock model access) and v2.11.1 (AWS identity check before deploy) are acceptable as direct.

**O-M2. "Unknown claims" shows two different numbers for the same article. Confirmed.** Cards and the Overview count impact-classified unknowns. The article sidebar counts every UNKNOWN claim. Examples: v2.1.6 card 0, article 4; v2.8.1 card 1, article 6; v2.10.0 card 0, article 4. All 27 analyzed articles differ. The card number understates uncertainty, and the Overview total "Unknown: 20" is the smaller figure.

**O-M3. Undefined AI-DLC jargon. Confirmed.** Articles use HUMAN_TURN, ledger, "preToolUse floors", engine (appears dozens of times), receipt, wave, AIDA, "Full Suite evidence artifact", State Version, sensor, and "dead hooks" with no in-text definition. The glossary exists only on the AI-DLC package page. It defines Harness, Unit, Bolt, Intent, Scope, Gate, Guard Policy, Construction, Conductor, Native Install and Copy Channel, but none of the terms above, and article pages do not link to it. "harness" appears 264 times in the articles.

**O-M4. Dense, unnatural phrasing in the 2.11.x and 2.12.0 claims. Confirmed.** Examples: "Units built side by side now carry on on a teammate's clone" (v2.12.0); "Far fewer gates end in a question with no way on, also under strict" (v2.11.2); "Reviewed Units land when AI-DLC's note of how the project looked at the start of Code Generation is not on that computer" (v2.12.0); "a project .env no longer reaches the engine" (v2.11.1, engine undefined). Several claims are 6 to 8 sentences in one bullet. These mirror the CHANGELOG style and are hard to read as English technical prose.

**O-M5. v2.1.6 safety conditions and action labels. Confirmed.** The card and first Quick Summary bullet say "approve and answer are refused unless a HUMAN_TURN was recorded" with no subject and no condition. The conditions (empty ledger fails open, autonomous Construction exempt, bypass variable) appear only in later bullets. The Kiro `preToolUse` hook that hard-blocks tool calls is labeled "No action needed", and the plain statement "Autonomous Construction is exempt" is also "No action needed", while a pure fact about the refusal is "Check recommended". The conditions themselves are present and correct in the article body, so the gap is in the summary layer.

**O-M6. v2.11.5 purge warning is ambiguous. Confirmed.** "Do not fix a rejected aidlc engine worktree purge call by deleting the word: a purge without its filter deleted every parked attempt for the slug." "The word" has no referent in the card, the past tense does not say whether current behavior still deletes everything, and the correct fix (pass the value with its flag name) is not given. Source line 49 describes the old behavior, `purge --slug payments 30`.

**O-M7. Kiro package page leaks internal wording on a published site. Confirmed.** "Verified in phase 1", "Verification covers mechanics on synthetic data", raw enum "NOT_COVERED" (four times), "(H-1)", "Enabling them needs a reviewed sources.json change". The page also marks Crew "Covered, 4 sources" while the package has no updates and Overview says "Kiro: Not available". A reader cannot tell what "Covered" and "Verified" mean.

### LOW

- **O-L1.** The 27 analyzed titles are all "AI-DLC vX: Main technical changes"; lists and browser tabs do not distinguish releases by content. Confirmed.
- **O-L2.** Metadata-only pages (7) print the raw enum "Accuracy: NOT_APPLICABLE"; the technical analysis block shows "Unknown: None recorded" and "Unknown items are always shown", which reads as "no unknowns" for a page that was never analyzed. Confirmed.
- **O-L3.** Privacy Notice opens with "It has no accounts and no forms" while every page has a GET search form (`Base.astro` line 125) and the Updates page has a filter form. Confirmed, minor.
- **O-L4.** v2.7.0 says "replace the whole dist/<harness>/ tree" but omits "in one quiescent operation" and the instruction that comes with it. Confirmed against the source.
- **O-L5.** v2.11.0 Quick Summary bullet "install.ps1 on Windows under UAC changed together with -Yes and AIDLC_ALLOW_ADMIN_INSTALL" does not say that the variable is no longer read; the detail claim does. Confirmed.
- **O-L6.** Idioms and unexplained terms in summaries: "closes the trap" (v2.1.3), "hooks were all dead" (v2.8.1), "this cut does NOT declare GA" (v2.2.0, GA undefined), "this bundle" (v2.8.0 unknowns, bundle undefined). Confirmed.
- **O-L7.** v2.8.0 Quick Summary lists one UNKNOWN (provenance steps) while the Unknowns group lists a different one (details of 2.7.x not in the bundle); counts and content do not line up. Confirmed.

### SUGGESTION

- **O-S1.** The Privacy Notice lists exactly what is sent. gtag.js can also emit Enhanced Measurement events (outbound click with full link URL, scroll, file download, search term) if those are enabled on the GA4 property. This cannot be seen in the repository. Possible. Confirm the property setting is off before analytics is enabled, or add a sentence to the notice.

### Checks requested by the briefing

| Check | Result |
| --- | --- |
| Natural technical English | MEDIUM O-M4. No grammar slips found beyond awkward constructions; mechanical scan of 1,547 English strings found no doubled words, article errors or dash characters. |
| Clear subject and scope | O-M5 (v2.1.6 card), O-M6 (v2.11.5). Titles all identical (O-L1). |
| Ambiguous references | "the word" (v2.11.5), "the engine" (v2.11.1), "this cut" (v2.2.0). |
| Grammar and punctuation | Clean apart from "carry on on" (v2.12.0 claim 18) and a double space (v2.11.3 claim 27). |
| Undefined jargon | O-M3. |
| Safety conditions (v2.1.6, v2.2.0, v2.7.0, v2.8.1, v2.11.0 to v2.12.0) | Present in article bodies and faithful to the sources. v2.1.6: O-M5. v2.2.0: unscoped Kiro IDE grant is stated in Quick Summary, Security and AWS sections, and the compile caveat and GA caveat are present. v2.7.0: O-L4 only; Codex trust command, `/hooks`, `disableAllHooks`, `allowManagedHooksOnly`, `AIDLC_UNATTENDED=1` and the pre-2.6.1 archive rule are all present. v2.8.1: dead hooks, Cursor blocking every tool call, umask exit 4 and the "run aidlc config" note are accurate. v2.11.0: Guard Policy off outside enterprise, previous `strict` for infra and security-patch, `Mode: strict` override and in-flight rules are accurate. v2.11.1 to v2.11.5: the CVE-2026-111497 text, `--allow-root`, AWS identity check and exit-code changes match the source; O-M6. v2.12.0: repair removes files added inside runtime, delete is permanent for work git does not have, `repos.json` without `url` exits 2, `.env` and `bunfig.toml` no longer loaded, State Version 9; all accurate. |
| AWS badge consistent with text | HIGH O-H1, O-H2; MEDIUM O-M1. The 15 "Contextual only" and 4 "None shown" badges match their text; 8 articles are badged Direct (v0.1.7, v0.1.8, v2.1.5, v2.9.0, v2.10.0, v2.11.1, v2.11.2, v2.11.4). |
| Approval wording | Accurate. "A person approved this entry for publication. That approval is not a check of each fact." appears on all 27 analyzed pages; all 34 records carry the same approver, one PR comment reference and one timestamp (blanket approval), which the wording does not claim to contradict. |
| Metadata-only wording | Accurate and honest ("No analysis. Official information for this version is limited to its release metadata."). The stated reason is true for v0.1.3 and v0.1.6, whose tagged CHANGELOG lacks their own section; v0.1.0 has no CHANGELOG at its tag. See O-L2. |
| Source coverage (v2.8.0, v2.8.1, v2.8.2, v2.10.0) | Correct. v2.8.0 does not claim to describe the 2.7.2 provenance flow beyond the CHANGELOG line. v2.8.1 states issues #1061 and #1058 were not read. v2.8.2 and v2.10.0 state unknowns the CHANGELOG leaves open. v2.10.0 keeps the list of release checks that remain required. Wording issues: "bundle" (O-L6), v2.8.0 count mismatch (O-L7). |
| Evidence integrity | Technical integrity passes (hashes, quotes, lines). Labeling fails: O-H3. |
| Privacy notice vs implementation | Matches `analytics.ts` and `analytics-client.ts` in the analytics-on build: no Google request and no cookie before consent, query and fragment stripped, referrer reduced to origin for other sites, `same-origin` referrer meta present on both builds, Google signals and ad personalization off, ad storage denied, `_ga` and `_ga_<id>` named, choice stored in `localStorage` key `adp-analytics-consent`, withdrawal deletes cookies it can reach. The analytics-off notice ("No Google Analytics script is loaded, no cookies") matches the official build, which has no `adp-analytics.js`. Open items: O-L3, O-S1. |

### Per-article coverage (34 of 34)

Depth: **A** = full article text read plus source comparison; **B** = Quick Summary, AWS section and unknowns read, selected claims compared with source; **C** = full page read.

| Article | Depth | AWS badge | Findings |
| --- | --- | --- | --- |
| metadata-only v0.1.0 to v0.1.6 (7 pages) | C | Not available | O-L2 |
| release v0.1.7 | B | Direct | O-H1 |
| release v0.1.8 | B | Direct | O-H1 |
| release v1.0.0 | B | None shown | none specific |
| release v1.0.1 | B | None shown | none specific |
| release v2.7.0 | A | Contextual | O-L4 |
| release v2.8.0 | A | Contextual | O-L6, O-L7 |
| release v2.8.1 | A | Contextual | O-L6 |
| release v2.8.2 | B | None shown | none specific |
| release v2.9.0 | B | Direct | O-M1 |
| release v2.10.0 | B | Direct | O-M1 |
| release v2.11.0 | A (summary, detail claims, source) | Contextual | O-L5, O-M4 |
| release v2.11.1 | B | Direct | O-M4 |
| release v2.11.2 | B | Direct | O-M4 |
| release v2.11.3 | B (CVE and unattended-install claims against source) | Contextual | none specific |
| release v2.11.4 | B | Direct | O-H2 |
| release v2.11.5 | B | Contextual | O-M6 |
| release v2.12.0 | A (summary, source breaking list) | Contextual | O-M4 |
| tag v2.1.1 | B | None shown | none specific |
| tag v2.1.2 | B | Contextual | none specific |
| tag v2.1.3 | B (against source) | Contextual | O-L6 |
| tag v2.1.4 | B | Contextual | none specific |
| tag v2.1.5 | B | Direct | none specific |
| tag v2.1.6 | A (full text and source) | Contextual | O-M5 |
| tag v2.1.7 | B (stage counts against source) | Contextual | none specific |
| tag v2.2.0 | A (full text and source) | Contextual | O-L6 |
| tag v2.3.0 | B | Contextual | none specific |
| tag v2.6.18 | B (default-scope rule against source) | Contextual | none specific |

All 27 analyzed articles also carry O-H3, O-M2, O-M3 and O-L1.

---

## Part 2. Candidate revision

### Score: 45 / 100. Verdict for this target: NEEDS_CHANGES

Same three HIGH findings remain. Candidates are correctly isolated: every candidate has `review_status` REVIEW_REQUIRED, the approval fields removed, `human_approved: false`, `is_new_analysis: false`, and a `base_record_review_digest`. They cannot publish without a new human approval.

### What the English candidate changes

Across the 27 analyzed candidates the English changes are exactly two things. (a) `claims[].basis_i18n.en` is added to 120 INFERENCE claims. In all 120 cases it is word for word equal to the existing `basis` text that the official build already shows, so the reader sees no new English. (b) `aws_impact_class` is added to six claims: v0.1.7 and v0.1.8 `UPSTREAM_REPO_CI_CD`; v2.9.0, v2.10.0 and v2.1.5 `PRODUCT_AWS_DEPENDENCY`; v2.11.4 `AWS_DEVELOPER_CONTEXT`. The seven metadata-only candidates have no English change. Evidence references are untouched, so evidence integrity is the same as in Part 1.

### Findings

**C-H1. Badge still contradicts text after the relabel (v0.1.7, v0.1.8). Confirmed.** `ClaimItem.astro` shows the new class label ("Upstream repository CI/CD only", help "not your environment") on the claim, but `awsImpactKey` and the counts still use `classification`, which stays `DIRECT_IMPACT` in all six candidates. The same article would show the sidebar badge "Direct impact stated" and "Direct impact claims 1" next to a claim that says the change is upstream CI/CD only. This is a new self-contradiction on one page, not a fix. This is O-H1 unresolved. Not rendered; derived from the component and `analysis.ts` code.

**C-H2. v2.11.4 relabel contradicts the claim kind and still lacks an AWS source. Confirmed.** The claim stays `kind: FACT` but is labeled "AWS development context (inference)" with help "The effect is reasoned, not stated by the source". A FACT cannot be an inference. The source still names no AWS service. O-H2 is unresolved.

**C-H3. FACT legend and quote coverage unchanged.** O-H3 is unresolved. No evidence record was added or converted to a quote.

**C-M1. v2.9.0, v2.10.0 page-level badge still "Direct impact stated".** The claim label is now "Product uses an AWS service" with help "No effect on your AWS resources is stated", which is accurate, but the badge and count do not change. This is O-M1 half fixed.

**C-M2. No English wording fix is present.** O-M2 to O-M7 and all LOW findings are untouched. The 120 `basis_i18n.en` additions duplicate `basis`; they change nothing for English readers and exist for the Japanese pairing.

**C-L1. The six-value claim label has no explanation on the page of how it relates to the three-value page badge.** Confirmed, minor.

Candidate scoring: the Part 1 score of 48, minus 3 for the new FACT-labeled-as-inference inconsistency (C-H2), with no credit for the partial relabel because the contradicting badge remains: 45.

---

## Disagreements with the implementer

No implementer self-assessment was read, so I cannot list disagreements. I did not rely on any claim of VERIFIED_FIXED. On the evidence above, nothing in the English candidates verifies as fixed.

## Not checked

- Japanese text of any kind.
- The candidates were not built or rendered. Candidate claim labels and badges were derived from component and library code, not from HTML.
- Browser behavior, consent bar interaction and the real `adp-analytics.js` network traffic. The GA4 property settings (Enhanced Measurement, data retention) are outside the repository.
- Word-by-word comparison of all 906 FACT claims with their sources. I compared the 14 articles named in Method step 2 against their sections and read the Quick Summary and AWS sections of all 27 analyzed articles. The remaining detail claims of v0.1.7, v0.1.8, v1.0.0, v1.0.1, v2.1.1 to v2.1.5, v2.3.0, v2.6.18, v2.8.2, v2.9.0 and v2.10.0 were read only as far as depth B in the table.
- Whether each unquoted LINK reference supports its claim in every case (spot checks only).
- CHANGELOG state at the tag for v0.1.1, v0.1.2, v0.1.4 and v0.1.5 (checked v0.1.0, v0.1.3, v0.1.6, v0.1.7).
- Kiro package claims against Kiro's own sources; Kiro has no analyzed article.
- Accessibility, layout and the Updates page filter behavior.
- 404 page text.

**Verdict**: NEEDS_CHANGES
