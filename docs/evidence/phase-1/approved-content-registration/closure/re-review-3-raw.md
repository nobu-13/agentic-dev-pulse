# Third final re-review: Metadata-only "last verified" and index claims bound in approval-check (PR #16)

Range `867bbcd..2d39b94` (one commit), with spot re-checks of the whole PR state at `2d39b94`. Reviewer model: Claude (exact version UNKNOWN). Independent agent, not the agent that wrote the change.

The commit addresses items 1, 2 and 5 of the second re-review. `approval_check.check` now refuses an index whose `whole_product_coverage` is not exactly `false` or whose `unofficial` is not exactly `true` (`INDEX_CLAIM`). It also requires each Metadata-only item's `last_verified_at` to be a `YYYY-MM-DDTHH:MM:SSZ` timestamp no later than the current time (`LAST_VERIFIED_INVALID`). A new synthetic test approves a real v2 analyzed record through a fresh registry entry and shows that a site-field edit on it gives `SITE_DATA_NOT_FROM_RECORD`. Nothing else in `src/`, `data/`, `site/`, the workflows or the registry changed, and both live gates pass on HEAD.

Watch for: (confirmed, stated limit) a Metadata-only "last verified" time can still be set to any past timestamp, including one just before the deploy. That makes an item look freshly verified, and it can move the overview's "Last checked" date forward to that time. The closure document states this limit. (confirmed, expected) `closure/regression-results.md`, `closure/state.json` and `closure/artifact-sha256.txt` are not written yet, so `test_closure_evidence_artifact_hashes` still skips.

**Verdict**: APPROVED (requested scale: **APPROVED_WITH_ISSUES**, 0 blocking, 3 non-blocking)

## High-level view

The second re-review's item 2 is closed by the `INDEX_CLAIM` check. It sits before the per-item loop, so it applies even to an empty index, and it uses identity comparison, so `"false"`, `0`, `1` and a missing key all fail. The exporter and `publish_check` already emit `unofficial: true, whole_product_coverage: false`, so the pin cannot reject current data.

Item 1 is closed as far as the commit claims. A future, malformed or non-string Metadata-only `last_verified_at` now fails `approval-check`. `publish-check`, which the deploy workflow runs first, still binds the detail `record.retrieved_at` to the index value, so the two gates together cover both files. Any past value is still possible. The closure document's item 5 and its accepted-limits list now state this, replacing the earlier "the same comparison" wording. The parser takes only the exact `Z` format, so values with milliseconds or `+00:00` fail closed. All 7 current Metadata-only items use the accepted format.

Item 5 is closed. `test_synthetic_future_analyzed_approval` builds a git repository with the committed v2.12.0 candidate record, a manifest, a registry entry drafted by `registry_entry_for_comment` and exporter-produced site data. It asserts a clean pass, then the `SITE_DATA_NOT_FROM_RECORD` refusal after a quick-summary edit. The existing synthetic fixtures gain `last_verified_at` and the two index claims to satisfy the new checks; their assertions are unchanged.

Nothing was relaxed. The commit only adds two checks and tests. `publish_check.py`, `metadata_only.py`, `sitedata.py`, `docs/approvals/`, `.github/`, `site/` and `data/` are unchanged since `867bbcd`. `approval-check --live` and `publish-check` both pass on HEAD, which re-confirms all 34 approved items against the live approval comment and the approval target `cbbaa0a`. pytest: 1794 passed, 2 skipped, 789 subtests passed. The tree at `867bbcd` collects 1790 tests, so the 6 new parametrized cases are the whole difference. The second review's "1666 passed" figure was presumably a miscount or a different collection. Vitest: 381 passed in 26 files.

The PR state at merge time matches what the earlier reviews established. `deploy-pages.yml` runs `publish-check`, then `approval-check --live`, before `npm ci`, the build and the Pages upload. PR #16 is an open, unmerged draft at `2d39b94`. `main` is `25e9e17`. The only deployment is still `04798d4` from 2026-12-10, and the `build` runs on `2d39b94` succeeded. `docs/evidence` relative to `cbbaa0a` is still additions only (24 files). The commit's only evidence edit is to `closure/deployment-approval-integrity.md`, which this PR added.

