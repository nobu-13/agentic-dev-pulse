# Source terms review: aidlc-git-files, aidlc-tags, aidlc-release-meta

Checked 2026-12-10 (UTC) by an AI agent. This is not legal advice and **not a human approval**. Every `GRANTED` permission in `sources.json` for these three sources is an agent proposal that no human has verified (the registry says so in each `evidence` field). Nothing here enables a source: all three have `enabled: false` in `sources.json`, which this work did not change. Labels: VERIFIED (read in this task), REPORTED (taken from an earlier document), INFERENCE, UNKNOWN, NOT_EXECUTED.

## 1. Scope of the three sources

| source_id | Content | `sources.json` endpoints | Used in the candidate for |
|---|---|---|---|
| `aidlc-git-files` | Files of `awslabs/aidlc-workflows` read at a pinned commit (`CHANGELOG.md`, `README.md`, `docs/`, and three exact paths, section 6) | `contents/CHANGELOG.md`, `contents/README.md` | Evidence quotes and permalinks, supplements |
| `aidlc-tags` | Tag names and commits | `tags` | Tag commits 30d674ed (v2.11.5) and 61fdb122 (v2.11.4) |
| `aidlc-release-meta` | Release metadata (version, date, URL, prerelease flag) | `releases` | `source_url`, release status, date |

All 171 evidence references of the earlier candidate and all references of r2 carry one of these three `source_id` values (VERIFIED, `reference-audit.json` in the r2 evidence directory). `aidlc-release-notes` (Release body) is `CONDITIONAL` and is not used (section 5).

## 2. License grant (separate from project policy)

| Item | Result | Label |
|---|---|---|
| Official license page | https://github.com/awslabs/aidlc-workflows/blob/30d674ed196c7051222130ce344bf513c82eff2b/LICENSE (and the same path at `61fdb122428d86b56b7e8d598787095f2c97d3e1`) | VERIFIED |
| LICENSE at the pinned commits | "MIT No Attribution", "Copyright Amazon.com, Inc. or its affiliates. All Rights Reserved." Same blob `09951d9f8743a65d034616e602995a40a56c5cbd`, 947 bytes, at both commits | VERIFIED (`gh api contents/LICENSE?ref=<commit>`) |
| GitHub's reading of the repository license | `mit-0`, SPDX `MIT-0` (`gh api repos/awslabs/aidlc-workflows`, `gh api licenses/mit-0`: permits commercial use, modification, distribution, private use; limits liability and warranty; no conditions) | VERIFIED |
| Text of MIT-0 | The repository LICENSE text equals the SPDX list text of MIT-0 apart from the copyright line (SPDX list data `text/MIT-0.txt` read from `raw.githubusercontent.com/spdx/license-list-data`). The SPDX and OSI web pages returned HTTP 403 from the sandbox | VERIFIED (SPDX list data), NOT_EXECUTED (spdx.org, opensource.org pages) |
| What MIT-0 grants | Use, copy, modify, merge, publish, distribute, sublicense and sell copies of "this software and associated documentation files (the Software)", without restriction and **without an attribution condition**. Warranty and liability are excluded | VERIFIED (LICENSE text) |
| Scope | "Software and associated documentation files" of the repository. The three exact paths and `docs/` are files of the repository. No `NOTICE`, `THIRD-PARTY` or other license marker exists at the repository root (tree of 30d674ed listed) or in the cited files that were cached (grep for `spdx`, `copyright`, `licensed under`: no match) | VERIFIED for the root tree and the cached cited files; UNKNOWN for every other file |
| What MIT-0 does not state | Release Notes bodies (they are GitHub Release objects, not repository files). Tag names and release metadata are facts held by GitHub, not files; their use rests on the GitHub terms and on their factual nature, not on the license | INFERENCE |
| Contributions | GitHub Terms D.6: content added to a repository that has a license notice is licensed under the same terms ("inbound = outbound"), unless a separate agreement says otherwise | VERIFIED (terms text) |
| Trademarks | MIT-0 grants no trademark right. Use of the names AWS, AI-DLC and Kiro was not reviewed | UNKNOWN |

Project policy (not part of the license): `project_policy` in each registry entry sets `no_full_reproduction`, `no_full_translation`, `no_image_reproduction`, `no_raw_html_in_public_repo` and `quote_limit_chars: 200`. `attribution.link_to_source` is true although MIT-0 requires no attribution. These rules are stricter than the license. They are the project's own choice and a human can change them.

## 3. GitHub terms for the API

Pages read 2026-12-10: [GitHub Terms of Service](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service) (effective April 27, 2026), [Acceptable Use Policies](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies), [Rate limits for the REST API](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api). VERIFIED that the pages say what is paraphrased here. The registry stores `last_updated: null` for the terms URL (checked 2026-12-08); the terms changed or were re-dated since is UNKNOWN.

