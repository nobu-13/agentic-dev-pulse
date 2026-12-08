# Input retention review: committed `analysis-input` evidence

Scope: `docs/evidence/phase-1/functional/aidlc-agentic/analysis-input/` and `.../kiro-crew-agentic/analysis-input/`. Reviewed at the start of Quality Integration (FEAT-001, WP2). Phase 0 evidence was not touched. No history was rewritten. All values below were measured from the committed files (VERIFIED).

## What is stored

| File | Bytes | Excerpt lines | Excerpt characters | Section lines | Lines cut to 200 chars |
|---|---|---|---|---|---|
| aidlc-agentic/analysis-input/aidlc-release-v2.11.4.json | 27060 | 60 (of 144) | 10488 | 144 | 51 |
| aidlc-agentic/analysis-input/aidlc-release-v2.11.5.json | 26773 | 60 (of 100) | 10206 | 100 | 48 |
| kiro-crew-agentic/analysis-input/kiro-release-v0.14.3.json | 5813 | 7 (of 14) | 1078 | 14 | 4 |

Each excerpt is one CHANGELOG line cut to the registry quote limit (`quote_limit_chars` 200, same limit for all sources). The remaining bytes are metadata, hashes and the record seed. The whole CHANGELOG section is not stored.

Analysis outputs (`analysis-output/*.json`, 8 to 10 KB each) and records (`run/updates`, `site-data`) hold only the quotes the agent chose: 10, 11 and 7 evidence references, 895, 826 and 713 characters in total.

## Findings

1. Retention exceeds what the analysis needed. The bundles keep about 10 KB of upstream text per AI-DLC version (60 lines), while the records quote about 0.9 KB. The per-line limit (200) is respected, but the sum is a long excerpt in aggregate. For AI-DLC the licence is MIT-0 (repository files) so the licence risk is low (INFERENCE: the licence text allows it, the registry `project_policy` says `no_full_reproduction`). The Kiro Crew bundle is small (Apache-2.0).
2. Truncation damaged meaning. 51 of 60 AI-DLC lines were cut at 200 characters in the middle of a line (48 for v2.11.5). A cut can drop a negation or a condition at the end of the line. The earlier outputs recorded the truncation under `unknowns`, so the effect is disclosed, but the analysis saw cut text (VERIFIED from `lines_cut_to_limit`).
3. The bundle is a working file, not an evidence artifact. The new workflow keeps bundles in a temp directory outside git. The old `analysis-input` directories are the only place where bundle text entered git.
4. The committed bundles are tied to `input_sha256` in the committed outputs. Editing them would break the link between output and input (VERIFIED by design: `input_sha256` is the canonical-JSON hash of the bundle).

## Impact

- Public exposure: the repository is the review surface for Draft PR #16. The bundles are readable there. No site data embeds them (`site-data` holds records only).
- Correctness: records derived from cut lines carry the disclosed gap. WP3 re-analyzes both versions with whole lines.
- Policy: the aggregate excerpt volume is larger than the project needs. It does not break the 200 character per quote rule.

## Options

| Option | Effect | Cost |
|---|---|---|
| A. Leave as is, add this review | Keeps the hash link. History stays intact. Aggregate excerpt stays in the tree. | None. Residual retention concern remains. |
| B. New commit that removes the `excerpt` text from the old bundles and keeps only `input_sha256`, counts and hashes | Removes the retained text from the working tree. History still holds it. The hash link to the output breaks (the stored hash can no longer be recomputed). | Small. Needs a note in each README. |
| C. New commit that deletes the old bundles after WP3 supersedes them, and keeps only a manifest (hashes, counts) | Same as B, cleaner. | Small. |
| D. Rewrite history | Would remove the text from history. | Forbidden here (no history rewrite). |

## Recommendation

Choose A for this feature. Choose C after WP3 has produced the replacement evidence (bundles outside git, records plus a coverage manifest in git), as a separate reviewed commit. The orchestrator or a human decides. Nothing was deleted in this change.

## New rule going forward (implemented in FEAT-001)

- `analyze-prepare` writes bundles to a temp directory. Evidence committed to git must not include `analysis-input/`.
- A record keeps quotes of at most `quote_limit_chars` (200) plus coverage ranges and counts (`source_metadata.changelog_coverage`), never CHANGELOG text.

## Resolution (pre-acceptance finalization)

Option C was implemented by the agent in a new commit: the three `analysis-input` bundles listed above were deleted and `input-retention-manifest.json` (same directory) records for each file its SHA-256, the `input_sha256` that the committed output binds, the sources, the analyzed scope, the counts and the reason. Constraints: the bundle hash can no longer be recomputed from the working tree; the files stay in Git history and in earlier clones; history was not rewritten and nothing was force-pushed. This is not a human approval of option C (a human may still ask for a different handling). The statements above describe the state before the removal.
