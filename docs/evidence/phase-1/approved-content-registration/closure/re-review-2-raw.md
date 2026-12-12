# Second final re-review: approval-check binds analyzed site fields to the approved record (PR #16)

Range `874dff7..867bbcd` (one commit), with spot re-checks of the whole PR range `cbbaa0a..867bbcd`. Reviewer model: Claude (exact version UNKNOWN). Independent agent, not the agent that wrote the change.

The commit closes the blocking finding of the previous re-review. For each analyzed item, `approval_check` now exports the approved record through `sitedata.export_site_data` and requires the index item (minus `human_review`) and the detail `labels`, `schema_version` and key set to equal that output. Every tamper case from the earlier round, and the extra fields asked about, now fails with `SITE_DATA_NOT_FROM_RECORD`. The registry hardening items (entry shape, repo-relative paths, whole-token `Total:`) are in and tested. Two reader-visible fields outside any approved record can still change with both gates passing: the "last verified" timestamp of Metadata-only items, and the index-level `whole_product_coverage` flag. Neither changes approved update content.

Watch for: (confirmed) on a Metadata-only item, setting index `last_verified_at` and detail `record.retrieved_at` to the same value (for example `2099-12-31T00:00:00Z`) passes `publish-check` and `approval-check`. That value then shows as "Last verified" on the detail page and becomes the "Last checked" date on the overview. (confirmed, pre-existing) Setting index `whole_product_coverage: true` passes both gates and makes the About page say "The data reports whole product coverage."

**Verdict**: APPROVED (requested scale: **APPROVED_WITH_ISSUES**, 0 blocking, 5 non-blocking)

## High-level view

The blocking finding is closed. `_expected_site` runs the real exporter on the approved record with a fixed clock. The approved record is already bound to the approval target by digest. Comparing exporter output with the published index and detail files therefore covers every exporter-derived display field: quick summary, sections, note, model, accuracy, dates, release status, source type, analysis state and origin, reader source, release classification, package, and extra keys. It also covers future registry approvals, because it does not depend on a byte-equal rebuild from one commit.

Metadata-only items still rely on `publish-check`, which rebuilds them from the contract record. `retrieved_at` is an input to that rebuild, though, not a record field, so it stays unbound. The closure document's "the same comparison" claim is true for every Metadata-only field except this one.

The remaining index-level fields mostly do not matter. The site never renders `generated_at`, `warnings` (the page warnings come from the loader), `unofficial` (the banner is unconditional), extra top-level keys or item order. Orphan detail files are never rendered because the loader is driven by the index, and duplicate index items are refused by `publish-check`. `whole_product_coverage` is the exception: the About page renders it, and neither gate checks it. The gap predates this PR and is a site-wide claim rather than approved content, so it is non-blocking.

The registry hardening works as asked. `package_paths` and `comment_must_contain` must be non-empty lists of non-empty strings. `manifest`, `package_paths` and `comment_evidence` must be normalized repo-relative paths. `Total: <n>` must match as a whole token. The new regex fails closed on `Total: 34.` (a trailing period), which only matters for the wording of future approval comments.

Nothing was relaxed. `publish_check.py`, `metadata_only.py`, `sitedata.py`, the registry, the workflow and `site/` are unchanged in the commit. The two edited tests keep their assertions. One moves its tampered manifest into a git-ignored repo path to satisfy the new path rule. The synthetic multi-approval fixtures switch to Metadata-only-shaped records. As a result, the new site-field comparison is exercised on the real 34-item data but not on a synthetic future approval. pytest: 1666 passed, 2 skipped (closure artifact hashes, unrelated backfill). Vitest: 381 passed.

