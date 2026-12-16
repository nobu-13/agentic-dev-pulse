# Publication and operation start runbook

Status: PREPARED, NOT EXECUTED. Every step below is a human action. No step was done by an agent. No approval was recorded, no Google Analytics property exists, no repository variable was set, nothing was merged, deployed or registered. Reading this file publishes nothing.

Related: `docs/ops/publication-boundary.md` (what the gate checks and who does what), `docs/ops/pages-preview-runbook.md` (synthetic preview), `docs/ops/analytics.md` (GA4 design and setup), `docs/ops/generator-contracts.md`, `docs/ops/scheduled-tasks/README.md` (daily run), `docs/evidence/phase-1/final-publication-readiness/final-report.md`.

Labels: VERIFIED (checked by a command or test in this repository), REPORTED (stated by a document or tool, not re-checked), INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

## Ground rules

- Agents never approve, merge, push to `main`, change GitHub settings, create a Google account or property, or deploy. The `human_review` marker is written only by a named human.
- Do not relax the Publication Gate. If it refuses, fix the cause.
- Do not edit past evidence under `docs/evidence/`. A changed candidate gets a new Record Hash and Review Digest, and an earlier approval is then refused (`STALE_REVIEW`, `RECORD_CHANGED_AFTER_REVIEW`).
- Never put the GA measurement ID in a secret or in code. It is a public value stored as the repository variable `PUBLIC_GA_MEASUREMENT_ID`.
- Order matters. Steps 4 to 7 (GA setup) can run in parallel with steps 1 to 3 (content), but steps 8 to 11 need all of them.

## The 14 steps

### Step 1. Check the latest Human Review Package

- Precondition: branch `feat/phase1-autonomous-mvp` checked out at the commit you intend to merge.
- Do: run `python3 scripts/integrated_review_package.py --check` (expect `stale files: none`). Open `docs/evidence/phase-1/integrated-content-improvement/review-package/index.md` and the pointer `docs/evidence/phase-1/final-publication-readiness/human-review-package.md`. Compare each candidate's Record Hash and Review Digest with the pointer table. Confirm every row says re-review PASS or PASS_WITH_NOTES and STALE `no`. Read the independent re-review notes of the PASS_WITH_NOTES candidates.
- Expected result: 34 candidates (27 analyzed, 10 of them Tag-only; 7 Metadata-only), unique digests, Quality Gate BLOCK 0, Publication Gate refuses all 34 only because no human approval exists.
- If it fails: a stale file or a STALE row means the package and the records differ. Stop. Regenerate with `python3 scripts/integrated_review_package.py` only if a candidate record changed legitimately, review the diff, commit, and return to this step. Do not hand-edit generated files.

### Step 2. Decide the safety REVIEW items

- Precondition: step 1 done. Read `review-package/triage.md` and `docs/evidence/phase-1/final-publication-readiness/wp3-safety-triage.md` (13 items classified with CHANGELOG line citations, 0 dangerous recommendations; the doc ends with the human final confirmation list).
- Do: for each of the 13 items decide: accept the triage, or reject the candidate. Pay attention to the bypass wording in v2.1.4 and v2.1.6 (`AIDLC_SKIP_ARTIFACT_GUARD=1`, `AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1`), which the Summaries now scope to synthetic CI against bare fixtures.
- Expected result: a written decision per item (a PR comment or a note kept by the reviewer). The Quality Gate stays at REVIEW for these candidates; that is not relaxed.
- If it fails (you disagree with a classification): do not approve that candidate. Open an issue or PR with the correction. A correction to a record means a new Record Hash and Review Digest and a new independent re-review before approval.

### Step 3. Approve (or withhold) the latest 34 candidates

