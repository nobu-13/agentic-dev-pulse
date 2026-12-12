# Final report: publication readiness (WP1 to WP8)

Branch `feat/phase1-autonomous-mvp`. Nothing was pushed, merged, deployed or published. No `HUMAN_APPROVED` was set, `data/site-data/` was not touched, no external LLM API, AWS resource, Google Analytics account or Scheduled Task was used or created.

Labels: VERIFIED (recomputed or executed in this work), REPORTED (stated by a document or a tool, not re-run), INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

Details per work package: `wp1-wp2/report.md`, `wp3-safety-triage.md`, `wp3-wp4/tag-only-source-url.md`, `regression-results.md`, `human-review-package.md`; operations: `docs/ops/publication-runbook.md`, `docs/ops/analytics.md`, `docs/ops/generator-contracts.md`.

## 1. WP completion status

| WP | Subject | Status |
|---|---|---|
| WP1 | Generator compatibility (version-aware verification) | VERIFIED complete |
| WP2 | Reproducibility of the latest 34 candidates | VERIFIED complete (27 of 27 analyzed live; 7 Metadata-only have no bundle by design) |
| WP3 | Final safety triage of the 13 REVIEW items | VERIFIED complete; 2 Summaries edited; independent re-review of the edits APPROVED |
| WP4 | Tag-only reader URL separated from the identifier | VERIFIED complete |
| WP5 | GA4 integration with consent | VERIFIED at build and Vitest level; real browser and real GA NOT_EXECUTED |
| WP6 | Privacy Notice and analytics documentation | VERIFIED complete (text); legal review UNKNOWN |
| WP7 | Final regression and acceptance | Partly: Python, site and Vitest VERIFIED; browser and 5-viewport checks NOT_EXECUTED |
| WP8 | Publication runbook and final report | VERIFIED complete (documents); the full-diff independent review is pending (item 18) |

## 2. Generator compatibility implementation

VERIFIED. `src/adp/generator_contracts.py` holds a registry: `integration-gen-1` (LEGACY, commit `4fbc8ef`, fingerprint `079813d4`), `integration-gen-2` (CURRENT, commit `8cb990d`, fingerprint `43e869dd`) and `bundle-gen-1`. `verify_bindings` and `require_manifests_by_update` take `allow_legacy` (default False, so new analyses stay strict). `manifest-verify --generation-contract` selects the contract. The Quality Gate and Publication Gate verdicts always use the latest gate (`adp-gate/2`, content review on, rule set hash `03b828e0...`); an older gate version, content review off or a changed rule set hash is rejected. A drift between code and registry gives `CONTRACT_REGISTRY_STALE`. Hash comparison is not relaxed. 14 tests in `tests/adp/test_adp_generator_contracts.py`. Doc: `docs/ops/generator-contracts.md`. Limit: no real artifact exists under the CURRENT generation, so the new-generator case is a unit fixture plus a deterministic Integration input rebuild for v0.1.7 (Integration output NOT_EXECUTED; it needs a re-analysis that was out of scope).

## 3. Verification of old artifacts

VERIFIED. All 27 manifests bind the legacy Integration generator `079813d4`. With the generation-time contract (`allow_legacy=True`) every bound Integration input hash and every A, B and Integration output hash is reproduced (27 of 27). With the strict latest contract the same 27 are refused with `INTEGRATION_GENERATOR_MISMATCH`. Negative cases (tampered prompt, hash mismatch, unknown generator, altered artifact) are refused (`wp1-wp2/offline-verification.json`, tests). No past manifest or evidence file was changed.

## 4. Reproducibility of the latest 34 candidates

VERIFIED (live, `scripts/final_publication_verify.py --live`, empty `mktemp` work directory, deleted at the end): the Input Bundle of 27 of 27 analyzed candidates was rebuilt from the persisted manifest and the official source at the pinned commit with a blob SHA check (27 MATCH, 0 refused). The 7 Metadata-only candidates carry version, release URL, commit, classification, source, Record Hash and Review Digest and have no bundle by design. Persisted artifacts exist and are git-tracked for 27 of 27. Offline check: `python3 scripts/final_publication_verify.py --check`. The branch exists on GitHub at the earlier base commit `ca8cf5e`; the new commits are local (push NOT_EXECUTED). The re-run of an AI analysis was NOT_EXECUTED (forbidden: full re-analysis).

