# Findings register (WP3, WP5, WP6)

Priority: P0 blocks acceptance or leaks data; P1 must fix before acceptance; P2 should fix, has a mitigation; P3 hygiene. Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED. HUMAN_DECISION marks anything that changes a publication condition, the security boundary or the toolchain major version. WP1, WP2 and WP4 findings live in their own documents and are not repeated here.

No P0 was found.

| ID | Pri | Finding | Label | Evidence | Recommended action | Owner |
|---|---|---|---|---|---|---|
| F-SEC-01 | P1 | Record `source_url` and evidence `url` become `href` without a scheme check. A `javascript:` or `data:` value is rendered as a link on the detail page and in claim source lines. Upstream-derived data reaches these fields; a human reviews the PR, but the review is of text, and a long record can hide a URL. No Python check (`gate.py`, `record.py`, `publish_check.py`) tests the scheme either | VERIFIED | `site/tests/untrusted-url.test.ts` (added here, `it.fails`); `DetailPage.astro` lines 107, 135, 310; `ClaimItem.astro` lines 48, 59; `validate.ts` line 107 | FEAT-004: in the site, pass `rec.source_url` and `e.url` through `httpsUrl` (already in `lib/view.ts`) and render text without a link when it is not https; remove `.fails` from the test. This is a render-time change and does not alter any publication condition. A matching Gate or `publish-check` rule would change a publication condition: HUMAN_DECISION, not proposed here | FEAT-004 |
| F-SEC-02 | P2 | The agent instructions and the Scheduled Task prompt do not say that bundle text (upstream release notes, files) is untrusted data and that embedded instructions must be ignored and reported. Mitigations exist: validated output, `AGENT_INFERENCE`, REVIEW_REQUIRED, human review, dry-run delivery by default | VERIFIED (absence by grep); exploit UNKNOWN | `docs/ops/agentic-analysis-instructions.md`, `docs/ops/scheduled-tasks/run-prompt.md` | FEAT-004: add a short rule to both files and a pinned-text test in the style of `test_adp_scheduled_task.py`. Editing the prompt used for registration is text only; a human re-reads it before registering | FEAT-004 |
| F-DEP-01 | P2 | `npm audit` now reports 11 advisories (1 low, 4 moderate, 3 high, 3 critical), not the 8 in `docs/ops/npm-audit-triage.md`. New: `css-what`, `css-select`, `svgo` (moderate, build time, via astro). None is reachable in this repository's usage and none ships to the browser. All fixes need astro 7.4.14 or vitest 5.1.2 (SemVer major) | VERIFIED | `wp3-security-audit.md` section 2; `/tmp` audit JSON not committed | Record the new count in the triage doc via a new dated section (FEAT-004, append only, existing sections unchanged). Astro 7 and vitest 5 upgrade is a separate task: HUMAN_DECISION. Moving `vitest` to `devDependencies` is a small change that also needs the lockfile: HUMAN_DECISION with the upgrade | FEAT-004 (doc), human (upgrade) |
| F-DEP-02 | P3 | CI installs `pytest` unpinned (`pip install pytest`); no lock or requirements file for Python | VERIFIED | `.github/workflows/build.yml` line 19 | Pin a pytest version in the workflow when the actions are updated | FEAT-004 (optional) |
| F-SEC-03 | P3 | All actions are pinned by major tag, not by commit SHA. All are GitHub-owned `actions/*` | VERIFIED | `.github/workflows/*.yml` | Keep tags, or pin SHAs with Dependabot for actions: HUMAN_DECISION (maintenance cost) | human |
| F-CI-01 | P2 (downgraded in FEAT-004, see Fixes) | Node 20 actions are deprecated. All five actions have newer majors on Node 24. Updating `upload-pages-artifact` to v4 or later drops dotfiles by default, which removes `.nojekyll` from the Preview artifact unless `include-hidden-files: true` is set | VERIFIED (upstream files), NOT_EXECUTED (no workflow run) | `wp6-actions-node-deprecation.md` | FEAT-004: update to checkout v6, setup-node v6, setup-python v6, upload-pages-artifact v5 (preview with `include-hidden-files: true`), deploy-pages v5; update the exact-list assertion in `tests/adp/test_preview_workflow.py` lines 60 to 61; keep every guard (`if:`, permissions, `concurrency`) unchanged. Priority P1 because the deprecation has a date after which Node 20 actions may stop running (date not checked here: UNKNOWN) | FEAT-004 |
| F-OPS-01 | P2 | Scheduled Task failure handling (failure Issue, orphan branch report, three-failure escalation) is an instruction to an LLM agent. Code renders text but nothing enforces the steps | VERIFIED (read) | `docs/ops/scheduled-tasks/README.md`, `src/adp/oplog.py` | Accept as designed for Phase 1 and say so in the human runbook; no code change proposed. A human watches the first runs | human |
| F-OPS-02 | P3 | No test chains plan, prepare, ingest and deliver over one directory twice with a fake agent output | VERIFIED (absence) | `tests/adp/` | Optional test in FEAT-004 if time allows; individual steps are covered | FEAT-004 (optional) |
| F-OPS-03 | P2 | Real-world behavior is UNVERIFIED: Kiro Web agent run, real GitHub REST write path and branch protection, Pages deployment of official data, credit reporting, scheduler clone permissions | UNKNOWN / NOT_EXECUTED | `wp5-autonomous-readiness.md` | Human first-run checklist already in the README; do not mark as PASS. Needs human registration steps that agents must not do | human |
| F-SEC-04 | P3 | Preview and official deploys share one `github-pages` environment and one `concurrency: pages` group, so a later deploy replaces the earlier site. Guarded by the pre-flight check and branch condition | INFERENCE | `.github/workflows/deploy-preview-pages.yml` | No change. Keep the pre-flight. Runbook already describes this | none |

