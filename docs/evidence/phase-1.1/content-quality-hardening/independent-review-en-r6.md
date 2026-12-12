# Independent English audit, round 6: Phase 1.1 content quality hardening

Session B, English reader-facing content only (non-/ja/ pages of 34 articles, package pages, home, updates index, About, Privacy, Corrections, 404). Branch `feat/phase1.1-content-quality-hardening`, HEAD `f6ba5b5`. Same model as the implementer: UNKNOWN. Japanese reader text, Japanese audit results, design docs, final-report, remaining-risks, unified-findings and any other review, response or correction-candidate file were not read. No repository file was edited except this one.

The audit used two builds from a copy of the repo (`/projects/sandbox/_en6_repo`). The official build ran `npm run build` with `ADP_REQUIRE_PUBLISHED=1` (83 pages, 41 English pages). The candidate review build ran `scripts/phase1_1_review_build.py --keep` with output outside the repo (83 pages). Reader text was extracted from both and compared to the CHANGELOG and `docs/guide/glossary.md` fetched from `awslabs/aidlc-workflows` by commit SHA. All 27 pinned commits were fetched, plus the tag commits of v0.1.0 to v0.1.7 (including `4e3f7a0` and `c86b663`). Privacy text was compared with `site/src/lib/analytics.ts` and `site/src/scripts/analytics-client.ts`.

## Summary

The candidate build is a clear improvement over the official build and I found no CRITICAL or HIGH finding in it. Spot checks of its articles against the CHANGELOG (every listed safety condition, every source coverage range and all seven metadata-only pages) matched the sources. The official build carries one HIGH finding: the AWS impact badge says "Direct impact stated" on three articles (v0.1.7, v0.1.8, v2.11.4) whose own text says the CHANGELOG states no effect on the reader's cloud resources. Both builds share two MEDIUM findings (missing possessive apostrophes in v2.11.5, and relabelled, silently shortened glossary quotes). The candidate has two more (a "Data published" count on its preview package page, and an ambiguous v2.11.0 full summary). The official build has two more beyond the badge: generic titles and undefined or internal terms.

Score (rubric unchanged: CRITICAL -25, HIGH -8, MEDIUM -3, LOW -1, repeats counted once): official build 73/100, candidate build 83/100.

Watch for: (1) official AWS badge contradicts article text on v0.1.7, v0.1.8 and v2.11.4 (confirmed). (2) Candidate package page says "Data published: 27 updates" while 27 analyses are unpublished (confirmed). (3) Candidate v2.11.0 full summary says "Three changes break scripts" and then lists a different pair of changes (confirmed). (4) Dropped possessive apostrophes in v2.11.5 in both builds (confirmed). (5) Several long v2.11.x bodies were read only in part (see "Not checked").

**Verdict**: NEEDS_CHANGES

## High-level view

The official build still shows generic titles ("Main technical changes") for all 34 articles, and its AWS badge logic labels repository-internal CI changes and an infra-plan change as direct AWS impact. Its wording also carries internal terms ("bundle text", undefined "State Version"), 65 repetitions of "Per the CHANGELOG:" in v2.11.3, and British spellings mixed into American text.

The candidate build fixes those: titles name the change, the badge distinguishes "Upstream repository CI/CD only", "Product uses an AWS service" and "No AWS service named", and the wording is consistent. Its safety content is faithful. The v2.1.6 human-presence bypass, the v2.2.0 unscoped Kiro IDE grant, the v2.7.0 hook trust steps, the v2.8.1 dead Copilot and Cursor hooks, the v2.11.0 lowered Guard Policy default and the v2.11.3 CVE and package-install hold all carry the conditions that the CHANGELOG gives.

Both builds share the glossary treatment and a few grammar slips in long bodies. The metadata-only pages, About, Privacy and Corrections are accurate.

<details>
<summary>Issues (13)</summary>

