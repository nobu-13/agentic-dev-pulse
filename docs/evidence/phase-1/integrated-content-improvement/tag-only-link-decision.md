# Tag-only source link: decision (FEAT-005)

## Question

The 10 Tag-only candidates (v2.1.1 to v2.1.7, v2.2.0, v2.3.0, v2.6.18) are git tags with no GitHub Release. Their records still carry `source_url`, `canonical_key` and the `aidlc-tags` source reference with a URL of the form `https://github.com/awslabs/aidlc-workflows/releases/tag/<version>`. FEAT-003 moved only the evidence references to the fixed commit of the tag. The open point was how the record and the Human Review Package name that link, so that it does not suggest that a formal Release exists, without breaking update ids and dedupe keys.

## Options compared

| Option | Effect on update id and dedupe | Effect on reproducibility | Risk of implying a Release |
|---|---|---|---|
| A. Rewrite `source_url` and `canonical_key` to `commit/<sha>` or `tree/<version>` | `canonical_key` is the dedupe key of the Gate (`adp.gate`, dedupe by `canonical_key`) and of the plan; a new key makes the same version a new item next to the old one | the Input Manifest binds `bundle_inputs.candidate.canonical_key` and `url`; a different key no longer matches the manifest, so the bundle hash chain breaks | none |
| B. Keep the identifiers, name the link by the record's release classification | unchanged | unchanged (no record field changes) | low, if every display names the link as the tag page |
| C. Add a new display field to each record | unchanged | changes the Review Digest of 10 records only to carry a label that the record already implies (`release_classification.classification` TAG_ONLY, `github_release_exists` false) | low |

## Decision

Option B.

- `source_url`, `canonical_key`, the `aidlc-tags` source reference URL and `update_id` (`aidlc-tag-<version>`) stay as they are. They are identifiers, not display text. On GitHub, that URL opens the page of the git tag; no Release Notes exist for these versions.
- The display name of the link is derived from the record: when `source_metadata.release_classification.classification` is `TAG_ONLY` (with `github_release_exists` false and `published_date` null), the link is named **"GitHub page of the git tag vX.Y.Z (no GitHub Release exists)"**, in Japanese **"GitHub のタグ vX.Y.Z のページ(GitHub Release はありません)"**. It is never called a Release page.
- The evidence link of a Tag-only record is the fixed commit of the tag (`https://github.com/awslabs/aidlc-workflows/commit/<tag commit>`), as set in FEAT-003.
- The Human Review Package (`review-package/<version>.md`, section 1) applies this rule. It shows the identifier URL with the words "No GitHub Release exists" and the fixed commit link as a separate row.
- The site already shows the Tag-only badge from the same field ("Tag-only (no GitHub Release)", `site/src/lib/release.ts` and `site/src/lib/i18n.ts`) and labels the link with the neutral text "Open the official source". The Publication Gate already refuses a Tag-only record presented as a Release (`adp.publish_check._check_tag_only`: TAG_ONLY_INCONSISTENT). No site or Gate change was made in this task. If the site later shows the link URL or a link title, it should use the names above (human decision, out of scope here).

## What a human confirms

- The link names above are acceptable for publication.
- Whether Tag-only entries are displayed at all (open since the reproducible recovery).
