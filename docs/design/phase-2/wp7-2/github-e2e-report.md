# GitHub source through run_dry (WP7.2 completion, Track B)

Status: implemented on branch `feat/phase2-kiro-information-pipeline`. Synthetic only. H-1 is UNAPPROVED, WP8 is NOT_APPROVED, PR #18 is a draft. Nothing here enables a real source, a real transport or a publication.

## 1. Before and after

| | Before | After |
| --- | --- | --- |
| `kiro_collect.collect_github` | called only by its own tests (`test_adp_wp72_collect.py`) | called by `kiro_dryrun` step 4 for every `GITHUB_API` source |
| `run_dry` methods | `OFFICIAL_FEED`, `PERMITTED_WEB` | plus `GITHUB_API` |
| Acceptance of GitHub scenarios | kiro_collect unit tests only | `tests/adp/test_adp_wp72_github_e2e.py` (62 tests), all starting at `run_dry` |
| AI-DLC `GhApiClient` | not used | not used (a test checks the AST of `kiro_dryrun`, `kiro_collect`, `kiro_release`) |

There is one collector. `kiro_dryrun` has no GitHub code of its own besides the glue described below.

## 2. Design

`run_dry` steps 1 to 17 are unchanged for all three methods. Only step 4 (acquisition) dispatches on the registry method:

```
OFFICIAL_FEED / PERMITTED_WEB -> kiro_feed.request + parse (existing, with retry)
GITHUB_API                    -> kiro_collect.collect_github -> kiro_feed.request -> synthetic transport
```

`collect_github` goes through `kiro_feed.request` for every request, so the ACQUIRE gate, the exact endpoint list and the synthetic transport check run before each one. It reuses the existing `GitHubAdapter` for parsing and Link pagination.

### Fixture schema additions (`dryrun.json`)

- A source with `method: GITHUB_API` and relative API endpoints (`repos/example-org/<repo>/tags`, `/releases`, `/contents/<file>`). The owner must start with `example` (transport rule).
- Budget `pages` of a GitHub source are the https pin URLs of its endpoints (`kiro_collect.pin_url`), because `validate_budget` requires https pages. `max_pages` is the page cap per endpoint passed to the collector.
- Transport fixture keys are the relative paths. The query string is ignored for the lookup, so the outcome list of one path is the page sequence.
- `"conditional": true` (optional) makes the synthetic transport answer 304 for a matching validator.
- `"availability_products": {division: name}` (optional) passes the product name to the analysis (section 6).

### Normalization (step 5)

`kiro_collect.record_entries` builds entries from the collection. The text is composed from metadata only: tag name and commit, release version, date and flags, file path and hash. Release notes, README and file bodies are never copied (the fixture release carries a body that a test proves never reaches an artifact outside the private run state body store).

- Tag and release of one URL are one record. They share one combined text, so a moved tag changes the record content (CONTENT_UPDATE).
- The division of an entry comes from the division config for the source. It is not guessed.
- A fixed path file (`github-file`) is evidence, never a record. A tag without release metadata has no date and is stopped by the gate.

### Manifest and pins

Every request is pinned. A page request keeps its query as a path label (`.../tags/query/page_2`), because a pin URL may not have a query. The step 8 comparison, the manifest and the digest checks are the existing ones.

## 3. release_status for GitHub records (no hard-coded value)

The same rule as Track E applies: only an explicit statement decides. GitHub gives two kinds of explicit statements:

1. A release flag. `prerelease: true` gives `Release status: prerelease.` and `draft: true` gives `Release status: draft.` (draft is a BLOCK in the real gate). `prerelease: false` and `draft: false` say nothing: a published release is not inferred to be stable. (The existing `Candidate.release_status` of `adapters.py` infers stable from the flags. This path does not use it.)
2. A statement in a fixed path file: `Release status: <label> (product: <p>; version: <v>)`. The version is written in its normalized form (`1.1.0` for the tag `v1.1.0`). A statement without a version, for another product or another version, or with an unknown label does not apply (REVIEW).

`kiro_release.sentences_for` selects the sentences that name the record, and `kiro_release.derive` decides. The basis (`source_metadata.release_status_basis`) holds the file URL as anchor, the sentence, its hash, product, version, scope and the retrieval time. A flag and a file statement that disagree are a contradiction and the pipeline adds a BLOCK check that no scope waiver removes.

A changed file statement changes the text of the records it names (a note without the statement form), so those records are gated and analysed again. A record cannot keep a release_status that the file no longer states.

## 4. Scenario coverage (all through `run_dry`)

