# WP7.1-F UI and browser acceptance report

Commits: `d1f2100` (component fixes, automated checks, harness), `176ad7d` (harness fixes found in the real-browser run). Synthetic preview data only. The production build was rebuilt and has no `kiro/` directory.

## Environment

- The sandbox cannot download a browser (Playwright CDN blocked by the proxy, no `apt-get`).
- A remote headless Chromium (Playwright MCP) is available. It cannot reach sandbox ports or `file://`, and its code runner is a VM without `URL`, `Buffer` or `require`.
- Method: `site/tests/browser/kiro-harness-build.mjs` embeds the built Kiro pages, CSS and JS in one code file. That file serves them through `page.route` on `https://<variant>.adp-preview.invalid/` and aborts every other request.

## Component defects fixed (`site/src/components/ProductViewPage.astro`)

1. The filter script was emitted after `</html>`.
2. A `max-width` media query broke the site's min-width-only rule.
3. There was no `:focus-visible` style on the filter buttons.
4. Hidden `role=status` notes were not announced; there is now one live region.
5. Fact and AI-insight badges looked the same.
6. Long words could overflow.

## Automated checks without a browser (vitest)

`site/tests/kiro-a11y.test.ts` builds six times: the default build and the SYNTHETIC variants `view.json`, `view-empty.json`, `view-degraded.json` and `view-long-text.json`. It checks:

- The default build has no `/kiro/` or `/ja/kiro/` and no link to them. Non-Kiro output is byte-identical across variants.
- In both languages:
  - lang, one h1 and no skipped headings;
  - one main landmark and a skip link;
  - unique ids and accessible names;
  - tables wrapped, noindex, and the language switch target exists.
- Scope, coverage, the "not a complete record" sentence, statuses, the unsupported list, source attribution, and separate fact and insight sections are shown.
- The no-JS fallback works.
- The empty state says nothing was published and does not claim collection.
- Kiro CSS contrast is at least 4.5:1. The tightest pairs are the pressed filter at 4.64 and the sample badge at 4.55.

`site/tests/kiro-harness.test.ts` tests the harness itself.

## Real-browser results (remote Chromium, 2026-12-12)

The variants are synthetic, empty, degraded (divisions UNKNOWN or NOT_COVERED) and long text, each in EN and JA. Each page was checked at 1440 (desktop), 768 (tablet) and 375 (mobile).

| Run | Result | Cause and action |
| --- | --- | --- |
| 1 | `ERR_BLOCKED_BY_CLIENT` on the first page | The runner has no `URL` global, so every request was classed as external. The harness URL parser was replaced (`176ad7d`) and a test added. |
| 2 | 479 checks, 461 passed, 18 failed | All 18 were "long text wraps" on variants without long text. The expectation counted the inline filter script as text. Fixed and tested (`176ad7d`). |
| 3 | **461 checks, 461 passed, 0 failed**. 0 external requests, 0 missing same-origin files | Final |

Check categories in run 3:

- **24 per category** (8 pages × 3 widths): status 200, lang, one h1, heading order, one main, no horizontal overflow, no clipped section, text contrast at least 4.5:1 (computed styles), no page errors, never an error state.
- **18 per category** (6 non-empty pages × 3 widths): filter revealed by script, filter reachable by Tab, filter by keyboard (Enter and Space), back to All by keyboard, visible focus indicator, fact and insight separated, source attribution on every item, scope, coverage and not-complete sentence, unsupported divisions listed.
- **8 per category**: language switch target and navigation.
- **6 per category**: empty state explicit and claims no collection; no-JS shows all items; long text wraps inside the viewport.
- **1**: no request outside the harness origin.

Results file: `docs/evidence/phase-2/wp7-1/browser-acceptance.json`. Console errors were only 404s for fonts, which the acceptance harness does not embed.

Screenshots are SYNTHETIC session artifacts and are not committed. Their sha256 values are in the evidence file.

| File | Content |
| --- | --- |
| `wp71-synthetic-en-1440.png` | Desktop EN, full page |
| `wp71-long-ja-375-fonts.png` | Mobile JA, long text, full page, font subsets inlined |
| `wp71-long-ja-375.png` | Same without fonts: Japanese glyphs render as boxes because the remote browser has no CJK system font. This is a harness limit, not a site defect. |
| `wp71-empty-en-768.png` | Tablet EN, empty state |

I looked at the screenshots: the layout fits each width, long tokens wrap, the empty state is explicit, and the synthetic banners are visible.

## Not verified

- Japanese glyph rendering in the 461-check run (fonts not embedded). It was checked visually on one inlined-font screenshot only.
- Real devices, Safari and Firefox.
- Screen readers, which were checked only through DOM and ARIA.
- Hover states.
- Native-speaker review of the Japanese wording.
- The in-page error branch, which cannot be built because an invalid view fails the build.

The empty state with a declared scope shows only the not-complete sentence (design decision). No AI-DLC page, shared component, config or analytics file was changed.

## Verdict

Browser acceptance for the synthetic preview is EXECUTED and PASSED within the limits above. This is an agent acceptance, not a human or Architect acceptance.
