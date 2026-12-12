# Independent English content audit, round 2: Agentic Dev Pulse Phase 1.1

Branch feat/phase1.1-content-quality-hardening, HEAD c5490c7. Reviewer model: UNKNOWN (same-model status relative to the implementer is unknown).

Scope: English reader-facing pages (everything outside /ja/) for all 34 AI-DLC articles plus the common pages (home, updates list, AI-DLC and Kiro package pages, About, Privacy, Corrections, 404), in two builds, checked against official evidence (data/updates/**/data.json and the CHANGELOG.md pinned at each tag commit). Rubric unchanged: CRITICAL -25, HIGH -8, MEDIUM -3, LOW -1, out of 100.

## Summary

The official build still contains three HIGH defects: two AWS impact badges that say "Direct impact" over text that states no effect on the reader's environment (v0.1.7, v0.1.8), and a missing upgrade safety condition in v2.7.0. It scores 18/100. The candidate build removes all three HIGH defects and nine of the official build's MEDIUM defects, and scores 70/100. The candidate does not fix several defects that sit on every page of a kind (analysis methodology boilerplate, metadata-only wording, Kiro package status wording, one privacy statement), so it also falls short of a clean pass. No CRITICAL defect was found in either build. No evidence integrity failure was found.

Watch for: (1) official v0.1.7 and v0.1.8 badge contradicts text (confirmed); (2) official v2.7.0 omits "one quiescent operation" from the upgrade steps (confirmed); (3) both builds show internal pipeline jargon in the methodology box of all 27 analyzed articles (confirmed); (4) both builds say metadata-only versions have only release metadata as official information, while later CHANGELOGs describe them (confirmed against GitHub).

| Build | HIGH | MEDIUM | LOW | Score |
|---|---|---|---|---|
| Official (site/dist, ADP_REQUIRE_PUBLISHED=1) | 3 | 14 | 16 | 18 |
| Candidate (phase1_1_review_build.py) | 0 | 5 | 15 | 70 |

Arithmetic: official 3x8 + 14x3 + 16x1 = 82. Candidate 5x3 + 15x1 = 30.

## High-level view

Evidence integrity holds. All 27 CHANGELOG pins resolve to the tag commit of their version, every CHANGELOG blob SHA matches the file fetched at that commit, and all 116 quoted excerpts appear on their stated lines with matching quote and line hashes. The 544 link-only references were not checked for meaning.

The official build is the weaker one for readers. Its AWS badges over-claim, its 27 article titles are all "Main technical changes", and several safety conditions (v2.7.0 quiescent replace, v2.11.0 Guard Policy downgrade, v2.11.5 purge) are absent or ambiguous in summaries. The candidate rewrites these correctly and matches the CHANGELOG in every safety statement I traced.

Defects in the shared boilerplate remain in both builds: the methodology box leaks internal pipeline names, metadata-only pages overstate how little official information exists, and the Kiro package page uses four different status terms for one source.

The privacy notice matches analytics.ts and analytics-client.ts in both the analytics-off and analytics-on renderings, with one wording tension described below.

<details>
<summary>Issues (33)</summary>

Official build only:

