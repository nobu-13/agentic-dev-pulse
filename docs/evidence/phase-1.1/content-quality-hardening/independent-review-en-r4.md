# Independent English content audit, round 4 (Session B)

Scope: English reader-facing pages only (all 34 article pages, home, updates index, AI-DLC and Kiro package pages, About, Privacy, Corrections), plus the official evidence they cite. Repo `agentic-dev-pulse`, branch `feat/phase1.1-content-quality-hardening`, HEAD `24866fc`. Reviewer model identity: UNKNOWN.

Scoring rubric (unchanged, not relaxed): CRITICAL -25, HIGH -8, MEDIUM -3, LOW -1, out of 100. A finding that repeats across pages is counted once. Findings that appear in both builds are scored in both.

## Summary

Two builds were audited from a copy of the repo (`_en4_repo`). The official build (`ADP_REQUIRE_PUBLISHED=1 npm run build`, 83 pages) is the currently publishable content. The candidate review build (`scripts/phase1_1_review_build.py --keep --out <dir outside repo>`, 34 items, 83 pages) is the reworded content that is still pending human review. Both were converted to text for all non-`/ja/` pages (40 pages each) and compared page by page.

Evidence integrity is sound in both builds. All 667 evidence excerpts match the pinned CHANGELOG line ranges, and the 27 pinned CHANGELOG files I re-fetched from GitHub by commit SHA match the recorded SHA-256 values. Every FACT claim has at least one evidence ref and no ref is dangling. The privacy notice matches `analytics.ts` and `analytics-client.ts` in both the analytics-off build and a build with a test measurement ID.

The candidate fixes most of what is wrong in the official build. It does not fix a group of shared problems, and four of them touch safety conditions or source coverage.

Watch for:

1. Official build: five articles (v0.1.7, v0.1.8, v2.9.0, v2.10.0, v2.11.4) carry a "Direct impact" badge on claims whose own text says no effect on the user's AWS resources is stated. This inflates the home total (Direct 9 in official, 4 in candidate). Confirmed.
2. Official build: v2.8.1 says the Cursor guard hook "may not have run" in 2.8.0, but the CHANGELOG says the Cursor hook blocked every tool call. Confirmed.
3. Official build: v2.12.0 marks the release-file repair as "No action needed" although the same item says a file you added inside the runtime folder is removed. Confirmed.
4. Both builds: v2.7.0 shows internal pipeline wording ("both agents", "Integration agent") to readers, and its Security section omits that autonomous mode skips the remaining stage gates. Confirmed.
5. Both builds: the v2.8.2 quick summary drops the condition on the summary re-confirmation, v2.10.0 states "updating alone does not move a project to Bedrock" as FACT, and only v2.8.0 states which CHANGELOG sections were analyzed. Confirmed.

## High-level view

Official build. The reader-facing safety wording is mostly present but weakest in the quick summaries. Three safety statements are wrong or mislabeled (v2.8.1 Cursor direction, v2.12.0 file removal labeled "No action needed", v2.1.6 refusal behavior labeled "No action needed"), and the v2.11.3 CVE action item omits the copy-channel Bun update that the body states. All 27 analyzed pages share the title suffix "Main technical changes", so lists and page titles cannot tell updates apart. The AWS badge logic counts "product uses an AWS service" as a direct impact, which contradicts the badge legend.

Candidate build. Titles are specific, the AWS badges follow the legend ("Product uses an AWS service" and "Upstream repository CI/CD only" labels replace false "Direct impact" labels), the v2.8.1 Cursor versus Copilot distinction is correct, the v2.11.3 and v2.12.0 safety conditions are in the quick summary, and first-person wording is gone. Remaining problems are shared with the official build: leaked internal wording, dropped or overstated conditions in a few quick summaries, uneven source coverage statements, inconsistent action labels, a misleading home card count label, and very long sentences in the largest articles.

Privacy and common pages. The privacy notice is accurate for the analytics-off state and for the analytics-on state. About, Corrections and the package pages are accurate with a few wording problems on the Kiro package page.