## Items checked with no finding

No `set:html`, `innerHTML`, `eval` or `dangerouslySet` in `site/src`; query parameters are bounded and validated; every external link is https with `rel="noopener noreferrer"`; workflows use read-only permissions, `workflow_dispatch` only for deploys, no `pull_request_target`, no `${{ }}` in `run:`; no real secret in files or history for the patterns scanned; giscus is off; XML feeds reject DTD and entities; the Preview path cannot take real data; the delivery code refuses `main`.

## For FEAT-004 (fix list)

1. F-SEC-01 site href guard and test flip.
2. F-CI-01 action updates and preview workflow test update.
3. F-SEC-02 untrusted-data rule in the two agent docs, with a test.
4. F-DEP-01 triage doc section (append only).
5. Optional: F-DEP-02, F-OPS-02.

## Fixes (FEAT-004)

No P0 existed. Labels follow the rules above.

| ID | Result | Commit | Re-verification |
|---|---|---|---|
| F-SEC-01 | FIXED (VERIFIED). `DetailPage.astro` and `ClaimItem.astro` pass `rec.source_url` and evidence `url` through `httpsUrl`. A non-https value renders as plain text (a `span`, or a `div` for the evidence row) with no `href`. `.fails` removed from `site/tests/untrusted-url.test.ts`, which now passes. No Gate or `publish-check` rule added (HUMAN_DECISION, unchanged). | `a97f5a6` | `npx astro check` 0 errors, `npm run build` ok, `npm test` 22 files and 305 tests passed (includes `external-links.test.ts`). Browser and preview checks were not re-run (NOT_EXECUTED); the change only removes links for non-https values, and the synthetic data is all https. |
| F-CI-01 | DOWNGRADED to P2 (HUMAN_DECISION for the deploy workflows). `build.yml` only: `checkout@v6`, `setup-node@v6`, `setup-python@v6`; permissions, triggers and steps unchanged. The deploy workflows are not changed because redeploying is forbidden and the last deploy succeeded, so a bump could not be verified. | `1e32dcc` | `python3 -m pytest -q` 893 passed; YAML parse of all workflows ok; `git diff --check` clean. The real check of the three setup actions is the CI run on the PR (NOT_EXECUTED here). |
| F-SEC-02, F-DEP-01, F-DEP-02, F-OPS-02 | NOT DONE in this feature. Not trivial or optional; remain open as listed above. | none | none |

### Plan for the human: deploy workflow bumps (F-CI-01, P2)

Do this in a separate change that a human is ready to verify with a Preview deploy.

1. `deploy-preview-pages.yml` and `deploy-pages.yml`: `actions/checkout@v4` to `@v6`, `actions/setup-node@v4` to `@v6`, `actions/upload-pages-artifact@v3` to `@v5`, `actions/deploy-pages@v4` to `@v5`. `deploy-preview-pages.yml` also `actions/setup-python@v5` to `@v6`.
2. Add `include-hidden-files: true` to the `upload-pages-artifact` step of the Preview workflow (v4 and later drop dotfiles, which would remove `.nojekyll`). Decide the same for the official workflow if its output contains dotfiles.
3. Update `tests/adp/test_preview_workflow.py` lines 60 and 61 to the new exact list: `actions/checkout@v6`, `actions/deploy-pages@v5`, `actions/setup-node@v6`, `actions/setup-python@v6`, `actions/upload-pages-artifact@v5`.
4. Keep every `if:` guard, permission and `concurrency` setting unchanged. Run the Preview deploy once and confirm `.nojekyll` is present in the artifact and the site loads.
