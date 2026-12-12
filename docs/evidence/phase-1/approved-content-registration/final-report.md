# Final report: approved content registration and pre-launch verification

Branch `feat/phase1-autonomous-mvp`, Draft PR #16. Nothing was merged, marked ready, deployed or scheduled. No GitHub setting, variable, Pages setting or ruleset was changed, no source was enabled, no external LLM API was used and nothing was sent to Google Analytics.

Labels: VERIFIED (executed or recomputed in this task), REPORTED (stated by a person or tool, not re-checked), INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

1. **Start HEAD**: `cbbaa0a01367e494cf1a5603d8486521b2f5565f` (VERIFIED, equal to the expected value).
2. **Final HEAD**: the commit that adds this report (a commit cannot name its own SHA). Content commits of this task: `6d3815e`, `a192142`, `88da48b`, `27de374`, `da62e90`, then the final evidence commit. Read it with `git rev-parse origin/feat/phase1-autonomous-mvp`.
3. **main**: `25e9e171dc111db499603301dde4073ccf5a2826`, unchanged (VERIFIED).
4. **PR**: #16 open, Draft, not merged (VERIFIED before the last push).
5. **How the human approval is recorded**: the PR #16 comment 7637558439 by `nobu-13` at `2026-12-11T22:47:20Z` (VERIFIED by API: owner account, user type, not via an app, not edited, body hash). Its values are written into every `record.approval` and `human_review` marker (`reviewed_by`/`approved_by` `nobu-13`, `reviewed_at`/`approved_at` `2026-12-11T22:47:20Z`, `approval_ref` the comment URL). The agent approved nothing. Limit: the API proves which account posted, not which person used it, and the sandbox credential is the same account (`human-approval-record.md`). The contract v2 decision is REPORTED (session chat, `contract-change.md`).
6. **Approval target**: 34 (17 Release, 10 Tag-only, 7 Metadata-only), bound to `cbbaa0a` (`approval-manifest.json`, VERIFIED).
7. **Registered**: 34 as `review_status: APPROVED` (27 analyzed, 7 Metadata-only); 69 files in `data/` (34 record store, 34 details, index); `publication` written: 0 (VERIFIED).
8. **Record Hash and Review Digest**: approved digests reproduced 34 of 34; marker `approved_review_digest` equals the approved Review Digest 34 of 34; body invariant 34 of 34; approved evidence file unchanged 34 of 34; changed fields limited to `review_status` and `approval` (+ `content_sha256` for the 7 Metadata-only, whose publication hash covers `review_status`); analyzed Record Hash unchanged 27 of 27 (VERIFIED, `registration-results.json`).
9. **Publication Gate**: `publish-check` PASSED on `data/`; approved 34 PASS, unapproved 0, duplicates 0, STALE 0, record store mismatch 0, Tag-only problems 0; approval set equals the manifest; 21 of 21 negative cases refused (VERIFIED, `publication-gate-results.json`).
10. **Quality Gate**: record-level BLOCK 0 of 34 (gate subset and content rules, offline without quote comparison; VERIFIED).
11. **Safety REVIEW**: kept as warnings, nothing relaxed. Findings are equal before and after registration (14 findings at 13 places, VERIFIED). The text of the 13 triaged items is unchanged (body invariant). Against `quality-gate-after.json`, one place moved (v2.1.4 summary no longer flagged, v2.1.6 summary flagged) because of the WP3 Summary edits made after that file (VERIFIED by commit order).
12. **Release and tag delta**: no new stable Release, no new tag, no new prerelease; 76 known prereleases; no change of the 34 (tag commit, Release, date); all three sources fetched OK (VERIFIED at 2026-12-11T22:39:50Z, `pre-launch-delta.json`, compared with the 2026-12-10 snapshot). Accepted by the owner.
13. **Official build**: `ADP_REQUIRE_PUBLISHED=1` with the workflow environment: exit 0, 83 pages, with the fake ID and without an ID (VERIFIED, `production-build-results.md`). No sitemap exists (the site has none; finding, not added).
14. **EN and JA**: 68 detail pages, correct `lang`, no preview banner, Tag-only commit links and wording, Metadata-only wording, evidence links, "Human-approved" / "人間承認済み", canonical URLs, 0 broken internal links (VERIFIED).
15. **Browser acceptance**: headless Chromium 151, 605 of 605 checks at 360, 375, 390, 768, 1440 px in EN and JA (VERIFIED, real browser). Existing viewport script: 272 PASS, 2 FAIL (EN Featured card 303.5 px over a 300 px design budget at 1440; non-blocking). Real devices, Safari, Firefox: NOT_EXECUTED.
16. **Analytics**: fake ID `G-FAKETEST01` only, every external request aborted. No Google request before consent on 80 page loads; Reject sends nothing; Accept requests gtag.js with the fake ID only (aborted); no query string sent; withdrawal stores denied and sets `ga-disable-G-FAKETEST01`; site works when gtag.js is blocked (VERIFIED). Off in dev, CI, preview, synthetic, unapproved and no-ID builds (VERIFIED by tests). GA4 property, stream, ID, Enhanced measurement settings and the repository variable: REPORTED by the owner, not readable by the agent.
17. **Regression**: pytest 1752 passed, 2 skipped (before the artifact list); Vitest 381 passed; astro check 0 errors; builds OK; `git diff --check` clean (VERIFIED, `regression-results.md`). After the final evidence commit the artifact-hash test also runs (expected 1753 passed, 1 skipped); that run is reported in the handoff message, because this file is hashed.
18. **Independent review**: separate review agent, model UNKNOWN. Verdict CHANGES_REQUIRED: 3 blocking items (evidence and governance records), all fixed; 6 non-blocking, 4 fixed, 1 documented, 1 left as a human step. Code, data and gate found correct (`independent-review.md`). Re-review of the fixes: NOT_EXECUTED.
19. **Not done**: merge, ready-for-review, deployment, preview deployment, Scheduled Task, GitHub settings, real GA traffic (all by instruction); real-device and Safari checks; re-review of review fixes; legal review of the Privacy Notice (UNKNOWN); sitemap.
20. **Residual risks**:
    - The marker is a claim in a file. A writer who edits a record and recomputes every marker digest passes `publish-check`; the manifest cross-check catches it, but only in pytest (CI on PRs), not in `deploy-pages.yml`. Branch protection and PR review remain the authority.
    - The contract v2 decision exists only in the session chat (REPORTED).
    - `registered_approval_only()` ties five historical tests to this approval; the next registration must extend it.
    - The pre-launch delta ages; a new upstream Release before deploy is not included.
    - `index.published: true` keeps its v1 meaning ("cleared for publication"), not "deployed".
    - CI (`build.yml`) has not yet run on the registration commits (it runs after this push).
    - `run-prompt.md` still says all 17 sources are disabled (must be fixed before any Scheduled Task).
    - Featured card height budget exceeded by 3.5 px (EN, 1440).
    - GA admin settings are REPORTED only.
