# WP7.2-A Collection and Update Detection Report

Status: implemented, synthetic only. H-1 UNAPPROVED. WP8 NOT_APPROVED. Nothing here approves, enables or fetches anything real.
Labels: VERIFIED (a test or command in this repo shows it), INFERENCE (reasoned, not shown), UNKNOWN, NOT_EXECUTED.

## 1. What was added

| Item | Where | Label |
|---|---|---|
| GitHub metadata collection (tags, release metadata, fixed path file metadata) on the synthetic pipeline | `src/adp/kiro_collect.py` `collect_github` | VERIFIED (`tests/adp/test_adp_wp72_collect.py`) |
| Request headers and `conditional=True` 304 mock on the synthetic transport | `src/adp/kiro_transport.py` (optional args only) | VERIFIED |
| Optional `headers` on `kiro_feed.request` | `src/adp/kiro_feed.py` | VERIFIED |
| Conditional GET with pin checks | `kiro_collect.fetch_conditional` | VERIFIED |
| Update detection and "no update, no agent run" | `kiro_collect.detect_updates` | VERIFIED |
| Collection trace file (hash, tamper, symlink, rerun) | `kiro_collect.build_trace/save_trace/load_trace` | VERIFIED |
| Allow list entry for the new module name | `tests/adp/test_adp_extensibility.py` (one line added, nothing weakened) | VERIFIED |

Reuse: `adapters.GitHubAdapter` (parsing, Link following, cap, scope), `kiro_html._PlanClient` pattern via `kiro_feed.request`, `kiro_dedupe.entry_key` and `classify`, `kiro_pinning` pins, `kiro_identity` map. The AI-DLC `GhApiClient` is not imported or called (VERIFIED by a source test). Release notes, README and implementation bodies are never read: the adapter reads names, shas, dates and flags only (VERIFIED: a fixture with a `body` field leaves no trace in entries or fingerprints).

## 2. Pagination and stop control

`complete` is true only when the adapter scope is `COMPLETE_HISTORY` or `INCREMENTAL_REACHED_KNOWN` and no stop occurred.

| Case | Result | Label |
|---|---|---|
| Three pages | complete, 3 requests in order | VERIFIED |
| 403 or 429 on page 2 | stop, no retry, `complete=False`, resume record with Retry-After time | VERIFIED |
| 403 without Retry-After | stop, resume time UNKNOWN, resume refused unless a human sets `allow_unknown_time` | VERIFIED |
| `x-ratelimit-remaining: 0` with a next page | stop `RATE_LIMIT_EXHAUSTED` | VERIFIED |
| Link to another host, http, another repo, another endpoint | stop `BAD_NEXT_LINK` or `NEXT_LINK_OUTSIDE_ENDPOINT` after one request | VERIFIED |
| Repeated page URL | stop `CYCLIC_PAGINATION` | VERIFIED |
| Request cap (`max_requests_per_run`) | stop `REQUEST_BUDGET_EXCEEDED` | VERIFIED |
| `max_pages` reached | scope `LIMITED`, not complete | VERIFIED |
| Endpoint not in the registry | refused before the transport is touched | VERIFIED |
| Permission evidence removed after page 1 | stop on page 2, one request made | VERIFIED |
| Gate denied at start | `AdapterError SOURCE_NOT_ALLOWED`, zero requests (a refusal, not a collection) | VERIFIED |
| Timeout | stop `TRANSPORT_TIMEOUTERROR` | VERIFIED |
| Redirect, missing or wrong content type, oversize body, invalid JSON, wrong shape | stop with a named code | VERIFIED |

Resume restarts from the first page because the existing adapter keeps no page cursor. It is refused before the Retry-After time (`RESUME_TOO_EARLY`), for another source (`RESUME_MISMATCH`), and when the time is unknown. A resumed run merged with the stopped one gives the same keys as one uninterrupted run (VERIFIED). A cursor based resume would save requests; that is NOT_EXECUTED and not needed for correctness (INFERENCE).

Synthetic Link headers use the host string `api.github.com` because `adapters.next_link` only accepts that host. The string is parsed, never resolved or contacted (VERIFIED: sockets are patched to fail in the tests). Tag URLs built by the adapter use `github.com` the same way. Owner and repo names are fictional (`example-org`).

## 3. Conditional GET

Pins are keyed by URL. Relative API paths get the reserved label host `https://github-api.example/` (never requested). Conditional requests apply to single document endpoints (file metadata), not to paginated lists, because page 1 validators say nothing about the link chain (INFERENCE).

A 304 is reused only when all hold: the pin passes `verify_pin`, belongs to this source and URL, carries a validator that was sent, the 304 has no body, a validator in the 304 does not contradict the pin (a validator the pin lacks also counts), and the cached body hashes to the pin. Each failure has its own code and is VERIFIED: `UNSOLICITED_304`, `PIN_INVALID`, `PIN_MISMATCH`, `NOT_MODIFIED_WITH_BODY`, `PIN_MISMATCH_ON_304`, `CACHED_BODY_MISMATCH`. Inside `collect_github` any of these stops the collection (`complete=False`).

## 4. Update detection

Existing decision names are reused: `NEW`, `UNCHANGED`, `CONTENT_UPDATE` (as in `kiro_dryrun`). Added because the feature needs them: `METADATA_CHANGED`, `DUPLICATE`, `IDENTITY_AMBIGUOUS`, and the report state `COLLECTION_INCOMPLETE`. `UPDATED` and `CONTENT_CHANGED` are not added: `CONTENT_UPDATE` already means that, and `kiro_pinning` already has `CONTENT_CHANGED` for pins.

| Status | Rule |
|---|---|
| NEW | key not in prior |
| UNCHANGED | same fingerprints and title hash |
| CONTENT_UPDATE | moved tag commit, changed file hash, or changed title |
| METADATA_CHANGED | release flags or date changed, or a new kind for a known key |
| DUPLICATE | the same key and kind seen twice with one fingerprint (only reported when nothing else changed) |
| IDENTITY_AMBIGUOUS | same key and kind with two fingerprints, or the review queue holds the ref. Never merged, not recorded in `next_prior` |

Report outcome: `COLLECTION_INCOMPLETE` whenever `complete` is false (never `NO_UPDATES`), else `UPDATES`, `IDENTITY_AMBIGUOUS`, `METADATA_CHANGED` or `NO_UPDATES`. `agents_required` is true only for NEW or CONTENT_UPDATE, so a rerun with no change makes no Agent A/B request (VERIFIED). `next_prior` never drops a key, so a partial collection cannot make a record vanish (VERIFIED). Arrival order does not change the report (VERIFIED).

## 5. Transport contract on the mock

Exact endpoint (VERIFIED), content type (VERIFIED), size cap (VERIFIED), timeout (VERIFIED), redirect refusal (VERIFIED), 403/429 stop (VERIFIED), request cap (VERIFIED), permission re-evaluation on every request (VERIFIED), reserved fixture hosts only (VERIFIED). A real transport, DNS or TLS: NOT_EXECUTED and out of scope.

## 6. Limits and UNKNOWN

- UNKNOWN: real GitHub response headers, real rate limit behaviour, real ETag support for these endpoints.
- Detection compares against a caller supplied `prior`. Persisting it is not implemented here (NOT_EXECUTED).
- METADATA_CHANGED does not start an agent run. Whether it should is a human decision (UNKNOWN).