The earlier re-confirmations still hold. The three blocking findings from the first review stay resolved, and nothing they depend on changed in this commit. Both approval comments keep their scope: the content comment is the only registry entry, the contract comment is still refused as a content approval, and neither is treated as approval to merge or deploy. `approval-check --live` passes on HEAD, which also re-confirms that all 34 `data/site-data` records equal the records at the approval target `cbbaa0a`. In `deploy-pages.yml`, `approval-check --live` still runs before `npm ci`, the build and the upload, with no `if:` or `continue-on-error`. The build job's permissions are `contents: read` and `pull-requests: read`. `PUBLIC_GA_MEASUREMENT_ID` is set only in the production build step, and `analytics.ts` and `preview.ts` are unchanged. In a fresh depth-1 clone of `867bbcd` where `cbbaa0a` was absent, `approval-check --live` fetched the target by SHA and passed. `data/` is unchanged since `874dff7`. `docs/evidence` relative to `cbbaa0a` is still 24 additions; the two closure files edited in this commit were themselves added within this PR. `main` is `25e9e17`. PR #16 is an open, unmerged draft at `867bbcd`. Only `build` runs exist, and the only deployment is `04798d4` from 2026-12-10.

<details>
<summary>Issues (5)</summary>

1. **Metadata-only "last verified" is unbound (non-blocking)**: index `last_verified_at` and detail `record.retrieved_at` of a Metadata-only item can be set to any matching string with both gates passing. Bind it, for example by recording it per item in the approval manifest, or by requiring it to be a valid timestamp no later than the registered `approved_at`. Then correct item 5 of `closure/deployment-approval-integrity.md`, which says Metadata-only items get "the same comparison".
2. **`whole_product_coverage` unchecked (non-blocking, pre-existing)**: `true` passes both gates and changes the About page claim. Pin it to `false` in `publish-check` next to `published`, `preview_not_published` and `data_origin`, or bind the whole index header.
3. **Dangling evidence reference (non-blocking)**: `closure/tamper-detection-results.json` points to `closure/regression-results.md`, which does not exist at `867bbcd`. Write it in the final evidence commit or drop the reference.
4. **Pending closure state and hashes (non-blocking, expected)**: `closure/state.json` (superseding the top-level `contract_decision`) and `closure/artifact-sha256.txt` are not written yet, and `test_closure_evidence_artifact_hashes` still skips. Write both in the final evidence commit and confirm the test runs instead of skipping.
5. **No synthetic analyzed-item approval in tests (non-blocking)**: the synthetic future-approval fixtures are Metadata-only-shaped, so `SITE_DATA_NOT_FROM_RECORD` is tested only on the current data. Add one synthetic approval with a minimal valid v2 analyzed record. Optionally, document that the comment needs `Total: <n>` with no trailing period.

</details>

<details>
<summary>Details</summary>

## Tamper results on temporary copies

Each case ran on a fresh copy of `data/`, through `PC.check_published(..., allow_any_dir=True)` and `AC.check(...)` (offline evidence source). The baseline and the unmodified repository also pass `approval-check --live`. Item ids: `aidlc-release-v0.1.7` (release), `aidlc-tag-v2.1.1` (Tag-only), `aidlc-metadata-only-v0.1.0` (Metadata-only).