21. **Time and credits**: started 2026-12-11T22:35:55Z, final commit about 2026-12-12T00:05Z, including two stops for human decisions (VERIFIED wall clock). Kiro credits: NOT_MEASURED (not visible to the agent).
22. **Human steps before merge**:
    1. Read the PR #16 diff, especially `data/`, `src/adp/publish_check.py`, `src/adp/metadata_only.py`, `schemas/metadata-only-record.schema.json`, `site/src/lib/{load,analytics,preview}.ts`.
    2. Confirm the contract v2 decision with a PR #16 comment (it is only in the session chat now).
    3. Check that CI `build.yml` is green on the final head.
    4. Re-run `python3 scripts/approved_content_delta.py` just before merge and decide on any new Release.
    5. Confirm the GA4 Enhanced measurement settings (outbound clicks and site search off) and the variable value in GitHub.
    6. Optionally run the Safari and iPhone check (`browser-acceptance.md`) and review the Privacy Notice text.
    7. Then mark PR #16 ready, merge, and deploy by the Runbook (steps 9 to 13). These need your separate explicit decision.
23. **GO / NO-GO**: **Conditional GO for merge, then deployment.** All completion criteria are met and verified. The conditions are human steps 2 to 5 above; real-device checks (step 6) are recommended and can also run after deployment (Runbook step 12). Without step 2 and a green CI run: NO-GO.
