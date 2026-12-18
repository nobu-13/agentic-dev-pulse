# WP8-B: GitHub transport decision for the Kiro Crew sources

## Decision

Option A is adopted: the transport is chosen by source type.

| Source type | Transport | Code |
|---|---|---|
| GitHub API sources with a relative `repos/...` endpoint (the three Kiro Crew sources: `kiro-crew-git-tags`, `kiro-crew-release-meta`, `kiro-crew-git-files`) | `gh api --method GET` through `adapters.GhApiClient`, wrapped by `github_source.GitHubSourceClient` | `src/adp/github_source.py`, `kiro_cli.make_github_client` |
| General web sources (feeds, HTML pages) | `net_transport.NetTransport` over the pinned HTTPS opener, unchanged | `src/adp/net_transport.py` |

`kiro_cli.TransportClient(github=...)` routes by source type. The GitHub path is opt-in (`use_gh`, `gh_runner` of `plan_client` and `run`); the default path
is still `NetTransport`. The Pilot 1 driver `scripts/wp8b_pilot1.py` always sets `use_gh` for the three Crew sources.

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

The cap of 10 source-acquisition requests is bounded, not unconditionally guaranteed (details: `wp8b-gh-behavior-findings.md` and the module text of
`github_source.py`). `gh` follows redirects by itself, so the production runner reads `GH_DEBUG=api` hop lines and kills the process at the second one;
one request plus one in-flight redirect hop is reserved per invocation, so with a budget of 10 at most 9 invocations start. An observed redirect stops the
run (`REDIRECT_OBSERVED`, persisted like a 403/429).

## Access-scope confirmation and stops

The access-scope confirmation is: the first source request returns 200 or 304, with no 403 and no 404. A 403, 404, 429 or any observed redirect stops the
run immediately. The report records it as an access-scope or limit result (`transport.access_scope_confirmation`: `CONFIRMED`, `DENIED_OR_LIMITED`,
`NOT_REQUESTED`). There is no retry.

## Optional state check

`--state-check` (default off) reads `gh api rate_limit` once before the sources. It is recorded as `state_check` in the report, is not counted against the
source budget of 10 and is not part of the source Recorder. It was never executed in this work.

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
| Budget precheck (reserve 2, pre-count, extra hops, pilot threshold) | 8 | 8 | 0 |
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
