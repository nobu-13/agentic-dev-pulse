# Harness navigation (Phase 2.1, WP14)

The sidebar has a Harnesses group after Packages with five items: Claude Code, Codex CLI, Cursor, opencode, GitHub Copilot. Each item is a non-link element (`aria-disabled="true"`, no `href`) with the label Planned (EN) or 提供予定 (JA). A note says that timing is not decided and that the order does not show priority. The Packages group, package registry, search, filters and categories are unchanged. No pipeline, data or source changes.

Config: `site/src/config/harnesses.ts`. Strings: `site/src/lib/i18n.ts` (`nav.harnesses`, `harnessNav`). Markup: `site/src/layouts/Base.astro`. Style: `site/src/styles/global.css` (`.nav-child-planned`, `.nav-note`).

## Primary sources (kept for the later decision, not fetched or rendered)

- awslabs/aidlc-workflows README at v2.12.0: https://github.com/awslabs/aidlc-workflows/blob/v2.12.0/README.md
- Harness directories in that repository: `claude`, `codex`, `copilot`, `cursor`, `opencode`, `kiro`, `kiro-ide`.
- Guides: `docs/guide/harnesses/*`.
- Minimum versions named there: Codex CLI >=0.145.0, opencode >=1.18.29, Copilot CLI >=1.0.74 / VS Code >=1.130.

These were supplied in the task brief. The sandbox did not re-verify them against upstream.

Screenshots: `screenshots/harness-nav-{en,ja}-{desktop,mobile}-chromium.png`.