## 5. Formal ingestion path

VERIFIED. All 34 are limited edits of the latest formally ingested records (`content_revision.is_new_analysis` false; base = formally ingested record; Record Hash after the edit; new Review Digest). Provenance checks (22 per candidate, `scripts/integrated_wp7_verify.py --check`): problems none. Formal registry: `aidlc-git-files`, `aidlc-release-meta`, `aidlc-tags` enabled; no other aidlc source enabled. Quality Gate BLOCK 0 on 34. The Publication Gate refuses all 34 with `NO_HUMAN_REVIEW`. The path from these records into `data/` is manual and has not been run (UNKNOWN, NOT_EXECUTED).

## 6. Final result of the safety REVIEW

VERIFIED (document review against the CHANGELOG at the fixed commits, `wp3-safety-triage.md`). 13 items classified, 0 dangerous recommendations: PROTECTION 5, DEPRECATED or MIGRATION 4, MIGRATION 1, RESTORE 1, FALSE_POSITIVE or SPEC 2. The earlier phase had already fixed 3 real issues. The Gate rules were not relaxed; the 13 items stay flagged for a human to confirm (Runbook step 2). No delete, sync, rollback or guard-disable command was run.

## 7. Additionally corrected articles and reasons

VERIFIED. v2.1.4 and v2.1.6, `summary.en` and `summary.ja` only. Reason: the old Summaries mentioned a guard bypass variable without its scope. v2.1.4 now says `AIDLC_SKIP_ARTIFACT_GUARD=1` is named for synthetic CI runs against bare fixtures, and is not for normal CI. v2.1.6 now names `AIDLC_SKIP_HUMAN_PRESENCE_GUARD=1`, says it disables the approve/answer gate and the Kiro preToolUse floors, and is not for runs where a person should approve.

| Candidate | Record Hash (unchanged, source content hash) | Review Digest before | Review Digest after |
|---|---|---|---|
| v2.1.4 | `857bac4d280142f02d0b1cfdfde7d31ee07a532d89d19e74aac34150069ebb02` | `bccdfa7e...` | `64f04aa980360164479901bb29a2aa2b6762b0d03dcbdaf0a1fde5c05831ed18` |
| v2.1.6 | `a99bcfe5f053c5ad82805f9a57d1736b47d8d4d7966623d5014e48afa9ec3dc6` | `08c4f7f4...` | `d76965700736b272b9179ae03a96ae7b7db393e2ba046539464b98cc24dfc303` |

Change-log findings FEAT003-FPR-01 and -02. Digests, the Review Package and the verification evidence were regenerated with the existing scripts. One CHANGELOG line citation was corrected in the triage doc (L11 to L12).

## 8. Tag-only URL improvement

VERIFIED. For the 10 Tag-only candidates the internal identifier (`update_id`, `canonical_key`, `source_url`, `releases/tag/<version>`) is unchanged. The reader-facing link is the Git commit of the tag, derived by `adp.sitedata.reader_source` into `reader_source` in `site-data` (not in the record, so no Review Digest change). The Publication Gate rejects a Tag-only record without a matching `reader_source` (`TAG_ONLY_SOURCE_INVALID`; tightening only). The site shows EN and JA wording "no GitHub Release exists". All 10 tags and commit URLs were checked against GitHub: tag exists, peels to the recorded commit, no GitHub Release (`releases/tags/<tag>` 404), commit URL returns 200 (`wp3-wp4/tag-only-url-verification.json`). The local 34-candidate acceptance build shows commit URLs and no `releases/tag/` link.

## 9. GA4 implementation

