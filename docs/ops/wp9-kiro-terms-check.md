# WP9 terms check for kiro.dev and the kirodotdev GitHub repositories (2026-12-19)

Policy: collection-first (`docs/design/phase-2/collection-policy.md`). A source with no confirmed prohibition is a collection target. A confirmed prohibition of an access method stops that method, and another method is used. Basis of the decision: the repository owner's WP9 task instruction of 2026-12-19 (nobu-13). That instruction is an owner decision on the source-use policy of this development branch. It is not formal permission from AWS, GitHub or the source owner, and no such permission was requested or received.

This check read the live pages on 2026-12-19 from the sandbox with unauthenticated HTTPS GETs (curl), about one request per URL. It is not legal advice.

Labels: **FACT** is a quote or an observed response. **INFERENCE** is a reading of the text, not a confirmed answer. **OPEN** is a question that stays unanswered.

## 1. AWS Site Terms (linked from the kiro.dev footer)

FACT. Every kiro.dev page footer links `https://aws.amazon.com/terms/` with the label "Site Terms" (also "Responsible AI Policy", "Legal", "Privacy Policy"). The page was HTTP 200 and reads "AWS Site Terms Last Updated: June 4, 2025". Its opening sentence:

> Welcome to the Amazon Web Services site (the "AWS Site"). Amazon Web Services, Inc. and/or its affiliates ("AWS") provides the AWS Site to you subject to the following terms of use ("Site Terms"). By visiting the AWS Site, you accept the Site Terms.

Section LICENSE AND SITE ACCESS:

> AWS grants you a limited license to access and make personal use of the AWS Site and not to download (other than page caching) or modify it, or any portion of it, except with express written consent of AWS. This license does not include any resale or commercial use of the AWS Site or its contents; any derivative use of the AWS Site or its contents; any downloading or copying of any other users' account information; or any use of data mining, robots, or similar data gathering and extraction tools.

FACT. `https://kiro.dev/terms/` is HTTP 404. `https://kiro.dev/license/` (HTTP 200) says "The Kiro IDE and Kiro CLI are each licensed to you as "AWS Content" under the AWS Customer Agreement ... and the AWS Intellectual Property License". It covers the IDE and CLI software, not the site content.

INFERENCE. The Site Terms define the "AWS Site" as "the Amazon Web Services site" and do not name kiro.dev. The footer link suggests that AWS applies them to kiro.dev as well, so this check does not treat them as inapplicable.

OPEN. Whether the Site Terms govern kiro.dev, and whether "derivative use" or "data mining, robots, or similar data gathering and extraction tools" covers reading the feeds and Markdown indexes described in section 3. This stays listed under `unconfirmed` in `sources.json` for every kiro.dev source.

## 2. kiro.dev robots.txt

FACT. `https://kiro.dev/robots.txt`, HTTP 200, text/plain, 991 bytes:

```
User-agent: *
Allow: /
Disallow: /2026/university/submit/thank-you
Disallow: /ambassadors/apply/thank-you
Disallow: /birthday/2026/challenge/thank-you
Disallow: /contact/thank-you
Disallow: /events/submit/thank-you
Disallow: /fr/2026/university/submit/thank-you
Disallow: /fr/ambassadors/apply/thank-you
Disallow: /fr/birthday/2026/challenge/thank-you
Disallow: /fr/contact/thank-you
Disallow: /fr/events/submit/thank-you
Disallow: /fr/launch/mcp/add
Disallow: /fr/launch/powers/add
Disallow: /fr/mobile/store
Disallow: /fr/registry/submit/thank-you
Disallow: /fr/showcase/submit/thank-you
Disallow: /fr/startups/thank-you
Disallow: /index
Disallow: /launch/mcp/add
Disallow: /launch/powers/add
Disallow: /mobile/store
Disallow: /payment/
Disallow: /payment/error
Disallow: /payment/success
Disallow: /redeem
Disallow: /registry/submit/thank-you
Disallow: /showcase/submit/thank-you
Disallow: /startups/thank-you

User-agent: Algolia Crawler
Allow: /*

Sitemap: https://kiro.dev/sitemap.xml
```

None of the endpoints registered in section 4 is disallowed. `tests/adp/test_adp_wp9_kiro_sources.py` checks the registered endpoints against these Disallow prefixes.

## 3. What kiro.dev publishes for machine reading

FACT.

- The head of `https://kiro.dev/changelog/` has `<link rel="alternate" type="application/rss+xml" href="https://kiro.dev/changelog/feed.rss"/>`, `<link rel="alternate" type="application/atom+xml" href="https://kiro.dev/changelog/feed.atom"/>` and `<link rel="alternate" type="text/markdown" href="https://kiro.dev/changelog.md"/>`.
- `https://kiro.dev/changelog.md` starts with "Fetch the complete documentation index at: https://kiro.dev/llms.txt. Use this file to discover all available pages before exploring further." and lists "Feeds: RSS · Atom" and "Product changelogs: IDE, CLI, Models, Web, Crew, GovCloud".
- `https://kiro.dev/llms.txt` says: "Each page has a Markdown twin at the same path with a `.md` suffix ... Fetch the `.md` version for clean Markdown without site chrome."

