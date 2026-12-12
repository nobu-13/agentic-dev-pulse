# WP3 review response (round 1)

Review: `2026-wp3-review-v1` (verdict NEEDS_CHANGES) on commit 86e617f. Regression tests are in `tests/adp/test_adp_wp3_review_fixes.py`. Each test except the UTF-8 BOM one fails on 86e617f and passes now.

| # | Severity | Decision | Change |
|---|----------|----------|--------|
| 1 | Major | Fixed | `github_entries` gates on the source id, then fetches with the registry's own record (`registry_source`). Endpoints in the caller's dict are never used. A dict whose endpoints differ from the registry's is refused (`SOURCE_ENDPOINTS_MISMATCH`). A dict without a string `source_id` is refused instead of raising `KeyError`. The gate is not changed. |
| 2 | Major | Fixed | RSS and Atom entries keep the link fragment as `Entry.anchor`, so `…/log#a` and `…/log#b` get different entry keys, and a feed fragment matches an HTML anchor on the same page (D19 now holds for feeds). As a second guard, records that would share an id get the member refs added to the id hash, so two distinct records never publish the same id. |
| 3 | Minor | Fixed | The record id hashes the key of the first observation (first member in input order), not the strongest key. Adding a GUID entry later does not change the id. Callers must pass entries in first-seen order for ids to be stable across runs. |
| 4 | Minor | Fixed | Precedence: a reviewer decision on an edge is applied even when the edge was queued as a CONFLICT inside a group. SAME keeps those members together when the unresolved conflict lies outside them. DIFFERENT splits the edge. Any component that still contains a REVIEW or DIFFERENT pair is split fully. Before, such decisions were never read. |
| 5 | Minor | Fixed (intended behavior defined) | `Entry.ref` no longer includes the content hash. A decision about identity survives an edit of the text, and the edit is still reported as `CONTENT_UPDATE`. A change of GUID, URL, anchor, date, version or title still creates a new ref and a new question. |
| 6 | Minor | Fixed | `content_sha256` hashes plain text: markup is stripped and whitespace is collapsed, so RSS (HTML in description), Atom and HTML forms of one entry no longer look edited. Residual: a feed summary and a full page body of the same entry still differ in content and can show `CONTENT_UPDATE`. That is a real difference in the text we hold, and the flag does not affect merging. |
| 7 | Minor | Fixed (doc) | The code behavior is kept: a UTF-8 BOM is harmless and is accepted (the HTML path now decodes with `utf-8-sig`). `design.md` now says so. UTF-16 and invalid UTF-8 are still rejected. A test pins both. |

Not changed: version extraction from titles (INFERENCE, extra review items only).

Phase 0 and Phase 1 evidence, `data/` and the permission gate are unchanged. WP3 evidence files already in the ledger are unchanged; `verification-summary-r2.{json,md}` are new.
