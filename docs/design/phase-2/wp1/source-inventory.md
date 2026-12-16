# Kiro source inventory

Status: DESIGN_ONLY_NOT_APPROVED. Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED. Evidence summary: `docs/design/phase-2/wp1/fetch-log.md`.

## Registered sources (live `sources.json`, all `enabled: false`)

| source_id | Method | Endpoint | Content | Label |
|---|---|---|---|---|
| kiro-changelog-feed | OFFICIAL_FEED | https://kiro.dev/changelog/feed.xml | metadata | VERIFIED registered; endpoint existence NOT_EXECUTED |
| kiro-changelog-page | PERMITTED_WEB | https://kiro.dev/changelog/ | body | VERIFIED registered; page reachable (HTTP 200) VERIFIED |
| kiro-blog-feed | OFFICIAL_FEED | https://kiro.dev/blog/feed.xml | metadata | VERIFIED registered; endpoint NOT_EXECUTED |
| kiro-docs | PERMITTED_WEB | https://kiro.dev/docs/ | body | VERIFIED registered as EXCLUDED |
| kiro-github-issues | GITHUB_API | repos/kirodotdev/Kiro/issues | body | VERIFIED registered as EXCLUDED |
| kiro-crew-git-tags | GITHUB_API | repos/kirodotdev/KiroCrew/tags | metadata | VERIFIED registered ELIGIBLE (Apache-2.0) |
| kiro-crew-release-meta | GITHUB_API | repos/kirodotdev/KiroCrew/releases | metadata | VERIFIED registered ELIGIBLE |
| kiro-crew-git-files | GITHUB_API | contents/CHANGELOG.md, README.md | files | VERIFIED registered ELIGIBLE |
| kiro-crew-release-notes | GITHUB_API | repos/kirodotdev/KiroCrew/releases | body | VERIFIED registered CONDITIONAL |
| kiro-github-other | GITHUB_API | repos/kirodotdev/powers | body | VERIFIED registered EXCLUDED |

## Observations from the single manual reads (2026-12-12)

- robots.txt allows `/` for all agents and does not disallow `/changelog/` or `/blog/`. It disallows `/docs/*.md` and `/llms.txt`. No Crawl-delay. VERIFIED.
- The changelog page is a single page whose top entry is a Kiro Crew release (0.15.0). It mixes behavior-change notes with feature paragraphs. VERIFIED. Whether older entries and IDE/CLI entries appear on the same page, or on paginated or per-product pages, is UNKNOWN (only the first page of text was read; no pagination followed).
- WP1.1 update: the Architect observed official RSS (`/changelog/feed.rss`) and Atom (`/changelog/feed.atom`) links on the changelog page on 2026-12-12. The registered `feed.xml` URL is different and its existence is unconfirmed. Details: `../wp1-1/endpoint-investigation.md`.
- No RSS/Atom link was visible in extracted text. (WP1 read, superseded for link existence by the line above.) UNKNOWN whether the HTML head declares one. The registered `feed.xml` URLs were not fetched because they were not seen as links on an official page (briefing rule). NOT_EXECUTED.
- Feed field inventory (guid, link, pubDate/updated, category, content:encoded, ETag, Last-Modified): UNKNOWN. Required human action: open the feed in a browser (or approve a single GET), record fields and conditional-GET headers.
- Per-product changelogs (IDE, CLI, web, powers) and any product filter: UNKNOWN.
- Blog, docs, GitHub pages beyond sources.json: NOT_EXECUTED.

## Division coverage by candidate source (INFERENCE)

| Division | Candidate source | Gap |
|---|---|---|
| crew | KiroCrew GitHub tags, releases, CHANGELOG.md | none for metadata; body CONDITIONAL |
| ide | kiro.dev changelog (page or feed) | needs a recorded rights basis (H-1 UNAPPROVED) and per-entry product classification |
| cli | kiro.dev changelog | same |
| web | kiro.dev changelog | same |
| powers | kirodotdev/powers repo (EXCLUDED), changelog | needs a decision on repository license and scope |

While H-1 is UNAPPROVED, ide, cli, web and powers have no usable source, so the kiro package cannot be COMPLETE (existing audit, VERIFIED).
