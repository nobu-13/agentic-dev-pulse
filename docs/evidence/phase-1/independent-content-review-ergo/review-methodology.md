# Review methodology — Amazon Ergo

## Fixed target and independence

- Repository: `nobu-13/agentic-dev-pulse`
- PR #16 verified before work: `open`, `draft: true`, `merged: false`, head `feat/phase1-autonomous-mvp`, head SHA `c1defb1d0616046fb1a1ec6f6b66b1e44fd4efb1`.
- Expected main verified: `25e9e171dc111db499603301dde4073ccf5a2826`.
- Review branch `review/phase1-content-ergo` was created from `c1defb1d0616046fb1a1ec6f6b66b1e44fd4efb1`. No merge/rebase to a newer HEAD, no force push, no PR creation/approval/merge, no deployment.
- Claude and ChatGPT review outputs were not read. No other agent temporary directory was accessed. Batch state was written to `review-state.json` after each batch so work can resume.
- Model: Amazon Ergo (formal version UNKNOWN; selected by human in Kiro Web). The platform did not expose a version string, so the version is UNKNOWN. Model choice alone was not treated as proof of technical independence.

## Candidate identity (WP1 / WP7 / WP8)

For every candidate the review started from `docs/evidence/phase-1/reproducible-recovery/review-package/index.md`, using the latest formally ingested record only. Old backfill/integration outputs were not reviewed.

For each of the 27 analyzed records the review recorded and checked:

1. Version, record path, `content_sha256` (Record Hash) and `adp.publish_check.review_digest` (Review Digest) from the package/index.
2. Input bundle and input manifest SHA-256; the manifest's fixed `commit_sha`, `blob_sha`, `section_range`, and extracted section hashes.
3. The official `CHANGELOG.md` fetched from `awslabs/aidlc-workflows` at the manifest's fixed commit (not the current `main`). All 27 git blob SHAs matched the manifest exactly (`BLOB_MATCH`).
4. Release existence, release URL, published-at metadata, tag object and dereferenced tag commit against the GitHub API. All 17 formal-release commit SHAs and all 10 tag-only commit SHAs matched.
5. Tag-only items: tag exists, fixed commit matches, no GitHub Release object, no release published date, and no conflation of a CHANGELOG heading date with a publication date.
6. Metadata-only items: tag, fixed commit, exact release timestamp, official URL, `NOT_ANALYZED`, and the reason. `v0.1.0`/`v0.1.1` have no `CHANGELOG.md` at the pinned commit (contents API 404). `v0.1.2`–`v0.1.6` have a CHANGELOG but no heading for their own version.

No Release Notes body, README or unapproved supplementary file was used as analysis evidence. No 403/429 occurred; no alternate route was used.

## Claim-level verification (WP2 / WP3)

All 905 FACTs were individually checked, not sampled. The evidence base has 664 refs: 657 line-located CHANGELOG refs and 7 release-metadata refs (the tag-only assertions with no line number). A deterministic check confirmed every line-located excerpt exists in the cited pinned line(s) and every referenced blob/commit matches the manifest. One version (v2.12.0) also received a cross-language code/number parity scan over every claim; the same scan was then run over all 27 records to detect omitted commands, numbers or paths in JA.

Each FACT was then read semantically against the full cited source line(s), checking: existence, entailment (not string match), applicability conditions, exceptions, strength of assertion, cross-version contamination, commands/exit codes/paths/settings, breaking-change wording and security claims. Verdicts: SUPPORTED / PARTIALLY_SUPPORTED / UNSUPPORTED / CONTRADICTED / UNVERIFIABLE.

INFERENCE and UNKNOWN items were checked for: inference presented as fact, explicit premises, unsupported effects, UNKNOWN filled by guesswork, unmeasured performance/cost/security effects, and invented AWS relevance. AWS impact was accepted only when directly in the source or explicitly conditional.

## Completeness, language and reader value (WP4 / WP5 / WP6)

Each official section was compared with the article. Record-level `change_coverage` dispositions were inspected for non-cited units; dispositions were accepted only when the omitted item was genuinely minor (repository-internal CI, documentation wording, dependency maintenance). Title, Summary, Quick Summary, Technical Analysis, AWS Developer Impact, Compatibility, Security Considerations, Recommended Actions and Evidence were evaluated individually. Version-only titles receive improvement proposals; no unsupported title content is proposed.

Both JA and EN were read for all 1147 claims (905 FACT, 122 INFERENCE, 120 UNKNOWN). Semantic parity was checked for technical meaning, conditions, exceptions, certainty, numbers, commands, recommended actions and FACT/INFERENCE/UNKNOWN labels. Japanese and English prose quality were assessed as technical writing, not literal equivalence.

## Scoring (WP9 / WP10)

The WP9 rubric was used unchanged. Analyzed: technical accuracy 30, evidence alignment 25, completeness 15, developer usefulness 15, JA/EN consistency 10, readability 5. Metadata-only: version/tag/commit 30, release/published-at 25, official source 25, not-analyzed reason 15, display clarity 5. Grades: 95–100 EXCELLENT, 90–94 PASS, 80–89 MINOR_REVISION_REQUIRED, 70–79 MAJOR_REVISION_REQUIRED, <=69 FAIL. Any CONTRADICTED evidence or serious factual issue overrides the numeric score to not recommended for publication.

Findings use CRITICAL / HIGH / MEDIUM / LOW / SUGGESTION with required/optional status. No finding was created to inflate counts.

## Persistence and limits

Work was done in batches of 3–5 candidates with state saved after each batch. This directory contains only new review artifacts; existing records, prompts, gates, registries, UI, publication gates and `data/site-data/` were untouched. Article text was not corrected in place.

Limitations: no AI-DLC execution or runtime behavior verification; no repository source-code audit beyond the approved CHANGELOG; no Release Notes/README supplementation; no security exploit validation; no cost/performance measurement; tag creation timestamps were not used (tag-only publication dates remain UNKNOWN); model version and AI credit consumption are UNKNOWN/NOT_MEASURED; GitHub API request total is reconstructed rather than metered. Findings that require runtime confirmation remain UNKNOWN by design.