- Precondition: steps 1 and 2 done. The human reviewer fact-checks each candidate with the checklist in its `review-package/v<version>.md` entry.
- Do: for each candidate you accept, recompute the hashes from the record that will be published (`adp.publish_check.review_digest(record)` and `content_sha256`), then follow "How a human records an approval" in `review-package/index.md` and the reviewer edits in `docs/ops/publication-boundary.md`: `human_review` marker (decision `APPROVED`, named `reviewed_by`, `reviewed_at`, `reviewed_content_sha256`, `reviewed_record_sha256`; Metadata-only items also `reviewed_version` and `reviewed_commit_sha`) on the record, the index item and the detail, in `data/updates/...` and `data/site-data/...`. Run `PYTHONPATH=src python3 -m adp.cli publish-check`.
- Expected result: `publish-check` prints PASSED. A candidate you did not approve has no marker and must not be in `data/site-data/`.
- If it fails: read the code. `NO_HUMAN_REVIEW` (marker missing), `STALE_REVIEW` (digest differs), `RECORD_CHANGED_AFTER_REVIEW` (record edited after review), `RECORD_STORE_MISMATCH` (record differs between `data/updates` and `data/site-data`), `TAG_ONLY_SOURCE_INVALID`, `TAG_ONLY_INCONSISTENT`. Fix the record or the marker, never the gate.
- Known gap (partly resolved): for updates of already published articles, `scripts/apply_candidates_to_data.py` writes the merge-gated updates (27 technical records) and `publish-check --base-ref` validates them (see `simplification/OPERATIONS_AND_RECOVERY_RUNBOOK.md`). That path does not write a `human_review` approval marker; the PR review and merge are the approval, and PR #19 is not yet reviewed (NOT_EXECUTED). The manual reviewer-marker flow described here is still not run for any record, and the 7 metadata-only candidates were left unchanged (schema decision).

### Step 4. Create the Google Analytics property

- Precondition: a Google account owned by the project owner; the person responsible for the Privacy Notice agrees to use GA4 (see `docs/community/policy.md`, "Privacy and analytics").
- Do: in Google Analytics create an account (if none) and a GA4 property. Do not use an existing property that has Google Ads or Search Console links.
- Expected result: a property exists with no data.
- If it fails: no repository change is needed. Analytics simply stays off. The site works without it.
- Do not: send test data to the real property before step 11.

### Step 5. Register the Web data stream

- Precondition: step 4. The production URL is known (`https://nobu-13.github.io/agentic-dev-pulse/` unless a custom domain is used).
- Do: add a Web data stream for that URL. Apply the admin settings in `docs/ops/analytics.md`, "Human setup": turn off Enhanced measurement events you do not need (outbound clicks, site search, scrolls, file downloads, video, history page changes), Google signals off, minimum data retention that serves reporting, optional data sharing off, no Ads or Search Console links, optional internal traffic filter and custom dimensions `adp_lang`, `adp_package`, `adp_update_id`, `adp_page_type`, `adp_link_host`. Accept the Data Processing Terms.
- Expected result: a stream with a measurement ID of the form `G-XXXXXXXXXX`.
- If it fails: leave analytics off (step 7 not done). If a setting is wrong after the fact, fix it in GA Admin; the site code does not depend on it, but Enhanced measurement can send automatic events on its own (REPORTED), so check it before the first deploy.

### Step 6. Obtain the measurement ID

- Precondition: step 5.
- Do: copy the ID from the data stream details (`G-` followed by letters and digits). It is public. Do not copy the Measurement Protocol API secret (none is needed or used).
- Expected result: one valid ID string. The build accepts only the `G-` form (`site/src/lib/analytics.ts`); an invalid value turns analytics off.
- If it fails: you cannot find the ID: open Admin > Data streams > the stream. Do not guess or reuse an ID from an unrelated site.

### Step 7. Set the GitHub repository variable `PUBLIC_GA_MEASUREMENT_ID`

- Precondition: step 6. You have permission to edit repository settings. Checked precondition: in GA Admin > Data streams > the stream > Enhanced measurement, Outbound clicks and Site search are OFF (and Page changes, File downloads, Scrolls, Video engagement unless you need them). The code cannot disable these automatic events, and Site search would read `?q=` and outbound clicks send full link URLs. Do not set the variable until this is confirmed; verify after the first deploy in DebugView (step 13).
- Do: repository Settings > Secrets and variables > Actions > Variables > New repository variable. Name `PUBLIC_GA_MEASUREMENT_ID`, value the ID. Use a Variable, not a Secret.
- Expected result: only the `npm run build` step of `.github/workflows/deploy-pages.yml` reads it (VERIFIED by `site/tests/analytics.test.ts`). CI (`build.yml`), the preview workflow and local builds do not pass it, so they stay off.
- If it fails or is wrong: delete the variable or set it empty to keep analytics off. A malformed value also keeps it off. Nothing else needs a rollback. Analytics is enabled in a build only when the ID is valid, `ADP_REQUIRE_PUBLISHED=1`, the data is published and REAL, and it is not a preview. Visitors still have to click Accept.

