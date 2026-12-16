# Real transport design (Phase 2 Integration Readiness, WP8 preparation)

Status: DESIGN ONLY. NOT IMPLEMENTED. NOT APPROVED. NOT EXECUTED. H-1 UNAPPROVED. WP8 NOT APPROVED.

This document proposes how a real network transport for the Kiro pipeline could be built, approved and tested. It changes no code, enables no source, sends no request and approves nothing. No real source, no kiro.dev page and no network endpoint was contacted to write it. A human decision is required before any part of it is implemented, and H-1 must be approved before any real request is sent.

Baseline: branch `feat/phase2-kiro-information-pipeline`, HEAD `c22d28e`.

## 0. Labels

| Label | Meaning |
|---|---|
| VERIFIED | Read in the code at `c22d28e`, or observed in a local synthetic probe or test run described in section 0.1 |
| INFERENCE | Follows from the code or the docs but was not run |
| UNKNOWN | Cannot be decided from the repository; needs a human or an external fact |
| NOT_EXECUTED | A test or action that is designed here and has not been run |

### 0.1 What was run to establish current behaviour

- `python3 -m pytest -q tests/adp/test_adp_wp71_e2e.py tests/adp/test_adp_wp71_permission.py tests/adp/test_adp_wp3_adapters.py tests/adp/test_adp_wp3_review_fixes.py tests/adp/test_adp_wp6_backfill.py`: 265 passed (VERIFIED). The full suite was not re-run here.
- Probe A: `adp.kiro_dryrun.run_dry("tests/adp/fixtures/kiro_synthetic/e2e", <tempfile.mkdtemp()>, now=2026-12-09T00:00:00Z, run_id="probe-1")`, three times. The first run was unchanged. The second ran with `kiro_scope.run_gate_scoped` monkeypatched in the probe process to return verdict `PASS`, and the third with it patched to return `BLOCK`. Results in section 8.1.
- Probe B: `kiro_html.github_entries` with the test registry helper (`tests/adp/test_adp_wp71_permission.py::source("syn-tags")`, endpoint `repos/example-org/example-repo-0/tags`) and synthetic transports that script pagination, a 403 on page 2, `X-RateLimit-Remaining: 0`, gate revocation between pages and a cross-host `Link`. Results in section 7.1.
- Probe C: `kiro_feed.request` with URL variants of an allowed absolute endpoint, and `kiro_feed.response_body` with statuses 301 and 304.

All probe output went under `tempfile.gettempdir()`. `git status --short` was empty after every probe.

## 1. Current state of the transport boundary

| # | Fact | Label | Where |
|---|---|---|---|
| S1 | Only `SyntheticTransport` objects issued by `synthetic_transport(...)` are accepted, checked by object identity in a private issue table (`_ISSUED`). Functions, subclasses, proxies, copies and `__new__` objects are refused | VERIFIED | `src/adp/kiro_transport.py` `require_synthetic`, lines 214-233 |
| S2 | Every fixture and request URL must be on a reserved host (`*.example`, `*.invalid`, `*.test`, `example.com/net/org`) or match `repos/example*/...`. Userinfo, backslash, IP literals and `localhost` are refused. Host matching lower-cases the host | VERIFIED | `kiro_transport.reserved_target`, lines 58-78 |
| S3 | `kiro_transport` imports no network module. A test pins this | VERIFIED | `tests/adp/test_adp_wp71_permission.py::test_transport_module_imports_no_network_module` (line 536) |
| S4 | `kiro_feed.request` is the only path from a Kiro adapter to a transport. Before the transport is called it requires an issued `AcquirePlan`, the same registry object, a live ACQUIRE `PERMITTED`, an unchanged registry record (fingerprint), `require_synthetic`, and a URL in the plan endpoints | VERIFIED | `src/adp/kiro_feed.py` `check_plan` and `request`, lines 302-321 |
| S5 | Endpoint matching: an absolute URL must equal an endpoint string exactly. A relative GitHub key is compared without its query string, so any query (`?page=N`, `?per_page=100`) is accepted on an allowed path | VERIFIED (probe C: `?x=1`, upper case, userinfo and `#f` on an absolute endpoint are all refused `TARGET_NOT_IN_ENDPOINTS`) | `kiro_feed._path_only`, `request` |
| S6 | Transport call signature is `t(url)` / `t.get(endpoint)`. There is no way to pass request headers, so conditional GET (`If-None-Match`) cannot be sent although `kiro_pinning.conditional_headers` builds the headers | VERIFIED | `kiro_transport.SyntheticTransport.__call__`; `src/adp/kiro_pinning.py` lines 118-125 |
| S7 | No redirect is followed. A 3xx is an `HTTP_ERROR` in `response_body`, `FAILED HTTP_3xx` in the dry run and in `kiro_backfill` | VERIFIED (probe C: 301 gives `HTTP_ERROR HTTP_301`) | `kiro_feed.response_body`; `kiro_dryrun._fetch`; `kiro_backfill._fetch_page` |
| S8 | 304 Not Modified is treated as an error (`HTTP_ERROR HTTP_304`) | VERIFIED (probe C) | `kiro_feed.response_body` |
| S9 | The size cap (`MAX_BYTES` = 1 MiB) is checked by `check_input` after the full body is in memory. There is no streaming cut-off, no Content-Length check and no decompression handling | VERIFIED | `kiro_feed.check_input`, lines 103-114 |
| S10 | No Content-Type check exists in any Kiro module or in `adapters.py` | VERIFIED (grep for `content-type`, case-insensitive, finds nothing in `src/adp/kiro_*.py` and `adapters.py`) | |
| S11 | No timeout is defined in the Kiro path. `TimeoutError` raised by a transport is retried up to `max_retries` | VERIFIED | `kiro_backfill._fetch_page`; `kiro_dryrun._fetch` |
| S12 | 403 and 429 stop without retry, with `retry_after` and `blocked_at` kept in the state block, in both `kiro_backfill` and the dry run. `parse_retry_after` follows RFC 9110 and fails closed | VERIFIED | `kiro_backfill._fetch_page` line ~370, `parse_retry_after`; `kiro_dryrun._fetch` |
| S13 | `kiro_backfill` calls the ACQUIRE gate and `require_synthetic` again before every request (per attempt, retries included). It does not go through `kiro_feed.request` / `check_plan`; it uses `acquire` plus `endpoints_of` | VERIFIED | `kiro_backfill._fetch_page` |
| S14 | Budget approval: `kiro_approval.verify_budget_approval` binds an approval record to the budget digest and to a digest of the ACQUIRE permission state and evidence. It is a label check, not a signature | VERIFIED | `src/adp/kiro_approval.py` |
| S15 | The registry ACQUIRE evidence record has no URL list. Schema fields: `basis`, `scope` (stage names), `confirmed_at`, `expires_at`, `revoked`, `revoked_at`. Endpoints live only in `source.endpoints` | VERIFIED | `schemas/sources.schema.json` `evidence_record`, lines 21-32 |
| S16 | Real Kiro registry entries: all `enabled: false`, none has `permission_evidence`. `kiro-changelog-feed`, `kiro-changelog-page`, `kiro-blog-feed` and `kiro-crew-release-notes` are `CONDITIONAL` with all four stages `UNCONFIRMED`. `kiro-docs`, `kiro-github-issues` and `kiro-github-other` are `EXCLUDED`. `kiro-crew-git-tags`, `kiro-crew-release-meta` and `kiro-crew-git-files` are `ELIGIBLE` with ACQUIRE/PROCESS/PUBLISH `GRANTED`, but they are disabled and have no evidence, so the gate refuses them (`SOURCE_DISABLED` first) | VERIFIED | `sources.json` (read with a Python one-liner) |
| S17 | The AI-DLC GitHub client `adapters.GhApiClient` runs `gh api --method GET [-i] <path>` through `subprocess.run(..., timeout=60)`. It uses the ambient `gh` credentials and paces requests with `min_interval_s` | VERIFIED | `src/adp/adapters.py` lines 239-298 |
| S18 | `kiro_html` imports `adapters`, which imports `subprocess`. Network-capable code is therefore reachable from a Kiro module by import, although no Kiro path calls `GhApiClient` | VERIFIED (imports); INFERENCE (no Kiro call site, from grep of `GhApiClient` usage) | `src/adp/kiro_html.py` line 12; `adapters.py` line 9 |
| S19 | Other modules with network imports: `approval_check.py` (`urllib.request`, `subprocess`), `inventory.py` (`urllib.request`), `evidence_guard.py` (`subprocess`). They are AI-DLC or tooling modules | VERIFIED | grep of `src/adp/*.py` |

