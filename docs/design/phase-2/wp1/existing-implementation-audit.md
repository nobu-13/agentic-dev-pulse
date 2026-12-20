# Existing implementation audit (Phase 2 WP1)

Status: DESIGN_ONLY_NOT_APPROVED. Base SHA `e2aea21c420b76867e6718f86115508d95a11359`. Labels: VERIFIED, INFERENCE, UNKNOWN, NOT_EXECUTED. Nothing here was run against Kiro data.

## 1. Conclusion

The pipeline is product neutral in its core (collection, plan, hashes, gate, run state, publication contract, UI). It has only been exercised on AI-DLC, whose source is a GitHub repository with tags, Releases and a `CHANGELOG.md`. The Kiro package is configured but dormant. Four gaps decide the Kiro design (VERIFIED unless noted):

1. No adapter can read `kiro.dev`. `FeedAdapter` is locked to reserved synthetic hosts and no HTML (`PERMITTED_WEB`) adapter exists.
2. Evidence pinning, the Input Manifest and Backfill assume a Git commit and a `CHANGELOG.md` section. A web or feed entry has no commit.
3. All `kiro.dev` permissions are `UNCONFIRMED` (H-1, UNAPPROVED). No code or data change may enable them before a rights basis is recorded as evidence.
4. The Kiro package can never reach `COMPLETE` while four required divisions have no source, so the Quality Gate BLOCKs every Kiro record with `completeness.partial` or an equivalent state rule. Whether this is intended for the Phase 2 first target is a design decision (INFERENCE from `division.py` and `test_gate_still_blocks_records_while_package_not_complete`).

## 2. Files and modules audited

### 2.1 `sources.json` and the registry (VERIFIED)

- 17 sources, schema `adp-sources/v1`. 10 for `kiro`, 7 for `aidlc`.
- Kiro sources:

| source_id | method | endpoint | eligibility | enabled | publication permission |
|---|---|---|---|---|---|
| kiro-changelog-feed | OFFICIAL_FEED | `https://kiro.dev/changelog/feed.xml` | CONDITIONAL | false | UNCONFIRMED |
| kiro-changelog-page | PERMITTED_WEB | `https://kiro.dev/changelog/` | CONDITIONAL | false | UNCONFIRMED |
| kiro-blog-feed | OFFICIAL_FEED | `https://kiro.dev/blog/feed.xml` | CONDITIONAL | false | UNCONFIRMED |
| kiro-docs | PERMITTED_WEB | `https://kiro.dev/docs/` | EXCLUDED | false | NOT_GRANTED |
| kiro-github-issues | GITHUB_API | `repos/kirodotdev/Kiro/issues` | EXCLUDED | false | NOT_GRANTED |
| kiro-crew-git-tags | GITHUB_API | `repos/kirodotdev/KiroCrew/tags` | ELIGIBLE | false | GRANTED |
| kiro-crew-release-meta | GITHUB_API | `repos/kirodotdev/KiroCrew/releases` | ELIGIBLE | false | GRANTED |
| kiro-crew-git-files | GITHUB_API | `repos/kirodotdev/KiroCrew/contents/CHANGELOG.md` | ELIGIBLE | false | GRANTED |
| kiro-crew-release-notes | GITHUB_API | `repos/kirodotdev/KiroCrew/releases` | CONDITIONAL | false | UNCONFIRMED |
| kiro-github-other | GITHUB_API | `repos/kirodotdev/powers` | EXCLUDED | false | NOT_GRANTED |

- `kiro-changelog-feed` records `robots_status: UNCHECKED`, terms URL `https://aws.amazon.com/terms/` (last_updated 2025-06-04, checked_at 2026-12-08 as written in the file), license `UNKNOWN` (scope Site Terms), condition "Written permission or documented human decision for machine access (H-1)" not satisfied (quoted from the registry as stored; WP2b rule: a documented human decision is not a rights basis, see `../wp1-1/terms-and-rights.md` section 2), `reeval_due` 2027-03-08. The stored `checked_at` (2026-12-08) is quoted as written.
- `schemas/sources.schema.json` has no package enum. Source methods `OFFICIAL_FEED`, `GITHUB_API`, `PERMITTED_WEB`, `MANUAL`. Permission states `GRANTED`, `NOT_GRANTED`, `CONDITIONAL`, `UNCONFIRMED`, `NOT_APPLICABLE`.
- `src/adp/registry.py`: `validate_registry`, `Registry`, `check_stage`, `check_manual`.

### 2.2 `packages/kiro` and `packages/aidlc` (VERIFIED)

