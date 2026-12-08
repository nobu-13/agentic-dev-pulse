# WP2 read-only check: pagination and remote published state

Run on 2026-12-08 with `gh api` GET only (no writes, `remote_writes=0`, delivery dry run). Sources were enabled in memory with `--local-enable`; `sources.json` is unchanged. No release body or file text is stored here. Labels: VERIFIED means observed in this run.

Command (both modes): `PYTHONPATH=src python3 -m adp.cli run --package aidlc --out <tmp> --repo nobu-13/agentic-dev-pulse --local-enable --mode initial|incremental --max-pages 10`

| Item | Result | Label |
|---|---|---|
| `awslabs/aidlc-workflows` tags | 108 tags in 2 pages (`per_page=100`), scope COMPLETE_HISTORY. The first page alone holds 100, so the old first-page-only run missed 8 | VERIFIED |
| Releases metadata | 98 releases in 1 page, scope COMPLETE_HISTORY | VERIFIED |
| Git files | 2 files, COMPLETE_HISTORY | VERIFIED |
| Package state / outcome | COMPLETE / UPDATES, 208 candidates (5 NEW to process, 28 PENDING, 175 EXCLUDED), Gate REVIEW, delivery DRY_RUN_OK | VERIFIED |
| Incremental mode | Same result: nothing is published on remote `main`, so no known item stops the walk. Releases fit in one page | VERIFIED |
| Remote published state (`nobu-13/agentic-dev-pulse` main) | Read through the git tree and blobs REST endpoints. Result: 0 published records, 0 versions, 0 duplicate candidate groups, 0 open `adp/` PRs, 0 orphan `adp/` branches | VERIFIED |

Defect found by this run and fixed: GitHub answers the next link as `/repositories/<id>/tags?page=2`, which the endpoint guard rejected. The paginator now keeps the registry path and takes only the query of the next link, after checking the path shape (`rebase_next`). Before the fix the real run ended with the tags source INCOMPLETE and package state COLLECTION_PARTIAL, as designed.

Not executed: incremental stop against a populated published state (no published records exist yet; covered by synthetic tests).