## 2. Design principles

1. Fail closed. Every unknown is a refusal with a stable code. A refusal is recorded and never turned into success.
2. One door. All real network I/O lives in one new module (proposed name `src/adp/kiro_net.py`). Everything else stays network-free and is statically checked.
3. The gate decides per request. Nothing about a permission is cached across requests, pages or redirects.
4. The synthetic path is not weakened. `require_synthetic` keeps its current meaning and its current tests. The dry run keeps calling `require_synthetic` only and can never accept a real transport.
5. Approval is bound to what was approved: the transport code digest, the allowlist digest, the budget digest and the ACQUIRE evidence digest. Changing any of them invalidates the approval.
6. The real transport is GET only, unauthenticated by default, with no cookies and no automatic redirects.

## 3. Controls

Each control lists the requirement, the proposed mechanism and the stable refusal codes. The codes are proposals (prefix `NET_`). The tests are in section 5.

### C1. Strict endpoint allowlist and URL canonicalisation

Requirement. A request goes out only to a URL that exactly matches an allowed endpoint in scheme, host, port and path, after a single canonical form is computed. There are no wildcards, no prefix matches and no "same host" rule.

Source of the allowlist. Today endpoints come from `source.endpoints` and the ACQUIRE evidence has no URL list (S15). Proposal: add an optional `endpoints` array to the ACQUIRE `evidence_record` (reviewed schema change). The real transport's allowlist for a source is then the intersection of `source.endpoints` and `permission_evidence.ACQUIRE.endpoints`. An empty intersection is a refusal (`NET_ALLOWLIST_EMPTY`). Because `kiro_approval.permission_evidence_ref` already hashes the whole ACQUIRE evidence record, the URL list becomes part of the approved evidence digest without further code. This needs a human decision (D3 in section 9).

Canonicalisation. One function `canonical_target(url)` returns `(scheme, host, port, path, query)` or raises. Applied both to allowlist entries (when the transport is constructed) and to every request URL and every redirect `Location`:

