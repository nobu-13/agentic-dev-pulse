# Official endpoint investigation (WP1.1)

Status: DESIGN_ONLY_NOT_APPROVED. Date: 2026-12-12 (sandbox clock). Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED. WP1.1 made no request to any kiro.dev endpoint. The facts below were gathered by the Architect and are recorded as observations.

## 1. What is known, kept apart

| Question | Answer | Label | Who observed |
|---|---|---|---|
| Does an official page link to an RSS feed? | Yes: `https://kiro.dev/changelog/feed.rss` | VERIFIED (link seen on the changelog page) | Architect |
| Does an official page link to an Atom feed? | Yes: `https://kiro.dev/changelog/feed.atom` | VERIFIED (link seen) | Architect |
| Did the server answer the two URLs with feed content types? | A fetch tool reported an unsupported content type, `application/rss+xml; charset=utf-8` for RSS and `application/atom+xml; charset=utf-8` for Atom. | VERIFIED as a tool message. It implies the server responded with those types. | Architect |
| HTTP status code of either response | Not shown by the tool | UNKNOWN | none |
| Was the XML body retrieved? | No. The tool refused the content type. This is a tool limitation, not a server denial. | VERIFIED (not retrieved) | Architect |
| Item structure, GUID, date format, pagination, item count, categories | Not seen | UNKNOWN | none |
| Is the registered `https://kiro.dev/changelog/feed.xml` the same as the new links? | No, the URL differs. Whether it exists or redirects is not known. | UNKNOWN | none |
| Does the changelog have pagination? | The Architect reports page splitting exists. Mechanism (query, path, load-more) not recorded. | VERIFIED (existence, per Architect), UNKNOWN (mechanism) | Architect |
| Are there versionless Models updates? | Yes, per Architect. | VERIFIED (existence), UNKNOWN (volume and format) | Architect |

Four levels must never be merged in any later document: link existence, response content type, body retrieval, internal specification. Today only the first two are known. An RSS link is not a statement of reuse rights (see `terms-and-rights.md`).

## 2. Consequences for design

- Feed adapter fixtures cannot be derived from real data yet. WP3 uses synthetic fixtures built from the RSS 2.0 and Atom standards, and marks every Kiro-specific field assumption as UNKNOWN until a human result record (section 4) exists.
- The registry entries `kiro-changelog-feed` (feed.xml) stays as registered and disabled. A proposal to add the rss and atom URLs as separate endpoints is a `sources.json` edit by a human-approved later change, not part of WP1.1.
- The choice between RSS, Atom and the page is open. Selection criteria for later: stable per-item identity, full dates, product category, completeness of history, and conditional GET support.
- Nothing in this document enables a source or authorizes a fetch.

## 3. Human procedure (single GET per endpoint)

Preconditions (all must hold, otherwise do not start):
1. A named human owner has read `terms-and-rights.md` and decided that a single read of each URL for design investigation is acceptable. This is an investigation decision only. It is not H-1 and does not permit automation, processing, publication or redistribution.
2. The human runs the check on their own approved machine with a browser or one `curl` request per URL. No script loop, no crawling, no other path, no retry.
3. The request identifies itself honestly (default client identity) and carries no credentials.

Steps for each of the two URLs (RSS, Atom), and optionally the registered `feed.xml`:
1. Send one GET. Do not follow more than one redirect hop, and record the redirect target if any.
2. Record: request time (UTC), final URL, HTTP status code, content type, byte size, SHA-256 of the body, and the response headers `ETag`, `Last-Modified`, `Cache-Control` (present or absent, value as seen).
3. Record the structure only: names of first-level elements under the root and under the channel or feed element, and the number of items. Do not copy item titles, descriptions or bodies into any note, ticket or repository.
4. Record the GUID or id form as a pattern (for example "absolute URL", "opaque string", "absent"), not a real value.
5. Record the date element name and its format pattern (for example "RFC 822", "ISO 8601"), not real dates.
6. Record whether the feed carries a product category element, a next-page link, or a total count.
7. Keep the downloaded file outside git (an encrypted or access-limited private location) until rights are decided. Do not attach it to the PR. Delete it on the owner's decision or keep it under the terms owner's rule.

Stop rules:
- HTTP 403 or 429 (or 401, 5xx, a challenge page): stop all steps at once, do not retry that day, record the status and time, and notify the design owner. Do not try another URL to "work around" it.
- Content type is HTML for a feed URL (a block or login page): record and stop.
- A `Retry-After` or similar header: record it and stop.
- Any request beyond the planned list: not allowed.

Result of the procedure is a result record (section 4) that a human commits only if it contains no copied content.

## 4. Result record template

Copy into a private note. Commit only the filled structural fields.

```
endpoint_result_record/v1
operator:            <name or handle>
decision_ref:        <link or id of the investigation-only decision>
machine:             <approved machine label, no IP>
requested_at_utc:    <timestamp>
url_requested:       <one of the three URLs>
redirect_target:     <none | URL>
http_status:         <number>
content_type:        <value>
byte_size:           <number>
sha256_of_body:      <hex>
etag:                <absent | present>      # value not needed
last_modified:       <absent | present>
cache_control:       <absent | value>
root_element:        <name>
first_level_elements: [<names only>]
item_element_name:   <name>
item_count:          <number>
item_child_elements: [<names only>]
guid_form:           <pattern>
date_element:        <name>
date_format:         <pattern>
category_element:    <absent | name>
next_page_link:      <absent | present>
stop_rule_hit:       <none | 403 | 429 | other>
body_stored_at:      <private location label, not a path in git>
notes:               <no copied content>
```

## 5. Page pagination and versionless Models updates (design inputs)

- Pagination mechanism is UNKNOWN. A human records it from the browser (URL pattern only) during the same single-read visit. The pipeline never follows pagination links on its own before the backfill design is approved (`backfill-design.md`).
- Versionless Models updates mean the update ID cannot rely on a version. Identity rules are in `dedupe-design.md`.

## 6. Unverified or not done

NOT_EXECUTED: any GET of the feeds, the registered `feed.xml`, `sitemap.xml`, per-product changelogs and the terms of kiro.dev. These need the human steps above.