### Step 8. Check the latest Release just before publication

- Precondition: steps 1 to 3 done; you are about to merge.
- Do: the 34 candidates were analyzed at fixed commits (latest recorded: v2.12.0). Check `awslabs/aidlc-workflows` for a newer Release or Tag than the newest candidate. Run the collection plan if you want a deterministic answer (`python3 -m adp.cli plan --package aidlc --out <dir> --repo nobu-13/agentic-dev-pulse --data-dir data`; read only, but it makes network requests to the official source).
- Expected result: no newer Release, or you decide a newer one is not part of this publication. Whether any newer Release is included is a human choice; new items go through the normal daily flow later, not through this publication.
- If a newer Release exists: do not add it by hand. Leave it for the first Scheduled Task run (see the Scheduled Task section). Re-verify that the fixed commits of the 34 candidates still resolve (`python3 scripts/final_publication_verify.py --check` is offline; `--live` rebuilds the Input Bundles over the network and is NOT needed for publication).

### Step 9. Final review of PR #16

- Precondition: steps 1 to 8 done. PR #16 is an open Draft on `feat/phase1-autonomous-mvp`.
- Do: read the diff of the whole PR. The orchestrator's independent full-diff review result is in section 18 of `docs/evidence/phase-1/final-publication-readiness/final-report.md`. Check CI (`build.yml`) is green on the head commit. Check `git diff --check`. Check that `data/site-data/` contains only what you approved in step 3. Check `docs/ops/analytics.md` and the Privacy Notice text against what you will enable. Mark the PR ready for review yourself.
- Expected result: you understand and accept the changes; CI green.
- If it fails: request changes in the PR, fix on the branch with normal commits (no force push), return to the affected step. If a candidate record changed, return to step 1.

### Step 10. Merge

- Precondition: step 9 accepted; branch protection (ruleset `main-human-gate`: PR required, required checks `python`, `publication-check` and `site` (job names, not the workflow name `build`), branch up to date with `main` before merge, no deletion, no non-fast-forward) is in place. This is a human setup item that this repository cannot apply or verify (re-check with `docs/ops/ruleset-recheck.md`).
- Do: a human merges PR #16 into `main`. Merge equals publication of the data, not of the site. Note the preview bootstrap stub (`docs/ops/pages-preview-runbook.md`) may already be on `main`; a path conflict on `.github/workflows/deploy-preview-pages.yml` is resolved in favour of the feature-branch version.
- Expected result: `main` holds the reviewed `data/`. If another update PR merged first, update the branch from `main` (merge, no rebase) and let CI run again: a stale parent is rejected by `publish-check --base-ref`. Nothing is deployed yet: `deploy-pages` needs a manual run and the variable.
- If it fails: a merge conflict is resolved on the branch (merge `origin/main` into it, no rebase, no force push) and CI re-run. If something wrong is merged: do not force push. Open a revert PR. Because nothing is deployed, the site is not affected.

### Step 11. Formal deployment

- Precondition: step 10; Pages enabled with source GitHub Actions (Settings > Pages); environment `github-pages` allows `main`; step 7 done if you want analytics; any preview is not running (stop it first, see step 14; the two workflows share the concurrency group `pages` and a later deploy replaces the earlier one).
- Do: set the repository variable `ADP_PAGES_DEPLOY_ENABLED` to `true`. Run the workflow: `gh workflow run deploy-pages.yml --ref main` or Actions > deploy-pages > Run workflow on `main`. The workflow runs `publish-check`, then `approval-check --live` (every item covered by a registered human approval, `docs/ops/publication-boundary.md`), then `npm run build` with `ADP_REQUIRE_PUBLISHED=1` (and the analytics variable on that step), then deploys.
- Expected result: the run is green and the site is live at the Pages URL. If analytics is armed, the built pages include the consent bar and `adp-analytics.js` (own origin) and no Google request is made before consent.
- If it fails: `publish-check` failure means the data is not publishable. Read the code (step 3), fix by PR. A build failure is a code problem, fix by PR. To stop deploys at any time set `ADP_PAGES_DEPLOY_ENABLED` to `false` or delete it. To take the live site down: Settings > Pages > Unpublish site. To withdraw items but keep the site, use the reviewed withdrawal in `publication-boundary.md`, "Withdrawing every published item". To turn analytics off: delete `PUBLIC_GA_MEASUREMENT_ID` and deploy again (the old pages stay live until the next deploy replaces them). Real deployment has never run: NOT_EXECUTED.

