# WP4: Tag-only reader-facing source URL (follow-up of `integrated-content-improvement/tag-only-link-decision.md`)

The earlier decision (option B) kept `source_url`, `canonical_key` and the `aidlc-tags` reference in the `releases/tag/<version>` form and named the link in text. That URL form still reads like a GitHub Release page when a reader sees it. This follow-up separates the identifier from the link a reader gets. The old decision file is not edited.

## Contract (a display-only extension, no record field changes)

- `update_id` (`aidlc-tag-<version>`), `canonical_key`, `source_url`, `source_references`, `content_sha256`, `analysis.output_sha256` and the Review Digest of all 10 candidates are unchanged (VERIFIED by `tests/adp/test_adp_tag_only_reader_source.py`: identifiers equal the formally ingested base records, and deriving the field leaves the record and its Review Digest unchanged). Dedupe by `update_id` and `canonical_key` and the Input Manifest binding therefore behave as before.
- `adp.sitedata.reader_source(record)` derives, for `source_metadata.release_classification.classification == TAG_ONLY`, the object `{kind: "GIT_TAG_COMMIT", url: "https://github.com/<repository>/commit/<tag_commit_sha>", tag, commit_sha}` from `source_metadata.provenance` (repository, tag, tag_commit_sha). The site export writes it into the index item (`reader_source`) and the detail `labels.reader_source`, so it lives in `site-data` only, not in the record.
- Gate (`adp.publish_check._check_reader_source`, tightening only): a Tag-only record must have a derivable `reader_source`; index item and detail labels must both equal it; the URL must pass `urlcheck.https_url_problem` and must not contain `/releases/`. Failure code: `TAG_ONLY_SOURCE_INVALID`.
- Site: `site/src/lib/release.ts readerSource()` accepts the object only if kind is known, the URL is https, is not a `/releases/` URL and ends with `/commit/<commit_sha>`; `validate.ts` rejects a malformed `reader_source` on an index item; `DetailPage.astro` uses it for the official-source button and the aside link and labels it from `i18n` `detail.tagSource`. The component reads data, with no product-specific branch. A record without `reader_source` keeps the plain source link and label.
- Wording: EN "Open the Git commit of tag {tag} (no GitHub Release exists)", JA "タグ {tag} の Git コミットを開く(GitHub Release はありません)". EN and JA use the same URL and the same structure (VERIFIED by `site/tests/tag-only-source.test.ts`).

## Why the fixed commit and not `tree/<tag>`

A commit URL cannot move; a tag URL can be re-pointed. Both resolve (HTTP 200) for all 10, and `releases/tag/<tag>` also resolves, which is the reason it looks like a Release. The commit is the one the evidence already pins (`provenance.tag_commit_sha`).

## URL verification (VERIFIED, `tag-only-url-verification.json`)

For v2.1.1, v2.1.2, v2.1.3, v2.1.4, v2.1.5, v2.1.6, v2.1.7, v2.2.0, v2.3.0, v2.6.18 in `awslabs/aidlc-workflows`: `git/ref/tags/<tag>` exists (annotated tag for 9, lightweight for v2.6.18), the tag peels to the `tag_commit_sha` of the record, `commits/<sha>` exists, `releases/tags/<tag>` returns 404 (no GitHub Release), and an HTTP GET of the commit URL returns 200. The repository is the registered official source of the package (`aidlc-git-files`, `aidlc-tags`).

## Evidence regenerated because of the Gate change

The offline verification builds a throw-away data tree without `reader_source`, so the Tag-only rows now list `TAG_ONLY_SOURCE_INVALID` next to `TAG_ONLY_INCONSISTENT`; the Publication Gate still refuses all 34 (`NO_HUMAN_REVIEW`). `wp7/offline-verification.json`, `review-package/` (the 10 Tag-only files) and `wp1-wp2/offline-verification.json` were regenerated with their scripts.

## Not covered

- Metadata-only Tag-only records already carry the commit URL as their `source_url` (`adp.metadata_only`), so they need no change (REPORTED from code and tests, not re-run against live data).
- The Human Review Package still prints the identifier URL with "No GitHub Release exists" and the commit link as a separate row; unchanged.
- Whether Tag-only entries are published at all stays a human decision.