INFERENCE. RSS and Atom feeds and an `llms.txt` file exist so that programs read them. Reading them once per run is the use the operator offers, not a crawl of the HTML site.

## 4. Decision per kiro.dev access method

| Method | Endpoint | Decision | Why |
|---|---|---|---|
| Changelog feeds | `/changelog/feed.rss`, `/changelog/feed.atom` | collection target, `kiro-changelog-feed` enabled | robots allows; operator advertises them; no explicit prohibition found |
| Changelog Markdown indexes | `/changelog.md`, `/changelog/models.md`, `/changelog/crew.md`, `/changelog/govcloud.md` | collection target, `kiro-changelog-md` enabled | same |
| Per product Markdown indexes | `/changelog/ide.md`, `/changelog/cli.md`, `/changelog/web.md` | collection targets, `kiro-changelog-ide-md`, `kiro-changelog-cli-md`, `kiro-changelog-web-md` enabled | same; one source per division |
| Blog feeds | `/blog/feed.rss`, `/blog/feed.atom` | collection target, `kiro-blog-feed` enabled (AUXILIARY context) | same |
| Changelog HTML pages | `/changelog/`, `/changelog/page/N/` | excluded, `kiro-changelog-page` stays disabled, `prohibition_review` OPEN | not needed: the feeds and `.md` indexes carry the same entries, and HTML scraping is the access closest to the "extraction tools" wording |
| Docs, pricing | `/docs/**`, `/pricing/` | excluded, `kiro-docs` stays disabled and OUT_OF_SCOPE | reference pages, not update events; model and pricing changes arrive in the changelog (`models.md`) |
| Per entry `.md` pages | `/changelog/<product>/<entry>.md`, `/blog/<slug>.md` | read as analysis evidence, one GET per analysed entry (WP10, owner instruction 2026-12-19; registry field `entry_pages` of the six kiro.dev sources) | the entry body is the evidence an article needs; same Permission Gate, request budget and 403/429 stop as the index; at most 25 pages per process; quotes at most 200 characters. Owner decision on the source-use policy, not permission from AWS; whether the Site Terms govern kiro.dev stays unconfirmed |

Recorded in `sources.json` for each enabled kiro.dev source: `robots_status` ALLOWED, `eligibility_status` ELIGIBLE, `classifications.prohibition_review` RESOLVED, `known_prohibitions` empty, every permission state UNCONFIRMED with basis `NO_RESTRICTION_FOUND` and evidence text "No explicit prohibition found ...; permission is NOT recorded as granted", `enabled_by` and `verified_by` naming the owner's WP9 instruction and stating "not formal permission from AWS, GitHub or the source owner". The limits stay: one conditional GET per endpoint per run, metadata only, quotes at most 200 characters, a link to the source, stop on HTTP 403 or 429.

No explicit prohibition found is not permission. If AWS, kiro.dev or a reviewer confirms that the Site Terms clause covers these endpoints, add a `known_prohibitions` entry to the sources concerned; the Permission Gate then refuses them and the alternatives in section 5 remain.

## 5. kirodotdev GitHub repositories

FACT (unauthenticated `api.github.com` reads, 2026-12-19; the product reads GitHub only through `github_source.GitHubSourceClient`).

| Repository | License | Tags | Releases | CHANGELOG file | Decision |
|---|---|---|---|---|---|
| `kirodotdev/KiroCrew` | Apache-2.0 | 213 | 162 | `CHANGELOG.md` (HTTP 200) | tags and `CHANGELOG.md`/`README.md` enabled (owner approval comment 7860922052); Releases stay disabled (AUXILIARY), the earlier redirect problem is avoided by not using them |
| `kirodotdev/Kiro` (IDE issue tracker) | none | 0 | 0 | none | no release source; issues are user content and stay excluded (`kiro-github-issues`) |
| `kirodotdev/powers` | none | 0 | 0 | none | no release source |
| `kirodotdev/kiro-reviewer-action` | Apache-2.0 | 2 | 2 | none | not added (a GitHub Action, also announced in the changelog) |
| `kirodotdev/KiroCrewApps`, `sample-kiro-docs-guides`, `experiment-loop-with-kiro`, `kiro-macropad-setup-presets`, `spirit-of-kiro`, `.github` | various | 0 for most | 0 | none | not release sources (`kiro-github-other` stays excluded) |

GitHub terms were read for the Crew sources in `docs/ops/wp8b-pilot1-terms-check.md` sections 5 and 6; nothing here changes that record.

## 6. What this check does not do

It records no permission, adds no ledger or receipt, registers no Scheduled Task and changes no AI-DLC source. It does not touch `main`.