### Step 12. Acceptance check on PC and smartphone

- Precondition: step 11 finished.
- Do: open the live URL on a PC browser and on a real smartphone. Run the checklist of `docs/ops/pages-preview-runbook.md`, "Smartphone acceptance checklist", and `docs/ops/ui-browser-check.md`. In addition check: 34 items appear (or only the ones you approved); EN and JA detail pages; Tag-only items link to the Git commit of the tag and say no GitHub Release exists; Metadata-only items say they are not analyzed; the Privacy Notice states analytics accurately; no preview banner appears (the preview banner must be absent on published data).
- Expected result: all checks pass on both devices. Note: the automated browser run (5 viewports 360, 375, 390, 768, 1440 px) is NOT_EXECUTED so far because Chromium could not be downloaded in the build sandbox. Layout and overflow are NOT_MEASURED until this step or a CI browser run happens. Run `site/tests/browser/viewports.playwright.mjs` where Chromium is available if you can.
- If it fails: a content problem: withdraw or correct by PR and redeploy (`docs/community/policy.md`, correction flow). A layout problem: file an issue; if it blocks reading, unpublish (step 11 recovery) until fixed.

### Step 13. Measurement check with GA4 Realtime

- Precondition: step 12; analytics armed (steps 4 to 7).
- Do: follow `docs/ops/analytics.md`, "How to verify": fresh browser profile; no request to Google hosts before Accept; after Accept `gtag/js?id=G-...` loads, cookies `_ga` and `_ga_<id>` appear and one `page_view` goes out with a path-only `dl`; in GA4 Realtime or DebugView see `page_view` with `adp_*` parameters, then click an official-source link and a Discussions link and see `adp_external_source_click` and `adp_discussions_click`; withdraw on the Privacy page and confirm no new requests and the cookies are removed; search `?q=test` and confirm no `q` in any `dl` or `dr`. This is the first time real GA receives data from this site (test traffic counts; use an internal traffic filter or a data filter in GA).
- Expected result: all five checks pass. Real gtag.js behavior is INFERENCE until now (browser checks are NOT_EXECUTED).
- If it fails: no event arrives: check the ID in the variable, that the deploy ran after the variable was set, and that Accept was clicked. Events arrive without consent, or a `q` value leaks: stop. Delete `PUBLIC_GA_MEASUREMENT_ID` and redeploy, then fix by PR. Wrong Enhanced measurement events (outbound click or site search events in DebugView): fix in GA Admin (step 5), the precondition of step 7.

### Step 14. Stop and tidy the Preview

- Precondition: you no longer need the synthetic preview. Do this before step 11 if the preview is live, because a later official deployment replaces it anyway.
- Do: `docs/ops/pages-preview-runbook.md`, "Stop and disable": set `ADP_PREVIEW_DEPLOY_ENABLED` to `false` or delete it; remove `feat/phase1-autonomous-mvp` from the `github-pages` environment branch policy; cancel a running run. Do NOT use "Unpublish site" if the official site is live. Then verify `/agentic-dev-pulse/preview/` returns 404 on the live site (caches may keep copies for a while). The branch and the preview workflow file may stay.
- Expected result: the preview URL returns 404, the official site is untouched.
- If it fails: the preview is still visible after the variable is off: it stays until a new deployment replaces it, so deploy the official site (step 11) or unpublish. Browser and search caches expire on their own.

## Scheduled Task pre-start checklist

Do this after the publication, before registering anything. Registering a Scheduled Task is a human action (T6.6) described in `docs/ops/scheduled-tasks/README.md`, "Human runbook", row 1. This repository registers nothing. `sources.json` has 17 sources. 3 are `enabled=true`, all of package `aidlc`: `aidlc-git-files` (AUXILIARY), `aidlc-tags` (REQUIRED) and `aidlc-release-meta` (REQUIRED). The other 14 (4 `aidlc`, 10 `kiro`) are `enabled=false`. A registered `aidlc.json` task would therefore collect from those 3 sources; `kiro.json` would collect nothing until a human enables Kiro sources in a reviewed PR.