1. **v0.1.7 AWS badge** (HIGH, confirmed) - "Direct impact" pill sits over text that says the changes target the upstream repository's own CodeBuild workflow and that effect on AWS developers cannot be determined. Candidate shows "Upstream repository CI/CD only". Fix: publish the candidate label.
2. **v0.1.8 AWS badge** (HIGH, confirmed) - "Direct impact" pill follows "It does not say how these affect a user's environment". Fix: publish the candidate label.
3. **v2.7.0 quiescent replace missing** (HIGH, confirmed) - CHANGELOG says replace the complete dist/<harness>/ tree "in one quiescent operation". Official text says only "replacing the whole dist/<harness>/ tree". Fix: adopt candidate wording "in one operation while nothing else is running".
4. **v2.10.0 AWS badge** (MEDIUM, confirmed) - "Direct impact" for "switches to Amazon Bedrock only when explicitly selected", which states no effect on the reader's AWS resources. Candidate: "Product uses an AWS service".
5. **v2.9.0 AWS badge** (MEDIUM, confirmed) - same pattern for Bedrock as a provider choice.
6. **v2.11.4 AWS badge** (MEDIUM, confirmed) - "Direct impact" for the infra plan, which names Terraform or CDK and no AWS service. Candidate: "No AWS impact stated".
7. **v2.1.6 key points** (MEDIUM, confirmed) - Quick summary says approve and answer "are refused unless a HUMAN_TURN was recorded" with no subject command, no definition of HUMAN_TURN, and no mention of the autonomous Construction and empty-ledger exemptions or the bypass variable. Those appear only in the full summary.
8. **v2.11.0 install.ps1 key point** (MEDIUM, confirmed) - "install.ps1 on Windows under UAC changed together with -Yes and AIDLC_ALLOW_ADMIN_INSTALL" cannot be acted on. CHANGELOG line 28: it now warns and asks instead of refusing, non-interactive runs need -Yes, and the variable is no longer read.
9. **v2.11.0 Guard Policy downgrade** (MEDIUM, confirmed) - Summary says new work starts with Guard Policy off but not that security-patch and infra were strict before (CHANGELOG line 24).
10. **v2.11.5 purge wording** (MEDIUM, confirmed) - "Do not fix a rejected ... purge call by deleting the word" gives no alternative and "the word" has no referent. A purge without its filter deleted every parked attempt.
11. **v2.8.0 "not in this bundle"** (MEDIUM, confirmed) - source coverage statement uses "bundle", which is undefined for readers. Candidate: "not in the analyzed CHANGELOG".
12. **Identical article titles** (MEDIUM, confirmed) - all 27 analyzed articles are titled "AI-DLC vX: Main technical changes", so list rows, tabs, search results and Related updates cannot be told apart.
13. **Informal wording** (LOW, confirmed) - "all dead" hooks (v2.8.1, 5 places), "closes the trap" (v2.1.3), "this cut" and bare "GA" (v2.2.0), "carry on" for Units on a teammate's clone (v2.12.0). Four findings counted separately.
14. **Home "Direct impact: 9"** (derived) - total is inflated by findings 1, 2, 4, 5 and 6. Candidate shows 4. No separate deduction.

Both builds:

15. **Methodology box jargon** (MEDIUM, confirmed) - all 27 analyzed articles show "input bundle", "Python validated structure and quote grounding", "integrated-content-improvement FEAT-003", "source_metadata.content_revision" and "Model: UNKNOWN (not recorded)". Replace with plain statements.
16. **Metadata-only overstatement** (MEDIUM, confirmed) - "Official information for this version is limited to its release metadata" conflicts with the methodology line that a later CHANGELOG may describe it. The CHANGELOG at tag v0.1.4 has a 0.1.3 section, v0.1.5 has 0.1.4, and so on. Say "no CHANGELOG section at the version's tagged commit".
17. **Kiro package status terms** (MEDIUM, confirmed) - Crew is "Source mapped", "Collection tested", "1 of 5 verified" and the package is "Not available". "Kiro Crew" and "H-1" are never explained.
18. **Privacy first paragraph vs analytics-on text** (MEDIUM, likely) - "does not itself collect or store personal information about visitors" sits above "Google processes the data ... on behalf of the project" and "Retention is set ... by the maintainers". Applies when PUBLIC_GA_MEASUREMENT_ID is set at deploy time. Reword the first paragraph.
19. **v2.8.1 control-state inference** (MEDIUM, likely) - says the guard hook "may not have performed the checks you expected" for Copilot and Cursor together. CHANGELOG says the Cursor failClosed hook blocked every tool call, a different failure from Copilot hooks erroring on every event.
20. **Metadata-only "None recorded"** (LOW, confirmed) - Facts, Inferences and Unknown all read "None recorded" on a page that is "Not analyzed".
21. **AI-DLC coverage sentence** (LOW, confirmed) - "Only the divisions marked verified below are covered" while no division is listed.
22. **v2.1.6 phrasing** (LOW, confirmed) - "enforced only once a HUMAN_TURN has been recorded" next to "refused unless a HUMAN_TURN was recorded" reads as a contradiction. Say an empty ledger is not checked.
23. **AIDA undefined** (LOW, confirmed) - v2.10.0 summary, and candidate title, use "AIDA review" with no expansion.
24. **State Version undefined** (LOW, confirmed) - featured v2.12.0 summary on the home and package pages.
25. **v2.9.0 reference** (LOW, confirmed) - "On those 2 harnesses" follows "harnesses other than Kiro CLI and Kiro IDE", so the nearest antecedent is wrong. "Other harnesses choose Amazon Bedrock or unchanged" is a fragment.
26. **Raw Markdown in prose** (LOW, confirmed) - "- **Integration branch**: <name>" in five v2.11.4 sentences.
27. **v2.11.4 deny regression** (LOW, confirmed) - key point says a shell(bun) or shell(aidlc) deny no longer stops AI-DLC commands, without the --deny-tool remedy that the details give.
28. **v2.11.3 key points** (LOW, confirmed) - omit "CISA lists as exploited in the wild" and the copy-channel step to update your own Bun.
29. **v2.11.3 fragment** (LOW, confirmed) - "unattended runs whose agent installs system packages" lacks a verb.
30. **Repeated attribution** (LOW, confirmed) - "According to / Per the CHANGELOG" opens 128 fact lines.
31. **Tag-only "Unknown" date** (LOW, confirmed) - package list shows "Unknown" for v2.1.x to v2.6.18 with no reason.

