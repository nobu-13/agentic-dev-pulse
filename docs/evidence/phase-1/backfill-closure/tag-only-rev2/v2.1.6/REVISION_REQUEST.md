# Revision request: Tag-only release-status wording (closure WP2)

This is a wording revision of the Integration output, not a new analysis. A and B outputs and the bundle are unchanged.

## Facts (from the bundle's `release_classification`, VERIFIED in the bundle)

- version: v2.1.6
- classification: TAG_ONLY
- github_release_exists: false
- published_date: None (state UNKNOWN)
- release_status of the tag candidate: unknown

`release_status=unknown` in the release-metadata line of the bundle does NOT mean that a Release of unknown status exists. It means the tag is not classified as a formal release. The two facts to keep apart: (1) no GitHub Release exists, so there is no Release publication date; (2) whether the tag counts as a formal release is not stated by the sources checked.

## Change

- `final_output.fields.unknowns[0]`: the status and date statement is replaced by a statement that says both facts.
- `final_output.summary`: one sentence says "tag-only release"; it is replaced by the same two facts.
- Nothing else changes: no other claim, no comparison entry, no new fact, no evidence, no coverage entry.

## Applied wording (en)

No GitHub Release exists for the tag v2.1.6 (`github_release_exists` is false), so the tag has no Release publication date. Whether this tag counts as a formal release is not stated in the sources checked. The 2026-07-03 in the CHANGELOG heading is a date written in the heading and is not treated as a publication date.

## Applied wording (ja)

タグ v2.1.6 に対応する GitHub Release は存在せず(`github_release_exists` は false)、Release としての公開日もない。このタグが正式リリースにあたるかどうかは、確認したソースには明記されていない。CHANGELOG 見出しの 2026-07-03 は見出しに書かれた日付であり、公開日としては扱わない。

## How this was applied

By the orchestrator as a deterministic edit (`scripts/closure_tagonly_revision.py`), because no separate Integration agent run was available in this session. Independence of the revised output is NOT_GUARANTEED.