VERIFIED at build and client-DOM level (Vitest), NOT_EXECUTED in a real browser and against real GA. Own-origin script `dist/adp-analytics.js` (bundled by esbuild in an Astro integration) and the consent bar are emitted only when all hold: valid `G-` ID, not dev, not preview, `ADP_REQUIRE_PUBLISHED=1`, index `published=true`, `preview_not_published=false`, data origin REAL, every item PUBLISHED and REAL. Static HTML contains no Google URL. Before consent nothing loads. After Accept, gtag.js loads asynchronously with `send_page_view:false`, `allow_google_signals:false`, `allow_ad_personalization_signals:false`, and ad consent denied. Withdrawal sets `ga-disable-<ID>`, updates consent to denied and deletes `_ga*` cookies. Failure of the script does not break the page (unit level). Files: `site/src/lib/analytics.ts`, `analytics-site.ts`, `site/src/scripts/analytics-client.ts`, `Base.astro`, `astro.config.mjs`. Doc: `docs/ops/analytics.md`. Real gtag.js network behavior and cookies it sets are INFERENCE (Google documentation, REPORTED).

## 10. How to set the measurement ID

Human step (Runbook steps 4 to 7): create a GA4 property and a Web data stream, copy `G-XXXXXXXXXX`, set the GitHub repository variable `PUBLIC_GA_MEASUREMENT_ID` (a Variable, not a Secret). Only the `npm run build` step of `deploy-pages.yml` reads it (VERIFIED by a test that parses the workflow). Unset or malformed keeps analytics off. NOT_EXECUTED: no property, stream or variable exists.

## 11. Analytics environment separation

VERIFIED (built HTML of 5 environments in `site/tests/analytics.test.ts`): `astro dev` off; `build.yml` CI build off (variable not passed); synthetic Preview off even with an ID; any build without `ADP_REQUIRE_PUBLISHED` off; unapproved, synthetic, local and candidate data off; official build with valid ID and published REAL data on (consent still required). `tests/helpers.ts` removes the variable from test builds; tests use only the fake ID `G-FAKETEST01`. The 34-candidate local acceptance build has 0 pages with analytics references.

## 12. Measured events

VERIFIED (payload allow list and sanitizer tests):

| Event | Parameters | Sent when |
|---|---|---|
| `page_view` | `adp_lang`, `adp_page_type`, `adp_package`, `adp_update_id`, page path only (no query, no hash), page title | once per page load after consent |
| `adp_external_source_click` | `adp_lang`, `adp_page_type`, `adp_package`, `adp_update_id`, `adp_link_host` (host only) | click on an official source link |
| `adp_discussions_click` | same as above | click on a Discussions link |

Deviation from the task wording: parameters are prefixed `adp_` to avoid Google reserved names, and there is no separate article view event (`page_view` with `adp_page_type=article` covers it). Search text, URL query and hash are never sent (VERIFIED in code and unit test). Google's own Enhanced measurement (outbound clicks, site search) can still send automatic events unless switched off in GA Admin (REPORTED; Runbook step 5).

## 13. Consent management

VERIFIED at client level (faked DOM and localStorage). Choice stored under `localStorage` key `adp-analytics-consent` as `{"v":1,"state":"granted"|"denied"}`; no project cookie. Reject loads nothing. Accept loads gtag once and sends one `page_view`. Re-accept after withdrawal does not double load. Withdrawal control is on the Privacy page. Blocked storage and a failed script load are survived. NOT_EXECUTED: behavior in real Chrome, Safari and Firefox.

## 14. Privacy Notice changes

VERIFIED (text and tests), legal adequacy UNKNOWN (no compliance guarantee is claimed). EN and JA text in `site/src/lib/i18n.ts` and `i18n-ui.ts`, rendered by `StaticPage.astro`. When analytics is off the page says it is not active. When on it states purpose, use of Google Analytics, cookies, processing by Google, the choice and how to withdraw, Discussions and giscus, a contact, and five Google links. The earlier "no analytics, no cookies" sentence was removed. `docs/community/policy.md` has a new "Privacy and analytics" section. Have the responsible person review the text before the first official deploy.

## 15. Python regression tests

VERIFIED: `python3 -m pytest -q` = 1715 passed, 1 skipped, 789 subtests passed (re-run after the last evidence commit; git status under `docs/evidence` clean). Baseline was 1674 passed, 2 skipped; the skip count differs by one (not investigated, INFERENCE: a test that depends on environment or data changed). Also VERIFIED: `scripts/final_publication_verify.py --check`, `scripts/integrated_wp7_verify.py --check`, `scripts/integrated_review_package.py --check` (stale files: none), `git diff --check`. `delivery_files` hardening (artifact set must equal the recorded set, symlinks refused, bytes hashed against `state.json`): 6 new tests.

