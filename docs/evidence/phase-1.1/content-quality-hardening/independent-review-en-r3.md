# English content audit, round 3: official build and WP9 candidate build

Session B, independent audit of the English reader-facing content (non-/ja/ pages) and the official evidence it cites. Repo `agentic-dev-pulse`, branch `feat/phase1.1-content-quality-hardening`, HEAD `dfc5912`. Same model as the implementer: UNKNOWN.

Both builds finished without errors and render 42 non-/ja/ pages: 34 article pages (27 analyzed, 7 metadata-only), the overview, the updates index, two package pages, About, Privacy, Corrections and 404. The official build (`ADP_REQUIRE_PUBLISHED=1`) still carries the old published text, including the identical title "Main technical changes" on all 27 analyzed articles. The candidate build (`phase1_1_review_build.py`, output outside the repo) fixes most of what is wrong in the official text but is a preview with human review pending. All 116 evidence excerpts in each data set were checked verbatim against the pinned CHANGELOG lines and all matched.

Scores use the fixed rubric (CRITICAL -25, HIGH -8, MEDIUM -3, LOW -1, repeated findings counted once, no relaxation).

| Build | HIGH | MEDIUM | LOW | Score |
|---|---|---|---|---|
| Official | 2 | 10 | 7 | 47 / 100 |
| Candidate | 0 | 7 | 12 | 67 / 100 |

Watch for:
- Official: the AWS impact badge says "Direct impact stated" on five pages whose text states no effect on the reader's AWS resources (v0.1.7, v0.1.8, v2.9.0, v2.10.0, v2.11.4). Confirmed.
- Official: v2.8.1 tells Cursor users the guard hook "may not have run", but the source says the Cursor failClosed hook blocked every tool call. Confirmed.
- Both: the v2.8.0 coverage statement says the analyzed CHANGELOG "holds only the 2.8.0 section", but the pinned file also holds 2.7.2, 2.7.1 and 2.7.0. Confirmed.
- Both: every article's "Related updates" block shows the three newest updates, not related ones. Confirmed.
- Candidate: no CRITICAL or HIGH finding remains. It is still a preview and cannot be published without the human approval step.

**Verdict**: NEEDS_CHANGES

## High-level view

The official build reads as a competent first pass. Facts carry evidence, AI authorship and "approved for publication, facts not verified" are stated honestly, and the privacy notice matches the analytics code. Its problems are labelling and safety emphasis. The AWS badge overstates impact on five pages, the v2.8.1 guard warning misdescribes the Cursor failure, summaries of v2.11.0 and v2.11.3 leave out the safety condition that matters most, and all 27 titles are the same phrase.

The candidate build corrects each of those: descriptive titles, a Cursor-versus-Copilot split for v2.8.1, the strict-to-off Guard Policy downgrade and the CVE exposure conditions in the summaries, and badge counts that agree with the text. What remains is smaller. Source coverage wording for v2.8.0 is inaccurate, the two oldest metadata-only pages give a conditional reason where the data records a definite one, and the 51-item v2.12.0 and v2.11.x pages pack several changes into each FACT.

The privacy notice agrees with `analytics.ts` and `analytics-client.ts` in both its states. With no measurement ID the notice says analytics is not active, which matches the code. I rebuilt the official build with a test ID to read the enabled text, and it matches what the code sends, how referrers are cut down, the cookies, withdrawal, and the consent storage key. The one soft spot is that the notice lists what is sent as if the list were exhaustive.

The metadata-only wording is mostly accurate and honest ("This page does not say the version has no changes"), apart from the two oldest versions. Approval wording is consistent: official pages say approval is for publication and facts are not individually verified, and candidate pages say the revision is not yet approved.

<details>
<summary>Issues (19 official, 19 candidate)</summary>

Official build

