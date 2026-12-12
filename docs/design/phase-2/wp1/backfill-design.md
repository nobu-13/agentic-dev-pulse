# Kiro backfill design

Status: DESIGN_ONLY_NOT_APPROVED. No backfill is run or approved by WP1. Existing `backfill` module assumes Git commits and CHANGELOG.md (VERIFIED), so Kiro needs an extension.

## Strategy by source type

- GitHub (KiroCrew): list tags and releases via the API in bounded pages, oldest-first windows, using the existing backfill planner. Requires no H-1.
- kiro.dev pages: manual window only. A human supplies the list of entry URLs (manual_registration fields already in registry: url, title, published_date, version). No automated pagination or crawling of the site.
- Feed: a feed shows only recent items. A feed alone is never a completeness proof. No claim "all history collected" is allowed from RSS only.

## Completeness statement

The report states: collected N entries, earliest date, source, method, and `COMPLETENESS: NOT_ASSERTED` unless a human supplies an independent list (for example a sitemap count they verified) and counts match.

## Stop conditions

- HTTP 403 or 429 on any request: stop immediately, no retry in the same run, record BLOCKED_ACCESS with the status and time, set the source `enabled` review trigger (HTTP_403/HTTP_429 are existing reeval triggers).
- Robots disallow the path, terms change, or permission becomes UNCONFIRMED: stop.
- More than the per-run request cap (1 per source per run for kiro.dev; backfill windows capped per approval).
- Hash mismatch on re-fetch of a pinned entry: stop and flag.

## Order and size

Newest first for day-to-day; backfill windows approved one at a time by a human with an explicit item cap. Analysis cap stays at `max_updates_per_session` (5) per session.

## Open

Maximum backfill window and whether pre-2025 entries exist: UNKNOWN.