| Input property | Rule | Code |
|---|---|---|
| Scheme | Must be exactly `https` after lower-casing. `http` is refused (no upgrade, no downgrade) | `NET_SCHEME_NOT_HTTPS` |
| Userinfo | Any `@` in the authority is refused | `NET_USERINFO` |
| Host case | Lower-cased | |
| Trailing dot | `kiro.dev.` is refused, not stripped. Stripping would make two spellings equal; refusing is simpler and fails closed | `NET_HOST_TRAILING_DOT` |
| IDN / Unicode host | Any non-ASCII host is refused. A host that contains an `xn--` label is accepted only when that exact A-label is in the allowlist (no IDNA conversion is done by the transport, so no IDNA2003/2008 difference can matter) | `NET_HOST_NOT_ASCII` |
| IP literal | IPv4 dotted, decimal, octal or hex forms and any `[...]` IPv6 literal are refused | `NET_HOST_IP_LITERAL` |
| Port | Absent means 443. An explicit `:443` is normalised to absent. Any other port must be in the allowlist entry explicitly | `NET_PORT_NOT_ALLOWED` |
| Path percent-encoding | Decode only unreserved characters (`A-Z a-z 0-9 - . _ ~`), upper-case the remaining hex digits (RFC 3986 section 6.2.2). Refuse encoded `/` (`%2F`), encoded `\`, `%00`, any decoded control character, and any `.` or `..` segment, literal or encoded | `NET_PATH_INVALID` |
| Empty path | `""` becomes `/` | |
| Backslash, whitespace, control characters anywhere | Refused | `NET_URL_INVALID` |
| Query | Must equal the allowlist entry's query exactly. Exception for GitHub API endpoints: only the keys `per_page` and `page` with decimal values are allowed in addition (section 7) | `NET_QUERY_NOT_ALLOWED` |
| Fragment | Stripped before sending. Never part of the match | |

Match. Canonical request tuple equals a canonical allowlist tuple. Otherwise `NET_TARGET_NOT_ALLOWED`. This check runs inside the real transport, in addition to `kiro_feed.request`'s `TARGET_NOT_IN_ENDPOINTS` (defence in depth). The existing absolute-URL exact string match in `request` (S5) stays.

### C2. Redirects

Requirement. No automatic redirect. A redirect is followed only when its target passes the same checks as an original request.

Mechanism.

- The HTTP client is configured with redirects off. A 301, 302, 303, 307 or 308 response returns to `kiro_net`, which reads `Location`.
- The `Location` is resolved against the request URL, canonicalised (C1) and must exactly match an allowed endpoint of the same source. Then the ACQUIRE gate and `check_plan` run again (C8), the budget is charged one request (C3), and only then is the new request sent.
- Cross-host redirects are refused, even when the other host is in the allowlist of another source (`NET_REDIRECT_CROSS_HOST`). A redirect to `http` is refused (`NET_SCHEME_NOT_HTTPS`).
- Maximum hops: 2 per original request (`NET_REDIRECT_LIMIT`). A loop (a canonical URL seen twice in one chain) is refused (`NET_REDIRECT_LOOP`).
- 303 is refused, because the transport only sends GET and a 303 has no meaning for it (`NET_REDIRECT_STATUS`). 300 and 305 are refused.
- A redirect that is refused stops the source with status `FAILED`, records the full chain in the request log (C11), and is never retried.

Recommendation: a permanent redirect (301, 308) on a real source is a signal that the registry endpoint is stale. It should stop the run and ask a human to update the registry, rather than be followed every run. Proposed default: follow 307 only; refuse 301, 302 and 308 with `NET_REDIRECT_REVIEW_REQUIRED` so a human updates `sources.json`. This is the stricter option and needs a decision (D5).

### C3. Request limits

| Level | Limit | Where it comes from | Enforced in |
|---|---|---|---|
| Per request chain | 1 request + at most 2 redirect hops; every hop counts as a request | this design | `kiro_net` |
| Per source per session | `budget.max_requests_per_session` | approved budget (`kiro_backfill.BUDGET_FIELDS`) | `kiro_backfill._fetch_page`, dry run `_fetch` (existing, VERIFIED) |
| Per source per backfill | `budget.max_requests_total`, `budget.max_sessions` | approved budget | existing (VERIFIED) |
| Per source per run (incremental) | `source.rate_limit.self_imposed.max_requests_per_run` (1 for the Kiro feeds and pages, 30 for GitHub entries) | registry | `adapters.EndpointGuard` for GitHub (VERIFIED); proposed for feed and HTML in `kiro_net` |
| Spacing | `max(budget.min_delay_seconds, source.rate_limit.self_imposed.min_interval_s)` between any two requests to the same host, redirects included | budget and registry | `kiro_net` with an injectable clock (the dry run does not apply it today: VERIFIED, docstring "Known limits") |
| Process-wide hard ceiling | 100 requests per process lifetime regardless of budgets | this design, a safety cap like `BUDGET_LIMITS` | `kiro_net` counter |

Every limit is checked before the request is sent and a refused request is never counted. The transport approval (C9) records the budget ids it may serve; a request under a budget id not in the approval is refused (`NET_BUDGET_NOT_APPROVED`).

### C4. Timeouts

| Timeout | Proposed value | Behaviour |
|---|---|---|
| DNS resolution | 5 s | `TimeoutError` |
| Connect (TCP + TLS handshake) | 5 s | `TimeoutError` |
| Read (gap between bytes) | 10 s | `TimeoutError` |
| Total per request, including body | 30 s (wall clock deadline checked while streaming) | `TimeoutError`, partial body discarded |
| Total per session | `batch_size` x 30 s x (1 + `max_retries`) + spacing | session stops `FAILED TIMEOUT` |

`TimeoutError` keeps the existing retry semantics (`max_retries`, every attempt counted and gated). The values are proposals and are UNKNOWN against the real sources' behaviour.

### C5. Response size cap

- The cap per response is `MAX_BYTES` (1 MiB) unless the source record sets a lower value. A higher value is not possible without a code change.
- Streaming cut-off: the body is read in chunks of at most 64 KiB and the transport stops reading and closes the connection as soon as `received > cap` (`NET_BODY_TOO_LARGE`). The partial body is discarded and never parsed or stored.
- Content-Length: if present and greater than the cap, refuse before reading the body. If present and the body ends before or runs past it, refuse (`NET_LENGTH_MISMATCH`). A missing Content-Length is allowed, but the streaming cap still applies.
- Compression: send `Accept-Encoding: identity`. Any `Content-Encoding` other than absent or `identity` is refused (`NET_ENCODING_NOT_ALLOWED`). This removes the compression-bomb surface entirely. If a source only serves gzip (UNKNOWN), a later reviewed change could allow gzip with a streaming decompressor whose decompressed output has the same cap and a ratio limit (decompressed/compressed > 20 refused). That is not part of this design.
- `Transfer-Encoding: chunked` is accepted; the cap counts decoded bytes.
- The existing `check_input` (UTF-8 only, no BOM other than UTF-8) still runs on the accepted body.

### C6. Content-Type per source method

| Registry `method` | Accepted media types (parameters ignored except `charset`) | `charset` |
|---|---|---|
| `OFFICIAL_FEED` | `application/rss+xml`, `application/atom+xml`, `application/xml`, `text/xml` | absent or `utf-8` |
| `PERMITTED_WEB` | `text/html` | absent or `utf-8` |
| `GITHUB_API` | `application/json` (GitHub also sends `application/vnd.github+json`; accept both) | absent or `utf-8` |

A missing Content-Type, another type, or another charset is refused (`NET_CONTENT_TYPE`). Sniffing is never done. The parser is chosen by `method`, not by the response type (the dry run already does this with `METHOD_PARSER`, VERIFIED). Whether the real sources send these exact types is UNKNOWN; the check can only be tuned after H-1 and a human-performed single GET (pilot phase P1).

### C7. 403 and 429 stop

Reuse the `kiro_backfill` semantics without change:

- 403 and 429 are never retried. The session stops `BLOCKED_ACCESS` with `url`, `status`, raw `retry_after` and `blocked_at` in the state block. `acknowledge_block` enforces the same-UTC-day rule and `parse_retry_after` (RFC 9110, invalid means far future).
- The block applies per source and also stops every other source of the same host for the rest of the process (one host-level flag in `kiro_net`), because a 403 or 429 is a statement about the client, not about one URL.
- For GitHub: a 403 with `X-RateLimit-Remaining: 0` is the primary limit, a 403 or 429 with `Retry-After` is the secondary limit. Both are `BLOCKED_ACCESS`; the distinction is recorded, not acted on (section 7.4).
- 401 and 407 are `FAILED` with `NET_AUTH_REQUIRED` and are never retried; the transport never answers an authentication challenge.
- 5xx keep the existing retry rule (`RETRYABLE_STATUS`, `max_retries`).

### C8. Stop on permission revocation

- Before every request, every redirect hop and every page: `kiro_feed.check_plan` (issued plan, same registry object, live ACQUIRE `PERMITTED`, record fingerprint unchanged) and the transport approval check (C9: approval not expired, transport digest unchanged, ACQUIRE evidence digest unchanged). This is already true for one request and for GitHub pages through `_PlanClient` (VERIFIED in probe B: revocation or `enabled: false` between pages refuses the second page before the transport is called). The new parts are redirect hops and the transport approval check.
- The registry must be re-read from disk before each request in a real run, not only re-resolved from the same in-memory object, so that an operator who edits `sources.json` to revoke during a session is seen. Proposal: the real-run entry point passes a path, which `_resolve_registry` already loads each time (INFERENCE from `kiro_feed._resolve_registry` with a path argument; a path is loaded on every call).
- An operator stop file (proposal: `<kiro state root>/STOP`) is checked at the same points. Its presence stops the session `BLOCKED_GATE NET_OPERATOR_STOP`.
- Mid-stream revocation: the gate and the stop file are re-checked between body chunks at most every 1 s or every 64 KiB, whichever comes first. A revocation seen during a body read aborts the read, discards the partial body and stops the session `BLOCKED_GATE`. A revocation that happens after the last chunk is read but before the body is accepted is caught by a final check before `_accept` / parse. Bytes already received from a revoked source are discarded and never stored.
- After any `BLOCKED_GATE`, the next session re-verifies the budget approval and the transport approval from the start (existing behaviour for the budget: VERIFIED).

### C9. How a real transport is approved and registered

Requirements.

- No configuration flag, environment variable, attribute (`simulated`) or parameter can make a transport real or accepted. Acceptance is decided only by code that was reviewed and by an approval record bound to that code.
- The synthetic path keeps exactly its current guarantees and tests.

Mechanism.

1. New module `src/adp/kiro_net.py`, the only module that may import network code (C10). It defines `RealTransport` (`__slots__`, read only, not copyable, not picklable, subclassing refused, like `SyntheticTransport`) and a factory `real_transport(approval, registry, now)`. The factory is the only constructor (private key object) and records issued objects in its own issue table `_ISSUED_REAL`, separate from `kiro_transport._ISSUED`.
2. Transport approval record, new schema `adp-kiro-transport-approval/v1` (proposed fields):

   | Field | Meaning |
   |---|---|
   | `approval_id` | id |
   | `h1_decision_ref` | reference to the recorded H-1 decision (path and commit of the human-written record) |
   | `transport_module` | `adp.kiro_net` |
   | `transport_digest` | sha256 of the bytes of `src/adp/kiro_net.py` and of the pinned HTTP client version (section C10) at the reviewed commit |
   | `review_ref` | PR number and merge commit of the reviewed change |
   | `allowlist_digest` | sha256 of the canonical allowlist (C1) per source |
   | `budget_ids` | budgets this transport may serve |
   | `source_ids` | sources this transport may contact |
   | `approved_by`, `approved_at`, `expires_on` | human; `approved_by` must differ from the PR author and from every budget `approver` (same label rule as `APPROVAL_SELF_ATTESTED`) |
   | `permission_evidence_refs` | `kiro_approval.permission_evidence_ref` per source |

   The factory recomputes `transport_digest` from the file on disk at construction and on every request (cheap: one file hash, cached by mtime and size and re-hashed when they change). A mismatch refuses (`NET_TRANSPORT_DIGEST_MISMATCH`).
3. The record is not a signature (same limit as `kiro_approval`, S14). Options for stronger binding, for a human decision (D2): (a) the record is accepted only from a path in the repository at a commit whose merge was approved by the human owner under the `main-human-gate` ruleset; (b) the owner signs the approval commit or a tag (GPG or SSH signature) and `kiro_net` verifies it with a pinned public key. (a) needs no key management and fits the current repository governance; (b) is stronger against a local writer. Recommendation: (a) now, (b) before any Scheduled Task registration.
4. Acceptance function. Add `kiro_transport.require_approved_transport(transport, *, mode, approval=None, registry=None, now=None)`:
   - `mode="SYNTHETIC"`: identical to `require_synthetic(transport)`; returns the same object. Used by the dry run and all existing tests.
   - `mode="REAL"`: `require_synthetic` must fail (a synthetic transport is never accepted as real), then `kiro_net.require_real(transport, approval, registry, now)` must pass: issued object, approval valid and not expired, digests equal, source and budget listed.
   - Any other mode is refused. `mode` is a required keyword with no default.
   - `kiro_transport` does not import `kiro_net` at module load; `require_approved_transport` imports it lazily only when `mode="REAL"`, so the existing static test that `kiro_transport` imports no network module (S3) stays valid.
5. Call sites. `kiro_feed.request`, `kiro_backfill.run_backfill` / `_fetch_page` and `kiro_html.github_entries` receive the mode explicitly from their caller. `kiro_dryrun` passes `mode="SYNTHETIC"` as a constant and keeps `require_synthetic` checks unchanged (a test asserts the dry run module source contains no `"REAL"` mode). There is no `adp.cli` subcommand for a real run until WP8 decides one.
6. `simulated` is no longer read anywhere. The `simulated` property stays on `SyntheticTransport` for compatibility, but no code decides on it (it is already only informational: VERIFIED, `kiro_backfill` uses `require_synthetic`). `RealTransport` has no `simulated` attribute.

### C10. Network boundary

- Static rule. Only `src/adp/kiro_net.py` may import `socket`, `ssl`, `http`, `urllib.request`, `urllib3`, `requests`, `httpx`, `aiohttp`, `asyncio`, `selectors`, `socketserver`, `subprocess` or `ftplib`/`smtplib`/`poplib`/`imaplib`/`telnetlib`/`xmlrpc` (`kiro_transport.NETWORK_MODULES`). `urllib.parse` stays allowed everywhere. A new AST test parses every `src/adp/kiro_*.py` and fails on any other module importing these names, directly or through `importlib`/`__import__` string literals.
- Transitive reach. `kiro_html` imports `adapters`, which imports `subprocess` (S18). Proposal: move the pure GitHub parsing (`next_link`, `rebase_next`, `resume_info`, `GitHubAdapter`, `EndpointGuard`) into a module without `subprocess`, or add a test that the Kiro import graph reaches `subprocess` only via `adapters.GhApiClient` and that no Kiro module references `GhApiClient`. The second option changes no AI-DLC code and is recommended for WP8 (Phase 1.1 conflict risk, see the conflict matrix).
- Runtime check. A test runs every Kiro module in a subprocess with `socket.socket`, `socket.create_connection`, `socket.getaddrinfo` and `subprocess.Popen` replaced by functions that raise, then runs the synthetic suite (the existing `no_network` fixture in `tests/adp/test_adp_wp71_permission.py` line 47 is the model).
- Egress allowlist at runner level (outside Python, INFERENCE that the runner supports it, UNKNOWN for the chosen runner): the host that runs a real session allows outbound TCP 443 only to the resolved addresses of the approved hosts, and DNS only to the configured resolver. This is a second, independent boundary in case the Python checks are bypassed in-process (permission-boundary-report section 8 residual risk).
- DNS rebinding and resolve-then-connect pinning. `kiro_net` resolves the host once per request chain, refuses any address that is loopback, private (RFC 1918, RFC 4193), link-local, multicast, unspecified, CGNAT (100.64/10), or IPv4-mapped forms of those (`NET_ADDRESS_NOT_PUBLIC`), then connects to that exact address with SNI and `Host` set to the allowlisted name. The certificate must validate for the allowlisted name. Redirect hops on the same host reuse the pinned address set.
- Proxies. Environment proxy variables (`HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, `NO_PROXY`, lower-case forms) are ignored. If a proxy is ever required it is a reviewed constant in `kiro_net`, included in `transport_digest`.
- TLS. Verification is mandatory: system trust store or a pinned CA bundle (decision D6), hostname check on, TLS 1.2 minimum. There is no parameter to disable verification. A certificate error is `FAILED NET_TLS` and never retried.
- Cookies and authentication. No cookie jar; `Set-Cookie` is ignored and logged by name only. No `Authorization` header, no netrc, no `gh` credentials. GitHub unauthenticated access has a 60 requests per hour primary limit (registry `rate_limit.documented` text for the synthetic GitHub source, VERIFIED in probe B output); if a token is needed it is a separate human decision (D7) with its own least-privilege, read-only, public-repo scope.
- Request headers are a fixed set: `User-Agent` (a reviewed constant naming the project and a contact URL), `Accept` per method (C6), `Accept-Encoding: identity`, and conditional headers from `kiro_pinning.conditional_headers` (C11, section 7.5). No other header can be passed.
- Library. Proposal: Python standard library `http.client` with an explicit `ssl.SSLContext`, because it gives direct control of redirects, address pinning and streaming without a new dependency. A third-party client (for example `urllib3`) would need a dependency review and pinning. Decision D8.

