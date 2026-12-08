# Publication boundary re-review (WP6)

Scope: `src/adp/publish_check.py`, `.github/workflows/deploy-pages.yml`, the site `ADP_REQUIRE_PUBLISHED` guard (`site/src/lib/load.ts`), `docs/ops/publication-boundary.md`. Reviewer is the coding agent; this is not a human approval and records none. Nothing is published and `data/site-data/` does not exist, so `publish-check` fails closed on this repository (VERIFIED, `test_repo_data_dir_without_site_data_rejected`).

## Result per focus item

| # | Focus item | Status | Evidence (tests in `tests/adp/test_adp_publish_check.py`) |
|---|---|---|---|
| 1 | Deploy from a non-main ref is rejected | VERIFIED | Both jobs carry `if: ... github.ref == 'refs/heads/main'` and the `ADP_PAGES_DEPLOY_ENABLED` variable; trigger is `workflow_dispatch` only. `test_deploy_workflow_is_main_only_and_checks_first`. A real dispatch from a non-main ref: NOT_EXECUTED |
| 2 | Published data separated from evidence | VERIFIED | Only repository `data/` is accepted (`NOT_CANONICAL_DIR`), anything under `docs/evidence` is `EVIDENCE_PATH`, symlinks rejected. `test_arbitrary_dir_rejected_without_test_flag`, `test_evidence_dir_rejected_even_with_test_flag`, `test_updates_symlink_rejected` |
| 3 | Unreviewed article rejected | VERIFIED | `REVIEW_STATUS`, `NO_HUMAN_REVIEW` on index and detail, pending marker rejected, exporter never writes `published: true` or `human_review`. `test_negative_cases`, `test_exporter_*` |
| 4 | Synthetic data rejected | VERIFIED | `DATA_ORIGIN` (index, item, detail) and `SYNTHETIC`. `test_negative_cases` |
| 5 | Source Registry publication permission | VERIFIED | `UNKNOWN_SOURCE`, `SOURCE_NOT_ELIGIBLE`, `PUBLICATION_NOT_GRANTED`; all registry sources stay `enabled: false`. `test_source_*`, `test_unknown_source_rejected`, `test_not_eligible_source_rejected`, `test_registry_sources_stay_disabled` |
| 6 | Reviewed content equals published content | GAP, FIXED | Before: the marker had no link to the content, so a reviewed marker survived any edit. Now the marker carries `reviewed_content_sha256` (= `record.content_sha256`) and `reviewed_record_sha256` (= sha256 of the canonical JSON of the record, `review_digest`); index and detail markers must be identical and the index item must match the record. Tests: `test_review_binding_accepts_matching_digests`, `test_marker_without_digests_rejected`, `test_index_and_detail_markers_must_match`, `test_index_must_describe_the_reviewed_record` |
| 7 | Updated article is re-reviewed | GAP, FIXED | A changed source hash gives `STALE_REVIEW`, any record edit gives `RECORD_CHANGED_AFTER_REVIEW`, until a human writes a new marker. `test_updated_article_content_requires_re_review`, `test_record_edited_after_review_rejected` |
| 8 | Correction and deletion | VERIFIED | `removed`, `corrected`, `correction` on item or record are rejected (`REMOVED_OR_CORRECTED`, `REMOVED`, `CORRECTED`). `test_negative_cases`, `test_correction_and_removal_fields_reject`. Withdrawing an already deployed page needs a new deploy: operational, NOT_EXECUTED |

## Limits (stated explicitly)

- A `human_review` marker file does not prove a human approved anything. Anyone able to commit to `data/` can write one. Authority is `main` branch protection plus the Human Gate (both unchanged). `test_marker_file_alone_is_not_proof_of_approval` shows a well-formed marker written by an arbitrary name passes the check. UNKNOWN: whether the Ruleset enforces required review on `main` today (see `docs/ops/ruleset-recheck.md`; no Ruleset was changed).
- The digests bind the marker to the content; they do not authenticate the reviewer. No Trusted Anchor was added, by instruction.
- The site loader guard (`load.ts`) checks markers and labels but not the digests. `publish-check` runs before the build in the workflow and is authoritative. INFERENCE: a divergent loader is acceptable as a secondary gate.
- The marker format is new (two added fields). No real `data/site-data` exists, so no migration was needed.
