# Human review package (WP9)

All entries are REVIEW_REQUIRED candidates. Nothing here is approved, registered or published.

**Template changes that alter reader-visible content need explicit human approval.** This covers the renderer, UI and shared-content
fixes of WP5 to WP7 (marked English fallback, reader view, approval wording, UI hardening). They change the page text of all 34 articles.

## Template-level wording that needs approval (not a record field)

- **Metadata-only note (7 pages: aidlc-metadata-only-v0.1.0 to v0.1.6).** The analysis-method card of the detail page shows a template text chosen by the recorded reason code
  (`site/src/lib/analysis.ts`, `METADATA_ONLY[...].detail`). It says the pipeline recorded that a later CHANGELOG has a section. It is not written into any record.
  The approved stored summary and index summary are shown unchanged (review r7). Approve or reject this note as a template change.
- **AWS impact badge wording.** "none" is replaced by "not stated" or "undetermined" on approved pages that had no direct and no contextual claim.
- **AWS impact class proposals.** `aws_impact_class` values in candidates come from a keyword heuristic (`suggest_class`). They are proposals; a person must read each claim.
- **Search term not in the address (analytics builds only).** With an analytics ID the updates search term is not written to the address bar (review r7). Back and Forward keep the term through in-memory history state (review r7 v2).
- **Version sort option on the updates list.** `version` (newest first) and `version-asc` sort choices were added as an explicit version-order option, a WP7 requirement of the Phase 1.1 task ("必要に応じて明示的なVersion順の選択肢を追加する"). Approve or reject as a template change.

## Counts

- Candidates: 34
- Records changed: 27
- Re-analyzed: 0; re-analysis avoided: 34
- Evidence added: 0 (none was needed, so no source license check was triggered)
- Machine-drafted Japanese basis translations awaiting review: 120 claims
- AWS impact class proposals awaiting semantic review: 5 claims

## Articles

- [aidlc-metadata-only-v0.1.0](aidlc-metadata-only-v0.1.0.md): renderer_fix, common_content (record unchanged)
- [aidlc-metadata-only-v0.1.1](aidlc-metadata-only-v0.1.1.md): renderer_fix, common_content (record unchanged)
- [aidlc-metadata-only-v0.1.2](aidlc-metadata-only-v0.1.2.md): renderer_fix, common_content (record unchanged)
- [aidlc-metadata-only-v0.1.3](aidlc-metadata-only-v0.1.3.md): renderer_fix, common_content (record unchanged)
- [aidlc-metadata-only-v0.1.4](aidlc-metadata-only-v0.1.4.md): renderer_fix, common_content (record unchanged)
- [aidlc-metadata-only-v0.1.5](aidlc-metadata-only-v0.1.5.md): renderer_fix, common_content (record unchanged)
- [aidlc-metadata-only-v0.1.6](aidlc-metadata-only-v0.1.6.md): renderer_fix, common_content (record unchanged)
- [aidlc-release-v0.1.7](aidlc-release-v0.1.7.md): renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix
- [aidlc-release-v0.1.8](aidlc-release-v0.1.8.md): renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix
- [aidlc-release-v1.0.0](aidlc-release-v1.0.0.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v1.0.1](aidlc-release-v1.0.1.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v2.10.0](aidlc-release-v2.10.0.md): renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix
- [aidlc-release-v2.11.0](aidlc-release-v2.11.0.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v2.11.1](aidlc-release-v2.11.1.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v2.11.2](aidlc-release-v2.11.2.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v2.11.3](aidlc-release-v2.11.3.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v2.11.4](aidlc-release-v2.11.4.md): renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix
- [aidlc-release-v2.11.5](aidlc-release-v2.11.5.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v2.12.0](aidlc-release-v2.12.0.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v2.7.0](aidlc-release-v2.7.0.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v2.8.0](aidlc-release-v2.8.0.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v2.8.1](aidlc-release-v2.8.1.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v2.8.2](aidlc-release-v2.8.2.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-release-v2.9.0](aidlc-release-v2.9.0.md): renderer_fix, common_content, language_field_fix, claim_fix, title_fix, text_fix
- [aidlc-tag-v2.1.1](aidlc-tag-v2.1.1.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-tag-v2.1.2](aidlc-tag-v2.1.2.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-tag-v2.1.3](aidlc-tag-v2.1.3.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-tag-v2.1.4](aidlc-tag-v2.1.4.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-tag-v2.1.5](aidlc-tag-v2.1.5.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-tag-v2.1.6](aidlc-tag-v2.1.6.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-tag-v2.1.7](aidlc-tag-v2.1.7.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-tag-v2.2.0](aidlc-tag-v2.2.0.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-tag-v2.3.0](aidlc-tag-v2.3.0.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
- [aidlc-tag-v2.6.18](aidlc-tag-v2.6.18.md): renderer_fix, common_content, language_field_fix, title_fix, text_fix
