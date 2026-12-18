# WP8-B: `gh api` request behavior findings (FEAT-001)

## Method

`scripts/wp8b_gh_behavior_probe.py` (not part of the pytest suite) runs `gh api --method GET [-i] repos/x/y/...` against a fake HTTP server on a
Unix socket in a temporary directory. The child gets a throwaway `GH_CONFIG_DIR` whose `config.yml` sets `http_unix_socket`, `GH_HOST=localhost`, a
dummy `GH_ENTERPRISE_TOKEN`, no `https_proxy`/`http_proxy`/`all_proxy`, `NO_PROXY=*`, and no inherited `GH_*`/`GITHUB_*` variables. With
`http_unix_socket` set, gh dials the socket for every request whatever the URL host says, so a redirect to `other.invalid` also lands on the local server.
The server records path, Host header, whether Authorization was absent, the dummy token or another value (the raw value is never stored), and
If-None-Match. No non-local request was made. The real gh config and token were not read.

gh under test: `gh version 2.95.0 (2026-06-17)`, the Go binary `gh.real` in the mise install directory.

Important environment FACT: the mise shim `/root/.local/share/mise/shims/gh` resolves to a sandbox wrapper script that overwrites `GH_HOST` and
`GH_ENTERPRISE_TOKEN` with the Provider Gateway host and its access token before exec'ing `gh.real`. A test environment cannot override those through
`GH_HOST`/`GH_ENTERPRISE_TOKEN` when calling `gh`. The probe resolves the path and refuses to run anything that is not an ELF binary. During the first
probe run (through the wrapper), the gateway token went only to the local Unix socket server; it was not printed or written, and the socket redirect kept
the request local.

Run: `python3 scripts/wp8b_gh_behavior_probe.py` (table) or `--json`.

## Findings

| # | Scenario | Server-received requests | Result | Label |
|---|---|---|---|---|
| 1 | 200 | 1 | exit 0, body on stdout, stderr empty | FACT |
| 2 | 200 with `Link: rel="next"`, no `--paginate` | 1 | exit 0, next page not fetched | FACT |
| 3 | 301 / 302 / 307 / 308 to the same host | 2 each | redirect followed automatically, exit 0 | FACT |
| 4 | Authorization on a same-host redirect target | sent on both hops | dummy token forwarded | FACT |
| 5 | 301 / 302 / 307 / 308 to a different host (`other.invalid`) | 2 each | redirect followed automatically, exit 0 | FACT |
| 6 | Authorization on a different-host redirect target | sent on hop 1 only | header stripped on the cross-host hop | FACT |
| 7 | `-i` after a followed redirect | n/a | stdout shows only the final response (`HTTP/1.1 200 OK`), no 3xx status line | FACT |
| 8 | 304 with `-H 'If-None-Match: "abc"'` | 1 | header forwarded as given; exit 1, stderr `gh: HTTP 304`; `-i` shows `HTTP/1.1 304 Not Modified` | FACT |
| 9 | 403 (with `X-RateLimit-Remaining: 0`) | 1 | no retry; exit 1, stderr `gh: forbidden (HTTP 403)` (the body `message`) | FACT |
| 10 | 429 (with `Retry-After: 1`) | 1 | no retry, no wait; exit 1, stderr `gh: slow down (HTTP 429)` | FACT |
| 11 | 500 / 502 / 503 | 1 each | no automatic retry; exit 1, stderr `gh: <message> (HTTP 5xx)` | FACT |
| 12 | Server closes the connection before any response (Unix socket) | 1 | no retry; exit 1, stderr `Get "https://localhost/api/v3/repos/x/y/reset": EOF` | FACT |
| 12b | A real TCP RST (`connection reset by peer`) | not producible over a Unix socket | | UNKNOWN |
| 13 | `GH_DEBUG=api` | 1 for 200, 2 for a 302 | one `* Request to <url>` block per HTTP request, including each redirect hop | FACT |
| 14 | Secrets in `GH_DEBUG=api` stderr | n/a | `Authorization: token` value shown as block characters, dummy token absent from stdout and stderr in every case | FACT |
| 15 | Other content of `GH_DEBUG=api` stderr | n/a | full request and response headers and the response body are written to stderr | FACT |
| 16 | Redaction of other credential forms in `GH_DEBUG` (e.g. `Bearer`, tokens in URLs or bodies) | not tested | | UNKNOWN |
| 17 | Behavior against the real api.github.com (HTTPS, HTTP/2, real rate limit headers) | not tested by constraint | | UNKNOWN |
| 18 | Redirect hop limit and redirect loops | not tested | | UNKNOWN |