Candidate build only:

32. **Residual "dead"** (LOW, confirmed) - v2.8.1 full summary and two Basis lines still say "dead".
33. **v2.1.7 title** (LOW, confirmed) - starts lowercase ("run-stage directive ..."). Also, the seven metadata-only pages say "Approved for publication (release metadata only)" under a banner that says all pages are unpublished and pending review (LOW, confirmed); counted in the score below.

</details>

<details>
<summary>Details</summary>

## Official build

Pages: site/dist built in a copy of the repo at c5490c7 with ADP_REQUIRE_PUBLISHED=1, 83 pages, 42 outside /ja/.

### AWS badge against text

The official v0.1.7 AWS section shows a "Direct impact" pill ("The official source states an effect on the user's own AWS resources or environment") over a fact that the changes "target this repository's own CodeBuild workflow", followed by an unknown that says whether AWS developers are affected "cannot be determined". v0.1.8 is worse: the fact reads "It does not say how these affect a user's environment" and the pill is still Direct. Both pills are the source of the Direct counts in the header ("Direct impact claims 1"). v2.9.0 and v2.10.0 mark Bedrock being a provider choice as Direct, and v2.11.4 marks the infra plan as Direct. The statements are true but none says anything about the reader's own AWS resources. The Direct pills that remain in the candidate (v2.1.5 Bedrock model access for the 1M window, v2.11.1 AWS identity check before deploy, two in v2.11.2 for the Bedrock profile moving to a git-ignored file) each match a CHANGELOG statement about the reader's environment and are not findings.

### Safety conditions

v2.1.6: the CHANGELOG (line 7 and lines 9 to 13) matches the full summary. The quick summary does not carry the exemptions or the bypass (finding 7).

v2.2.0: text matches the CHANGELOG, including the unscoped Kiro IDE tool grant and that this release does not declare GA. Official wording "this cut" and bare "GA" are informal (finding 13).

v2.7.0: the CHANGELOG upgrade sentence says "replace the complete dist/<harness>/ tree in one quiescent operation, then run /aidlc plugin sync for every installed plugin". The official key point and its fact item omit the quiescent condition. The condition appears nowhere on the official page (searched for "one operation", "quiescent", "nothing else is running"). The pre-2.6.1 archive requirement is present.

v2.8.1: summary matches the CHANGELOG. Finding 19 applies to both builds.

v2.11.0: CHANGELOG line 24 lists the Guard Policy default change from strict (security-patch, infra) and relaxed (others) to off, with team memory Mode: strict still winning. The detail item has it, the summary and key point do not (finding 9). Finding 8 covers install.ps1.

v2.11.3 to v2.12.0: the CVE-2026-111497 text, the exit-code changes, the Copilot deny change, the repair-on-install behavior with its "a file you added inside it is removed" caveat, and intent delete losing work git does not hold all match the CHANGELOG.

### Approval wording

Article header and methodology agree: "Human review: Approved for publication", "The approval is for publication", "That approval is not a check of each fact". No overstatement found.

### Metadata-only wording

Seven pages (v0.1.0 to v0.1.6) are identical apart from date and version. Finding 16 and finding 20 apply. Verified with GitHub: the CHANGELOG at tags v0.1.2 and v0.1.3 has only a 0.1.1 section, and at v0.1.4 and later has the previous version's section, so the tagged-commit rule leaves each version without a section even though a later CHANGELOG describes it.

### Source coverage statements