### C11. Execution evidence

Per request, `kiro_net` appends one JSON line to a request log:

| Field | Content |
|---|---|
| `request_id` | run id + sequence |
| `source_id`, `budget_id`, `transport_approval_id`, `budget_approval_id` | ids |
| `gate_decisions` | ACQUIRE decision code and `check_plan` result for this request, and the time they were taken |
| `url`, `final_url`, `redirect_chain` | canonical URLs |
| `resolved_address` | the pinned IP |
| `status` | HTTP status |
| `headers` | subset only: `content-type`, `content-length`, `content-encoding`, `etag`, `last-modified`, `retry-after`, `x-ratelimit-limit`, `x-ratelimit-remaining`, `x-ratelimit-reset`, `x-ratelimit-resource`, `location`, and the names (not values) of any `set-cookie` |
| `bytes`, `body_sha256` | byte count and sha256 of the accepted body (or of the discarded partial body, marked `discarded`) |
| `timing` | DNS, connect, first byte, total (ms) |
| `outcome` | `ACCEPTED` or the refusal code |

Storage. The log and any fetched body live only under the Kiro state root (`kiro-` prefix, outside `data/`, `docs/evidence/` and the AI-DLC tree), for example `<state root>/requests/<run_id>.jsonl` and the existing `bodies/<sha256>.body`. Nothing goes to `docs/evidence/` until a human reviews it. What may then be committed to `docs/evidence/phase-2/wp8/` is the request log without bodies, plus hashes. No body of a real source is ever committed; quoted text in published views follows the existing quote policy (at most 200 characters per anchor, `quote.limit` LOCKED_BLOCK in `src/adp/gate.py`). Bodies are kept only as long as the rights basis allows (UNKNOWN, rollback-plan section 6).

