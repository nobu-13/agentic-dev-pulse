# Source scope labels and collection status in the site UI (WP8-A FEAT-004)

## Decision

The site no longer shows permission as a status. Each source shows two separate facts, rendered by the shared
`site/src/components/ScopeBadges.astro` (used by the package page of every product: AI-DLC, Kiro, future products):

| Fact | Values | Source of truth |
|---|---|---|
| Scope | EN `In Scope` / `Out of Scope`, JA `対象` / `対象外` | `classifications[source_id].scope` in `sources.json` (or an inline `classification`). When absent, derived like `adp.registry.source_scope`. |
| Collection status | `uncollected`, `failed`, `partial`, `complete` (EN Uncollected, Failed, Partial, Complete; JA 未収集, 失敗, 一部収集, 完了) | Derived from published data: none gives `uncollected`, some gives `partial`. `failed` and `complete` appear only when the source record carries `collection_status`. |

Permission and `enabled` never imply scope or collection. The removed strings are `許可待ち`, `許可済み`, `利用許諾確認中`, `Permission Pending`, `Permission Granted`
(a vitest check scans `site/src`). The site reads `sources.json` directly at build time (`loadRegistry`), so no Python export was needed.

Label mapping for tests: `sourceCounts` `{enabled} permitted, {unconfirmed} pending, {off} not enabled` became `{inScope} In Scope, {outScope} Out of Scope`
(ui-hardening test); Kiro lineup `4 sources, 3 permitted` became `4 sources, 4 In Scope` (round3 test). The JA division coverage words `対象`/`対象外` became
`取得を検証済み`/`未検証` so they do not collide with the scope label. The EN division coverage words follow the same meaning: `In scope`/`Not covered` became `Collection tested`/`Not verified`, so in English "In Scope" means only the classification (scope-labels test).

## Source display label (WP9)

The Sources list names a source by `SourceView.display`: `ENABLED` (automation and publication GRANTED), `COLLECTION_TARGET` (EN Collection target, JA 収集対象: enabled, ELIGIBLE, in scope, permission UNCONFIRMED, so collection-first: no explicit prohibition found, not a permission), `EXCLUDED` (EN Excluded, JA 除外: disabled, out of scope or a NOT_GRANTED permission) and `PENDING`. For the first two non-granted labels the Permissions row shows the label instead of `Not confirmed` and the help text says that no prohibition was found and that this is not a permission from the source owner. The registry state is not changed and `data-source-state` still reports the permission derived state.

## Completeness

Package pages show overall completeness (`data-overall-completeness`) apart from per-division completeness (one pill per lineup tile).
Overall is `complete` only when the package declares whole product coverage and every division is complete. Out of Scope sources are excluded from both.

## REAL Kiro view

A REAL view creates no approval. It is a display of records that are already published under the publication contract of main
(`adp publish-check`, `adp approval-check`, `human_review` markers in `data/site-data`). There is no view marker, no registry field and no new ledger.

`loadKiroView` accepts `data_origin: REAL` only when `kiroViewProblems` and `kiroRealProblems` return nothing. For every item of the view:

1. the record is in `data/site-data/index.json` (a published REAL index: `published` true, `preview_not_published` false, no dry run) and has a detail file;
2. publish-check item rules hold: `review_status` APPROVED or PUBLISHED, not removed, corrected, synthetic, preview or Metadata-only, package `kiro`,
   an APPROVED `human_review` marker equal in index and detail, `reviewed_content_sha256` = `record.content_sha256`, `reviewed_record_sha256` = digest of the record,
   `approved_review_digest` = digest of the reviewed form, marker equal to `record.approval` for APPROVED, stored revision equal to the record;
3. approval-check route: a merge-gated marker (`PR_MERGE`, `github-pr-merge`, `pr-merge`), a marker without `approval_ref` (new flow), or an `approval_ref`
   registered in `docs/approvals/registry.json`. The merge itself is gated by `adp publish-check --merge-context main`, which the deploy runs;
4. every source of the record is registered in `sources.json` and ELIGIBLE, and either publication GRANTED, or a collection-first source (classification IN_SCOPE, prohibition review RESOLVED, no known prohibition at PUBLISH, state UNCONFIRMED or CONDITIONAL with satisfied conditions, no revoked evidence; `sourceDisplayable`, mirror of `permission_gate.display_allowed`). An UNCONFIRMED state is never rewritten to GRANTED;
5. the item is that record: `record_sha256` equals the record content hash that the marker reviewed, and title, source URL, every quote and every statement text
   (except the adapter's "the record has no statement" lines) come from the published record; no `.invalid` source host.

Anything else is refused (`KIRO_REAL_VIEW_RECORD_NOT_PUBLISHED`, `..._NO_HUMAN_REVIEW`, `..._STALE_REVIEW`, `..._SYNTHETIC_HOST`, and the other `KIRO_REAL_VIEW_*` codes),
so the production build fails. SYNTHETIC still needs a preview deploy and is never accepted in a production build. As shipped, no Kiro record is published, so every REAL view is refused.

Python: `kiro_view.build_view(..., synthetic=False, published_data_dir=<data>, merge_context="main")` runs `publish_check.check_published` on that tree and binds each
entry to the published record (`REAL_VIEW_*` / `REAL_RECORD_*` errors), and sets the optional item field `record_sha256` (`schemas/kiro-view.schema.json`).
Without `published_data_dir` it still raises `REAL_VIEW_NOT_SUPPORTED`. `kiro_view_adapter.build_entry(..., real=True)` takes a record with a real source host.