## 16. Site regression tests

VERIFIED: `npm run build` OK (19 pages with default data), `npx astro check` 0 errors 0 warnings 0 hints, Vitest 25 files, 368 tests passed (baseline 312). NOT_EXECUTED: 5-viewport browser regression (360, 375, 390, 768, 1440 px) and every Playwright check, because `npx playwright install chromium` failed with a download failure and no system Chrome exists. Layout and overflow are therefore NOT_MEASURED here. The existing `site/tests/browser/viewports.playwright.mjs` is unmodified and should be run where Chromium is available (`docs/ops/ui-browser-check.md`).

## 17. Analytics communication tests

VERIFIED at Vitest level (`site/tests/analytics.test.ts`, 42 tests, no request to Google was made): no traffic with an unset ID, in preview and in local builds; no Google tag before consent; none after refusal; measurement only after consent; withdrawal stops new measurement; per-language and per-article parameters; search strings not sent; no double `page_view`; the site usable when analytics fails (unit only). NOT_EXECUTED: browser-level communication tests (real gtag.js, aborted request page usability) and any send to real Google Analytics (forbidden). The full table of 11 checks is in `regression-results.md`.

## 18. Independent review result

- WP3 summary edits (v2.1.4 and v2.1.6): VERIFIED as reviewed by an independent review agent, verdict APPROVED with 4 non-blocking notes (an unlabeled inference in the v2.1.4 clause "does not approve gates and is not for normal CI runs"; JA "空のフィクスチャ" is stronger than the CHANGELOG "bare fixtures"; JA "変更記録" versus "CHANGELOG" inconsistency between the two records; stale re-review entries, since recorded in commit `053c35f`). Result file: `.agents/tasks/task-final-publication-readiness/2026-12-11-144814-review-wp3-summaries.md` (task workspace, outside the repository). The independent reviewer is a separate agent, not a different model (model UNKNOWN).
- Earlier independent re-review of the 34 candidates: PASS or PASS_WITH_NOTES for all 34 (`docs/evidence/phase-1/integrated-content-improvement/independent-re-review/results.json`).

### ORCHESTRATOR SECTION (to be filled after the full-diff review)

- Full-diff review: VERIFIED as done. Reviewer: a separate review agent, model UNKNOWN. Version v1, date 2026-12-11 (result file `.agents/tasks/task-final-publication-readiness/2026-12-11-151543-review.md`, task workspace outside the repository). Verdict: APPROVED with 5 non-blocking issues. Scope: the whole diff of WP1 to WP7 (`git diff ca8cf5e`).
- Checks the reviewer ran: reproduced Python (1715 passed, 1 skipped), `npm run build`, `astro check` (0 errors) and Vitest (368 passed); confirmed a default build has no `adp-analytics.js` and no `gtag` or `googletagmanager` string in `dist`; reviewed the generator registry and strict path, `reader_source` and `TAG_ONLY_SOURCE_INVALID`, the consent-gated GA4 client, environment separation (layout, asset integration, workflow), EN and JA privacy text, test coverage, and scope (no `HUMAN_APPROVED` written, `data/` unchanged).
- Non-blocking issues and handling:
  1. Enhanced measurement depends on GA admin: FIXED in documents. `docs/ops/publication-runbook.md` step 7 now has a checked precondition (Outbound clicks and Site search OFF before setting the variable), with DebugView verification in step 13; `docs/ops/analytics.md` is consistent. The human setup itself remains a human step.
  2. Duplicated enablement rule: FIXED by tests in `site/tests/analytics.test.ts` ("astro.config.mjs asset condition"). They pin the ID pattern and the two environment conditions in `astro.config.mjs` to those of `decideAnalytics`. This is a source-text check, not a shared function, so a different kind of drift is still possible (residual, low; the asset condition is the looser one, so drift yields an unused file, not a leak).
  3. Bundle generator registry is report-only: FIXED in `docs/ops/generator-contracts.md` (stated that `BUNDLE_GENERATIONS` is checked by tests and `scripts/final_publication_verify.py`, not by `verify_bindings`).
  4. Earlier review notes replaced in `results.json`: NOT changed (past evidence is immutable). Residual risk: the earlier v2.1.4 and v2.1.6 notes survive in git history only (see commit `053c35f`).
  5. Browser verification pending: NOT_EXECUTED, human step. Before the first official deploy, run `site/tests/browser/viewports.playwright.mjs` and the manual analytics browser checks where Chromium is available.

