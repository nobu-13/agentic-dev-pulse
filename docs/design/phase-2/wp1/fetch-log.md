# WP1 manual web read log (structural summaries only, no raw content)

Date: sandbox clock 2026-12-12. One manual read per URL. No crawling, no pagination, no backfill. Raw content is not stored.

| # | URL | Result | Structural summary | Label |
|---|---|---|---|---|
| 1 | https://kiro.dev/robots.txt | HTTP 200, 1056 bytes | `User-agent: *` with `Allow: /`. Disallow list covers `/docs/*.md`, `/fr/docs/*.md`, `/llms.txt`, `/payment/`, `/redeem`, `/index`, submit/thank-you pages and a few launch/mobile paths. `/changelog/` and `/blog/` are not disallowed. Lists `Sitemap: https://kiro.dev/sitemap.xml`. No `Crawl-delay`. A separate `Algolia Crawler` group allows all. | VERIFIED |
| 2 | https://kiro.dev/changelog/ | HTTP 200, about 6 KB text | Extracted text shows one top entry about a Kiro Crew release (version 0.15.0), organized as a lead paragraph, a list of behavior-change notes, and feature paragraphs each ending with "Learn more" links. Text extraction exposed no link targets, no RSS/Atom alternate link, no per-product filter and no pagination control. | VERIFIED (text only), UNKNOWN (HTML link elements) |
| 3 | https://kiro.dev/changelog/ with search phrase "rss" | 0 matches | The extracted text has no mention of RSS. This does not prove the HTML head has no alternate link. | VERIFIED (0 matches), UNKNOWN (head) |
| 4 | https://kiro.dev/terms/ | HTTP 404 | A guessed terms path does not exist. It was not an official link, so it is recorded as a failed guess and not used. | VERIFIED |

WP1.1 addendum: see `../wp1-1/endpoint-investigation.md` for the Architect's 2026-12-12 observation of the official RSS and Atom links. Row 2 above (no RSS/Atom alternate link found by text extraction) is superseded for link existence: the Architect saw the links on the page. Text extraction could not see link elements, as that row already said.

NOT_EXECUTED: `feed.xml` endpoints (not seen as links on an official page in this read), kiro.dev/blog, kiro.dev/docs, GitHub pages, AWS Site Terms text, per-product changelogs. Human action: open the pages in a browser, record link targets and terms text, and decide H-1.