## 4. Threat model

| # | Threat | Control | Residual risk |
|---|---|---|---|
| T1 | A request goes to an unapproved host or path (bug, typo, injected registry edit) | C1 allowlist from registry and ACQUIRE evidence; `request` endpoint check; approval `allowlist_digest`; runner egress allowlist | A reviewed but wrong registry entry is approved by a human |
| T2 | URL confusion (case, trailing dot, IDN homograph, userinfo, IP literal, `%2F`, `..`) makes a URL pass the check but reach another target | C1 canonicalisation with refusals | Parser differential between `canonical_target` and the HTTP library; mitigated by sending the canonical form we computed and pinning the address |
| T3 | Redirect to another host, to `http`, or to an internal address (SSRF) | C2 no automatic redirects, re-validation, cross-host refusal, max 2 hops; C10 public-address check | None known beyond T2 |
| T4 | DNS rebinding: name resolves to a public address at check time and to an internal one at connect time | C10 resolve once, check, connect to that address | Resolver compromise; mitigated by runner egress allowlist |
| T5 | Oversized body, Content-Length lie, compression bomb exhausts memory or disk | C5 streaming cap, length check, `identity` only | None for identity; gzip would need its own review |
| T6 | Slowloris or hung server blocks the run | C4 connect, read, total timeouts | Scheduled run duration is bounded only by C3 and C4 |
| T7 | Wrong content parsed as a feed (error page, HTML login page, JSON error) | C6 Content-Type per method, existing parser shape checks | A source that labels types wrongly is refused (false refusal is acceptable) |
| T8 | Rate limit ignored, source blocks the project or the rights holder objects | C3 limits, C7 403/429 stop with Retry-After, host-level stop | Unknown real limits; budgets are conservative proposals |
| T9 | Permission revoked during a session but requests continue | C8 gate per request, per hop, per page and during streaming; re-read registry from disk; operator stop file | A revocation that is not yet written to `sources.json` cannot be seen by code |
| T10 | A non-approved transport is passed (test fake in production, monkeypatched function, a `simulated=True` object, a modified `kiro_net.py`) | C9 issue tables, `transport_digest`, approval record, mode keyword with no default | In-process monkeypatching can bypass any Python check (permission-boundary-report section 8). Runner egress allowlist is the independent control |
| T11 | Approval forged by whoever can write files | C9 record bound to digests, separation of approver, review via protected `main` | Not a signature unless option D2(b) is chosen |
| T12 | Credentials or cookies leak to a source, or ambient `gh` credentials are used | C10 no auth, no cookies, no netrc, no `GhApiClient` in the Kiro path | A future token decision (D7) reintroduces this risk |
| T13 | Proxy environment variables route traffic through an unexpected host | C10 proxies ignored | None |
| T14 | TLS interception or misconfiguration | C10 mandatory verification, no disable switch | Trust store compromise |
| T15 | Real source text leaks into the repository or evidence | C11 bodies only under the Kiro state root, review before evidence, quote limit | Human review error |
| T16 | REVIEW-verdict data reaches publication | Section 8 rule `GATE_REVIEW_REFUSED` | None once implemented; today REVIEW completes (section 8.1) |

## 5. Test plan (synthetic servers only)

Every test below runs against local in-process fakes. A "synthetic server" here means one of: (a) an in-process fake of the HTTP connection object that `kiro_net` uses (injected through a private test seam that is itself refused outside pytest, like the WP4 test hook), returning scripted status, headers and body chunks; or (b) for the TLS, DNS and socket-level tests, a fake resolver and a fake socket factory, never a listening port. No test resolves a real name, opens a socket to anything, or contacts a reserved test host over the network. All are NOT_EXECUTED.

| Control | Tests |
|---|---|
| C1 | Table-driven: each row of the canonicalisation table is accepted or refused with its code; mixed-case host, `:443` and fragment are accepted as equal; trailing dot, Unicode host, unlisted `xn--` host, `127.0.0.1`, `2130706433`, `0x7f.1`, `[::1]`, userinfo, `%2F`, `%2e%2e`, `%00`, backslash, tab, extra query key are refused; a URL that equals an endpoint of another source is refused; empty allowlist intersection refused. Property test: for random URLs, accepted implies `canonical_target(url) in allowlist` |
| C2 | Fake returns 301/302/307/308 with Location to the same endpoint (per D5: 307 followed, others refused with review code), to another path, to another allowed host, to `http`, to an IP literal, relative Location, 3-hop chain, loop, 303. Each hop is counted and gated: a revocation between hop 1 and hop 2 refuses before hop 2 |
| C3 | Budget counters: the request that would exceed each limit is not sent; redirects count; spacing honoured with a fake clock and fake sleep; process ceiling of 100; budget id not in the transport approval refused |
| C4 | Fake connection that raises timeout at DNS, connect, read, and one that sends one byte per second past the total deadline; retries counted; final `FAILED TIMEOUT` |
| C5 | Content-Length above cap refused before reading; body stream of cap+1 bytes stops reading at the first chunk past the cap (fake records how many chunks were pulled); Content-Length smaller and larger than the actual body; `Content-Encoding: gzip`, `br`, `deflate` refused; chunked body counted after decoding |
| C6 | Each method with each accepted and each refused type, missing type, `charset=iso-8859-1`, `text/html` for a feed |
| C7 | 403, 429 with Retry-After seconds, IMF-fixdate, invalid; state block fields identical to `kiro_backfill`; `acknowledge_block` refusal same day and before Retry-After; a 429 on one source stops a second source on the same host; 401 refused without retry |
| C8 | Revocation (evidence `revoked`, `enabled: false`, expiry passing) before request, between pages, between redirect hops, between body chunks (fake that mutates the registry file between chunks; partial body discarded and not stored), after the last chunk; operator stop file at each point |
| C9 | `real_transport` refuses: missing, malformed, expired approval; digest mismatch after a one-byte edit of a copy of `kiro_net.py` (test uses a temp copy loaded under another module name); source or budget not listed; approver equals PR author or budget approver. `require_approved_transport`: synthetic accepted only with `mode="SYNTHETIC"`, refused with `mode="REAL"`; real refused with `mode="SYNTHETIC"`; missing mode refused; `RealTransport` subclass, copy, pickle, `__new__`, proxy refused. All existing `require_synthetic` tests unchanged and passing. Dry run source contains no `"REAL"`. Mutation: removing each check in `require_real` must make a test fail |
| C10 | AST test over `src/adp/kiro_*.py` for network imports (only `kiro_net` allowed); test that no Kiro module references `GhApiClient`; runtime no-network fixture; fake resolver returning private, loopback, link-local, CGNAT and IPv4-mapped addresses all refused; address pinned across hops; proxy environment variables set in the test process have no effect (fake connection factory records the target); TLS context has `verify_mode == CERT_REQUIRED` and `check_hostname` true and no parameter changes it; no `Authorization` or `Cookie` header ever reaches the fake |
| C11 | Request log line schema for each outcome; header subset exact (a `Set-Cookie` value never appears); log written under the state root only (path guard like `kiro_dryrun.check_out_dir`); no body bytes in the log |