Not proven, and not tested now: the quality effect of Complexity-aware Analysis with real Agents is **UNPROVEN**. No additional large-scale real-Agent verification is run in this work. The first real run is the evidence.

| # | Confirm | How | Status today |
|---|---|---|---|
| 1 | Sub-agent delegation really happens (Agent A, Agent B, Integration as separate runs) | First run in Kiro Web; check three distinct run ids and `dual-register-run` for A, B and INTEGRATION. If the platform cannot delegate, the run stops with `FAILED_SUBAGENT_UNAVAILABLE` | UNVERIFIED (UNKNOWN until a real run). Code path VERIFIED by tests with fake runs |
| 2 | Reproducible in a separate session | Rebuild each Input Bundle from the persisted manifest in an empty directory; `scripts/final_publication_verify.py --live` did this for 27 of 27 candidates. For new runs check `manifest-verify --bindings` | VERIFIED for the 27 existing candidates (live, empty temp dir). NOT_EXECUTED for a new scheduled run |
| 3 | State saving and GitHub delivery | State files under `run_state` (see `docs/ops/scheduled-run-state.md`) are hash verified before delivery; `delivery_files` refuses an unlisted, changed or symlinked file. Run first with `DELIVERY_MODE: DRY_RUN`, read `delivery-result.json` (`DRY_RUN_OK`) | VERIFIED in tests (SimulatedRemote). Real GitHub PR delivery NOT_EXECUTED. Whether the Kiro Web agent may create branches and PRs is UNKNOWN |
| 4 | AI analysis skipped on NO_UPDATES | Plan summary says NO_UPDATES; no bundle and no Agent A, B or Integration Agent run; only log and credit record. Valid only when state is COMPLETE and all REQUIRED sources are OK | VERIFIED in tests. Real scheduled run NOT_EXECUTED |
| 5 | No duplicate with open PRs | `plan --repo` reads open PRs and branches; an update with an open PR or an existing branch is PENDING, an orphan branch is reported as `ORPHAN_BRANCH` | VERIFIED against fakes; real GitHub read NOT_EXECUTED |
| 6 | Only new information is processed | `run-state-decide` and plan classify `new`, `content_update`, `unchanged`; published updates are never re-analyzed; `session_cap` is 3 | VERIFIED in tests. The first real run will treat everything not in `data/` as new |
| 7 | Split analysis of a large CHANGELOG | The Input Bundle gets complexity mode `UNIT_SPLIT` for a large or complex section (provisional size trigger 20,000 characters, `adp.agentic`), and the Integration Agent merges per-unit worksheet rows (`adp.dual`); check the bundle's `complexity.mode` and that every unit is covered | VERIFIED in tests and in the analyzed candidates (see their Input Manifests). Real-agent behavior on a large input is NOT_MEASURED |
| 8 | Quality Gate | `adp-gate/2`, content review on; BLOCK gives no PR and a local failure report (no Issue is opened by the run) | VERIFIED (BLOCK 0 on the 34; BLOCK path in tests) |
| 9 | Human review and Merge | Records arrive as `AGENT_INFERENCE`, `REVIEW_REQUIRED`, no `human_review`; a human reviews the PR, runs `publish-check`, and merges under branch protection. Agents never approve or merge | VERIFIED by the Publication Gate (refuses all 34 without a marker) |

Before registering: Draft PR #16 merged (every run clones the default branch), Ruleset recheck all PASS (`docs/ops/ruleset-recheck.md`), a reviewed PR enabling only the sources of one package, `DELIVERY_MODE: DRY_RUN` first. Register only `aidlc.json`; `kiro.json` stays `NOT_REGISTERED`.

## 14-day operations evaluation

Purpose: decide after 14 days of operation whether to continue, adjust or stop. Nothing below has been measured yet: the Scheduled Task has never run for real, so every value is NOT_MEASURED today.

Cost split. Keep two ledgers and never add them together:

- Initial build cost (one time): the work that produced the 34 candidates, the generator, the gates, the site and the analytics. Record it once from the Kiro Web usage screen and the session notes (REPORTED by a human). The existing reports state Kiro credits as NOT_MEASURED; do not estimate.
- Periodic operating cost (per day): only what a scheduled run, its human review and its upkeep use. Only this ledger feeds the credit, time and effort rows below.

What the repository already records (checked in `src/adp/oplog.py`, `src/adp/metrics.py` and `docs/ops/scheduled-tasks/README.md`):

- `adp.oplog.render_run_log` prints counts (candidates, new, content_update, unchanged, pending, excluded, to_process), required and auxiliary source failures, gate verdict, delivery state and outcome per run. It carries no timing and no credits.
- The `adp-credit-record/v1` line (one per run) has `started_at`, `ended_at`, `outcome`, `credits_consumed` (a number only when the platform reports it) and `credits_source`.
- `adp.metrics` defines `coverage_rate`, `fact_accuracy_rate`, `evidence_rate`, `duplicate_rate`, `time_to_publish`, `review_effort` and `credit_consumption`, with reason codes and NOT_MEASURED instead of zero. It does not define the other items below; they are recorded by the human in the evaluation sheet.

| Measure | Definition | Where recorded | Today |
|---|---|---|---|
| Information collection success rate | Runs where every REQUIRED source was OK, divided by runs. Count a failed REQUIRED source as a failure, never as NO_UPDATES | Run log outcome (`COLLECTION_FAILED` and the failure report); computed by hand from 14 run logs. No metric function exists | NOT_MEASURED |
| Update detection rate | Updates found by the plan, divided by updates that exist upstream in the same period (a human lists upstream Releases and Tags in the window) | `plan-summary.json` counts, plus the human upstream list. `metrics.coverage_rate` is the nearest existing field (needs an independent inventory) | NOT_MEASURED |
| Time to publication | Upstream release time (or detection time) to merge time of the delivery PR; also detection to PR | Run log time, PR created and merged times on GitHub. `metrics.time_to_publish` exists as a field | NOT_MEASURED |
| AI credit consumption | Credits per run and per day, from the platform only | `credits_consumed` in the credit record, `REPORTED_BY_PLATFORM` only; or a human note from the Kiro Web usage screen. Whether the agent can see credits is UNKNOWN | NOT_MEASURED |
| Agent execution time | `ended_at` minus `started_at` per run; per role if the platform shows it | Credit record. WP5 of dual-agent measured about 34 minutes and 5 agent invocations for 2 updates (REPORTED, one earlier trial) | NOT_MEASURED for scheduled runs |
| Human review effort | Minutes a reviewer spends per PR and per candidate, and number of review rounds | Human notes per PR (a column in the evaluation sheet). `metrics.review_effort` exists as a field (default reason NOT_YET_RUN) | NOT_MEASURED |
| Number of article corrections | Corrections after publication (Issues from the correction template, reviewer edits after a PR is opened) | GitHub Issues with the correction template; PR review comments; `change-log.json` of edited candidates for the 34 (the 34 carry 2 to 30 limited edits each before approval, VERIFIED in the review package, but those are build-phase edits, not operation) | NOT_MEASURED |
| Number of operational failures | Runs with a `FAILED_*` code, `COLLECTION_FAILED`, delivery failure or a failure report; count by code | Run log outcome and failure reports | NOT_MEASURED |
| Use via GA4 | Page views by `adp_lang`, `adp_package`, `adp_update_id`; `adp_external_source_click`; `adp_discussions_click`; consent acceptance cannot be measured (declined visitors send nothing), so views understate real use | GA4 reports after step 13, with the custom dimensions registered | NOT_MEASURED (GA does not exist yet) |

Evaluation method: keep a sheet with one row per run and per PR for 14 days; record the numbers above with a date; mark any value you cannot observe as NOT_MEASURED with the reason, never zero. Do not use GA4 numbers as a fact-quality measure. Decide thresholds before the window starts (for example the success rate you will accept), not after.

## What is not covered

- Real browser behavior of the consent bar and gtag.js, and the 5-viewport layout check, are NOT_EXECUTED (no Chromium in the build sandbox).
- The path from the 34 evidence candidates to approved records in `data/` is manual and has not been run.
- Real Scheduled Task, real delivery PR and real deployment are NOT_EXECUTED.
