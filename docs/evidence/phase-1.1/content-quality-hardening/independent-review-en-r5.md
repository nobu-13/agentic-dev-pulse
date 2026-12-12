# Independent English audit, Session B round 5

Scope: English reader-facing pages (non-/ja/) of the official build and the candidate review build, plus the official evidence they cite. Repo HEAD 3b9fc67, branch feat/phase1.1-content-quality-hardening. Reviewer model relation to implementer: UNKNOWN. Rubric: CRITICAL -25, HIGH -8, MEDIUM -3, LOW -1, out of 100, repeated findings counted once, not relaxed.

## Method

- Worked in a copy (`/projects/sandbox/_en5_repo`). Official build: `ADP_REQUIRE_PUBLISHED=1 npm run build` (83 pages). Candidate build: `scripts/phase1_1_review_build.py --keep --out` outside the repo (83 pages). Both built without errors. Only the 42 non-/ja/ pages of each were audited (34 article pages, home, updates index, packages/aidlc, packages/kiro, about, privacy, corrections, 404).
- Fetched all 27 distinct CHANGELOGs pinned by commit SHA from awslabs/aidlc-workflows, plus the CHANGELOGs at the v0.1.0 to v0.1.6 tag commits (for the metadata-only pages), and `main`.
- Mechanical checks on both builds: all 196 quoted evidence excerpts match the cited CHANGELOG lines (0 mismatches); all 27 "Source coverage" statements (read range, section range, commit) match the real section boundaries; identifier tokens in all FACT claims (flags, env vars, file names, numbers) appear in the cited section (no fabricated identifiers found); 885 FACT claims with line links were checked for word overlap with the cited lines (12 low-overlap claims reviewed by hand, one finding below).
- Official-vs-candidate text diff per article page to locate what differs, then read candidate text against the CHANGELOG section.
- Privacy notice compared with `site/src/lib/analytics.ts`, `analytics-site.ts`, `scripts/analytics-client.ts`, `layouts/Base.astro`, `.github/workflows/deploy-pages.yml` and the built HTML.

## Privacy notice vs analytics code: no findings

The built notice says analytics is off, and both built sites contain no `googletagmanager`, `adp-analytics` or consent markup, and no cookie or storage use outside the analytics client. Activation in code needs a valid `PUBLIC_GA_MEASUREMENT_ID`, `ADP_REQUIRE_PUBLISHED=1`, a published REAL index and approved items, and the notice and layout both call `siteAnalytics()`, so they cannot disagree. The "analytics on" notice text (read from `lib/i18n.ts`) matches the client: nothing loaded before consent, page address reduced to origin plus path, cross-site referrer reduced to origin, link events carry only the target host, Google signals and ad personalization off, consent kept in localStorage key `adp-analytics-consent`, `_ga` and `_ga_<id>` cookies after accept, equal-weight accept and reject buttons (same CSS class), withdrawal deletes the GA cookies. The deploy workflow passes `vars.PUBLIC_GA_MEASUREMENT_ID`, so the live site may render the "on" variant. I did not render that variant.

## Findings common to both builds

Each is counted once in each build's score.