v2.8.0 uses "bundle" (finding 11). v2.8.1 and v2.10.0 say "the sources checked" without naming them. v2.8.2 has only "cannot be confirmed from the CHANGELOG alone". The package page states the real limit (git files, tags and release metadata only; Release Notes bodies not read) but the article pages show "Source type: GitHub release" without that limit. I treat these as acceptable, not scored.

## Candidate build

Pages: python3 scripts/phase1_1_review_build.py --keep --out /projects/sandbox/_cand_out, 34 items, 83 pages. The script has no --help handler, so my --help call ran one extra build into a temporary directory outside the repo. Repository status was clean before and after.

All 34 candidate article pages differ from the official ones by the preview banner and Pending review labels. Beyond that I compared the text line by line; it changes in titles, 5 AWS badges and the pages for v0.1.7, v0.1.8, v2.1.3, v2.1.6, v2.2.0, v2.7.0, v2.8.0, v2.8.1, v2.11.0, v2.11.5, v2.12.0). Every changed safety statement matches the CHANGELOG: v2.1.6 exemptions and bypass, v2.7.0 quiescent condition, v2.11.0 strict-to-off downgrade and install.ps1 behavior, v2.11.5 purge guidance (pass the value with the flag name the error lists). The candidate preview banner and "Pending human review" badges are consistent with the review status.

Remaining candidate defects are findings 15 to 33. Finding 19 (v2.8.1 inference) is the only one that concerns a safety statement. Finding 33 covers the metadata-only approval label inside a preview build.

## Common pages

Home, updates list, About, Corrections and the 404 page read naturally. Corrections and About make no claim that conflicts with the data. The home "Analysis ready 27 of 34" and the claim counts agree with the article headers.

## Privacy notice against analytics code

I read site/src/lib/analytics.ts, site/src/scripts/analytics-client.ts and site/src/lib/i18n.ts (English), and built the site a third time in the copy with a dummy PUBLIC_GA_MEASUREMENT_ID to see the analytics-on text.

Analytics-off text ("not active ... no cookies ... no data sent") is true for a build without a valid ID, which is what both audited builds are. In the on rendering every statement traces to code: nothing loads before consent, the tag is requested with referrerPolicy no-referrer, the page sets referrer policy same-origin, only the listed parameters can leave (ALLOWED_PARAMS), query string and fragment are stripped, a cross-site referrer is reduced to its origin, link clicks send only the host, Google signals and ad personalization are off, the choice is stored in localStorage under adp-analytics-consent, and withdrawing sets ga-disable and deletes _ga cookies it is able to delete. The notice hedges the deletion correctly. The one tension is finding 18.

## Evidence integrity

27 distinct CHANGELOG.md commits were fetched from awslabs/aidlc-workflows. Each equals the tag target for its version. Each blob SHA recorded in evidence_references matches the git blob SHA of the fetched file (660 CHANGELOG references). All 116 QUOTE references have their excerpt on the stated line, with matching quote_sha256 and source_line_sha256. The 544 LINK references were not checked for relevance.

## Not checked

- Japanese pages and any Japanese reader text. The English 404 page is bilingual and I saw its Japanese lines incidentally; I did not assess them.
- A claim-by-claim comparison of all roughly 1,070 fact lines. I compared full CHANGELOG sections against the pages for v2.1.3, v2.1.4, v2.1.6, v2.2.0, v2.7.0, v2.8.0, v2.8.1, v2.8.2 and v0.1.7, and selected statements in v2.9.0, v2.10.0, v2.11.0, v2.11.3, v2.11.4, v2.11.5 and v2.12.0. Other articles were read for language and badge consistency only.
- Semantic relevance of the 544 link-only evidence references.
- The production value of PUBLIC_GA_MEASUREMENT_ID, and any GA4 property setting (for example enhanced measurement outbound-click collection) that the client code cannot control. The notice could be wrong on that point and I cannot show it.
- Rendered layout, accessibility and the browser behavior of the consent bar. I read the markup and scripts only.
- Whether the preview and official builds match what GitHub Pages serves today.

</details>

## Files used

Official text: _enb2_repo/site/dist (copy outside the repo). Candidate text: /projects/sandbox/_cand_out/dist. Evidence: data/updates/**/data.json and CHANGELOG.md fetched with gh api at each pinned commit. No repository file other than this one was edited.

**Verdict**: NEEDS_CHANGES
