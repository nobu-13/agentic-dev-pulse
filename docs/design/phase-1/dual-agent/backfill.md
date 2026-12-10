# Historical inventory and backfill foundation (WP6, WP7)

Status labels: VERIFIED (checked by code or command in this task), REPORTED (stated by a platform), INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

## Scope of this change

- Built: `src/adp/inventory.py` (WP6) and `src/adp/backfill.py` (WP7), CLI subcommands `inventory`, `backfill-init`, `backfill-run`, `backfill-complete`, `backfill-status`.
- Executed once: the read-only inventory of `awslabs/aidlc-workflows`. Evidence: `docs/evidence/phase-1/dual-agent/inventory/aidlc-inventory-snapshot.json` and `aidlc-inventory-report.md`.
- NOT_EXECUTED: a full backfill. No AI analysis of historical versions ran. Only synthetic data is used in tests. No external LLM API, AWS resource, API key, kiro.dev fetch or `data/site-data/` write is involved.

## WP6 Inventory

Sources (allowed scope: git files, tags, Release metadata of the official repository):

- `GET /repos/awslabs/aidlc-workflows/releases?per_page=100` and `/tags?per_page=100`, every page, following the `Link: rel="next"` header through `adapters.next_link` (same-host check). Only the metadata fields `tag_name`, `published_at`, `prerelease`, `draft`, `html_url` are copied. The Release body is never stored (`release_notes_body_used` is false).
- `CHANGELOG.md` at each tag commit from `raw.githubusercontent.com/<repo>/<commit>/CHANGELOG.md`, read for formal releases and tag-only versions only. The section of the version is located with `pinning.version_section`. Prerelease CHANGELOGs are not read.
- HTTP client: standard-library `urllib`, https only, hosts limited to `api.github.com` and `raw.githubusercontent.com`, no credentials. The fetch function is injectable, and tests use fakes only.

Completeness rule (VERIFIED by tests): the snapshot status is `COMPLETE` only if every page was read and every CHANGELOG read returned content or a definite 404. A failed or non-200 page, invalid JSON, a foreign `next` link, a hit page cap (`--max-pages`, default 50), rate limit exhaustion with more pages pending, or a CHANGELOG fetch failure makes it `INCOMPLETE` with the reasons in `problems`. The backfill refuses an INCOMPLETE snapshot.

Classes: `FORMAL_RELEASE`, `PRERELEASE`, `DRAFT`, `TAG_ONLY_FORMAL_CANDIDATE` (no Release, plain `vX.Y.Z` name), `TAG_ONLY_UNKNOWN` (formality not shown by the name, never guessed). Access: `OBTAINABLE` or `UNOBTAINABLE` (no commit). Duplicate versions are grouped by the name without the leading `v`. CHANGELOG states: `SECTION_FOUND`, `NO_SECTION`, `ABSENT`, `NOT_CHECKED`, `FETCH_FAILED`.

Result of the real run (fetched 2026-12-10T07:26:46Z, status COMPLETE, VERIFIED by the run itself):

| Item | Value |
|---|---|
| Total releases listed | 100 |
| Total tags listed | 110 |
| Formal releases | 24 |
| Prereleases | 76 |
| Tag-only formal candidates | 10 |
| Analyzable (formal or candidate, with CHANGELOG section) | 27 |
| Metadata-only (obtainable formal or candidate, no usable CHANGELOG section) | 7 |
| Unobtainable | 0 |
| Latest formal version | v2.12.0 |
| Oldest obtainable version | v0.1.0 |

Notes. The Releases list has exactly 100 entries, equal to the page size. The response carried no `rel="next"` link and a manual request for page 2 returned an empty list, so this is a real count and not a truncation. Drafts are visible only to authenticated callers, and the run was unauthenticated, so "0 drafts" is a lower bound. Tag-only versions have no publication date (`published_at` is UNKNOWN). Tag-only formality rests on the tag name only.

## WP7 Backfill

Operating mode: historical backfill is separate from scheduled collection. Every `backfill-init`, `backfill-run` and `backfill-complete` call exits with code 2 unless `--i-am-a-human-starting-a-historical-backfill` is given. Nothing registers this mode as a Scheduled Task.

Flow:

1. `inventory` writes the snapshot (no analysis).
2. `backfill-init --snapshot S --work-dir W [--version V ...]` creates `W/backfill-state.json` from a COMPLETE snapshot. Targets are formal releases and tag-only formal candidates that are obtainable. Prereleases, drafts, UNKNOWN formality and unobtainable versions are never targets (prerelease adoption awaits human judgment, `prerelease_policy` EXCLUDE_MVP).
3. `backfill-run --batch-size N` prepares at most N items: IN_PROGRESS (resume) first, then PENDING. FAILED items are retried only with `--retry-failed`.
4. For DETAILED and STANDARD items the run writes `W/items/<version>/work-item.json` (fixed commit, input hash, tier) and sets PREPARED. An operator then runs the existing path pinned to that commit: `analyze-prepare`, `dual-prepare`, Agent A, Agent B, Integration, `dual-ingest` (FEAT-002 engine).
5. `backfill-complete --version V --out <dual-ingest out dir>` marks the item DONE only if the dual manifest has exactly one update for the version, its bundle commit equals the fixed commit, the bundle `input_sha256` equals the item, the update is in `accepted`, the Quality Gate verdict is PASS or REVIEW, and the dual engine refused nothing. The evidence is then re-verified from the files (`dual.delivery_problems`, including attestation), so a hand-edited `ingest-summary.json` is not enough. Otherwise the item becomes FAILED with the reasons.

`backfill-run` refuses a snapshot whose sha256 differs from the one stored by `backfill-init` and a snapshot that is not COMPLETE. An item left PREPARED after a failed dual run is not selected again by design: run `backfill-complete` (it becomes FAILED with reasons, or DONE) and then `backfill-run --retry-failed`. This keeps an unfinished analysis from being silently prepared twice.

State and recovery: item states are PENDING, IN_PROGRESS, PREPARED, DONE, FAILED, SKIPPED. The state file is JSON, replaced atomically after each version, so an interruption loses at most the current version. There is no database and no server.

Duplicate prevention and reproducibility: the item key is `version@commit@input-hash`. The input hash covers repo, version, commit, CHANGELOG file hash and section hash. DONE items are never selected again. A version that is already DONE at another commit is FAILED with `COMMIT_MISMATCH`. If the snapshot no longer matches an item (commit or hash), the item is FAILED with `SNAPSHOT_MISMATCH`.

Tiers (decided from snapshot facts only, VERIFIED by tests; no importance is guessed):

- METADATA_ONLY: no commit, not a formal version, or no non-empty CHANGELOG section.
- DETAILED: the section contains the word "breaking", or at least 3 bullets under an Added/Features heading.
- STANDARD: any other non-empty section.

The thresholds are code constants (`FEATURE_BULLETS_DETAILED`) and are a heuristic over objective text, not a statement about real importance. A human may reassign tiers before analysis. On the real snapshot the tiers computed offline are DETAILED 16, STANDARD 11, METADATA_ONLY 7 for 34 targets (v2.11.5 and v2.11.4 are DETAILED). This was a computation only; nothing was analyzed.

METADATA_ONLY candidates: `W/candidates/<version>.json` holds facts only (version, commit, Release date and its source, permalink). `summary` is null. `publishable` is false, `publication_contract_check` is NOT_EXECUTED and `human_approval` is NOT_GRANTED. This code never sets approval. Publishing such an entry needs a check against the existing publication contract and a human decision. Analyzed candidates also carry `publishable: false`; the Publication Gate (`publish-check`) is unchanged and runs separately.

Time and credits: every item records `started_at`, `finished_at` and `elapsed_seconds` (operator wall time between start and completion, which includes waiting). Credits are `NOT_MEASURED` unless `backfill-complete --credits N --credits-source "<where the platform reported it>"` is given, which records `REPORTED`.

## Estimating the effort and cost of a full backfill

`backfill-status` prints `estimate`, always labeled INFERENCE:

- Counts: analyzed versions = DETAILED + STANDARD; agent runs = analyzed versions x 3 (Agent A, Agent B, Integration); human review items = analyzed + METADATA_ONLY.
- Current snapshot (INFERENCE): 27 analyzed versions, 81 agent runs, 7 metadata-only entries, 34 review items.
- Credits: `NOT_MEASURED` until at least one analyzed item has REPORTED credits. Then total = mean reported credits per analyzed version x analyzed versions (INFERENCE). A DETAILED version probably costs more than a STANDARD one, so measure a small batch of each tier (for example the WP5 versions v2.11.5 and v2.11.4 plus one STANDARD version) before extrapolating, and report the spread, not only the mean.
- Wall time: the same method using recorded `elapsed_seconds`; NOT_MEASURED when no item has completed.
- Version counts will grow with new releases; re-run `inventory` and `backfill-init` into a new work directory to refresh.

Full backfill remains unapproved. Approval, batch size and the order of tiers are human decisions.