### 5.1 What cannot be tested before H-1

These are UNKNOWN until a human approves H-1 and performs or authorises a real request. None is tested by this plan.

- The real Content-Type, Content-Encoding, ETag and Last-Modified behaviour of kiro.dev feeds and pages, and whether they redirect.
- The real response sizes and whether 1 MiB is enough.
- Real TLS certificate chain, CDN behaviour, IPv6 availability and DNS answers for kiro.dev and api.github.com.
- Real rate limits and the behaviour on 403/429, including GitHub secondary limits for unauthenticated clients.
- Whether the runner's egress allowlist works as designed.
- Whether the real feed and page structures parse with the existing parsers (`kiro_html` parses a synthetic convention only, its docstring says so: VERIFIED).
- Timeout values against real latency.

## 6. Interaction with existing modules

| Module | Change proposed for WP8 | Label |
|---|---|---|
| `kiro_transport` | add `require_approved_transport`; `require_synthetic` unchanged | design |
| `kiro_feed.request` | take the mode from the caller, call `require_approved_transport`; extend the relative-key query rule to `page`/`per_page` only (S5 today allows any query) | design |
| `kiro_backfill` | accept a transport approval next to the budget approval; per-host block flag | design |
| `kiro_html.github_entries` | see section 7 | design |
| `kiro_dryrun` | no real mode, ever. Add GitHub step (section 7) and REVIEW refusal (section 8) | design |
| `sources.json`, `schemas/sources.schema.json` | optional `endpoints` in the ACQUIRE evidence record (D3) | design, human decision |

## 7. GitHub Adapter end-to-end connection plan

### 7.1 Current state

| Fact | Label | Where |
|---|---|---|
| The dry run does not call `kiro_html.github_entries`. `METHOD_PARSER` covers `OFFICIAL_FEED` and `PERMITTED_WEB` only, and a `GITHUB_API` source stops step 1 with `METHOD_NOT_SUPPORTED` | VERIFIED | `src/adp/kiro_dryrun.py` `METHOD_PARSER` and `_step1` |
| `github_entries` decides ACQUIRE with `plan_acquire`, refuses a caller dict whose endpoints differ from the registry, requires a synthetic client, wraps it in `_PlanClient` so every page goes through `kiro_feed.request(via="get")`, and reuses `adapters.GitHubAdapter` | VERIFIED | `src/adp/kiro_html.py` lines 106-130 |
| Converted entries: `kind="github"`, `url_scope="entry"`, `date` from the candidate, `version` from the candidate or a tag-like title, `text=""`, `has_body=False`. Release bodies are never read | VERIFIED | `github_entries`; `GitHubAdapter` docstring |
| Pagination follows `Link rel="next"` only on `https://api.github.com`; a `repositories/<id>/<name>` form is rebased to the registry path; the query (cursor) is kept | VERIFIED (probe B: two pages, calls `.../tags` then `.../tags?page=2`) | `adapters.next_link`, `rebase_next` |
| A cross-host next link is `AdapterPartial PARSE_ERROR BAD_NEXT_LINK` | VERIFIED (probe B) | `adapters.next_link` |
| `X-RateLimit-Remaining: 0` with a next link stops with `AdapterPartial ACCESS_RESTRICTED RATE_LIMIT_EXHAUSTED` before the next page is requested | VERIFIED (probe B) | `GitHubAdapter._paged` |
| 403 on page 1 raises `AdapterError HTTP_403` with `resume` from Retry-After. 403 on page 2 raises `AdapterPartial ACCESS_RESTRICTED HTTP_403` with `resume = None`: the Retry-After information is dropped when the error is wrapped | VERIFIED (probe B) | `GitHubAdapter._paged` re-raises `AdapterPartial(e.kind, e.message_code, e.http_status, ...)` without `e.resume` |
| `EndpointGuard` computes `resume_info` with `time.time()` (wall clock), not the run's injected `now` | VERIFIED | `adapters.EndpointGuard.get` |
| Revocation or `enabled: false` between pages refuses page 2 before the transport is called (`AdapterPartial SOURCE_NOT_ALLOWED GATE_SOURCE_DISABLED`; one transport call) | VERIFIED (probe B) | `_PlanClient.get` → `kiro_feed.request` → `check_plan` |
| No ETag / If-None-Match on the GitHub path: the transport signature has no headers (S6) | VERIFIED | |
| `github_entries` has no budget and no approval record; the request cap is `rate_limit.self_imposed.max_requests_per_run` via `EndpointGuard` | VERIFIED | |
| Real Kiro GitHub endpoints (`repos/kirodotdev/...`) cannot be fixture keys: `reserved_target` accepts only owners starting with `example` | VERIFIED | `kiro_transport._REL_RE` |

### 7.2 Design: a GitHub step in the dry run

- Fixtures: extend `adp-kiro-dryrun-fixtures/v1` (or a `v2`) so a source with `method: GITHUB_API` is allowed in the dry-run registry, with endpoints like `repos/example-kiro/example-crew/tags` and `repos/example-kiro/example-crew/releases`. Transport keys use the same relative form, and query variants (`?per_page=100`, `?page=2`) are listed explicitly in the fixture so pagination is scripted.
- Step 4 calls `KH.github_entries({"source_id": sid}, r.transport, r.registry, r.now, per_page=..., max_pages=...)` for `GITHUB_API` sources, inside the same budget counters as feeds (`_fetch` counters). Because `GitHubAdapter` drives its own loop, the budget check needs a hook: wrap the client passed to `github_entries` in a counting client that runs the dry-run budget checks and state checkpoint before delegating to `kiro_feed.request`. The wrapper must not bypass `_PlanClient`; it sits between `_PlanClient` and the synthetic transport, or `github_entries` gains an optional `before_request` callback. Recommendation: the callback, so the plan check stays first.
- The budget `pages` for a GitHub source list the registry endpoints (paths without query), not each page; `max_requests_per_session` bounds the page count. `validate_budget` today requires `https://` page URLs (VERIFIED), so it must accept relative `repos/...` paths for `GITHUB_API` sources, or a GitHub budget type is added. Decision for the implementer and reviewer, not for a human.
- `AdapterPartial` maps to a dry-run stop: `ACCESS_RESTRICTED` → `BLOCKED_ACCESS` with the same block fields as feeds (`url`, `status`, `retry_after`, `blocked_at`); `RATE_LIMIT_EXHAUSTED` → `BLOCKED_ACCESS` with `retry_after` taken from `x-ratelimit-reset`; `SOURCE_NOT_ALLOWED` → `BLOCKED_GATE`; `BAD_NEXT_LINK` and `NEXT_LINK_OUTSIDE_ENDPOINT` → `FAILED`. A partial result is never used: one refused source refuses the run (existing dry-run rule).
- Fix needed before connection: keep `resume` when `_paged` wraps an error into `AdapterPartial`, and compute `resume_info` from an injected clock. Both are changes to `adapters.py`, which is AI-DLC code; check the Phase 1.1 conflict matrix before changing it. Alternative without touching `adapters.py`: the Kiro wrapper reads the raw 403/429 response headers itself before `EndpointGuard` sees them. Recommendation: the wrapper, to avoid a Phase 1.1 conflict.

### 7.3 Pagination

