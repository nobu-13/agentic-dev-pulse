# Normalization and dedup design

Status: DESIGN_ONLY_NOT_APPROVED. Existing building blocks (VERIFIED in the audit): canonical key, update ID and content hash in `src/adp`. AI-DLC update IDs and URLs must not change; Kiro adds new ID namespaces only (`kiro-...`) and existing records are never rewritten.

## Reuse

Canonical key, update id and content hash functions are reused. The update-id derivation currently assumes version/tag; Kiro entries without a version need a date-plus-slug key (EXTEND, see reuse-matrix). The EXTEND must be additive: existing inputs produce byte-identical IDs, proven by a golden test over the 34 AI-DLC records.

## Relations

- same: identical canonical key (after URL normalization) or identical source entry guid. Merge into one update; keep all source refs.
- related: different entries that describe the same release (feed entry plus GitHub release, blog plus changelog). Keep separate records only if the content differs materially; link with `related_to`.
- different: distinct release, product or date.

Decision rule: same requires a matching entry identity (feed guid, else date plus slug) and a matching canonical key; fragment stripping never applies to the entry identity, so entries sharing one `/changelog/` page stay distinct; related requires same product and version string or same date plus title similarity at or above a threshold chosen in WP3 (INFERENCE, threshold UNKNOWN). Ambiguity resolves to related, never silent merge.

## The 13 dedup cases

1. Same entry from feed and page, identical content: same, one record.
2. Same entry, feed has summary, page has body: same, body wins for content hash, feed supplies metadata.
3. Same entry, edited later (typo): same, CONTENT_UPDATE with new content hash, update id unchanged.
4. Entry URL changes (slug rename), same guid: same via guid, alias recorded.
5. Same URL with tracking query or trailing slash: same after normalization. A fragment alone is not noise when it identifies one entry on a shared page: different entries stay different.
6. Kiro Crew GitHub release and kiro.dev changelog entry for the same version: related, linked; Crew division primary.
7. Tag exists without release: same product version, tag-only record stays metadata-only.
8. Two entries same date, different products: different.
9. Same version string for different products (for example 1.0 IDE and 1.0 CLI): different (product is part of key).
10. Multi-product single entry: same entry, several divisions, one record.
11. Blog post announcing a feature already in a changelog entry: related.
12. Entry removed from source: record stays, status SOURCE_REMOVED, never deleted automatically.
13. Prerelease then stable (rc then final): different versions, related; prerelease policy stays UNDECIDED.

## Hash scope

Content hash covers normalized text of fields permitted for processing only. It never stores raw bodies of CONDITIONAL sources.