## Scores

| Build | Deductions | Score |
|---|---|---|
| Official | 3 HIGH (24) + 14 MEDIUM (42) + 7 LOW (7) = 73 | 27 / 100 |
| Candidate | 9 MEDIUM (27) + 6 LOW (6) = 33 | 67 / 100 |

The shared findings (S-1 to S-15 below) cost 33 points in each build. The official build adds O-1 to O-9 (40 points).

<details>
<summary>Issues (24)</summary>

Shared by both builds (S):

1. **S-1 Leaked internal wording in v2.7.0 (MEDIUM, confirmed)**: "shared by both agents" and "the Integration agent's reasoning from both agents' similar inferences" appear in the use case and AWS "Basis" lines. Replace with "this analysis".
2. **S-2 v2.7.0 Security omits autonomous-mode gate skip (MEDIUM, confirmed)**: Security says human gates are stronger but never says autonomous mode skips the remaining stage gates (stated in Specific changes only). Add it to Security.
3. **S-3 v2.8.2 dropped condition (MEDIUM, confirmed)**: quick summary and Compatibility say "a receipt recorded before the fix may need one fresh confirmation". The CHANGELOG limits this to a receipt over a body that already contained the newly excluded divider. Restore the condition.
4. **S-4 v2.10.0 FACT overreach (MEDIUM, confirmed)**: AWS section states as FACT that "updating alone does not move a project to Bedrock", then an INFERENCE says this is "unlikely" and "should be checked". The CHANGELOG supports only "configuration keeps the current provider unless Bedrock is explicitly selected". Make the first claim match the CHANGELOG.
5. **S-5 Source coverage statements uneven (MEDIUM, confirmed)**: only v2.8.0 says which CHANGELOG section was analyzed and that neighboring sections were not. v2.8.1, v2.8.2 and v2.10.0 (roll-up "since 2.9.0") say nothing. Add the same statement or state the rule once on the package page.
6. **S-6 Home card label "3 changes" (MEDIUM, confirmed)**: "Technical analysis • 3 changes (0 Direct / 2 Contextual / 1 Unknown)" counts AWS impact claims, not changes in the release. Rename to "impact claims".
7. **S-7 Action labels do not match content (MEDIUM, confirmed)**: v2.8.0 labels the conditional "upgrading from before 2.7.2" item "Action required" and the install-command item "Check recommended"; v2.2.0 labels the maintainer `compile` warning "No action needed" while its How-to step tells maintainers not to run it. Align the labels.
8. **S-8 Very long sentences (MEDIUM, confirmed)**: v2.12.0 "Who this applies to" first item is one sentence of about 170 words with a dozen semicolon-joined cases; several v2.11.x Specific-changes items run 150 words or more. Split into short items.
9. **S-9 Metadata-only explanation is opaque (MEDIUM, confirmed)**: "The recorded reason says a later CHANGELOG has a section for it, but the analysis uses one commit per version" appears on seven pages. Say who recorded the reason and what "one commit per version" means, or drop the clause.
10. **S-10 Undefined jargon (LOW, confirmed)**: Bolt, conductor, wave, shard, `preToolUse`, Guard Policy, "unit-major" are used with only a glossary link. Titles also use "wave-stage" (v2.8.2). Define on first use or avoid in titles and summaries.
11. **S-11 Spelling and term drift (LOW, confirmed)**: "catalogue", "labelled", "recognise" next to "honor" and "labeled"; "catalogue" in prose while the commands say `marketplace`. Pick one spelling and keep the source term.
12. **S-12 Kiro package page wording (LOW, confirmed)**: "sample data" versus "synthetic data" for the same test; "Unofficial tracker." has no clear subject; "Terms aws.amazon.com" does not say it is a terms link; "the only Kiro source" and "the only candidate sources" repeat each other; home shows "Not published yet" twice for Kiro.
13. **S-13 Methodology box (LOW, confirmed)**: "The writing agent is the Kiro agent, a tool the project uses. The project is not affiliated with Kiro or AWS." next to "Model: Not recorded" and "prompt version agentic-analysis-prompt/v3" leaves the reader unsure what produced the text.
14. **S-14 Advice written as FACT (LOW, confirmed)**: items such as v2.8.2 "Check any automation that calls these commands" and v2.10.0 Compatibility "must be updated" sit under FACT while the same point is INFERENCE in the quick summary.
15. **S-15 Raw markdown in v2.11.4 (LOW, confirmed)**: "Team work needs a - **Integration branch**: <name> line" shows list and bold markers in prose. Quote the line as code.