- `per_page=100` and `max_pages` from the budget, capped by `max_requests_per_session`.
- Scope result `COMPLETE_HISTORY`, `LIMITED`, `INCREMENTAL_REACHED_KNOWN` is recorded in the step log. `LIMITED` means the history is not complete; the scope declaration must not claim more (completeness stays `NOT_ASSERTED`).
- Query allowlist on GitHub keys reduced to `page` and `per_page` with decimal values (today any query passes, S5).

### 7.4 Rate-limit headers

- Record `x-ratelimit-limit`, `-remaining`, `-reset`, `-resource` on every response (C11).
- Stop before the next page when `remaining == 0` (existing). Proposal: also stop when `remaining < 5` so a parallel consumer cannot push the project into a 403 (INFERENCE, threshold is a proposal).
- Secondary limit: 403 or 429 with `Retry-After`, or 403 without `remaining == 0`. Both are `BLOCKED_ACCESS`, recorded with the raw `Retry-After`. Never retried.

### 7.5 ETag / If-None-Match

- Transport signature gains an optional `headers` argument restricted to `If-None-Match` and `If-Modified-Since` (values from `kiro_pinning.conditional_headers`). The synthetic transport records received conditional headers in `calls` so tests can assert them; fixtures can script a 304 for a request carrying a given ETag.
- `response_body` treats 304 as "unchanged, use the pinned body" only when a pin for that exact URL exists and `kiro_pinning.verify_body` passes for the stored body; otherwise 304 stays an error. Whether a 304 counts against the GitHub rate limit for unauthenticated requests is UNKNOWN here (no web access was used for this document).
- `conditional_get` is `true` for the real Kiro GitHub sources in `sources.json` and `false` for the synthetic test source (VERIFIED, S16 and probe B output).

### 7.6 Permission per endpoint

- Each GitHub endpoint is a separate registry source today (`kiro-crew-git-tags`, `kiro-crew-release-meta`, `kiro-crew-git-files`, `kiro-crew-release-notes`), so permission is already per endpoint family (VERIFIED). `kiro-crew-release-meta` and `kiro-crew-release-notes` share `repos/kirodotdev/KiroCrew/releases` with different eligibility (`ELIGIBLE` vs `CONDITIONAL`): metadata only is allowed by design, notes (release bodies) are not. The adapter never reads release bodies (VERIFIED), so only `kiro-crew-release-meta` would be used. A test should pin that `kiro-crew-release-notes` stays unused even if enabled.
- The ACQUIRE evidence `endpoints` list (C1, D3) would bind each GitHub path to its evidence.

### 7.7 Mapping and dedupe

- Mapping stays as in `github_entries`. `product` is `unclassified` (default in `Entry`), so the division config must place GitHub sources explicitly (dry-run step 1 requires every source in the division config, VERIFIED).
- Dedupe with feed entries: GitHub entries have `has_body=False`, a version, a date and an entry URL on `github.com`; feed entries have the changelog URL. `kiro_dedupe` / `kiro_identity` match by keys that include version and date (INFERENCE from `Entry.ref` and the WP5 design; the exact matching rule for a GitHub tag versus a changelog entry with the same version was not traced). Required test: a tag `v1.3.0` and a feed entry "1.3.0" on the same date become one record with two members, and the record body comes from the feed member (`_record_v2` and `_step14` take the first member with `has_body`, VERIFIED; `_bundle_sources` skips members whose plain text repeats, so an empty GitHub text is offered at most once, VERIFIED by reading). A tag without a matching feed entry becomes its own record with no text; `build_input` must then refuse analysis or produce `availability UNKNOWN` (behaviour to be pinned by the test, currently UNKNOWN).

### 7.8 Tests to add (NOT_EXECUTED)

1. Dry run with one GitHub tags source and one feed: completes; `transport_calls` include `repos/example-kiro/.../tags?per_page=100` and page 2.
2. Dry run, GitHub 403 on page 2 with `Retry-After: 120`: stop step 4 `BLOCKED_ACCESS`, block has `retry_after "120"`; `acknowledge_block` refused the same day.
3. Dry run, `X-RateLimit-Remaining: 0` with a next link: stop before page 2, no second call.
4. Dry run, cross-host `Link`: `FAILED`.
5. Dry run, gate revoked between pages (registry fixture replaced through the test seam): stop `BLOCKED_GATE`, one call.
6. Budget counter: `max_requests_per_session = 1` with a two-page source stops before page 2.
7. Conditional GET: second run sends `If-None-Match` with the pinned ETag; scripted 304 reuses the stored body; 304 without a pin refuses.
8. Dedupe: tag plus feed entry merge into one record; tag alone gives a record that the analysis handles as pinned by the test.
9. Mutation: removing the `before_request` budget hook or the `resume` carry-over makes a test fail.

## 8. Quality Gate REVIEW

### 8.1 Current behaviour

| Verdict at step 11 | Step 11 | Steps 12-14 | Step 15 | Run outcome | Label |
|---|---|---|---|---|---|
| `REVIEW` (the committed e2e fixtures give `review.unknown_status`) | `OK`, `verdict: REVIEW`, `reason_codes: ["review.unknown_status"]`, waived `completeness.partial`, `completeness.failed` | run | `OK`, writes `preview/probe-1/kiro-view.synthetic.json` (2 items) | `COMPLETED`, `update_outcome: UPDATES_FOUND` | VERIFIED (probe A, unmodified run) |
| `PASS` (forced by monkeypatch in the probe) | `OK`, `verdict: PASS` | run | `OK`, preview written | `COMPLETED` | VERIFIED (probe A) |
| `BLOCK` (forced by monkeypatch; a real BLOCK is also covered by `tests/adp/test_adp_wp71_e2e.py` line 419, `raw_text.secret`) | `STOPPED GATE_BLOCK` | `NOT_RUN` | `NOT_RUN`, no preview | `REFUSED` | VERIFIED (probe A and existing test) |

Further VERIFIED details:

- The REVIEW and PASS previews are byte-identical (same sha256 `2f7f377c266f2e12…`). The view (`kiro_view.build_view`) has no verdict or review field, so a reader of the preview cannot tell that the gate said REVIEW. The verdict exists only in `runs/<run_id>/gate-result.json` and the step 11 log.
- The code path: `kiro_dryrun._step11` stops only on `res["verdict"] == "BLOCK"` (line 709). `_step15` checks PUBLISH per source and `data_origin == "SYNTHETIC"` and never reads the verdict.
- With the dry-run record builder, PASS cannot occur today: `_record_v2` hard-codes `release_status: "unknown"`, and `review.unknown_status` is a REVIEW check in `gate.DEFAULT_SEVERITY` that is not waivable by `run_gate_scoped` (only `completeness.partial` and `completeness.failed` are waived). Every successful dry run is therefore a REVIEW run (INFERENCE from the code; consistent with probe A).
- `PARTIAL_SCOPE_DECLARED` does not waive REVIEW checks inside the gate (VERIFIED: `run_gate_scoped` waives only the two completeness checks and recomputes the verdict). The dry run ignores REVIEW anyway, so the waiver question does not arise there today.
- The existing e2e test asserts `gate["verdict"] != "BLOCK"` (`tests/adp/test_adp_wp71_e2e.py` line 173). No test asserts that REVIEW refuses anything.

Production publication path today:

- No Python code path publishes a Kiro view. `kiro_view.build_view` raises `REAL_VIEW_NOT_SUPPORTED` unless `synthetic=True`; the dry run has no publish flag and no `adp.cli` subcommand; its output directory must be under the temp directory and outside the repository (`check_out_dir`) (VERIFIED by reading).
- The site builds a Kiro page only when `ADP_KIRO_VIEW` is set. `loadKiroView` refuses a view under `data/site-data`, `data/updates` or `docs/evidence`; a `SYNTHETIC` view in a non-preview build (`KIRO_SYNTHETIC_VIEW_IN_OFFICIAL_BUILD`); a `REAL` view always (`KIRO_REAL_VIEW_NOT_APPROVED_FOR_PUBLICATION`); and in a preview build, a synthetic view whose item source host is not exactly `example.invalid` (`KIRO_SYNTHETIC_SOURCE_HOST_NOT_SYNTHETIC`) (VERIFIED by reading `site/src/lib/product-view.ts` lines 113-196). No workflow in `.github/workflows/` sets `ADP_KIRO_VIEW` (VERIFIED by grep).
- The dry-run preview items use `https://docs.example/...` source URLs (VERIFIED in probe A), so the dry-run preview as written would be refused even by a preview build (INFERENCE; the site build was not run).

Conclusion: a REVIEW verdict does not reach production today, because nothing reaches production. The gap is that REVIEW and PASS produce the same artifact, so the first real publication path would inherit no REVIEW refusal unless one is added.

### 8.2 Rule

Rule R-REVIEW: a scoped Quality Gate verdict other than `PASS` refuses the publication path. `BLOCK` keeps its current stop. `REVIEW` stops the run at step 15 with the stable code `GATE_REVIEW_REFUSED` (status `BLOCKED_GATE`, detail = sorted reason codes).

Two options for what happens to the preview:

| Option | Behaviour | For | Against |
|---|---|---|---|
| A. Refuse entirely | Step 15 writes no preview when the verdict is REVIEW. Steps 12-14 still run, so analysis artifacts exist under `kiro-analysis/` for a reviewer | Simplest; no artifact that could be mistaken for publishable exists; matches the existing "a refused gate is never turned into success" rule | A reviewer must read the analysis store instead of a rendered preview |
| B. Labelled review artifact | Step 15 writes `review/<run_id>/kiro-view.review.json` with a different `schema_version` (`adp-kiro-review-view/v1`) and `data_origin: "REVIEW_ONLY"`, plus the gate reason codes. Outcome `REFUSED` with `GATE_REVIEW_REFUSED` | The reviewer sees the rendered result | A second schema and directory; a careless copy could still be fed to the site, so the site must also refuse it |

Recommendation: Option A. Reasons: (1) every successful dry run today is REVIEW (8.1), so Option B would make the review artifact the normal output and blur the line the rule is meant to draw; (2) the analysis store (`kiro-analysis/<record_id>/view.en.json`, `view.ja.json`) already holds the rendered per-record views for a reviewer; (3) no new schema or site rule is needed. Consequence: the dry-run fixtures need a PASS path for the positive e2e test. That means `_record_v2` must stop hard-coding `release_status: "unknown"` and derive it from the analysis availability (for example `GA` when `kiro_analysis` returns product-wide GA), or the e2e test must assert `GATE_REVIEW_REFUSED` as the expected result for the current fixtures and a second fixture set must give PASS. Which of the two is chosen is an implementation decision for the reviewer; the rule does not depend on it.

Where the check lives:

- `kiro_dryrun._step15`, first statement: re-read `runs/<run_id>/gate-result.json` from disk (not the in-memory value), verify it is the file step 11 wrote (sha256 in `r.artifacts`), and refuse unless `verdict == "PASS"`. Checking on disk at the publication call site follows the existing pattern "permission stages are checked where the operation happens".
- A future real publication entry point (WP8, does not exist) must call the same function, `kiro_scope.require_publishable_verdict(gate_result)`, which returns only for `PASS` and raises `GATE_REVIEW_REFUSED` or `GATE_BLOCK` otherwise, and refuses a result without `scope_declaration` information.
- REVIEW cannot be waived by `PARTIAL_SCOPE_DECLARED`: `require_publishable_verdict` ignores `scope_declaration.waived` and decides on the recomputed `verdict` only; `run_gate_scoped` keeps waiving only the two completeness checks.
- Human override: none in code. A human who accepts a REVIEW item does so by changing the data or the gate configuration through a reviewed change (within `LOCKED_BLOCK` limits), which produces a PASS on the next run.

### 8.3 Verification plan (NOT_EXECUTED)

1. REVIEW refuses step 15: run the committed fixtures; expect outcome `REFUSED`, stop step 15 `GATE_REVIEW_REFUSED`, no file under `preview/`, steps 16 and 17 recorded, run state `BLOCKED_GATE`, `last_complete_run` unchanged.
2. PASS still publishes the preview (fixture set that gives PASS): outcome `COMPLETED`, preview written.
3. BLOCK unchanged: stop step 11 `GATE_BLOCK`.
4. REVIEW is not waivable by declaration: a fixture with a valid approved declaration (`PARTIAL_SCOPE_DECLARED`, completeness waived) and a REVIEW check other than completeness still gives `GATE_REVIEW_REFUSED`. Unit test on `require_publishable_verdict` with `scope_declaration.waived` containing the REVIEW check id still refuses.
5. Tampering: edit `gate-result.json` on disk between step 11 and step 15 (test seam) to `PASS`: refused because the sha256 differs from the step 11 artifact. Delete it: refused.
6. Never reaches `site/` or an official build: a REVIEW run writes nothing under the repository (existing `check_out_dir` tests); a site test feeds the analysis-store `view.en.json` of a REVIEW run as `ADP_KIRO_VIEW` and expects a refusal (it is not a `adp-kiro-view/v1` document); official build with any synthetic view refuses (existing `KIRO_SYNTHETIC_VIEW_IN_OFFICIAL_BUILD` test). Under Option B this test would instead assert that `REVIEW_ONLY` is refused in both preview and official builds.
7. Mutation: change the check to `verdict != "BLOCK"`, to `verdict in ("PASS", "REVIEW")`, remove it, or read the in-memory verdict instead of the file; each mutant must be killed by tests 1, 4 or 5. Record the mutant results like the XR-2 guard flips.

## 9. Decisions needed from a human

| # | Decision | Recommendation |
|---|---|---|
| D1 | H-1: rights basis per source and stage. Nothing in this design can run against a real source until it is approved | none; only the human can decide |
| D2 | How a transport approval is bound: (a) record at a commit merged under the protected `main`, or (b) owner signature with a pinned key | (a) for the pilot, (b) before any Scheduled Task |
| D3 | Add an `endpoints` list to the ACQUIRE evidence record so the allowlist is bound to the permission evidence | yes |
| D4 | REVIEW handling: Option A (refuse, no preview) or B (labelled review artifact) | A |
| D5 | Redirect policy: follow 307 only and refuse 301/302/308 for registry update, or follow same-host redirects to allowed endpoints | follow 307 only |
| D6 | TLS trust: system store or pinned CA bundle | system store, with the runner image pinned |
| D7 | GitHub access: unauthenticated (60 requests per hour) or a read-only token | unauthenticated for the pilot |
| D8 | HTTP library: standard library `http.client` or a reviewed third-party client | standard library |
| D9 | Runner and egress allowlist: where a real session runs and who configures the firewall | UNKNOWN; needs the owner |
| D10 | Body retention period and deletion on request | UNKNOWN; tied to the rights basis |
