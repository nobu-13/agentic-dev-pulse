# AI-DLC real-data run (M3, T3.3) and platform review (T3.7)

- Run date: 2026-12-08. Evidence: `docs/evidence/phase-1/m3/aidlc-real-run/`.
- Command (from `src/`): `python3 -m adp.cli run --package aidlc --out <dir> --local-enable --repo nobu-13/agentic-dev-pulse`
- Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. No human has reviewed the records or approved enablement.

## 1. What is real and what is not

| Item | Origin |
|---|---|
| Tags, Release metadata (tag, date, URL, prerelease and draft flags) and the heading and `Compatibility:` line of the matching `CHANGELOG.md` section of `awslabs/aidlc-workflows` | REAL. Read through `gh api` GET (REST) on 2026-12-08. |
| ja and en title, summary and claim text | TEMPLATE. Produced by `adp.analysis` from a fixed template. **No AI model was called.** Each record says `analysis.origin=DETERMINISTIC_TEMPLATE`, `ai_generated=false`, `accuracy=NOT_MEASURED`. |
| Quality Gate verdict (`REVIEW`, reason `review.unknowns`) | REAL computation on the real records. REVIEW is expected: each record lists one UNKNOWN claim (the change content was not analyzed). |
| Delivery | DRY RUN. Read-only re-checks against `nobu-13/agentic-dev-pulse` (REAL remote, GET only). `remote_writes=0`. No branch, no PR. |
| Metrics | `evidence_rate` is measured by a deterministic count over the two records. All other metrics are `NOT_MEASURED` with reason codes. `coverage_rate` is `NO_INDEPENDENT_INVENTORY`. |
| Site data (`site-data/`) | Preview of the two records, `preview_not_published=true`. Not published. |

Not read: Release Notes bodies (`aidlc-release-notes`), the Pages site, the Atom feed, issues. Those sources stay disabled.

## 2. Result

- Inventory: 30 tags and 30 Releases (first API page only, not an exhaustive history), 2 files.
- Plan: 62 candidates. NEW 2 (`aidlc-release-v2.11.5`, `aidlc-release-v2.11.4`, both stable). EXCLUDED 60: 28 prereleases (`PRERELEASE_EXCLUDED_MVP`), 30 tags that duplicate a Release (`TAG_COVERED_BY_RELEASE`), 2 files (`SUPPORTING_FILE_ONLY`). PENDING 0.
- Gate: REVIEW. Delivery: DRY_RUN_OK for both records.
- The `aidlc-*` sources were enabled in memory only (`--local-enable`). `sources.json` is unchanged and all sources are still `enabled=false`.
- Releases older than the first API page are not part of this run.

## 3. Platform fixes found by the run

| # | Problem | Fix |
|---|---|---|
| 1 | Prereleases were always `PENDING` with `PRERELEASE_POLICY_UNDECIDED`, which contradicts the recorded AI-DLC decision (prereleases excluded from the MVP). | `build_plan(prerelease_policy=...)`. `EXCLUDE_MVP` gives `EXCLUDED/PRERELEASE_EXCLUDED_MVP`. `UNDECIDED` (default, used by Kiro) keeps the old behavior. The policy is set per package in `packages/<id>/package.json`. Drafts stay `EXCLUDED/DRAFT_RELEASE`. |
| 2 | The Gate did not check release status against the policy. | New locked check `policy.release_status`: drafts always BLOCK, prereleases BLOCK under `EXCLUDE_MVP`. |
| 3 | A tag and its Release became two separate updates. | Tags whose version has a Release in the same collection are `EXCLUDED/TAG_COVERED_BY_RELEASE`. |
| 4 | Tag-only prereleases had status `unknown`. | Semver pre-release suffixes in tag names set `release_status=prerelease` (INFERENCE from the name). |
| 5 | Repository files (CHANGELOG, README) became NEW updates. | Files are `EXCLUDED/SUPPORTING_FILE_ONLY`. They are evidence for Releases, not updates. |
| 6 | `GhApiRemote.count_prs` sent `head=<branch>` without `owner:`. GitHub then ignores the filter and returns all open PRs, so the re-check reported `PR_EXISTS` for every branch. Found in this run. | The owner prefix is sent and results are filtered on `head.ref`. |
| 7 | `GhApiRemote` treated every failed request as "does not exist", so an outage would pass the pre-publication re-check. | Only HTTP 404 means absent. Other failures raise `REMOTE_READ_FAILED` or `REMOTE_WRITE_FAILED`. |

## 4. Known limits

- Only the first API page is read (30 items). A sustained backlog beyond 30 would be missed. Pagination is future work.
- File changes (CHANGELOG edits without a new Release) do not create updates.
- `published` state is not loaded from a remote yet (`--published-from` is not implemented), so a rerun on a merged repository must pass `published` programmatically.