1. **Official AWS badge contradicts text (HIGH, official only, confirmed)**: v0.1.7 and v0.1.8 show "Direct impact stated" while the text says the changes concern the upstream repo's own CodeBuild workflow and "states no effect on cloud accounts or resources". v2.11.4 shows "Direct impact stated" while the same section says the CHANGELOG names no AWS service. Reclassify as the candidate does.
2. **Generic official titles (MEDIUM, official only, confirmed)**: All 34 official titles and H1s read "AI-DLC vX: Main technical changes". Use the candidate's specific titles.
3. **Possessive apostrophes dropped in v2.11.5 (MEDIUM, both builds, confirmed)**: "the plan own defaults", "the Unit earlier stages", "every listed stage open findings", "the agent retyping of it", "the dropped request plan question", "the team and the project own rules", "a teammate clone". Restore the apostrophes.
4. **Glossary quotes relabelled and silently shortened (MEDIUM, both builds, confirmed)**: The package glossary says definitions are quotes. Labels differ from the official terms ("Native Install" for "Native channel", "Gate" for "Approval gate", "Unit" for "Unit of work", "Copy Channel" for "Copy channel"), and each entry stops after its first sentence or two with no ellipsis. Use the official term names and mark cuts, or word the heading as "from".
5. **"Data published" on a preview package page (MEDIUM, candidate only, confirmed)**: `/packages/aidlc/` shows "Data published: 27 updates" (also 10 and 24) while the same page says 27 updates are pending human review. Change the label in preview mode, and explain that the three counts overlap.
6. **v2.11.0 full summary is ambiguous (MEDIUM, candidate only, confirmed)**: "Three changes break scripts." is followed by the uninstall/prune confirmation change and the install.ps1 change, which are not two of the three in the CHANGELOG (`--reapprove` retired, composed plan writes no scope file, install.ps1 under UAC). Name the three.
7. **Undefined and internal terms in official text (MEDIUM, official only, confirmed)**: v2.12.0 uses "State Version" with no gloss (the candidate adds one); "bundle text" appears in v2.11.3, v2.12.0 and v2.1.2. Define or remove.
8. **Repeated "Per the CHANGELOG:" prefix (LOW, official only, confirmed)**: 65 times in v2.11.3. The candidate uses "According to the CHANGELOG," in the same places.
9. **Spelling and casing mix (LOW, official only, confirmed)**: "catalogue" (17), "honour", "behaviour", "recognise", "labelled" against 114 uses of "behavior"; "the changelog" against "the CHANGELOG".
10. **About page overstates dates (LOW, both builds, confirmed)**: "Each entry shows ... publication date", but the ten tag-only entries show "Not recorded (tag only, no release date)".
11. **Guard Policy off "not stated" (LOW, both builds, confirmed)**: v2.11.0 says the CHANGELOG does not say what Guard Policy off skips. The CHANGELOG says a change after an approval is stated once with no stood-aside line, and the glossary entry on the same site defines the setting. Rephrase.
12. **Bypass phrased as a requirement (LOW, both builds, confirmed)**: The v2.1.6 key point says synthetic CI "needs" `AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1` and carries no caution in that line (the caution is in the full summary). Add "only for runs against bare fixtures" to the key point.
13. **Small clarity gaps (LOW, both builds, confirmed)**: v1.0.0 "Units Planning ghost stage" and v2.9.0 "18-stage v1 flow" are not explained. v2.11.4 closes with "affected scripts and PCs listed in the analysis".

</details>

<details>
<summary>Details</summary>

## Official build: AWS badge against article text

