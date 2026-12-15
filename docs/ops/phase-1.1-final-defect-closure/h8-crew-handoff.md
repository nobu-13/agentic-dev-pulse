# H8 handoff for Kiro Crew (C6.4)

Status: **H8 is NOT_EXECUTED.** It was not run in this task and is not run now. A past success is not counted for the integrated state.

## Fixed points

| Item | Value |
|---|---|
| Phase 1.1 HEAD to test | the final Phase 1.1 HEAD, recorded in `regression-report.md` ("Verified commit"). A commit cannot contain its own hash, so the hash is written by the orchestrator in the PR comment or the task record after the last commit. Use `git rev-parse HEAD` of the branch `feat/phase1.1-content-quality-hardening` that you were given. The commit at the end of the code changes is `68cc24c`; later commits are documents and the regression report |
| Phase 2 fixed HEAD | PR #18 head `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001` (read again with `gh api repos/nobu-13/agentic-dev-pulse/pulls/18` and `git ls-remote origin refs/pull/18/head` in this task; the PR is open) |
| Merge base of PR #18 and this branch | `e2aea21c420b76867e6718f86115508d95a11359` |
| Isolated integration | merge of the Phase 2 head into the Phase 1.1 HEAD in a throwaway clone, one conflict (`tests/adp/test_adp_technical_evidence_audit.py`, resolved to the Phase 2 side). See `phase2-integration-report.md` |
| Integrated tree hash | recorded in `phase2-integration-report.md` ("Integrated tree"). The earlier patch of `docs/ops/phase-2-integration/` does not apply to the current HEAD (`git apply --check` fails at `tests/adp/test_adp_semantic_claim.py:154`), so the compensating patch is still to be rebuilt by the Phase 2 owner. The browser run needs only the built site, not the compensating test patch |
| Browser acceptance script | `site/tests/browser/kiro-acceptance.playwright.mjs` from PR #18 (git blob `cc74b0a758fee81156faa54d85bc421cae49d6f3`, SHA-256 `43876c0171387a74f90fbd5a01fd223c3cda21d0a544198e2ebc0d16e75aff2b`), with `kiro-harness-build.mjs`; Phase 1.1 pages use `phase11-acceptance.playwright.mjs` and `viewports.playwright.mjs`. Plan: `docs/ops/phase-1.1-handoff-drafts/browser-acceptance-plan.md` (checks B1 to B7) |

## Expected results

All three browsers must pass every check on the integrated tree. Nothing is PASS without the raw output.

| Browser | Expected | Prior result (not counted) |
|---|---|---|
| Chromium | exit 0, every check PASS, 0 external requests | Chromium 158: 203/203 |
| Firefox | same; record a crash as a FAIL, not as skipped | Firefox 162: 203/203 |
| WebKit | same | WebKit WPE 27.2: 203/203 |

## Conditions of the prior 203/203 (docs/ops/phase-1.1-closure/phase2-integration-closure.md)

- Run on the isolated trial tree of that time (an older Phase 1.1 HEAD and the Phase 2 head at that time), with `kiro-acceptance.playwright.mjs` on the ready and empty builds (`wp71-ready`, `wp71-empty`).
- Synthetic data only, the fake origin served through `page.route`, no real Kiro source, no real analytics ID.
- Browsers: Chromium 158, Firefox 162, WebKit WPE 27.2. WPE is not Safari.
- That tree did not contain the prompt contract generation v3-u, the verification receipt, the canonical candidate registry or Quality Contract v2 Layer 2. The result therefore says nothing about the integrated state and must be run again.

## Remaining check: macOS Tab

The Tab key behavior on macOS (browser setting "Press Tab to highlight each item" and the Safari default) is not covered by the Linux runs and was never observed. It stays an open check: run the B5 keyboard check in Safari on macOS and report it separately. It is not claimed as resolved.

## Reproduction steps

1. Clone the repository, check out the Phase 1.1 HEAD to test.
2. `git fetch origin refs/pull/18/head` and confirm it is `2fcc4ecfb9ea5934f19be6f6883b05f77e2d0001`.
3. In a throwaway clone (not the PR branch): `git merge --no-commit --no-ff FETCH_HEAD`; resolve `tests/adp/test_adp_technical_evidence_audit.py` to the Phase 2 side (`git checkout --theirs`); `git add -A` and commit locally. `git rev-parse HEAD^{tree}` must equal the tree hash in `phase2-integration-report.md`.
4. Node 22: `cd site && npm ci && npm run build` (19 pages measured in this task). `npx astro check` with `ASTRO_TELEMETRY_DISABLED=1` and a writable `XDG_CONFIG_HOME`.
5. `npm i --no-save playwright && npx playwright install chromium firefox webkit` (`package.json` must stay unchanged), then run the scripts named above as described in the plan.
6. Report a table B1 to B7 per browser with raw output, browser versions, commit and tree id.

## Impact scope

- The merged tree has 16 failing Python tests until the compensating patch exists (list in `phase2-integration-report.md`). They are pin and allowlist tests, not browser behavior, so the site build and the browser run are not blocked by them.
- H8 touches no data, no Ledger and no Phase 0/1 evidence. Do not push to PR #18, do not enable a source, do not use a real GA4 ID. Findings go back as a list; fixes are a new task.