Official build only (O):

16. **O-1 AWS badge contradicts text (HIGH, confirmed)**: v0.1.7, v0.1.8, v2.9.0, v2.10.0 and v2.11.4 show "Direct impact stated" and the legend "The official source states an effect on the user's own AWS resources", but the claim text says "states no effect on cloud accounts or resources" (v0.1.7) or only names Bedrock as a provider choice (v2.9.0, v2.10.0). Home totals (Direct 9, 59 claims) inherit the error. Use the candidate classification.
17. **O-2 v2.8.1 wrong direction for Cursor (HIGH, confirmed)**: INFERENCE says that on Copilot or Cursor "the guard hook may not have run". CHANGELOG: Cursor `failClosed` hooks returned no output and "blocked every tool call". Use the candidate wording.
18. **O-3 v2.12.0 data-loss item labeled "No action needed" (HIGH, confirmed)**: the repair restores the runtime folder "as the release shipped it, so a file you added inside it is removed". Label it "Action required" as the candidate does.
19. **O-4 v2.11.3 CVE action incomplete in summary (MEDIUM, confirmed)**: the "Action required" item tells every reader to move a plain HTTP collector to HTTPS and omits "on the copy channel, update your own Bun to 1.4.4 or newer" (in the body) and that the bug is exploited in the wild.
20. **O-5 v2.1.6 refusal labeled "No action needed" (MEDIUM, confirmed)**: approve and answer now refuse without a recorded HUMAN_TURN, which can stall CI. Label "Check recommended".
21. **O-6 v2.11.5 destructive purge warning is ambiguous (MEDIUM, confirmed)**: "a purge without its filter deleted every parked attempt" does not say this was the behavior before 2.11.5. Add "Before 2.11.5".
22. **O-7 Identical titles (MEDIUM, confirmed)**: 27 analyzed pages are titled "<package> vX: Main technical changes". Page title, list rows, related-updates links and search results are indistinguishable.
23. **O-8 Pipeline voice and slang (MEDIUM, confirmed)**: "our reasoning", "our judgment", "From this I infer", "dead" hooks (v2.8.1), "floors" (v2.1.6) are first-person or undefined slang. The candidate removes them.
24. **O-9 Small wording (LOW, confirmed)**: "honour", "summarise", "Behaviour", mixed "changelog" and "CHANGELOG", "unchanged" with no gloss (v2.9.0), "State Version" undefined in the v2.12.0 quick summary, "damaged" release files in v2.12.0 where the CHANGELOG says "missing or changed".

</details>

<details>
<summary>Details</summary>

## Method and build facts

I copied the repo to `_en4_repo`, ran the official build and the candidate review build (output outside the repo), and converted every non-`/ja/` `index.html` plus `404.html` to text. Page sets match in both builds (40 text pages each). I diffed official against candidate for all 34 articles, then read candidate articles in full and checked each against the pinned CHANGELOG section. I fetched each pinned CHANGELOG at the recorded commit SHA from `raw.githubusercontent.com` and confirmed its hash against `source_references`. I did not read Japanese reader text, prior audit results, design docs, final reports, unified findings or any other review or response file. The 404 page contains Japanese lines by design; I did not assess them.