The AWS impact badge, the "Direct impact claims" counter, the home and package cards, and the "Direct impact" tag inside the article all come from one classification. For v0.1.7 the article text reads "The changes target this repository's own CodeBuild workflow ... The CHANGELOG states no effect on cloud accounts or resources", and the tag next to it is "Direct impact: the official source states an effect on the user's own AWS resources or environment". v0.1.8 says the CHANGELOG "does not say how these affect a user's environment" and still carries the Direct tag. v2.11.4 carries it for the infra-plan item whose own unknown item says the CHANGELOG "names no AWS service change beyond the infra plan". The candidate relabels these as "Upstream repository CI/CD only" (v0.1.7, v0.1.8) and "No AWS service named" (v2.11.4), moves the three badges to "Cannot determine" or "Contextual only", and the home totals fall to Direct 4, Contextual 30, Unknown 21 (55 claims). Official v2.9.0 and v2.10.0 keep "Direct" for Amazon Bedrock provider choices, and the candidate downgrades them to a new "Product uses an AWS service" tag with a Contextual badge. Both treatments are defensible. I did not score that difference.

## Glossary quotes against the official glossary

I compared every definition on the package page with `docs/guide/glossary.md` at `a278ff7` (the commit the articles cite). Scope, Phase, Claim, Lead's project, Space and Walking skeleton match exactly. Harness, Bolt, Intent, Guard Policy, Conductor, Copy Channel, Board and Fence match the first sentence or sentences and omit the rest (for example Fence omits the note that only the first four fences are switchable, and Harness omits the note that the term has four senses in the repo). The AI-DLC entry matches `README.md` line 3 at `1cab9fe`. The text is the same in both builds. The article-level "Terms used" lists reuse the same quotes. Because the heading promises quotes, the cuts and the renamed labels read as exact quotations when they are not.

## Metadata-only pages (v0.1.0 to v0.1.6)

Every claim checked out against the GitHub tag commits: no `CHANGELOG.md` at `d001db3` (v0.1.0) and `b0ebbb2` (v0.1.1); v0.1.2 to v0.1.4 begin at an older section; `c86b663` (v0.1.5) begins at `## [0.1.4]`; `4e3f7a0` (v0.1.6) line 4 is `## [0.1.5] - 2026-02-24` and has no 0.1.6 section; the CHANGELOGs pinned at v0.1.7, v0.1.8, v1.0.0 and v1.0.1 have no 0.1.5 section; v0.1.7's CHANGELOG has a 0.1.6 section, which supports the "later CHANGELOG has a section" reason. The wording says "No analysis", names the template origin and does not claim the version has no changes. The status line "Approved for publication (release metadata only)" is accurate in the official build. The candidate shows the same status and explains it in its banner. The v0.1.5 page says "Checked on 2026-12-12 by this project"; the sandbox date is 2026-12-12, so that is consistent.

## Source coverage statements

I compared the "this analysis read lines X to Y (the section is lines X to Z)" sentence of all 27 analysed articles with the CHANGELOG at the pinned commit. In every case the unread tail is blank lines (v0.1.7 reads its whole section), and v2.3.0 stops at line 13 of 15 where lines 14 and 15 are blank. The v2.8.0 article states that it did not read the 2.7.2 section (lines 13 to 20) that holds the provenance and verification steps, which is correct and is the right place to say so. v2.8.1, v2.8.2 and v2.10.0 list unknowns for what the CHANGELOG leaves out (issue contents, wave routing conditions, the Full Suite replacement).

## Safety conditions

v2.1.6: the CHANGELOG exemptions (autonomous Construction, empty ledger fails open) and the bypass limits are present. v2.2.0: the unscoped Kiro IDE grant of read, write and shell to five delegation agents is present in the key points, security section and AWS section. A trust-prompt change I first suspected belongs to v2.1.8, not v2.2.0, so there is no omission. v2.7.0: autonomous mode skipping the remaining gates, the Codex trust command, the Claude Code `/hooks` approval, `disableAllHooks` and `allowManagedHooksOnly` are all present. v2.8.1: dead Copilot and Cursor hooks and the Cursor `failClosed` blocking behavior are present. v2.11.0: the lowered Guard Policy and the statement that approval gates and human-turn checks are unchanged are present, and the approval over an unfinished review is covered with its strict-lock exception. v2.11.3: the CVE, the exploited-in-the-wild note, the HTTP collector forgery condition and the system package hold under every Guard Policy are present in the candidate. In the official build the key point leaves out the exploited note and the forgery reason, which appear only in the security section. v2.11.4: the Copilot `--deny-tool` and the administrator managed-settings entries are present. v2.12.0: the `.env` and `bunfig.toml` change, the removal of a file added inside the runtime folder, and the "fifteen" script-compatibility count (the CHANGELOG has 15 "Breaking for scripts" bullets) match.