<details>
<summary>Issues (3)</summary>

1. **Metadata-only "last verified" accepts any past time (non-blocking, stated limit)**: a value just before the deploy passes and can move the overview "Last checked" date. To close it fully, record `last_verified_at` per Metadata-only item in the approval manifest, or bound it by the item's approval time. Otherwise keep the stated limit.
2. **Dangling evidence reference (non-blocking, expected)**: `closure/tamper-detection-results.json` still references `closure/regression-results.md`, which does not exist at `2d39b94`. Write it in the final evidence commit.
3. **Pending closure state and hashes (non-blocking, expected)**: `closure/state.json` and `closure/artifact-sha256.txt` are not written yet, and `test_closure_evidence_artifact_hashes` skips. After the final evidence commit, confirm the test runs and passes instead of skipping.

</details>

<details>
<summary>Details</summary>

## Tamper results on temporary copies

Each case ran on a fresh copy of `data/` in a temp directory, through `PC.check_published(..., allow_any_dir=True)` and `AC.check(...)` with the committed comment evidence. The Metadata-only item is `aidlc-metadata-only-v0.1.0`, and "both" means index `last_verified_at` and detail `record.retrieved_at` were set together. The wall clock was 2026-12-12T01:17Z.

```
case                                          publish-check                  approval-check
baseline                                      PASS                           PASS
MO both = 2099-12-31T00:00:00Z                PASS                           LAST_VERIFIED_INVALID
MO both = 2026-12-12T03:00:00Z (now + ~2h)    PASS                           LAST_VERIFIED_INVALID
MO both = 2020-01-01T00:00:00Z (past)         PASS                           PASS        <- stated limit
MO both = "yesterday"                         PASS                           LAST_VERIFIED_INVALID
MO both = ...:50.000Z / ...:50+00:00          PASS                           LAST_VERIFIED_INVALID (each)
MO both = null / 12345                        MO_LAST_VERIFIED               LAST_VERIFIED_INVALID
MO index only = 2099                          MO_DETAIL_DIFFERS_FROM_RECORD  LAST_VERIFIED_INVALID
index whole_product_coverage true/"false"/0   PASS                           INDEX_CLAIM (each)
index whole_product_coverage removed          PASS                           INDEX_CLAIM
index unofficial false / 1 / removed          PASS                           INDEX_CLAIM (each)
analyzed item index last_verified_at edited   PASS                           SITE_DATA_NOT_FROM_RECORD
```

## How the new checks behave

The timestamp check (`approval_check.py:271-278`) compares against `datetime.now(timezone.utc)` at check time. The deploy runner's clock therefore decides what counts as the future. A record verified a few seconds before a deploy on a runner with a slightly slow clock could fail closed, which is the safe direction. The check reads only the index value. Detail `record.retrieved_at` is bound to it by `publish-check` (`MO_DETAIL_DIFFERS_FROM_RECORD`), and `deploy-pages.yml:46` runs that step before `approval-check --live` at line 51. Running `approval-check` alone leaves the detail value unchecked, but the deploy path always runs both.

</details>

<details>
<summary>File map</summary>

`src/adp/approval_check.py`: `INDEX_CLAIM` pin of `whole_product_coverage`/`unofficial`; `LAST_VERIFIED_INVALID` check for Metadata-only items. `tests/adp/test_adp_approval_check.py`: parametrized last-verified and index-claim tests, a synthetic analyzed future approval in a temporary git repository, and synthetic fixtures updated with `last_verified_at` and the index claims. `docs/evidence/phase-1/approved-content-registration/closure/deployment-approval-integrity.md`: item 5 wording, two detection-table rows, two accepted limits (fields not compared, the `Total:` trailing-period rule).

Full diff: `git diff 867bbcd..2d39b94` in `/projects/sandbox/agentic-dev-pulse`.

</details>