Articles read end to end in the candidate build: v2.1.3, v2.1.4, v2.1.5, v2.1.6, v2.2.0, v2.7.0, v2.8.0, v2.8.1, v2.8.2, v2.9.0, v2.10.0, v2.11.0, v1.0.0, v1.0.1, v0.1.8, metadata-only v0.1.0 and v0.1.6. v2.12.0 and v2.11.2 were read for the quick summary, Use cases to Compatibility and Unknowns, but not every one of their 51 and 52 Specific-changes items. v2.11.1, v2.11.3, v2.11.4, v2.11.5, v2.1.1, v2.1.2, v2.1.7, v2.3.0, v2.6.18 and v0.1.7 were checked through quick summary, Security, AWS section, Compatibility and the full official-versus-candidate diff, not line by line in the body.

## Evidence integrity (both builds, confirmed)

For each of the 667 evidence references in each build, the excerpt (after removing backticks and normalizing whitespace) appears in the pinned CHANGELOG at `line_start` to `line_end`. Zero mismatches in either build. Every FACT claim cites at least one evidence ref, and every cited ref exists. The 27 pinned CHANGELOG fetches match `raw_sha256` or `content_sha256`. For the seven metadata-only records, the reasons are true: v0.1.0 and v0.1.1 tags have no `CHANGELOG.md` (HTTP 404), and v0.1.2 to v0.1.6 have a CHANGELOG with no section for their own version.

## Privacy notice against analytics code (both builds, confirmed)

The official build has no `PUBLIC_GA_MEASUREMENT_ID`, so `decideAnalytics` returns "measurement ID is not set" and the notice says analytics is not active, no script loads, no cookies are set. That is correct: the built pages contain no Google script, no consent bar and no cookie code. I rebuilt the official copy with a test ID `G-TEST123456`. The notice then switches to the analytics-on text and the page carries the consent bar, but still contains no Google script URL before consent, and `<meta name="referrer" content="same-origin">` is present. I compared the on-state text with the code:

The listed items sent with page views and clicks (address without query or fragment, title, language, page type, package and article id, target host for source and Discussions links) equal `ALLOWED_PARAMS` and `linkEventParams`. The referrer is reduced to the origin for other sites and kept as origin plus path for the same site (`sanitizeReferrer`). Google signals and ad personalization are off (`allow_google_signals: false`, `allow_ad_personalization_signals: false`, ad storage denied). The tag loads only after acceptance, with referrer policy `no-referrer`. The cookies named are `_ga` and `_ga_<id>`, consent is kept in local storage under `adp-analytics-consent`, and withdrawal deletes cookies on the host and parent domains. The notice also warns that enhanced measurement settings in the property are not verified, which is the right caveat. No mismatch found. Not checked: the real value of the repository variable `PUBLIC_GA_MEASUREMENT_ID` on the live deployment, so the live notice state is not verified (the workflow passes it through, and the notice follows the same decision function as the layout).

## AWS badge versus text

The badge legend reads "Direct impact: the official source states an effect on the user's own AWS resources or environment". In the official build, claims classified `DIRECT_IMPACT` with class `PRODUCT_AWS_DEPENDENCY` or upstream CI/CD still render that legend. The v0.1.7 claim itself says "The CHANGELOG states no effect on cloud accounts or resources". The candidate renders those claims as "Product uses an AWS service ... No effect on your AWS resources is stated" or "Upstream repository CI/CD only", and its header counts become v0.1.7 0, v0.1.8 0, v2.9.0 0, v2.10.0 0, v2.11.4 0 direct. The remaining direct claims in the candidate (v2.1.5 Bedrock model access, v2.11.1 AWS identity check before deploy, v2.11.2 Bedrock profile location, two claims) do describe an effect on the user's AWS environment and match the legend. The home figures agree with the pages in both builds (official 9 + 30 + 20 = 59, candidate 4 + 30 + 21 = 55).

## Safety conditions

v2.1.6: the candidate carries the empty-ledger fail-open, the autonomous Construction exemption, the Kiro-only `preToolUse` block and the warning that `AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1` disables both the gate and the Kiro blocking. It is correct in both builds. The official quick summary labels the new refusal "No action needed" (O-5).