## 19. Latest Human Review Package

VERIFIED. Package: `docs/evidence/phase-1/integrated-content-improvement/review-package/index.md` (34 candidates, per-candidate entries and `triage.md`). `python3 scripts/integrated_review_package.py --check` reports stale files: none; it was not regenerated in the final step because no candidate record changed after the WP3 regeneration. Pointer with each candidate's Record Hash, Review Digest, re-review result and STALE status (0 of 34 STALE): `human-review-package.md`. Every candidate is REVIEW_REQUIRED; the Publication Gate refuses all 34.

## 20. Formal publication Runbook

VERIFIED (document exists, cross-linked; steps not executed): `docs/ops/publication-runbook.md`. It has the 14 human steps, each with precondition, expected result and recovery; a Scheduled Task pre-start checklist (9 confirmations); and the 14-day operations evaluation (9 measures, initial build cost separated from periodic operating cost). Of those measures only structures exist today: `oplog.py` records counts, outcomes and failure codes, the `adp-credit-record/v1` line records time and platform-reported credits, and `metrics.py` has fields for coverage, time to publish, review effort and credits. All 9 values are NOT_MEASURED. The quality effect of Complexity-aware Analysis with real Agents is UNPROVEN; no additional large-scale real-Agent verification was run.

## 21. Residual risks

- NOT_EXECUTED: browser tests (consent bar, gtag.js, five viewports), real device checks, real deployment, real GA4 receipt, real Scheduled Task, real GitHub PR delivery. Layout and overflow NOT_MEASURED.
- UNKNOWN: whether Kiro Web can delegate sub-agent runs, expose credits, or create branches and PRs.
- UNPROVEN: quality benefit of Complexity-aware Analysis with real Agents.
- No real artifact exists under the CURRENT Integration generator generation; the new path is covered by tests and a deterministic rebuild only.
- The route from the 34 evidence candidates to approved `data/` records is manual and untested for these records (known gap in `publication-boundary.md`).
- 13 safety items remain for human confirmation; the v2.1.4 clause "not for normal CI runs" is the author's inference, not CHANGELOG text.
- Review issues 4 and 5: earlier v2.1.4 and v2.1.6 re-review notes survive in git history only; the Playwright viewport script and analytics browser checks must be run where Chromium exists before the first official deploy.
- GA Enhanced measurement can send automatic events unless a human turns them off; GA4 usage numbers understate use because declined visitors send nothing; Privacy Notice legal adequacy is UNKNOWN.
- GitHub Actions Node deprecation and Pages specifics are covered in earlier audit documents, not re-checked here.
- The skip count changed from 2 to 1 against baseline (not investigated).
- The new commits are local; the remote branch is at `ca8cf5e`.

## 22. Final HEAD SHA

The SHA of the last content commit (runbook, Human Review Package pointer) is `badd95565fc7688f70e12ba3db15c5f576956653`. The commit that adds this report follows it. A commit cannot contain its own SHA, so the final HEAD SHA is reported by the orchestrator after the last commit, and any later fix commit changes it. Check it with `git rev-parse HEAD` on `feat/phase1-autonomous-mvp`.

## 23. GO / NO-GO for the human publication approval process

**GO to start the human publication approval process. This is not approval of publication.** Publication stays blocked until a human completes Runbook steps 1 to 14. Conditions of this GO:

- VERIFIED: tests, gates, hashes and reproducibility described above pass; no candidate is approved; the Publication Gate refuses all 34.
- Pending before the human merges PR #16: the orchestrator's full-diff independent review (item 18).
- Conditions the human should accept knowingly: browser and real-device checks are NOT_EXECUTED (do them at Runbook step 12), real GA4 receipt is checked only after deployment (step 13), analytics can be kept off by leaving `PUBLIC_GA_MEASUREMENT_ID` unset, and the Scheduled Task is not registered.
- Stop here and wait for the human's decision.