1. **AWS badge overstates impact (HIGH, confirmed)**: v0.1.7, v0.1.8, v2.9.0, v2.10.0 and v2.11.4 show "Direct impact stated" while the text says the change is upstream CI, a provider option, or names no AWS effect. Recompute the classification as the candidate does.
2. **v2.8.1 Cursor guard warning (HIGH, confirmed)**: the quick summary and Security item say the guard hook may not have run on Copilot or Cursor. On Cursor the hook blocked every call (CHANGELOG L13). Split the two cases.
3. **Safety conditions missing from summaries (MEDIUM, confirmed)**: v2.11.0 does not say in the summary that infra and security-patch moved from strict to off. v2.11.3 says to move metrics to HTTPS without the exposure condition or the exploited-in-the-wild note.
4. **Identical article titles (MEDIUM, confirmed)**: all 27 titles are "AI-DLC vX: Main technical changes". Use the descriptive titles.
5. **Ambiguous "those 2 harnesses" (MEDIUM, confirmed)**: v2.9.0 AWS item reads as if it refers to the harnesses just listed as having Bedrock.
6. **Undefined wording (MEDIUM, confirmed)**: "dead hooks" (v2.8.1), "preToolUse floors" (v2.1.6), "this cut" (v2.2.0) and "this bundle" (v2.8.0) are not defined or are non-standard.
7. **v2.12.0 label and wording (MEDIUM, confirmed)**: file repair is labelled "No action needed" although it removes files a user added to the runtime folder, and says "damaged" where the source says missing or changed.
8. **v2.8.0 coverage statement (MEDIUM, confirmed)**: see candidate issue 1.
9. **Oldest metadata-only pages (MEDIUM, confirmed)**: see candidate issue 2.
10. **"Related updates" is not related (MEDIUM, confirmed)**: see candidate issue 3.
11. **"Collection not confirmed" (MEDIUM, confirmed)**: see candidate issue 4.
12. **v2.11.2 bundled inference (MEDIUM, confirmed)**: see candidate issue 5.
13. **Attribution and spelling inconsistent (LOW, confirmed)**: see candidate issue 8.
14. **Dangling "Calling them deliberate" (LOW, confirmed)**: v2.1.6 Security basis refers to a statement the item does not make.
15. **v2.1.3 `--test-run` (LOW, confirmed)**: see candidate issue 10.
16. **Privacy notice list (LOW, possible)**: see candidate issue 12.
17. **Methodology passive voice (LOW, confirmed)**: see candidate issue 13.
18. **Disabled Discussions button (LOW, confirmed)**: see candidate issue 14.
19. **v2.1.6 "No action needed" on the Kiro blocking hook (LOW, confirmed)**: see candidate issue 15.

Candidate build

