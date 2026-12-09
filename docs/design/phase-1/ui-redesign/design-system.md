# UI design system (dark dashboard)

Scope: frontend only (`site/`). Visual reference only; no data, wording of articles or statuses comes from the design mockups.

## Tokens

Defined once in `site/src/styles/tokens.css`. No other colour literal exists in the site CSS (`site/tests/css.test.ts` enforces this). Tints use `color-mix()` on these tokens.

| Token | Value | Use |
| --- | --- | --- |
| `--canvas` | `#101014` | page background |
| `--sidebar` | `#19191F` | sidebar background |
| `--surface` | `#222229` | cards, inputs |
| `--border` | `#303039` | 1px borders, dividers |
| `--primary` | `#9146FF` | active nav item, active language segment, primary button |
| `--accent` | `#B68AFF` | links, focus ring |
| `--text` | `#F5F5F7` | main text |
| `--text-secondary` | `#A1A1AA` | secondary text |
| `--success` | `#34D399` | published pill |
| `--warning` | `#FBBF24` | pending, preview |
| `--error` | `#F87171` | error pill |
| `--info` | `#60A5FA` | informational pill |

Layout constants: `--radius` 12px, `--radius-sm` 8px, `--gap` 24px (card gap), `--sidebar-w` 240px (the only place the width is a literal), `--topbar-h` 3.5rem, `--tap` 2.75rem (minimum tap target). Body text is 15px (0.9375rem), h1 is 28px on mobile and 32px from 40rem.

Dark is the default and only theme (`color-scheme: dark`). Focus uses `:focus-visible` with a 2px `--accent` ring. `prefers-reduced-motion` removes transitions. Media queries are `min-width` only: 40rem (tablet) and 64rem (desktop, sidebar visible).

## Fonts

Bundled by Vite from npm packages into `dist/_astro` (woff2). The pages make no request to Google Fonts or any other origin. The Latin and Japanese files use `unicode-range` slices, so a page downloads only the slices it needs.

| Package | Version | Role | License |
| --- | --- | --- | --- |
| `@fontsource-variable/inter` | 5.3.1 | UI text | OFL-1.1 |
| `@fontsource-variable/noto-sans-jp` | 5.3.2 | Japanese text | OFL-1.1 |
| `@fontsource-variable/jetbrains-mono` | 5.3.1 | code-like items (package names, versions) | OFL-1.1 |

Licenses were read from each package's `package.json` (`"license": "OFL-1.1"`). Stacks: `--font-sans` (Inter, Noto Sans JP, system), `--font-mono` (JetBrains Mono, system mono).

## Application shell

`site/src/layouts/Base.astro`. Desktop (>= 64rem): 240px sidebar, page header (page title and EN | JA switcher), content. Below 64rem: top bar with menu button, logo and name, and the sidebar becomes a collapsible panel.

- Nav: Overview, Latest Updates, Packages (expandable, children from `site/src/lib/packages.ts`), Community (external link to GitHub Discussions built from `config/community.ts`), About. Privacy and Corrections are in the footer.
- Package children come from `packages/*/package.json` plus any package that has items but no definition. Each has a dot colour from a hash of its id (6 slots) and a status pill derived from the items (published, pending review, listed, or "Not available" when there are no items).
- Mobile menu: a `<button aria-expanded aria-controls="sidebar">` that is hidden until JS runs. Without JS the nav is always shown in the page flow. Esc closes the panel and returns focus to the button.
- The top bar is sticky; anchors use `scroll-margin-top` so it does not cover them.
- Kept hooks: `data-banner`, `data-unofficial`, `lang-switch` with `data-lang-switch`, canonical and hreflang links.

## Icons and logo

`site/src/components/Icon.astro`: monoline icons (24px grid, 1.75 stroke, `currentColor`): overview, updates, packages, community, about, external, chevron, check, warning, filter, menu, close. `site/src/components/PulseLogo.astro`: an own pulse waveform on a purple rounded square. It is not the Kiro logo or the ghost mark.

## View-model libraries

- `site/src/lib/packages.ts`: package registry (read-only from `packages/` and `sources.json`), source enabled state derived only from the automation and publication permission fields, dot index, package status.
- `site/src/lib/updates.ts`: list rows, change counts (only when claims carry a classification), Featured Update rule, period buckets, search match.
- `site/src/lib/filters.ts`: existing exports unchanged; optional product, type, period and search predicates added.
