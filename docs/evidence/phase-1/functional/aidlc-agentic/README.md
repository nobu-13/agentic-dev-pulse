# AI-DLC agentic analysis (real run, WP4)

Run date: 2026-12-08. Target: `awslabs/aidlc-workflows`. Labels: VERIFIED (observed in this run), INFERENCE, UNKNOWN, NOT_EXECUTED.

## Result

| Item | Value |
|---|---|
| Records | `aidlc-release-v2.11.5`, `aidlc-release-v2.11.4` (latest two stable releases, VERIFIED from the plan) |
| `analysis.origin` | `AGENT_INFERENCE`, `ai_generated` true (VERIFIED in `run/updates/*.json`) |
| Author of the analysis text | The Kiro agent of this session wrote `analysis-output/*.json` by reading `analysis-input/*.json`. Python selected candidates, built bundles, validated and merged. No external AI API was called. |
| Model name | `UNKNOWN`. The environment does not expose it to the agent. It was not guessed. |
| Validation | Both outputs ACCEPTED on the first ingest (VERIFIED, `ingest-summary.json`). No rejection occurred, so none is recorded. Negative cases are covered by `tests/adp/test_adp_agentic.py`. |
| Gate | `REVIEW` (VERIFIED, `gate-result.json`). The only failed check is `review.unknowns` (UNKNOWN claims are listed on purpose). `analysis.agentic` PASSED for both records. |
| Delivery | Dry run `DRY_RUN_OK` for both. `remote_writes` 0. No branch, PR or push. |
| Site data | `site-data/` is a preview (`preview_not_published` true). Nothing is published. |
| Fact accuracy | **UNCONFIRMED_PENDING_HUMAN_REVIEW.** Accuracy metrics stay NOT_MEASURED. No human approval is recorded anywhere in these files. |

## Sources used

- VERIFIED: `aidlc-release-meta` (version, date, prerelease flag, URL), `aidlc-git-files` (`CHANGELOG.md` section of the target version only), through read-only `gh api` GET. `aidlc-tags` was also collected for completeness (tag candidates are covered by releases).
- Not used: Release Notes bodies (`aidlc-release-notes` stays disabled, `release_notes_body_used` false), README, Pages, third-party sources.
- The registry `sources.json` is unchanged (all `enabled=false`). Sources were enabled in memory with `--local-enable`.
- Scope (VERIFIED, `prepare-summary.json`): all three required or auxiliary GitHub sources `COMPLETE_HISTORY`, package state COMPLETE.

## Excerpt storage

> **Retention option C applied (pre-acceptance).** The `analysis-input/` files described below were removed in a new commit and replaced by `../../quality-integration/input-retention-manifest.json` (original hashes, sources, scope, counts, reason). `input_sha256` in `analysis-output/*.json` can no longer be recomputed from this tree. The files remain in Git history (last present at `a32ab11`). No history was rewritten.

`analysis-input/*.json` holds at most 60 non-blank lines of the version's CHANGELOG section, each cut to 200 characters (`quality.json` `quote_limit_chars`). The whole file and the section are not stored. For both versions the section is longer than the excerpt (v2.11.5: 100 lines, v2.11.4: 144 lines), so the analysis covers only the visible part. The outputs list this under `unknowns`.

## What the agent did (INFERENCE labels)

- FACT items cite `evidence_refs` with a verbatim quote of an excerpt (checked by the validator).
- INFERENCE items carry a `basis`. Examples: the audience for `unit pin` (v2.11.5), script review advice (both).
- `aws_developer_impact` is UNKNOWN for both versions: no excerpt mentions AWS or Amazon (VERIFIED by reading the bundles).

## Limits

- The validator checks structure and quote grounding. It cannot check that a FACT sentence is a correct reading of its quote. A human must check (see `review-checklist.md`).
- Both CHANGELOG sections have the line `Compatibility: breaking for scripts`. The scope of the breaking change is only partly visible.

## Reproduce

```
PYTHONPATH=src python3 -m adp.cli analyze-prepare --package aidlc --out DIR --local-enable --latest-stable 2
# the agent writes DIR/analysis-output/<update_id>.json (see docs/ops/agentic-analysis-instructions.md)
PYTHONPATH=src python3 -m adp.cli analyze-ingest --package aidlc --out DIR --local-enable --repo nobu-13/agentic-dev-pulse
```

Tests run for this feature: `python3 -m pytest -q` (see the commit). Browser or site build checks: NOT_EXECUTED here (no site change).