- Both use `adp-package/v1`. They differ in repository (`kirodotdev/KiroCrew` vs `awslabs/aidlc-workflows`), source list, `prerelease_policy` (`UNDECIDED` vs `EXCLUDE_MVP`), and the `divisions` block (Kiro only).
- `packages/kiro/package.json` declares `max_updates_per_session: 5`, `whole_product_coverage: false`, `changelog_file: CHANGELOG.md`, and the package-wide sources (the three `kiro.dev` sources, docs, issues, other).
- `packages/kiro/quality.json` sets `completeness.partial`, `review.unknowns` and `review.unknown_status` to REVIEW.
- `src/adp/package.py`: `validate_package`, `load_package`, and `OFFICIAL_SITE_HOSTS = ("kiro.dev",)`.

### 2.3 `src/adp` modules (VERIFIED, read for function names and the lines cited in `reuse-matrix.json`)

| Module | Role | Product coupling |
|---|---|---|
| adapters.py | `GitHubAdapter`, `ManualAdapter`, `FeedAdapter`, `EndpointGuard`, `Candidate` | Feed adapter is synthetic only. No HTML adapter. |
| collection.py | `collect_package`, `completeness` | None |
| inventory.py | Release/tag/CHANGELOG snapshot | GitHub specific; AI-DLC wording and CLI defaults |
| division.py | Divisions and package state downgrade | Kiro names in `KNOWN_DIVISIONS` |
| plan.py | NEW, CONTENT_UPDATE, UNCHANGED, PENDING, EXCLUDED | None (AI-DLC comment) |
| util.py | `make_update_id`, `canonical_key`, `normalize_text`, hashes, `branch_name` | None |
| agentic.py, dual.py, coverage.py, quality.py | Input bundle, dual-agent runner, validation | CHANGELOG line units; `kiro.dev` forbidden marker; AI-DLC title in the prompt |
| pinning.py, input_manifest.py | Commit pinning and Reproducible Input Manifest | Git commit and `## [version]` CHANGELOG sections |
| gate.py | Quality Gate | None; per package severity config |
| run_state.py | Persisted run state and decisions | None |
| backfill.py | Batch backfill over an inventory snapshot | Version plus commit item key |
| delivery.py, delivery_run.py, publish_check.py, approval_check.py, metadata_only.py, sitedata.py | PR delivery and publication contract | None |
| scheduled.py | Scheduled task target check | None |

### 2.4 Schemas (VERIFIED)

`adp-input-manifest`, `agentic-analysis`, `dual-integration`, `metadata-only-record`, `metrics`, `plan`, `sources`, `update-record-v2`. `package` is a free string in the record schema. The record evidence `source_kind` enum already includes `WEB`. `source_type` includes `changelog_page` and `blog_post`.

### 2.5 Tests (VERIFIED, files read by name and the cited test functions)

`tests/adp/` has 70 test files. Kiro specific: `test_adp_kiro.py` (7 tests, covers disabled state, NOT_ENABLED, manual path, refusal of real Kiro feeds, Crew shaped synthetic plan, Crew registry shape, eligibility document) and `test_adp_division.py`. Baseline suite: 1794 passed, 2 skipped (see `baseline.md`).

### 2.6 Site (`site/src`, `site/tests`) (VERIFIED)

Names, descriptions, division names and icons for Kiro exist in `site/src/config/display-names.ts`. Pages are data driven. `site/src/lib/load.ts` defaults to an AI-DLC evidence directory when no data path is given. Site tests were not run (NOT_EXECUTED).

### 2.7 Phase 1 design and ops documents (VERIFIED)

Read: `kiro-product-division.md`, `source-eligibility-final/approval-package.md`, the dual-agent-optimization and backfill-readiness design documents (headings and constraints), `final-acceptance-audit/` file list, `docs/ops/publication-boundary.md`, `docs/ops/scheduled-run-state.md`, `docs/ops/scheduled-tasks/kiro.json`. Key rules carried into Phase 2: merge equals publication; agents never register a Scheduled Task or approve; no all-history analysis without a human decision; `NO_UPDATES` only after an exhaustive collection scope.

### 2.8 Workflows (VERIFIED)

`build.yml` (pull_request and push, read-only), `deploy-pages.yml` (manual, guarded), `deploy-preview-pages.yml`. None names a product.

## 3. AI-DLC specific hardcoding

Full list with line references: `reuse-matrix.json`, key `ai_dlc_hardcoding`. Summary: inventory CLI default repo and output names; AI-DLC title in the dual-agent prompt; CHANGELOG path and heading assumptions in pinning and the manifest; the default site data path; one-off Phase 1 scripts. No schema, no workflow and no gate check is AI-DLC specific. Whether the CHANGELOG-unit coverage rules in `coverage.py` fit a short Kiro changelog entry is UNKNOWN (not tested).

## 4. What this audit did not do

- No Kiro page or feed was fetched (see the terms and source documents for what was read, if anything).
- No Kiro analysis, collection, manifest, gate run or build was executed. NOT_EXECUTED.
- Test files were classified from names, function names and the specific tests cited; they were not all read line by line.