1. **v2.8.0 coverage statement (MEDIUM, confirmed)**: the Unknown item says 2.7.1 and 2.7.2 are not in "the analyzed CHANGELOG, which holds only the 2.8.0 section". The pinned file holds those sections. Say that only the 2.8.0 section was analyzed.
2. **v0.1.0 and v0.1.1 metadata-only wording (MEDIUM, confirmed)**: the pages say "If that commit has no section for the version", but the data records NO_CHANGELOG_FILE. Say there is no CHANGELOG file at that tag, as v0.1.2 to v0.1.6 say for their case.
3. **"Related updates" (MEDIUM, confirmed)**: every article, including metadata-only ones, lists v2.12.0, v2.11.5 and v2.11.4. Rename it "Latest updates" or select related items.
4. **"Collection not confirmed" (MEDIUM, confirmed)**: the AI-DLC package page shows this for permitted sources whose data the site publishes. The Kiro page says "Crew 4 sources" but lists three. Reword and reconcile the count.
5. **v2.11.2 AWS inference (MEDIUM, confirmed)**: one INFERENCE bundles four unrelated conditions, and "answer keep current" is unquoted and unclear. Split it and quote the answer.
6. **v2.10.0 title (MEDIUM, confirmed)**: the title carries a parenthetical about what AIDA stands for. Move it into the body.
7. **Many changes per FACT (MEDIUM, confirmed)**: v2.12.0 (51 items) and v2.11.x FACTs often join three to six changes under one evidence reference. Split or tag them.
8. **Attribution and spelling inconsistent (LOW, confirmed)**: "According to the CHANGELOG", "Per the CHANGELOG:", none; "changelog" and "CHANGELOG"; "Behaviour", "summarise" next to American spelling; "we/our" and "I infer".
9. **Dangling "Calling them deliberate" (LOW, confirmed)**: v2.1.6 Security basis.
10. **v2.1.3 `--test-run` (LOW, confirmed)**: the page advises `--test-run` for dry runs and states "use them only for such dry runs" as a FACT. It does not mention that v2.1.4 removed the flag because an agent could approve its own work, and the advice is not in the source.
11. **v2.2.0 jargon and cross-reference (LOW, confirmed)**: "autonomy-guarded and fail-open" is unexplained, and "described under security considerations" does not match the section name "Security".
12. **Privacy notice list (LOW, possible)**: the notice says the site "sends these items". Google tag automatic events and enhanced measurement depend on the property settings, which I could not see. State that or confirm they are off.
13. **Methodology passive voice (LOW, confirmed)**: "The text was then edited in a limited way" does not say by whom, and the AI-agent sentence is repeated.
14. **Disabled Discussions button (LOW, confirmed)**: "Open in GitHub Discussions" is shown disabled with no link, while the notice says a link appears only if configured.
15. **v2.1.6 "No action needed" (LOW, confirmed)**: the Kiro preToolUse hook now blocks tool calls while approval is pending, yet the key point is labelled "No action needed".
16. **v2.7.0 grammar (LOW, confirmed)**: "the certain steps are replacing...".
17. **v2.11.4 AWS chip (LOW, confirmed)**: "No AWS impact stated" sits beside a FACT that Environment Provisioning applies approved Terraform or CDK.
18. **v2.11.1 hedge inside a FACT (LOW, confirmed)**: "Behaviour in an AWS environment was not verified" is placed in a FACT instead of Not verified.
19. **AIDA in quick summary (LOW, confirmed)**: the quick summary uses "AIDA" bare, and only the full summary says the CHANGELOG does not expand it.

</details>

<details>
<summary>Details</summary>

### AWS badge against text, and the safety wording of v2.8.1

In the official build the header badge and the card badge for v0.1.7 and v0.1.8 read "Direct impact stated". The AWS section of each page says the changes target the upstream repository's own CodeBuild workflow and that the CHANGELOG "states no effect on cloud accounts or resources". For v2.9.0 and v2.10.0 the single direct claim is that Amazon Bedrock is a provider choice, and the v2.10.0 chip itself says "No effect on your AWS resources is stated". For v2.11.4 the direct claim is that the infra plan writes Terraform or CDK, with no AWS service named in the source (CHANGELOG line 52). The candidate reclassifies all five and gives each an explanatory chip ("Upstream repository CI/CD only", "Product uses an AWS service", "No AWS impact stated"). The three remaining Direct pages in the candidate (v2.1.5, v2.11.1, v2.11.2) have FACT text that does state an AWS effect, such as Bedrock model-ID pins and the AWS identity check before deploy.

The official v2.8.1 page turns the 2.8.0 hook failure into one warning for Copilot and Cursor: the guard hook "may not have performed the checks you expected". The source (CHANGELOG L12 and L13) says Copilot hooks failed on every event and Cursor failClosed hooks returned no output, so every tool call was blocked. For Cursor nothing was let through unchecked. The candidate states that difference and keeps the review advice for Copilot. This is the safety-condition case the brief asked about, and the candidate is correct.

### Safety conditions in the versions named in the brief

v2.1.6: the candidate adds the CI bypass and the autonomous and empty-ledger exemptions to the quick summary. The Security inference ("probably better not to set the bypass variable") is hedged correctly. The leftover is a basis line that answers a claim ("Calling them deliberate") the item never makes.