```
case                                         publish-check              approval-check
baseline                                     PASS                       PASS
labels.analysis.quick_summary (text+action)  PASS                       SITE_DATA_NOT_FROM_RECORD
labels.analysis.sections                     PASS                       SITE_DATA_NOT_FROM_RECORD
labels.analysis.note / model / accuracy      PASS                       SITE_DATA_NOT_FROM_RECORD (each)
labels.analysis_state                        PASS                       SITE_DATA_NOT_FROM_RECORD
labels.reader_source (tag)                   TAG_ONLY_SOURCE_INVALID    SITE_DATA_NOT_FROM_RECORD
labels extra key / detail extra top key      PASS                       SITE_DATA_NOT_FROM_RECORD
detail schema_version                        PASS                       SITE_DATA_NOT_FROM_RECORD
index published_date / release_status        PASS                       SITE_DATA_NOT_FROM_RECORD
index source_type / analysis_state           PASS                       SITE_DATA_NOT_FROM_RECORD
index analysis_origin / last_verified_at     PASS                       SITE_DATA_NOT_FROM_RECORD
index package / extra item key               PASS                       SITE_DATA_NOT_FROM_RECORD
index reader_source / release_class. (tag)   TAG_ONLY_*                 SITE_DATA_NOT_FROM_RECORD
MO labels / detail record / index fields     MO_*_DIFFERS_FROM_RECORD   PASS
MO last_verified_at (index only)             MO_DETAIL_DIFFERS_...      PASS
MO last_verified_at + record.retrieved_at    PASS                       PASS          <- issue 1
index whole_product_coverage: true           PASS                       PASS          <- issue 2
index generated_at / warnings / unofficial   PASS                       PASS          (not rendered)
index extra top key / items reversed         PASS                       PASS          (not rendered / sorted)
orphan detail file not in index              PASS                       PASS          (not rendered)
duplicate index item                         DUPLICATE_UPDATE_ID        PASS
withdraw one item (index + detail)           PASS                       PASS          (allowed by design)
```

Analyzed-item `last_verified_at` is safe because the exporter takes it from `record.retrieved_at`, which is inside the approved digest. For Metadata-only items, `publish_check` (around lines 333-342) reads `lv = it["last_verified_at"]` from the index and builds the expected index and detail from it. Any value works if both files agree. `DetailPage.astro:161` renders it as "Last verified". `view.lastChecked` takes the latest `last_verified_at` across items, so a single future-dated Metadata-only item sets the "Last checked" date on the overview and package pages. The value is a verification timestamp, not reviewed text, and that is why this is non-blocking. Still, it is the one field from the original blocking list that remains unbound for one item kind.

`whole_product_coverage` is read in `StaticPage.astro:26`. `validate.ts` only checks that it is a boolean, and `publish_check.check_published` pins `published`, `preview_not_published`, `data_origin` and `local_dry_run`/`registry_overrides` but not this flag. Base `cbbaa0a` behaves the same, so the gap predates this PR.

## Fail-closed behavior of the new comparison

`_expected_site` catches `ValueError`, `KeyError` and `TypeError` and reports `SITE_DATA_NOT_FROM_RECORD`. A record the exporter skips (`removed`, or a state outside `states`) produces an `IndexError` that is not caught. It propagates out of `check`, and the CLI exits non-zero, so the deploy step still stops (likely; traced by reading, and such a record is already refused by `publish-check`). The fixed `_EXPORT_NOW` affects only the index `generated_at`, which is not compared.

## Registry hardening

`_repo_relative` rejects absolute paths, backslashes, non-normalized paths (`docs/../docs/x.md`, `./x`) and leading `..`. It also rejects legitimate names starting with `..`, which fails closed. The registry tests cover an empty list, a string, `[""]`, empty `package_paths`, `../`, an absolute path and a non-normalized path. `Total: 340` against 34 is refused. The closure document now lists as accepted limits that `package_paths` is not named in the comment text and that pytest is not a required status check on `main`.

</details>

<details>
<summary>File map</summary>

`src/adp/approval_check.py`: `_expected_site` and the `SITE_DATA_NOT_FROM_RECORD` comparison for analyzed items; `_repo_relative` and list-shape checks for registry entries; whole-token `Total:` regex. `tests/adp/test_adp_approval_check.py`: site-field tamper tests, extra detail key, registry shape and path tests, `Total: 340`; manifest-pin test moved into a git-ignored repo path; synthetic fixtures made Metadata-only-shaped. `docs/evidence/phase-1/approved-content-registration/closure/deployment-approval-integrity.md`: check items 5-6, detection table rows, two accepted limits. `closure/tamper-detection-results.json`: 35 results (was 20), and a reference to a not-yet-written `regression-results.md`.

Full diff: `git diff 874dff7..867bbcd` in `/projects/sandbox/agentic-dev-pulse`.

</details>