## Privacy notice against analytics code

The official and candidate builds had no measurement ID, so both render the "Analytics is not active on this version of the site" text. That text is correct for these builds, because `decideAnalytics` requires a valid `G-` ID plus `ADP_REQUIRE_PUBLISHED=1`. I read the analytics-enabled variant in `site/src/lib/i18n.ts` instead of the rendered page and compared it with the code. The listed data items (page address without query or fragment, title, language, page type, package and article id, link host), the referrer reduction to origin for other sites, `referrer policy same-origin`, Google signals and ad personalization turned off, the `_ga` and `_ga_<id>` cookies, localStorage key `adp-analytics-consent`, nothing loaded before consent, and deletion of the analytics cookies on withdrawal all match `analytics.ts` and `analytics-client.ts`. I found no mismatch.

## Grammar and wording in long bodies

The candidate and official bodies are close for v2.11.x and v2.12.0, so a body defect appears in both builds. Six passages in v2.11.5 drop a possessive apostrophe (issue 3). One passage reads "a teammate clone" in the same article. Aside from that, the v2.12.0 specific changes 1 to 30, compatibility, security and unknown sections, the v2.11.5 specific changes 1 to 35, and the v2.11.0, v2.11.3 and v2.11.4 key points read as natural technical English. Some sentences are dense, with several clauses and many product terms per sentence (for example the v2.12.0 summary), but each term is either defined in the glossary block or marked as used the way the CHANGELOG uses it.

## Candidate-only wording problems

The package page labels per-source counts "Data published" in a preview that says nothing is published (issue 5). The three counts (27, 10, 24) add up to 61 for 34 updates, because an update can come from more than one source, and nothing on the page says so. The v2.11.0 full summary lists the wrong pair after "Three changes break scripts" (issue 6), although the key point on the same page names the correct three.

## Not checked

1. The article bodies of v2.11.1 and v2.11.2 beyond their summaries, key points and the AWS and security items I sampled. About half of the specific changes of v2.12.0 (items 31 to 51), roughly a quarter of v2.11.5 (items 36 to 48), and most of v2.11.3 and v2.11.4 beyond the key points and the safety items listed above were not read in full.
2. Every individual FACT against the CHANGELOG. A few dozen claims were traced; the rest were not.
3. Evidence quote hashes, `@sha` link targets for every locator, and the "Direct 4 / Contextual 30 / Unknown 21" totals on the home and package pages.
4. The analytics-enabled Privacy page as rendered, the consent bar and the settings control (read from source only).
5. Browser rendering, accessibility, search and filter behavior, and the `/updates/` index page layout.
6. Japanese pages and the JA/EN language switch.
7. Whether the glossary text at `1cab9fe` (package page links) and at `a278ff7` (article links) differ for terms other than "Construction Verification Command"; only the quoted terms were compared, and they are identical.

</details>

## File map

Only this file was written. Working artifacts are outside the repo: `/projects/sandbox/_en6_repo` (copy and official build), `/projects/sandbox/_en6_cand` (candidate review build, not deployable), `/projects/sandbox/_ev` (CHANGELOGs by commit), `/projects/sandbox/_txt_off` and `_txt_cand` (extracted text).

**Verdict**: NEEDS_CHANGES