v2.2.0: the candidate states that the Kiro IDE tool grant of read, write and shell is unscoped and wider than the CLI sandbox, and surfaces it in the quick summary with "Check recommended". It also explains that the release does not declare general availability, which the official text calls a "cut". The Stop hook note says "autonomy-guarded and fail-open" without saying what fails open, and the cross-reference "described under security considerations" does not match the visible section name.

v2.7.0: the candidate adds that the tree must be replaced "in one operation while nothing else is running", and states the hook trust steps for Codex and Claude Code and the `disableAllHooks` and `allowManagedHooksOnly` conditions. The full summary has one ungrammatical phrase ("the certain steps").

v2.8.1: covered above. The "Check recommended" label on the update-failure fix and the "does not say it is required" note on `aidlc config` are accurate against L6 to L14.

v2.11.0 to v2.12.0: the candidate states in the summary and quick summary that infra and security-patch start with a weaker guard unless team memory holds `Mode: strict`. It states the CVE-2026-111497 exposure conditions (plain HTTP metrics collector, copy channel, CISA exploited note) and, for v2.11.4, that a Copilot CLI deny on `shell(bun)` or `shell(aidlc)` no longer stops AI-DLC commands, with the replacement flag in the specific-changes FACT. It says Codex CLI on Windows ran refused calls before 2.11.4. For v2.11.1 it frames "a crashed guard refuses nothing" on Cursor as a possible fail-open, with the basis stating this is an inference. The official build leaves the strict-to-off downgrade and the exposure conditions out of the summaries (they appear only in lower sections), and labels the v2.12.0 file repair "No action needed" although the page itself says a file added inside the runtime folder is removed.

### Source coverage statements

The package page says release notes bodies are not read, and that matches the data (`disabled_sources` lists the release-notes, atom, pages and third-party sources). The v2.8.1, v2.8.2 and v2.10.0 pages make no coverage claim beyond "the sources checked" and "the CHANGELOG lines". v2.8.0 does: the official text says earlier 2.7.x details are "not in this bundle", a term the reader has no definition for. The candidate says they are not in "the analyzed CHANGELOG, which holds only the 2.8.0 section". The pinned CHANGELOG at that commit has `## [2.7.2]`, `## [2.7.1]` and `## [2.7.0]` sections below 2.8.0, so the statement is wrong about the file and right only about what was analyzed.

The package pages also show "Collection not confirmed" for sources that are "Permitted", with a tooltip saying this does not mean data was collected. The site publishes 27 analyses built from exactly those sources, so a reader sees a status that contradicts the content next to it. The Kiro page says Crew has "4 sources" and then lists three Crew sources.

### Metadata-only pages

v0.1.2 to v0.1.6 say the CHANGELOG pinned at the tag has no section for the version, which matches `NO_CHANGELOG_SECTION`. v0.1.0 and v0.1.1 have `NO_CHANGELOG_FILE` in the data, but their pages say "If that commit has no section for the version, nothing is analyzed". A reader cannot tell whether the condition holds. These two pages should say there is no CHANGELOG file at the tag. The pages also say a later CHANGELOG "may describe it" where the data states the section does exist later, which understates what the site knows. Both statements are identical in the official and candidate builds, so these pages were approved earlier and carried over unchanged.

### Related updates and titles

Every article page, including metadata-only pages, lists the same three newest updates under "Related updates". That label promises relevance the block does not provide. In the official build the three names are also all "Main technical changes", so the block gives the reader no information. The candidate titles fix the second problem but the first remains. One candidate title (v2.10.0) embeds a parenthetical explaining that the CHANGELOG does not say what AIDA stands for, which belongs in the summary.

### Density of the long pages

The v2.12.0 page has 51 specific changes and the v2.11.x pages have 20 to 40. Many FACT items join three to six changes under one evidence reference, for example the "Units built side by side" item and the "Missing or changed release files" item. The text itself is faithful and readable sentence by sentence, but a reader cannot tell which clause an evidence link supports. The v2.11.2 AWS inference is the worst case: one INFERENCE joins the CI-without-terminal condition, the `AIDLC_UNATTENDED` rule, the Stop hook, and the copied-project exit 4. The phrase "answer keep current" in the v2.11.2 FACT is a literal answer without quotation.

