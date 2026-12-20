# Backfill design (WP1.1)

Status: DESIGN_ONLY_NOT_APPROVED. Updates `../wp1/backfill-design.md`. No backfill is run. Nothing here is executed until the terms for the source are resolved (`terms-and-rights.md`, section 5) and a human approves the budget.

## 1. The inconsistency being resolved

WP1 set "1 request per source per run" for kiro.dev and also wanted multi-page historical backfill. One page per run cannot walk many pages, and a loop inside one run would break the cap. The cap and the backfill describe two different things and need different rules.

## 2. Two modes

| | Daily run | Backfill |
|---|---|---|
| Purpose | New updates | Historical entries |
| Request limit | 1 request per source per run (unchanged) | A separately approved fetch budget |
| Trigger | Scheduled task (after approval) | Explicit human start per session |
| Data source | latest feed or first page | pages of the changelog or feed pages, if allowed |
| Approval | source approval | source approval plus budget approval |

The daily cap is never raised to serve a backfill. The backfill budget is its own object.

## 3. Approved fetch budget

A human-approved record with fields: source_id, allowed endpoints (exact URLs or URL patterns), maximum pages in total, maximum requests per session, minimum delay between requests, maximum sessions, maximum entries to analyze per session (existing `max_updates_per_session` of 5 still applies to analysis), time window of entries wanted, approver, date, expiry, and the terms decision reference. Over-budget requests are refused by code, not by prompt. A request not named in the budget is refused. The default delay is set by the approver and is never below the rate that the rights holder allows.

## 4. Checkpoint

After each page the run writes a checkpoint (private run state, not raw content): budget id, session number, last page marker as a URL pattern, count of pages and requests used, entry keys seen (keys only), hash of each page body for change detection, timestamp, status. Raw bodies of unconfirmed-terms sources are not stored in git. The checkpoint is written before the next request. A page is counted when the request is sent, whether or not it succeeded.

## 5. Multi-session and resume

- A backfill spans sessions. Each session starts from the latest checkpoint and a fresh gate check (terms, `enabled`, robots, budget not expired).
- Resume after an interruption continues at the checkpoint page. A half-fetched page is requested again only if the budget has room, and it counts again.
- If page content changed between sessions (hash differs for a page already done), stop and flag. Entries that shifted pages are handled by entry key (`dedupe-design.md`), not by position, so a shift does not create duplicates.
- Entry keys already collected are skipped as UNCHANGED; the plan decides.
- The session cap of 3 per package and 5 analyzed updates per session still bound analysis. Fetching a page is not analysis, so fetch pages may run ahead of analysis only within the budget; analysis follows the existing plan and review rules.
- Oldest-first or newest-first: newest-first, so that the most useful entries arrive first and a stop leaves a contiguous recent window.

## 6. Stop conditions (all stop the whole backfill)

HTTP 403 or 429 (no retry in that session), `Retry-After` header, robots disallow, terms or permission change to UNCONFIRMED, budget exhausted or expired, hash mismatch on a pinned entry, a challenge page, unexpected content type, any request outside the budget. Status BLOCKED_ACCESS is recorded with time and the budget id. Restart needs a human decision.

## 7. Completeness statement

A backfill reports: pages fetched, entries found, earliest date reached, whether the last page was reached (a human-visible indicator such as no next page), and `COMPLETENESS: NOT_ASSERTED` unless an independent count supplied by a human matches. Reaching the end of a paginated list is evidence for the scope, not proof for the product (`completeness-design.md`).

## 8. Where the pages come from

Pagination is an UNKNOWN mechanism (`endpoint-investigation.md`). The budget lists exact URL patterns found by the human single-read. Following links from the page body is not allowed unless the pattern is in the budget. No crawling of other paths.

## 9. KiroCrew GitHub

Tags and releases use the existing planner with bounded API pages. The same checkpoint idea applies. H-1 (kiro.dev, UNAPPROVED) is not involved for repository metadata under its license (as WP1 recorded); GitHub rate limits still apply.

## 10. Status

NOT_EXECUTED. Gated by: terms resolved for Acquire and Process, WP2 gate, WP6 run state, human approval of the budget. WP8 holds the first window.