Notes:

- For a non-github.com host gh prefixes `/api/v3`; the probe strips it when routing. The URL in error text and debug output shows `https://` although
  the socket carries plain HTTP.
- Exit code is 1 for every non-2xx tested, including 304, so a caller that sends If-None-Match must parse `-i` output rather than rely on the exit code.
- Because gh follows redirects and the first hop is not visible in `-i` output, a caller counting requests from gh output undercounts redirects by one
  per hop. Only `GH_DEBUG=api` exposes each hop.

## Budget design of the gh client (FEAT-002)

Code: `src/adp/github_source.py` (`GitHubSourceClient`, `PopenRunner`), routing in `src/adp/kiro_cli.py` (`make_github_client`, `TransportClient(github=...)`,
`plan_client(use_gh, gh_runner)`, `run(use_gh, gh_runner)`), stop and ETag persistence in `src/adp/kiro_net_state.py` (`close_run`, `etags_of`; keys
`block.code = REDIRECT_OBSERVED` and `source_etags` in the existing Run State, no new ledger). Tests: `tests/adp/test_adp_github_source.py`.

Rules: gh runs with `GH_DEBUG=api` through Popen. Only the count of `* Request to` lines and one scrubbed `gh: <message> (HTTP nnn)` line are kept from stderr.
The second request line kills the process. An invocation starts only with budget remaining >= 3; 1 is taken before the start and 1 for every further
observed hop. A killed process, a second request line or a 3xx status is a stop (`REDIRECT_OBSERVED`), persisted like a 403/429 (`BLOCKED_ACCESS`).
With a budget of 10, at most 8 invocations fit (reserve 3 per invocation; update after review round 1: it was 2). The Pilot adds a launch cap of 5 (`LAUNCH_CAP_REACHED`).

Cap status: BOUNDED, NOT unconditionally GUARANTEED. Guaranteed by construction: no start without room for three requests, every observed request counted, the first
redirect stops the run and survives a restart. Residual (not provable from the client): hop 2 may already be sent when the kill arrives (reserved); a
third hop would need the kill to take longer than a round trip; the Go hop limit is UNKNOWN (irrelevant while the kill happens at hop 2); hops behind a
gateway are invisible; a plain injected runner has no hop counter (1 per invocation). The acknowledgement flow (`resume_after_acknowledgement`) only
resumes `HTTP_*` stops, so a `REDIRECT_OBSERVED` stop stays INTERRUPTED after acknowledgement and needs a human decision.

Out-of-suite check (not committed, no network): a fake `gh` shell script in a temporary directory placed first on PATH, run through the default
`PopenRunner` and a real process. `ok` mode: 200 and 1 request counted. `redirect` mode (three request lines at once, then `sleep 30`): killed at once,
`REDIRECT_OBSERVED`, 3 counted (all lines read before the kill are counted). `deny` mode (429): stop with `retry-after`, 1 counted.

## Incident: real gateway token sent to a local fake server (FEAT-001)

During the first local probe, the PATH `gh` wrapper replaced the dummy token with the real gateway token (the wrapper reads a token file). The real token was
sent as an Authorization header to a local Unix-socket fake server started by the agent. There was no external transmission. The fake server classified
Authorization only as none, dummy or other and kept no raw value. An independent reviewer searched for the token (full value and a 40-character prefix) in
/projects/sandbox, the git history, /root (excluding mise installs and caches) and /var/tmp and found 0 occurrences.

This formally violates the rule not to send credentials to arbitrary endpoints. Preventive fix: `scripts/wp8b_gh_behavior_probe.py` now refuses any binary whose
basename is not exactly `gh.real` or that is not an ELF (wrapper scripts and mise shims), and it keeps stripping `GH_*` and `GITHUB_*` from the environment, using
a dummy token. Human decision pending: whether to revoke or rotate the token.
