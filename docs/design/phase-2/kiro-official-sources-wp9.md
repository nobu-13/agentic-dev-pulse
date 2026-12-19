# Kiro official product structure and candidate sources (WP9, 2026-12-19)

Goal of WP9: publish technical information for every Kiro category and every version that can be obtained. This document lists the official Kiro products found, the candidate sources for each, and the live fetch result of each candidate. Terms and the decision per access method: `docs/ops/wp9-kiro-terms-check.md`. Registry entries: `sources.json`, table in `source-classification.md`.

All fetches: 2026-12-19, unauthenticated HTTPS GET from the sandbox, one request per URL. Entry counts are counted in the response (RSS `<item>`, Atom `<entry>`, Markdown index lines `- [`, sitemap `<loc>`).

## 1. Official product structure

Source: [kiro.dev/llms.txt](https://kiro.dev/llms.txt) ("Use it in the Kiro IDE, the Kiro CLI, on the web, on mobile (Android and iOS), with Kiro Crew for orchestrating teams of agents, and in any ACP-compatible editor") and the product changelog list of [kiro.dev/changelog.md](https://kiro.dev/changelog.md).

| Product or feature | Official page | Changelog | Entries on 2026-12-19 | Package division |
|---|---|---|---|---|
| Kiro IDE | [kiro.dev/ide/](https://kiro.dev/ide/) | [changelog/ide.md](https://kiro.dev/changelog/ide.md) | 55 (IDE 0.1, 2025-07-14, to IDE 1.7.54, 2026-12-17) | `ide` |
| Kiro CLI | [kiro.dev/cli/](https://kiro.dev/cli/) | [changelog/cli.md](https://kiro.dev/changelog/cli.md) | 72 (to CLI 3.13.0, 2026-12-18) | `cli` |
| Kiro Web | [kiro.dev/web/](https://kiro.dev/web/) | [changelog/web.md](https://kiro.dev/changelog/web.md) | 27 | `web` |
| Kiro Crew | [kiro.dev/docs/crew/](https://kiro.dev/docs/crew/), [github.com/kirodotdev/KiroCrew](https://github.com/kirodotdev/KiroCrew) | [changelog/crew.md](https://kiro.dev/changelog/crew.md), repository `CHANGELOG.md` | 18 on kiro.dev (to Crew 0.16.0); 213 tags, 162 releases on GitHub | `crew` |
| Models | [kiro.dev/docs/models.md](https://kiro.dev/docs/models.md) | [changelog/models.md](https://kiro.dev/changelog/models.md) | 42 (model availability and lifecycle, no version numbers) | none (scope item `models`) |
| Extensions (Kiro for VS Code and other ACP editors) | changelog entries only | `/changelog/extensions/...` inside [changelog.md](https://kiro.dev/changelog.md); `extensions.md` is HTTP 404 | 6 | none (scope item `extensions`) |
| Mobile (Android, iOS) | changelog entries only | `/changelog/mobile/...` inside changelog.md; no `mobile.md` | 3 | none (scope item `mobile`) |
| General (account, pricing, platform) | [kiro.dev/pricing/](https://kiro.dev/pricing/) | `/changelog/general/...` inside changelog.md; no `general.md` | 29 | none |
| GovCloud | changelog entries only | [changelog/govcloud.md](https://kiro.dev/changelog/govcloud.md) | 9 (also listed under other products) | none |
| Powers | [kiro.dev/powers/](https://kiro.dev/powers/), [github.com/kirodotdev/powers](https://github.com/kirodotdev/powers) | none; Powers changes appear inside IDE and CLI entries (for example IDE 1.2.56 "Power Search", CLI 2.25.0 "Power Management") | repository has 0 tags, 0 releases | `powers` (no source) |
| Blog | [kiro.dev/blog/](https://kiro.dev/blog/) | [blog/feed.rss](https://kiro.dev/blog/feed.rss) | 25 in the feed, 138 in [blog.md](https://kiro.dev/blog.md) | package wide context |

The all-products index [kiro.dev/changelog.md](https://kiro.dev/changelog.md) has 252 entries: IDE 55, CLI 72, Web 27, Crew 18, Models 42, general 29, extensions 6, mobile 3 (GovCloud entries are also listed under their product). The HTML changelog is paginated (`/changelog/page/2/` to `/changelog/page/26/`).

## 2. Fetch results of every candidate

| URL | HTTP | Content type | Entries | Used |
|---|---|---|---|---|
| [kiro.dev/robots.txt](https://kiro.dev/robots.txt) | 200 | text/plain | n/a | terms check |
| [kiro.dev/sitemap.xml](https://kiro.dev/sitemap.xml) | 200 | text/xml | 1744 URLs | no |
| [kiro.dev/llms.txt](https://kiro.dev/llms.txt) | 200 | text/plain | 192 links | structure only |
| [kiro.dev/changelog/feed.rss](https://kiro.dev/changelog/feed.rss) | 200 | application/rss+xml | 25 items (2026-12-04 to 2026-12-18) | `kiro-changelog-feed` |
| [kiro.dev/changelog/feed.atom](https://kiro.dev/changelog/feed.atom) | 200 | application/atom+xml | 25 entries | `kiro-changelog-feed` |
| kiro.dev/changelog/feed.xml (old registry URL) | 404 | text/html | 0 | removed |
| [kiro.dev/changelog.md](https://kiro.dev/changelog.md) | 200 | text/markdown | 252 | `kiro-changelog-md` |
| [kiro.dev/changelog/ide.md](https://kiro.dev/changelog/ide.md) | 200 | text/markdown | 55 | `kiro-changelog-ide-md` |
| [kiro.dev/changelog/cli.md](https://kiro.dev/changelog/cli.md) | 200 | text/markdown | 72 | `kiro-changelog-cli-md` |
| [kiro.dev/changelog/web.md](https://kiro.dev/changelog/web.md) | 200 | text/markdown | 27 | `kiro-changelog-web-md` |
| [kiro.dev/changelog/crew.md](https://kiro.dev/changelog/crew.md) | 200 | text/markdown | 18 | `kiro-changelog-md` |
| [kiro.dev/changelog/models.md](https://kiro.dev/changelog/models.md) | 200 | text/markdown | 42 | `kiro-changelog-md` |
| [kiro.dev/changelog/govcloud.md](https://kiro.dev/changelog/govcloud.md) | 200 | text/markdown | 9 | `kiro-changelog-md` |
| kiro.dev/changelog/extensions.md, mobile.md, general.md, powers.md | 404 | text/markdown (error page) | 0 | no |
| [kiro.dev/changelog/](https://kiro.dev/changelog/), [page/2/](https://kiro.dev/changelog/page/2/) | 200 | text/html | about 10 per page, 26 pages | no (`kiro-changelog-page` disabled) |
| [kiro.dev/blog/feed.rss](https://kiro.dev/blog/feed.rss) | 200 | application/rss+xml | 25 (2026-11-05 to 2026-12-18) | `kiro-blog-feed` |
| [kiro.dev/blog/feed.atom](https://kiro.dev/blog/feed.atom) | 200 | application/atom+xml | 25 | `kiro-blog-feed` |
| kiro.dev/blog/feed.xml (old registry URL) | 404 | text/html | 0 | removed |
| [kiro.dev/blog.md](https://kiro.dev/blog.md) | 200 | text/markdown | 138 | no (blog is context only) |
| [kiro.dev/docs/](https://kiro.dev/docs/), [docs/models.md](https://kiro.dev/docs/models.md) | 200 | text/html, text/markdown | n/a | no (`kiro-docs` excluded) |
| [kiro.dev/pricing/](https://kiro.dev/pricing/), [pricing.md](https://kiro.dev/pricing.md) | 200 | text/html, text/markdown | n/a | no |
| [kiro.dev/powers/](https://kiro.dev/powers/) | 200 | text/html | n/a | no |
| [kiro.dev/license/](https://kiro.dev/license/) | 200 | text/html | n/a | terms check |
| kiro.dev/terms/ | 404 | text/html | n/a | n/a |
| [aws.amazon.com/terms/](https://aws.amazon.com/terms/) | 200 | text/html | n/a | terms check |
| [api.github.com/orgs/kirodotdev/repos](https://api.github.com/orgs/kirodotdev/repos) | 200 | application/json | 10 repositories | research |
| api.github.com/repos/kirodotdev/KiroCrew/tags | 200 | application/json | 213 (3 pages of 100) | `kiro-crew-git-tags` |
| api.github.com/repos/kirodotdev/KiroCrew/releases | 200 | application/json | 162 (2 pages) | not used (`kiro-crew-release-meta` disabled) |
| api.github.com/repos/kirodotdev/KiroCrew/contents/CHANGELOG.md | 200 | application/json | n/a | `kiro-crew-git-files` |
| api.github.com/repos/kirodotdev/Kiro/tags, /releases | 200 | application/json | 0, 0 | no |
| api.github.com/repos/kirodotdev/powers/tags, /releases | 200 | application/json | 0, 0 | no |
| api.github.com/repos/kirodotdev/kiro-reviewer-action/tags, /releases | 200 | application/json | 2, 2 | no |

The earlier Releases redirect problem (two redirects to an unknown target) did not appear on these unauthenticated reads. The product does not need Releases: tags plus `CHANGELOG.md` cover Crew, and the kiro.dev indexes cover every product.

## 3. Registry and package result

- Enabled collection targets (no explicit prohibition found, never recorded as granted): `kiro-changelog-feed`, `kiro-changelog-md`, `kiro-changelog-ide-md`, `kiro-changelog-cli-md`, `kiro-changelog-web-md`, `kiro-blog-feed`; plus the earlier `kiro-crew-git-tags`, `kiro-crew-git-files`.
- Excluded: `kiro-changelog-page` (HTML scraping not needed), `kiro-docs` (reference pages), `kiro-github-issues` and `kiro-github-other` (user content, no license, no release data), `kiro-crew-release-meta` and `kiro-crew-release-notes` (Releases not needed; bodies have an unknown license).
- `packages/kiro/package.json`: ide, cli and web each map their `.md` index; `kiro-changelog-md` is package wide; powers has no source. The new sources are AUXILIARY for the package until the pipeline has an adapter that reads them. Today's Crew run uses GitHub adapters only and reports them as not collected (`NO_ADAPTER`).
- `packages/kiro/scope-policy.json` and `scope-declaration.json`: the package snapshot lists the new division sources (otherwise every run fails `PACKAGE_CHANGED`); ide, cli, web, models, extensions and mobile are declared unsupported with `NOT_YET_BUILT`; powers and agents stay `NO_SOURCE`; approved_scope is unchanged (Crew only, owner comment 7860922052). Basis of the change: the owner's WP9 instruction.
- `kiro_cli._adapters` takes the tag page cap from `packages/kiro/package.json` `initial_tag_pages` (still 1). Raise it to 3 for a full KiroCrew tag backfill (213 tags, 3 pages of 100).

## 4. Next step for collection

An adapter that reads the Markdown index lines (title, entry link, product, version, release date) through `net_transport.NetTransport` and the Permission Gate, and turns each line into a candidate, is the missing piece for IDE, CLI, Web, Models and the other categories. The entry body (`/changelog/<product>/<version>.md`) is the evidence an article needs; registering those paths is a registry change for that feature. When the adapter exists, set the package role of the indexes to REQUIRED and move the divisions from `NOT_YET_BUILT` into the approved scope.

## 5. Adapter result (FEAT-004, 2026-12-19)

- `src/adp/kiro_web.py` (`KiroWebAdapter`) reads the six enabled kiro.dev sources through the same `TransportClient` / `NetTransport` and Permission Gate as the Crew sources (budget, 403/429 stop, pinned IP). Index lines and feed items become candidates: kind `changelog` (`kiro-changelog-<product>-<entry>`) and `blog` (`kiro-blog-<slug>`). Entries without a version (Models, General, Web and others) are candidates. `url` is the per-entry `.md` page and `canonical_key` the entry page. The Origin Hash covers entry key, product, title and day only, so the index and the feed agree (a patch note anchored in another entry page, `#patch-...`, is skipped in the feed because the index lists it as its own entry).
- The entry bodies are not fetched at plan time (that would be 252 more requests). WP10 update: the per-entry `.md` pages are readable as evidence through the registry field `entry_pages` (one https prefix per source, `.md` only, one GET each through the same `NetTransport`, Permission Gate and budget; `KiroWebAdapter.fetch_entry`, `build_entry_input`). `docs/ops/wp9-wp10-resume.md` has the WP10 state.
- The six sources are REQUIRED for the package. The index endpoints are `COMPLETE_HISTORY`, the feeds `LIMITED` (latest 25). ide, cli and web joined the approved scope (APPROVED_BACKFILL, 2025-01-01 to 2026-12-31) on the owner's WP9 instruction. WP10 (2026-12-19, owner instruction: every Kiro category is collected, quality bar unchanged): a `models` division now holds `kiro-changelog-md` (`evidence_reviewable` true like ide, cli and web, `APPROVED_BACKFILL` 2025-01-01 to 2026-12-31). General, Extensions and Mobile entries exist only in changelog.md (no index of their own) and a source belongs to one division, so they are judged under the same division by their own page evidence; extensions and mobile stay listed as declared unsupported taxonomy items.
- Request cost of a full plan: 16 source requests (Crew tags 3 pages, 2 files, 11 kiro.dev requests). The scheduled task parameter file said request budget 10, so a scheduled run stopped with `REQUEST_BUDGET_EXHAUSTED`; WP10 raised it to 60 (`docs/ops/scheduled-task-parameters/kiro.json`, `kiro_cli.DEFAULT_REQUEST_BUDGET`); a manual backfill passes `--request-budget` itself.
- Site: the Sources list labels an enabled, eligible, UNCONFIRMED source `Collection target` (JA 収集対象) and a disabled, out of scope or NOT_GRANTED source `Excluded` (JA 除外) instead of a permission state. See `ui-source-labels.md`.