| Item | Tests |
| --- | --- |
| Git Tags | moved tag is CONTENT_UPDATE of one record; identical rerun is NO_UPDATES; tag without release is a gate BLOCK |
| Release Metadata | new release is the only NEW record; prerelease flag; draft flag is BLOCK; flag contradicting the file is BLOCK; stable is never inferred |
| Synthetic File Metadata | pinned but never a record; statement change updates the record; 4 non-applying statements give REVIEW |
| Pagination | 3 pages read and pinned; budget page limit is SCOPE_LIMITED and not complete; cycle, cross host and other endpoint links fail; content type, redirect and 404 fail |
| Conditional GET, ETag, Last-Modified, 304 | second run sends If-None-Match and If-Modified-Since, a 304 reuses the pinned body; one validator only sends one header; explicit 304 matches the pin; mismatched ETag, 304 without a request that carried validators, 304 with a body and a tampered cached body are refused; a changed file (200) moves the pin |
| Rate Limit | `x-ratelimit-remaining: 0` with a next page is BLOCKED_ACCESS and needs a human decision |
| Retry-After, 403, 429 | block record keeps status, raw `retry-after` and `blocked_at`; `acknowledge_block` applies the Retry-After rule (same day, 999999 s, invalid value fails closed, none) |
| Resume | 503, timeout, connection error and interruption resume to the preview of an uninterrupted run; after a 403/429 block and an acknowledgement the pages already read are not requested again; a tampered state body is refused |
| Permission revocation | PROCESS, PUBLISH, REDISTRIBUTE between runs refuse at step 5, 11, 14; ACQUIRE refuses before any request; revocation between two pages stops the collection |
| Same path for Feed, HTML, GitHub | one run with all three methods reaches PASS and a preview; one refused GitHub source refuses the whole run |
| Gate enforcement | a REVIEW verdict (forced at the gate call) refuses the GitHub preview and writes the private package; a gate artifact changed after the gate refuses at step 15 |

The input is `tests/adp/fixtures/kiro_synthetic/github/` (committed; `tests/adp/kiro_github_fx.py` generates it and a test checks they are equal).

## 5. Resume: the restart-from-page-1 limit

`kiro_collect` still walks from page 1 after a stop because `GitHubAdapter` keeps no cursor (the `resume` record keeps `restart: FROM_FIRST_PAGE`). What changed is the cost. `collect_github(..., replay=...)` answers a request from stored pages after `kiro_feed.check_plan` re-checked the gate, so no page is requested twice. `kiro_dryrun` stores every page read (also when the collection stopped) in the run state and passes them back when the same `run_id` runs again. The adapter was not changed.

Limits that remain:

- After a 403 or 429 the state is BLOCKED_ACCESS. A human decision (`acknowledge_block`, with the Retry-After rule) is required before the same `run_id` resumes. Whether the run counts as `resumed` in step 16 is false for blocked runs (existing behaviour of the dry run).
- There is no retry for a GitHub source. A 5xx or a timeout is an INTERRUPTED stop that resumes. The feed and HTML sources keep their retries.
- Request budgets are checked before the collection (remaining requests cap `max_pages`) and counted after it. The collector cannot be paused between two requests, so one collection may exceed a session budget by the requests it made and then stops with BUDGET_EXHAUSTED.
- On a `RATE_LIMIT_EXHAUSTED` stop the block record has `status: null` and no `retry_after` (the response was a 200), so only the same-UTC-day rule of `acknowledge_block` applies.
- A cached body that does not match its pin makes a 304 a refusal (fail closed). The run state has to be cleared by a human.
- Conditional GET is used for fixed path files only. Tags and releases lists are read in full on every run.

## 6. product= for availability

`kiro_analysis.build_input(..., product=None)` stores the product name in the bundle (and so in `bundle_sha256`) only when given. The stub agents, `validate_analysis` and `integrate` pass `bundle["product"]` to `assess_availability`, which rejects a GA or Preview claim whose subject is not exactly that product (SUBJECT_MISMATCH, status UNKNOWN). `run_dry` passes it only when `dryrun.json` has `availability_products`. Without that key nothing changes (WP7.1 bundles keep their hashes). In the Feed fixture, "The feature is in public preview" gives PREVIEW without the key and UNKNOWN with `{"ide": "Kiro IDE"}`. The GitHub metadata text contains no availability claim, so the setting does not change GitHub records.

## 7. Changed files

- `src/adp/kiro_collect.py`: replay, recorded responses, block headers, stop kind, `record_entries`, `request_pin_url`, transport faults as stops.
- `src/adp/kiro_dryrun.py`: GitHub dispatch in step 2 and 4, evidence split in step 5, evidence folding, `_release_of` with file evidence, `availability_products`.
- `src/adp/kiro_release.py`: `scoped_statements`, `sentences_for`.
- `src/adp/kiro_analysis.py`: optional `product` in `build_input` and its use in the availability decisions.
- Tests: `tests/adp/test_adp_wp72_github_e2e.py`, `tests/adp/kiro_github_fx.py`, `tests/adp/fixtures/kiro_synthetic/github/`.

No existing test was changed, deleted or skipped.