v2.2.0: the candidate states the Kiro IDE grant of read, write and shell is unscoped and wider than the CLI sandbox, and it says the Stop hook allowance is "autonomy-guarded and fail-open" without explaining the terms, and says so. Correct. The maintainer `compile` item label is S-7.

v2.7.0: the stale-workflow warning (finish and archive workflows created before 2.6.1), `AIDLC_UNATTENDED=1`, the Codex trust step, the Claude `/hooks` approval and `allowManagedHooksOnly` are all present. Missing: autonomous mode skipping the remaining stage gates in the Security section (S-2). The base-release scoping ("from 2.6.124", "before 2.6.124") is stated correctly.

v2.8.1: the candidate separates Copilot (hooks failed on every event, guard may not have run) from Cursor (the `failClosed` hook returned no output, so every tool call was blocked, not let through). The CHANGELOG supports exactly this. Official build gets Cursor wrong (O-2).

v2.11.0: the candidate states that new work outside `enterprise` starts with Guard Policy off, that `security-patch` and `infra` were `strict` before, that team memory `Mode: strict` still wins, that in-flight intents keep Guard Policy but take the new Plan Approval and Collaborators defaults, and that "approval gates and human-turn checks are unchanged". All match the CHANGELOG. "Only the person can turn Plan Approval off" matches "(only the person turns it off)".

v2.12.0: the candidate keeps the exit-code changes, the `repos.json` no-url behavior (exit 2), the State Version 9 break for 2.11 teammates, the `.env` and `bunfig.toml` change on copy installs, and the removal of files added inside the runtime folder by repair. Quick-summary labels are right in the candidate and wrong in the official build for the repair item (O-3). The copy-install `.env` change is correctly tied to AWS credentials only as an INFERENCE with "not verified" conditions.

v2.11.3: the candidate quick summary now has the HTTP collector condition, the HTTPS default, the exploited-in-the-wild statement and the copy-channel Bun update (O-4 for the official build).

## Source coverage (v2.8.0, v2.8.1, v2.8.2, v2.10.0)

v2.8.0 states: "Only the 2.8.0 section of the pinned CHANGELOG was analyzed (the file also holds the 2.7.2, 2.7.1 and 2.7.0 sections, which were not analyzed)". In the official build the same Unknown says "not in this bundle", which a reader cannot interpret. v2.8.1, v2.8.2 and v2.10.0 have no equivalent statement, though the metadata shows each analyzed only its own section (`analyzed_range` lines 4 to 14, 4 to 15 and 4 to 15 of the pinned file). v2.10.0 is a roll-up "since 2.9.0", so a reader could assume it also covers 2.9.x content (S-5).

## Candidate-specific wording that I checked and found correct

The preview banner ("These pages are a preview ... A page marked Metadata only shows release metadata that was already approved for publication") and the per-page "Human review: Pending / This revision has not been approved for publication" are consistent with `review_status`. Metadata-only pages say "Approved for publication (release metadata only)" in both builds. The official approval wording ("The approval is for publication. Facts are not individually verified by a person") is accurate.

## What was not checked

The Japanese pages and any Japanese text in data files. The live deployed site, Pages artifact and the repository variable that enables analytics. Browser rendering, keyboard and screen-reader behavior, CSS, search and filter behavior, and link targets beyond the pinned GitHub line URLs. The full body of the long Specific-changes lists in v2.11.1 to v2.11.5 and v2.12.0 beyond the items quoted above. Item-level correctness of v2.1.2, v2.1.7, v2.3.0, v2.6.18 and v0.1.7 bodies (only summaries, AWS sections and diffs). Whether the CHANGELOG itself is accurate about upstream behavior. Whether the candidate data would pass the publication gates (`publish-check`, approval digests). No repository files other than this report were written. Working copies, builds and fetched CHANGELOGs are under `/projects/sandbox/_en4_*` and `/projects/sandbox/_homeb4`, outside the repo.

</details>

**Verdict**: NEEDS_CHANGES
