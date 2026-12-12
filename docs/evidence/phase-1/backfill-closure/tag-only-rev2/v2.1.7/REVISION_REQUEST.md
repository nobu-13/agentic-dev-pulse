# Revision request: Tag-only release-status wording (closure WP2)

This is a wording revision of the Integration output, not a new analysis. A and B outputs and the bundle are unchanged.

## Facts (from the bundle's `release_classification`, VERIFIED in the bundle)

- version: v2.1.7
- classification: TAG_ONLY
- github_release_exists: false
- published_date: None (state UNKNOWN)
- release_status of the tag candidate: unknown

`release_status=unknown` in the release-metadata line of the bundle does NOT mean that a Release of unknown status exists. It means the tag is not classified as a formal release. The two facts to keep apart: (1) no GitHub Release exists, so there is no Release publication date; (2) whether the tag counts as a formal release is not stated by the sources checked.

## Change

- `final_output.fields.unknowns[1]`: the status and date statement is replaced by a statement that says both facts.
- Nothing else changes: no other claim, no comparison entry, no new fact, no evidence, no coverage entry.

## Applied wording (en)

No GitHub Release exists for the tag v2.1.7 (`github_release_exists` is false), so the tag has no Release publication date. Whether this tag counts as a formal release is not stated in the sources checked. The date in the CHANGELOG heading cannot be confirmed as a publication date.

## Applied wording (ja)

タグ v2.1.7 に対応する GitHub Release は存在せず(`github_release_exists` は false)、Release としての公開日もない。このタグが正式リリースにあたるかどうかは、確認したソースには明記されていない。CHANGELOG の見出しの日付を公開日と確認することはできない。

## How this was applied

By the orchestrator as a deterministic edit (`scripts/closure_tagonly_revision.py`), because no separate Integration agent run was available in this session. Independence of the revised output is NOT_GUARANTEED.