| ID | Sev | Page(s) | Finding |
|---|---|---|---|
| C1 | HIGH | metadata-only v0.1.5 | The page says "a CHANGELOG at a later commit has a section for this version". No later CHANGELOG has a `[0.1.5]` section (checked at the v0.1.7, v0.1.8, v1.0.0 and v1.0.1 commits and on main; those files list 0.1.6, 0.1.4, 0.1.3 and so on, never 0.1.5). The same claim sits in the update's `reason_not_analyzable.detail`. It is a false statement about the official source. The other six metadata-only pages are accurate (v0.1.0 and v0.1.1 correctly say no CHANGELOG file exists at the tag; v0.1.2 to v0.1.6 sections do exist later, except 0.1.5). |
| C2 | MEDIUM | v2.8.0 | Quick summary and main points say the provenance and verification steps "are not described in the CHANGELOG". The pinned file's own 2.7.2 section (lines 13 to 21) describes tag binding, the tag/`AIDLC_VERSION` check and attestation verification with the optional GitHub CLI. The coverage note lists 2.7.2 as not analyzed, but the UNKNOWN is worded about the whole CHANGELOG. |
| C3 | MEDIUM | v2.6.18 quick summary | "The new express scope is a lightweight route with reviewers, Unit DAGs, skeleton ceremony and swarm dispatch disabled" reads as "a route with reviewers". Reviewers are disabled. The detail section words it correctly, and the Security section flags it, but the top of the page is ambiguous on a safety-relevant point. |
| C4 | MEDIUM | v1.0.1 | "FACT Neither of the 2 lines describes a change that breaks existing use" is an absence reading labeled FACT, while the same page says compatibility cannot be determined (UNKNOWN). Should be INFERENCE or removed. |
| C5 | MEDIUM | v0.1.8 | The glossary box defines "Scope" as "One of 11 named configurations (enterprise, feature, ...)" because the claim "Scope and details cannot be determined" uses the word in its ordinary sense. The definition misleads on a CI/security-scanner release. |
| C6 | LOW | many | Jargon used without definition, with only a "not defined in the glossary" note: wave, ledger, shard, preToolUse, failClosed, Stop hook, park, land, off-band verb intercept, pin. |
| C7 | LOW | v2.11.1, v2.8.0, v2.1.7, v2.2.0 | Internal claim ids shown as reader text: "specific_changes", "condition in applicability-2", "see applicability-4". |
| C8 | LOW | v2.7.0, v2.10.0, v2.6.18 | Glossary "Unit" entry says "decomposed during stage 2.7 (Units Generation)", which collides with the 2.7.0 version number on a 2.7.0 page. |
| C9 | LOW | v2.1.3 | Stop hook cap: "at most 2 nudges" in the main points, "released after one nudge" in the detail. The CHANGELOG itself says both. Pick one reading and say so. |
| C10 | LOW | v2.1.2, v2.11.3, v2.12.0 | "bundle" and "supplement file" (pipeline terms) appear in reader text ("cannot be confirmed from the bundle"). |
| C11 | LOW | metadata-only v0.1.x | Related-updates lists mix bare labels ("v0.1.5", "v0.1.4") and full titles ("AI-DLC v0.1.7: ..."). |
| C12 | LOW | v0.1.8, v2.11.3, v2.9.0 | Loose phrasing: "a restored PR head branch detection with a changed tag creation process", "bundles fixes to ..." (verb reads as noun), "the new ceremony defaults apply immediately where the CHANGELOG notes it" (which ones?). |
| C13 | LOW | v2.10.0 quick summary | "Bolts are scoped per intent" overstates the CHANGELOG ("Bolt branches, refs, and worktrees are scoped by intent"). |

## Official build

Findings specific to the official build (published content, "Approved for publication"):

| ID | Sev | Page(s) | Finding |
|---|---|---|---|
| O1 | HIGH | v0.1.7, v0.1.8, v2.9.0, v2.10.0, v2.11.4, home counts | AWS badge says "Direct impact stated" with 1 direct claim, but the text does not state an effect on the reader's AWS resources. v0.1.7's own text says "The CHANGELOG states no effect on cloud accounts or resources". v2.11.4's "infra plan writes Terraform or CDK" names no AWS service (the candidate's UNKNOWN says so). Home totals ("Direct impact: 9, 59 claims") inherit the overcount; candidate shows 4 and 55. |
| O2 | HIGH | v2.8.1 | Official main-points and security inference say that on Copilot or Cursor "the guard hook may not have run", and the AWS paragraph says the hooks "were all dead". The CHANGELOG says Cursor's failClosed hook returned no output and blocked every tool call, so on Cursor tool calls were stopped, not let through unchecked. The review advice points the wrong way for Cursor users. |
| O3 | MEDIUM | v2.1.6 | The AWS inference says CI that drives approve or answer with no human turn "is refused" with no qualifier. The empty-ledger fail-open and autonomous-Construction exemption appear only in the condition list below it. |
| O4 | MEDIUM | v2.11.0 | Summary and main points say new work starts "leaner" with Guard Policy off and omit that security-patch and infra were strict before (a weaker guard). The detail items state it. |
| O5 | MEDIUM | v2.11.0 | "install.ps1 on Windows under UAC changed together with -Yes and AIDLC_ALLOW_ADMIN_INSTALL" does not say what changed (it now warns and asks, a non-interactive run needs -Yes, the variable is no longer read). A script author cannot act on it. |
| O6 | MEDIUM | v0.1.7, v2.2.0, v2.3.0 | "this repository" and "this cut" refer to awslabs/aidlc-workflows but read as the Agentic Dev Pulse repository. |
| O7 | MEDIUM | v2.7.0, v2.8.2, v2.9.0, v2.10.0, v2.11.0 | First-person and pipeline voice: "our interpretation", "our reasoning", "From this I infer", "the Integration agent's reasoning from both agents' similar inferences", "a reading ... shared by both agents". This contradicts the methodology box (one AI agent wrote the text) and exposes internal process. |
| O8 | MEDIUM | v2.1.1, v2.1.3, v2.1.6, v2.1.7, v2.7.0, v2.8.1, v2.10.0 | Non-natural or unexplained wording: "hooks were all dead", "Kiro preToolUse floors" (8 uses), "the certain steps", "closes the trap", "uncompiled stage files", "dangling-consume gaps", "AIDA" without a note that the source does not expand it, "Stop hook cap drops from 8 to 2". |
| O9 | MEDIUM | 26 article pages | Every analyzed article is titled "AI-DLC vX: Main technical changes". Tabs, search results, related-update lists and home cards cannot tell releases apart. |
| O10 | LOW | 8 pages | Mixed spelling and casing: "honour", "summarise", lower-case "changelog" (31 uses; the candidate uses "CHANGELOG"). |

