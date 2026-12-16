# Phase 2 Kiro page browser acceptance plan (Kiro Crew handoff draft, H8)

Status: DRAFT, NOT_EXECUTED. The WP10 integration trial could not run a browser: the sandbox has no Chromium, WebKit or Firefox binary and no Playwright browser cache. Unit and build checks on the merged tree passed (see `docs/ops/phase-2-integration/integration-report.md`), but nothing below was observed in a real browser.

## Scope

The synthetic preview of the scoped Kiro product view (`/kiro/` and `/ja/kiro/`) on the tree made by merging Phase 2 (`2b78fb6`) into Phase 1.1 and applying `docs/ops/phase-2-integration/phase2-integration-r3-r8-combined.patch.txt`. Synthetic data only. No real Kiro source, no real analytics ID.

## Preparation

1. Build the merged tree as in the integration report ("Reproduce"), then `cd site && npm ci && npm run build`.
2. Use the existing scripts in `site/tests/browser/`: `kiro-acceptance.playwright.mjs` (needs no local server; the harness embeds the built files and serves them through `page.route` on a fake origin), `kiro-harness-build.mjs` (generates the single-file runner), `viewports.playwright.mjs`, `phase11-acceptance.playwright.mjs`.
3. Local use, from the header of `kiro-acceptance.playwright.mjs`: `cd site && npm i --no-save playwright && npx playwright install chromium`, then `node tests/browser/kiro-acceptance.playwright.mjs ready=<dist> empty=<dist> ...` (see the file header for the exact arguments). `package.json` must stay unchanged.

## Checks

| ID | Check | Pass criterion |
|---|---|---|
| B1 | `kiro-acceptance.playwright.mjs` on the ready, empty and error builds | exit code 0, every check reported PASS |
| B2 | `/kiro/` and `/ja/kiro/` at 375, 768 and 1440 px | no horizontal scroll, scope statement visible without interaction, fact and insight labels visible, JA and EN titles and `lang` correct |
| B3 | Empty and error state | an explicit empty or error message, no blank page, no invented numbers |
| B4 | Network | every request goes to the fake origin; any external request is recorded and fails the run |
| B5 | Keyboard and focus | all controls reachable by Tab, visible focus, no keyboard trap |
| B6 | Phase 1.1 pages after the merge: overview, glossary, one article, `/updates/` at 375 px | no regression against the Phase 1.1 acceptance (`phase11-acceptance.playwright.mjs`) |
| B7 | Browsers | Chromium and WebKit at minimum. Firefox if it does not crash (it crashed in the earlier final acceptance, so record the result either way) |

## Output expected from Crew

A table B1 to B7 with PASS, FAIL or NOT_RUN per browser, screenshots for any FAIL, the Playwright and browser versions, and the commit and tree id tested. Nothing is to be marked PASS without the raw run output.

## Constraints

- Do not push to PR #18 or change its branch. Run in a throwaway worktree.
- Do not enable any source in `sources.json` and do not use real GA IDs.
- Findings are reported back as a list. Fixes go through a new task.
