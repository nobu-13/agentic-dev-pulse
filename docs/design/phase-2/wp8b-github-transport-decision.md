# WP8-B: GitHub transport decision for the Kiro Crew sources

## Decision

Option A is adopted: the transport is chosen by source type.

| Source type | Transport | Code |
|---|---|---|
| GitHub API sources with a relative `repos/...` endpoint (the three Kiro Crew sources: `kiro-crew-git-tags`, `kiro-crew-release-meta`, `kiro-crew-git-files`) | `gh api --method GET` through `adapters.GhApiClient`, wrapped by `github_source.GitHubSourceClient` | `src/adp/github_source.py`, `kiro_cli.make_github_client` |
| General web sources (feeds, HTML pages) | `net_transport.NetTransport` over the pinned HTTPS opener, unchanged | `src/adp/net_transport.py` |

`kiro_cli.TransportClient(github=...)` routes by source type. **Update before Pilot 2:** the product CLI commands for package `kiro` (`plan`, `analyze-prepare`,
`kiro-run`, and with them the commit-pinned `CHANGELOG.md` read of `adp.agentic`, which uses the same client) now pass `use_gh=True`, so the GitHub REST
sources (`kiro-crew-*`) use the `gh` path in the normal pipeline and a future Scheduled Task. `--launch-cap N` (1 to 9, per command, optional) sets
`gh_max_launches`. Non-GitHub Kiro sources keep `NetTransport` (they are disabled). The `plan_client` and `run` functions still default to `use_gh=False`
for callers that inject an opener (tests). The Pilot 1 driver `scripts/wp8b_pilot1.py` still sets its own runner and launch cap. Collection of the Kiro
commands sends no `If-None-Match` (nothing restores a previous result, so a 304 would be `NOT_MODIFIED_NO_PREVIOUS_DATA`); the ETag support of
`GitHubSourceClient` and the `source_etags` persistence of the Run State stay. AI-DLC (`adapters.GhApiClient`, `NetTransport` path of its own commands) is unchanged.

## Why

The earlier Pilot 1 run through direct HTTPS ended with an HTTP 403 (`/projects/sandbox/wp8b-pilot1-run`, kept read-only as evidence). The `gh` CLI is the
client the other GitHub-reading code of this repository already uses, and it brings its own credential handling, so the pilot code never reads, passes or
stores a token.

## What is not known

- The cause of the earlier direct HTTPS 403 is **UNKNOWN**. It is also UNKNOWN whether the GitHub path avoids it. The first source request of the new run is
  the test.
- The authenticity of the Gateway to GitHub (the sandbox `gh` wrapper points `gh` at a Provider Gateway host) is **UNVERIFIED**. The client cannot see hops
  behind it.
- This is **not a bypass** of the 403. A 403, 404 or 429 on the GitHub path stops the run at once, is recorded, and is never retried or routed elsewhere.

## Budget

Budget contract (stated for a launch cap of 8 or less; the same text is the report field `budget_guarantee` and `BUDGET_GUARANTEE` in `github_source.py`):

- `gh api` launches: capped by the caller per command (Pilot 1 script: `--launch-cap` 1 to 5, default 5, `LAUNCH_CAP_INVALID` above 5; product commands: `--launch-cap` 1 to 9;
  Pilot 2 proposal: 8 in all), refused before the launch.
- Intended source requests: one per launch (Pilot 2 proposal: about 7 launches in `plan` and `kiro-run` together).
- HTTP requests are counted as observed client→gateway hops (`GH_DEBUG=api` request lines).
- HTTP request stop threshold: the request budget of the run (Pilot 1: 10; Pilot 2 proposal: 20). No new launch starts when the remaining budget is below the reservation of 3.
- Redirect detected: immediate stop (`REDIRECT_OBSERVED`, persisted in the Run State).
  Redirect following is not implemented: `gh` cannot be told not to follow, and `GH_DEBUG` monitoring plus kill cannot check the target before it is requested.
  Only diagnostics are persisted (`block.redirect`: status, redacted target, `SAME_HOST`/`CROSS_HOST`/`NON_HTTPS`/`UNKNOWN`). A rerun needs a human approval
  reference and a cause-related change note; the Pilot 1 budget (5 launches, threshold 10, reserve 3) is unchanged.
- Automatic retry: none by the wrapper/client; gh 2.95.0 showed no retry in local probes against a fake server (observed, not verified on the real gateway). A 403 or 429 stops the run as before.
- Gateway-internal traffic: UNVERIFIED and not counted.
- The wrapper's local telemetry ping (curl POST to 127.0.0.1:8083 per gh launch) is not a source request and is not counted.
- A strict hard upper bound on HTTP requests is NOT guaranteed: a redirect race could add hops before the kill lands (hop 2 may already be on the wire when
  the process is killed, and each further hop needs one more round trip before the kill). This is a risk, not a guarantee.

