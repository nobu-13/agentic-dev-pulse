# Harness navigation (Phase 2.1, WP14, revised in WP16)

The Packages list in the sidebar (and the mobile drawer, which renders the same list) shows five more items after AI-DLC and Kiro: Claude Code, Codex CLI, Cursor, opencode, GitHub Copilot. Each is a non-link `li` (`aria-disabled="true"`, no `<a>`, no `href`, not focusable) with the existing nav-child look and a pill labelled Coming soon (EN) or 提供予定 (JA). There is no separate Harnesses group, divider or note. The package registry, search, filters and categories are unchanged. No pipeline, data or source changes.

Config: `site/src/config/harnesses.ts`. Strings: `site/src/lib/i18n.ts` (`harnessNav`). Markup: `site/src/layouts/Base.astro`. Style: `site/src/styles/global.css` (`.nav-child-planned`).

## Primary sources (kept for the later decision, not fetched or rendered)

- awslabs/aidlc-workflows README at v2.12.0: https://github.com/awslabs/aidlc-workflows/blob/v2.12.0/README.md
- Harness directories in that repository: `claude`, `codex`, `copilot`, `cursor`, `opencode`, `kiro`, `kiro-ide`.
- Guides: `docs/guide/harnesses/*`.
- Minimum versions named there: Codex CLI >=0.145.0, opencode >=1.18.29, Copilot CLI >=1.0.74 / VS Code >=1.130.

These were supplied in the task brief. The sandbox did not re-verify them against upstream.

Screenshots in `screenshots/harness-nav-*` show the earlier separate group and are not updated (no browser in the WP16 sandbox).
