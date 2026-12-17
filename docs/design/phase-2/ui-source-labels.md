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
`取得を検証済み`/`未検証` so they do not collide with the scope label.

## Completeness

Package pages show overall completeness (`data-overall-completeness`) apart from per-division completeness (one pill per lineup tile).
Overall is `complete` only when the package declares whole product coverage and every division is complete. Out of Scope sources are excluded from both.

## REAL Kiro view

`loadKiroView` accepts `data_origin: REAL` only when `kiroRealProblems` returns nothing:

1. the view passes `kiroViewProblems`;
2. a top-level `human_review` marker: `decision: APPROVED`, `reviewed_by`, `reviewed_at`, `approval_ref`, `approved_review_digest`;
3. the digest equals sha256 of the canonical view without `human_review`;
4. `docs/approvals/registry.json` has an entry with the same `approval_ref` whose `approved_kiro_view_digests` lists the digest;
5. no `example.invalid` source host.

Otherwise the earlier refusals remain (`KIRO_REAL_VIEW_NOT_APPROVED_FOR_PUBLICATION` and the new `KIRO_REAL_VIEW_*` codes). SYNTHETIC still needs a preview deploy
and is never accepted in a production build. No real approval was added to the repository: acceptance was verified only in an isolated clone with a simulated registry entry.

Requests to Python owners (not done here): add optional `human_review` to `schemas/kiro-view.schema.json`; let `adp.kiro_view.build_view`/`approval-check` know the
`approved_kiro_view_digests` registry field; `kiro_view.build_view` still raises `REAL_VIEW_NOT_SUPPORTED`.