`gh` follows redirects by itself, so the production runner reads `GH_DEBUG=api` hop lines and kills the process at the second one. Three requests are reserved
per invocation (one request, the in-flight second hop, one more hop of margin), so with a budget of 10 at most 8 invocations could start; the Pilot launch
cap of 5 is tighter. The product-neutral client (`MAX_LAUNCH_CAP` 9) is not covered by this contract above a cap of 8. With charge-before-launch accounting, a
redirect on launch i stops the run, and the observed count is (i - 1) + 2 + d, where d is the number of extra round trips the local kill is late after the
second request line. With 5 launches that is at most 10 for d up to 4 and 11 for d = 5, which is why no hard upper bound is claimed.

Invariant: `GH_DEBUG=api` stderr is read line by line in memory and discarded. Only a scrubbed status line of at most 300 characters and allow-listed
diagnostic headers are kept. Counting `* Request to` lines does not depend on Authorization masking.

## Access-scope confirmation and stops

The access-scope confirmation is: the first source request returns 200 or 304, with no 403 and no 404. A 403, 404, 429 or any observed redirect stops the
run immediately. The report records it as an access-scope or limit result (`transport.access_scope_confirmation`: `CONFIRMED`, `DENIED_OR_LIMITED`,
`NOT_REQUESTED`). There is no retry.

## State check (not used)

`--state-check` (`gh api rate_limit`) is not used in Pilot 1. The read bypassed hop detection, the budget and the persisted stop, so `scripts/wp8b_pilot1.py`
refuses it with `STATE_CHECK_NOT_ALLOWED` before anything else happens.

## Report labels

The report counts gh launches (`requests.gh_launches`, `counting_basis`), not observed hops. Endpoints are the logical GitHub REST endpoints; the transport
is `gh via Kiro gateway (actual host is the gateway)`, which does not imply a direct api.github.com connection. The report carries `budget_guarantee` with the
budget contract above (a list of lines).

## Received, stored, analysed, published

| Stage | What |
|---|---|
| Received | The `gh api -i` output of the three endpoints (tags, releases, `CHANGELOG.md`/`README.md` contents). It is held in memory by the client |
| Stored | After minimization only: tag and release names, dates, flags, `html_url`, and the content of `CHANGELOG.md` and `README.md`. Release bodies, assets, authors are dropped. The private pilot directory holds the reduced copy (mode 0700); no token or header value is stored |
| Analysed | Nothing. Pilot 1 starts no Agent and reads no text; the report holds metadata only |
| Published | Nothing. No Candidate PR, no delivery |

## Final verification and mutation run (FEAT-004)

Full suite: `ADP_FAIL_ON_SKIP=1 PYTHONPATH=src python3 -m pytest -q` gives 6381 passed, 1 skipped (baseline before FEAT-004: 6307 passed, 1 skipped; the 74 new
tests are in `tests/adp/test_adp_wp8b_github_mutation_kills.py`). `publish-check --dir data --merge-context main` and `approval-check` (the offline form, as in
`build.yml`) both print PASSED. `git diff 9748b51` is empty for `.github`, `sources.json`, `data`, `docs/approvals`, `docs/evidence` and `site/`, so the Vitest and
browser results of that commit are reused. The protected-history diff (MDRT) against `c9d9ba67` (data/updates, docs/approvals, docs/evidence phase-0, phase-1,
phase-1.1, ledgers) and `2fcc4ecf` (docs/evidence/phase-2) is empty. The sha256 of the earlier Pilot 1 run state is unchanged (`1ab83923...f30`). No network and no
`gh` call was made.

Mutation run in a throwaway clone under `.scratch` (111 single-line mutants, each run against the ten affected test files plus the new one, stop at first failure):

| Boundary | Mutants | Killed | Survived |
|---|---|---|---|
| Budget precheck (reserve 3, launch cap, pre-count, extra hops, pilot threshold) | 8 | 8 | 0 |
| Redirect detection (second request line, kill, hops, 3xx range, 304, recorder) | 14 | 14 | 0 |
| Request header allow-list and response header filter | 9 | 9 | 0 |
| Field stripping (release body, assets, author, contents, tags, shapes) | 17 | 17 | 0 |
| 403/429 stop and stop detail | 9 | 9 | 0 |
| Persisted stop across clients (Run State) | 8 | 8 | 0 |
| ETag and 304 (send, store, validation, persistence, load in plan and run) | 15 | 15 | 0 |
| Endpoint restriction (shape, absolute URL, graphql, `..`, allowed list, permit, GhApiClient) | 18 | 18 | 0 |
| Routing and pilot driver (use_gh, recorder, scope, state check) | 13 | 12 | 1 |
| Total | 111 | 110 | 1 |

With the tests that existed before FEAT-004, 24 of the 111 mutants survived. They were killed by the 74 new tests (300/399 status edges, a killed process with one hop,
kill exactly at the second request line, content only for CHANGELOG.md and README.md, unknown shapes, ETag control characters, a 304 body, the saved ETags loaded by
`plan_client` and `run`, budget untouched by refused endpoints, the gh recorder stops, the state check).

The one survivor (`TransportClient` routes a GitHub endpoint with `self._route[...] = github` instead of `setdefault`) is an equivalent mutant: a REST endpoint that the
gh client takes is removed from the NetTransport list first, so the two routes never share a key and both forms give the same table.