### Privacy notice against the analytics code

Without a measurement ID the notice says no Google script is loaded, no analytics cookies are set and no other cookies are set. `decideAnalytics` and the client agree: nothing loads without an ID, and the client sets no cookie of its own.

With a test ID in the official build, the notice says the Google tag loads only after acceptance, that the page address is sent without query or fragment, that the referrer is cut to origin for another site, that only the target host is sent for source and Discussions clicks, that signals and ad personalization are off, that `_ga` and `_ga_<container ID>` are the cookies, that the choice lives in local storage under `adp-analytics-consent`, and that withdrawing removes cookies but not data already sent. Each of those matches `pageViewParams`, `sanitizeReferrer`, `linkEventParams`, the `config` call, `gaCookieNames`, `CONSENT_KEY` and `withdraw`. I did not find a mismatch.

Two soft points. The notice says the site "sends these items" as a closed list, while the Google tag can send automatic events and enhanced-measurement events depending on property settings (the repo's own ops note says they must be switched off in the admin screen). I could not see the property, so this is possible, not confirmed. The intro also says the same thing twice ("Some data is still processed by third parties" and "That does not mean no data is processed").

### Evidence integrity

For both data sets I compared every `excerpt` against the pinned CHANGELOG lines named by `line_start` and `line_end` (116 excerpts each, whitespace and backticks normalized). None failed. Every FACT in the 27 candidate records has at least one evidence reference, and the CHANGELOG commit SHA in each record matches the pinned file I used. I did not test that each FACT is fully supported by its cited lines. I did read the sections for v2.1.1, v2.1.3, v2.1.4, v2.1.6, v2.2.0, v2.7.0, v2.8.0, v2.10.0 and the CVE paragraph of v2.11.3 against their pinned CHANGELOG text, and found no unsupported FACT. The one exception is an advice sentence inside a FACT (v2.1.3, "use them only for such dry runs"), which the source supports only as "for automated dry runs".

</details>

<details>
<summary>What was not checked</summary>

- Japanese pages and any Japanese text were out of scope. The 404 page is bilingual by design and I did not assess its Japanese lines.
- Design docs, final reports, risk logs, findings files and other reviews were not read, as instructed.
- I read in full only these article pages: v2.1.6, v2.2.0, v2.8.0, v2.8.1, v2.8.2, v2.10.0 (candidate), plus v2.7.0 and v2.11.x in part. For the other articles I read the quick summary, Security, AWS and Limitations sections and diffed the official text against the candidate text. v0.1.7, v0.1.8, v1.0.0, v1.0.1, v2.1.1, v2.1.2, v2.1.7, v2.3.0 and v2.6.18 were checked at that level only. The specific-changes sections of v2.11.x and v2.12.0 were skimmed, not read word by word.
- FACT-to-source semantics were compared line by line only for the pages listed under Evidence integrity. For the rest I checked excerpts verbatim, not that each claim is fully supported.
- The pinned CHANGELOGs came from `/projects/sandbox/_cl`, which was already in the sandbox. I confirmed the v2.1.6 file is byte-size identical to a fresh download from GitHub. The others were not re-downloaded.
- Browser behavior (consent banner, focus handling, cookie deletion), the Google Analytics property settings, the deployed site, accessibility and visual layout were not tested.
- Search and filter behavior on the updates index was not exercised.
- Release dates and tag-only date statements were not compared with GitHub release metadata.

</details>

<details>
<summary>File map</summary>

Audited output: `site/dist` of the official build (copy at `/projects/sandbox/_en3_repo`) and `/projects/sandbox/_en3_cand/dist` of the candidate build, non-/ja/ pages only. Data checked: `data/updates/**/data.json` and `_en3_cand/site-data/updates/*.json`. Code compared: `site/src/lib/analytics.ts` and `site/src/scripts/analytics-client.ts`. The only file written in the repository is this one.

</details>

**Verdict**: NEEDS_CHANGES