Official score. Deductions: HIGH 3 (O1, O2, C1) = 24; MEDIUM 11 (O3 to O9 = 7, C2 to C5 = 4) = 33; LOW 9 (O10, C6 to C13) = 9. Total 66. **Official score: 34/100.**

Checks that passed on the official build: all quoted excerpts and coverage ranges (see Method); privacy notice; about and corrections pages; metadata-only pages (apart from C1); approval wording ("Approved for publication", "The approval is for publication", "That approval is not a check of each fact"); safety statements for v2.2.0 (unscoped Kiro IDE grant stated), v2.7.0, v2.12.0 (breaking list, .env and bunfig change, repair behavior) and v2.8.0 to v2.8.2 coverage statements (apart from C2).

## Candidate review build

The candidate fixes O1 to O10 (titles are specific; "this repository" is "the upstream repository (awslabs/aidlc-workflows)"; the Cursor failure is described correctly; the Guard Policy weakening for security-patch and infra is in the summary, main points and an inference; the UAC change is spelled out; AWS badges now match text; counts are 4 Direct, 30 Contextual, 21 Unknown, 55 total, which add up). It adds an accurate preview banner ("Preview, not published, pending human review") and "Human review: Pending / This revision has not been approved for publication" on analysis pages, while metadata-only pages keep "Approved for publication (release metadata only)". Nothing in the banner contradicts the page state.

Candidate-only finding:

| ID | Sev | Page | Finding |
|---|---|---|---|
| K1 | LOW | v2.1.3 | The official sentence "use --test-run or AIDLC_SKIP_ARTIFACT_GUARD=1 only for dry runs" became "The CHANGELOG names ... as ways to skip the artifact guard in automated dry runs", and the later claim "Both skip the artifact guard" lost "not for a real run". The Security inference still advises limiting the variable to dry-run jobs, so the warning survives but is no longer in the main points. |

Candidate score. Deductions: HIGH 1 (C1) = 8; MEDIUM 4 (C2 to C5) = 12; LOW 9 (C6 to C13 = 8, K1 = 1) = 9. Total 29. **Candidate score: 71/100.**

Safety-condition spot results on the candidate: v2.1.6 (fail-open on empty ledger, autonomous Construction exemption, bypass disables gate and Kiro blocking: all present in main points and AWS section), v2.2.0 (unscoped Kiro IDE grant in quick summary; GA not declared; compile drops composed entries), v2.7.0 (upgrade from before 2.6.124 needs every intervening note, quiescent replacement, plugin sync, AIDLC_UNATTENDED, autonomous gates skipped), v2.8.1 (Cursor blocks everything, Copilot hooks failed on every event; Cursor and Copilot projects work after the binary update; `aidlc config` not required), v2.11.0 (Guard Policy off outside enterprise, `Mode: strict` still wins, in-flight intents run lead agent only, three script breaks), v2.11.3 (CVE and HTTP collector condition, native 2.11.2 or earlier affected, copy channel Bun), v2.11.5 (worktree purge data-loss warning), v2.12.0 (2.11 teammates blocked at State Version 9, repair removes added runtime files, .env and bunfig no longer loaded on copy installs). No safety-condition defects found in these beyond C3.

## Not checked

- Japanese pages and any Japanese or implementation-side material (excluded by instruction).
- Full line-by-line reading of every candidate article. Read in full against the CHANGELOG: v0.1.8, v1.0.0, v1.0.1, v2.1.1, v2.1.2, v2.1.4, v2.1.5, v2.1.6, v2.2.0, v2.7.0, v2.8.0, v2.8.1, v2.8.2, v2.10.0. Read partially (quick summary, main points, safety and AWS sections, official-vs-candidate diff) for v0.1.7, v2.1.3, v2.1.7, v2.3.0, v2.6.18, v2.9.0, v2.11.0 to v2.11.5, v2.12.0. The long "Specific changes" bodies of v2.11.1 to v2.12.0 (roughly 70 percent of their text) were covered only by the mechanical identifier, excerpt and overlap checks, not by a semantic read.
- The official-build pages were audited mainly through the diff against the candidate; text that is identical in both builds was read in the candidate only.
- Glossary quotations were not re-fetched at the glossary commit (1cab9fe, a278ff7). GitHub release pages, release-metadata dates (for example v2.8.1 shows 2026-09-09 against the CHANGELOG date 2026-09-08) and the `sources.json` permission claims on the package pages were not verified.
- The "analytics on" privacy variant was not rendered. Consent banner text and keyboard behavior, link resolution (HTTP status), accessibility and visual rendering were not checked.
- Whether the live deployment has `PUBLIC_GA_MEASUREMENT_ID` set (repository variable) was not checked.
- The Kiro package page "Source limits" paragraph was read only partly (text truncated in my extraction).

**Verdict**: NEEDS_CHANGES