| Topic | What the terms say (paraphrase) | Consequence for this project |
|---|---|---|
| API use | Section H: the API is covered by the Terms of Service and Privacy Statement. Abuse or excessively frequent requests can lead to suspension of the account's API access; tokens must not be shared to exceed rate limits; the API must not be used to collect data for spam | Reads only, through `gh api` GET with the account's own token. Self-imposed caps: 30 requests per run, at least 1 second apart, conditional GET (all three registry entries) |
| Rate limits | 5,000 requests per hour for an authenticated user, 60 for unauthenticated. Secondary limits exist and may change without notice | The self-imposed cap is far below the primary limit (INFERENCE that it also stays below the secondary limits) |
| Automated access | Acceptable Use Policies section 4 forbids excessive automated bulk activity that burdens servers, and section 6 forbids exploiting the Service without permission. Section 7 separates scraping from collection through the API and refers to Terms section H for the API | The method is the REST API, not scraping. Whether the account that runs the Scheduled Task may run such a job is not covered by the page text (UNKNOWN) |
| AI processing | Section D.9 (access reciprocity) concerns automated access to publicly accessible Content "for the purpose of developing or training" a commercial AI system. Section J concerns GitHub's own AI features. Neither restricts using an AI agent to read and summarize public repository files | This project does not train a model. That D.9 does not apply is an INFERENCE. The terms of the agent's own model provider were not reviewed (NOT_EXECUTED) |
| Use of fetched information | AUP section 7 allows use of information from the Service for the listed purposes and forbids spam and personal-data sale; section 8 asks for privacy compliance for personal information | The candidate holds release facts and file quotes. It names no person. A check for personal data in quoted text was not run beyond the earlier secret and path scans (INFERENCE that none is present) |

## 4. Automated-fetch conditions (as the code applies them)

REPORTED from `src/adp/adapters.py`, `pinning.py`, `docs/design/phase-1/m1/source-eligibility.md`, and VERIFIED where a run is named. Reads go through `gh api` GET only and GraphQL is refused. Paths are checked against an allowlist (`CHANGELOG.md`, the exact `supplement_paths`, the `docs/` prefix). The sources are enabled only in memory with `--local-enable`, and `sources.json` stays unchanged: the r2 gate run (`gate-run/`) used this and reports `sources_json_changed: false` and `remote_writes: 0` (VERIFIED). `robots_status` is `UNCHECKED` for all three; robots.txt does not govern the REST API (INFERENCE).

## 5. Release Notes body is separate

`aidlc-release-notes` is `CONDITIONAL`, `mvp_adoption: DEFER`, condition "Confirm that the license covers Release Notes bodies" not satisfied. The analysis reads the repository `CHANGELOG.md` at the pinned commit, never the Release body (VERIFIED: the evidence references use only the three source ids above). Whether the Release body repeats the CHANGELOG text is UNKNOWN because it was not read. Keeping the body out is a project decision, not a finding that it is forbidden.

## 6. `supplement_paths`: scope and rationale

`packages/aidlc/package.json`: `changelog_file` `CHANGELOG.md`; prefix `docs/`; exact paths `core/scopes/aidlc-infra.md`, `core/aidlc-common/stages/operation/environment-provisioning.md`, `core/tools/aidlc-doctor.ts`; at most 5 supplement files per bundle, 20,000 characters per file, 40,000 in total.

- Rationale (REPORTED from the package file): an earlier content-quality task directed that the two stage documents behind the `infra` CHANGELOG lines and `aidlc-doctor.ts` be read at the pinned commit. Exact file paths are used on purpose so that `core/` as a whole stays outside the allowlist.
- The eligibility decision in `source-eligibility.md` for `aidlc-git-files` named `CHANGELOG.md`, `README.md`, `docs/` and `LICENSE`. The three exact paths go beyond that list and the registry `endpoints`. They are repository files under the same LICENSE (VERIFIED for the root tree and the cached files), but the widening is a **human decision to confirm**; the package file says so itself.
- Where the supplements appear: the r2 candidate cites `core/tools/aidlc-doctor.ts` (v2.11.5), `core/scopes/aidlc-infra.md` and `core/aidlc-common/stages/operation/environment-provisioning.md` (v2.11.4), as well as `docs/guide/...` pages.

## 7. Agent proposals (not approvals)

| # | Proposal | Needs |
|---|---|---|
| P1 | Treat `aidlc-git-files` as usable for processing and publication of summaries and short quotes under MIT-0 (registry `GRANTED`) | Human check of the license reading in section 2 |
| P2 | Treat `aidlc-tags` and `aidlc-release-meta` facts as usable without a license grant (registry `GRANTED`, basis `NO_RESTRICTION_FOUND`) | Human decision; this rests on INFERENCE, not on a stated permission |
| P3 | Accept the GitHub API terms as permitting this read-only, low-volume use | Human decision on the account that runs it |
| P4 | Keep the 200-character quote limit, link every claim to a commit-pinned permalink, and disclose AI analysis | Project policy, can stay |
| P5 | Accept the three exact `supplement_paths` | Human decision (section 6) |
| P6 | Keep `aidlc-release-notes` unused until a human decides | Human decision |

## 8. Not checked (UNKNOWN or NOT_EXECUTED)

- A human reading of any of the above. No human approval exists for any proposal.
- The spdx.org and opensource.org pages (HTTP 403 from the sandbox); the SPDX list data was read instead.
- Whether the Release body is covered by MIT-0 (not read).
- Trademark use of "AWS", "AI-DLC" and "Kiro" in titles and text.
- Copyright treatment of AI-written summaries and of a Japanese translation under Japanese law, and whether a short quote needs more than the project's own limit.
- The terms of the model provider behind the agent that wrote the analysis, and any restriction on submitting third-party text to it.
- Whether the registry `terms_urls` content changed after 2026-12-08.
- Personal data in the quoted CHANGELOG text beyond the earlier mechanical scans.
- The Kiro official site (`kiro.dev`) was not touched. Its sources (`kiro-changelog-feed`, `kiro-changelog-page`, `kiro-blog-feed`) stay `CONDITIONAL` and `enabled: false`; this is unchanged by the AI-DLC early publication candidate.
