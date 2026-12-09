# AI-DLC v2.11.5 and v2.11.4: final analysis (pre-acceptance)

Date: 2026-12-08. Labels: VERIFIED (run in this task), REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED. **Nothing here is human-approved.** Fact accuracy: UNCONFIRMED_PENDING_HUMAN_REVIEW. Review table for a human: [`review-table.md`](review-table.md).

> **Superseded for review** by `../../operational-readiness/aidlc-final/` (fact-checked against pinned upstream commits, claims corrected). This directory stays as history.

## What this is

A new analysis of the two latest stable AI-DLC releases under the 1,500 character quote budget ([`quote-policy.md`](../../../../design/phase-1/pre-acceptance/quote-policy.md)). It supersedes `../../quality-integration/aidlc-reanalysis/` for review purposes. That directory stays as history (its outputs hold 3.2 to 3.8 KB of quotes and are not valid under the new budget).

- Author of the analysis text: the Kiro agent of this session. Python selected candidates, built the bundles, validated and merged. No external AI API was called by Python.
- Model name: **UNKNOWN** (the environment does not show it; it was not guessed).
- Validation: `python3 -m adp.cli analyze-ingest --package aidlc --local-enable` ACCEPTED both outputs, gate verdict REVIEW (only `review.unknowns`, which lists UNKNOWN claims on purpose). VERIFIED (`ingest-summary.json`, `gate-result.json`).
- Claim check: Python checks that each quote is verbatim in a bundle line. The reading of each claim against its quote was done by the same agent while writing. It is not an independent-model check and not a human check. NOT_INDEPENDENT.
- Input: `analyze-prepare --max-input-chars 40000` (default budget unchanged). Bundles lived in a temp area outside git and are not kept. `input-manifest.json` records their hashes, ranges and chunk ranges. The hash cannot be recomputed from the repository.
- Sources used: `aidlc-release-meta`, `aidlc-git-files` (CHANGELOG section of the target version), and `aidlc-tags` for the tag commit SHA, all by read-only `gh api` GET. No Release Notes body, no kiro.dev, no third-party source.

## Closing the v2.11.4 gap

The earlier run left v2.11.4 lines 211 to 246 unread by the input budget. This run read lines 104 to 246 (107 non-blank lines, 9 chunks, all ANALYZED, integration performed). `unanalyzed_ranges` is empty. Claims that rest on the newly read lines: the `infra` plan now runs Code Generation and Build and Test (line 156 and 245), the breaking-for-scripts list (lines 237 to 246), and the unit-command, doctor and installer notes. VERIFIED from `input-manifest.json`.

## Quote volume and claims before and after

| Record | Quotes before | Quote chars before | Claims before | Quotes after | Quote chars after | Longest quote | Claims after |
|---|---|---|---|---|---|---|---|
| aidlc-release-v2.11.5 | 34 | 3,198 | 51 | 15 | 1,140 | 133 | 27 |
| aidlc-release-v2.11.4 | 34 | 3,794 | 51 | 14 | 1,337 | 145 | 28 |

"Before" is the prompt v2 run in `aidlc-reanalysis/` (VERIFIED by counting its outputs). The prompt v1 records under `../../functional/aidlc-agentic/` hold 11 and 10 quotes (826 and 895 characters), but cover only 60 cut lines of each section. Unused quotes before: 2 (v2.11.5) and 3 (v2.11.4); none now. Duplicates: none.

## What was cut and why

- Claims that needed several quotes for one detail were merged or dropped. A claim stays only when a quote of at most 200 characters (here at most 145) shows it.
- Dropped as weak or not specific to AWS developers: the third CONTEXTUAL_IMPACT item of each version. They are listed at the end of each version in the review table.
- Kept (2 per version): CI and automation jobs affected by changed exit codes and refusals (v2.11.5); Kiro plugin rebuild (v2.11.5); the `infra` plan writing CDK or Terraform behind a code plan approval (v2.11.4); the Kiro harness rename (v2.11.4). Each is INFERENCE with assumed AWS context, conditions and unverified items. There is no DIRECT_IMPACT, because no quoted line names AWS or Amazon.
- Where evidence was not enough, the item is UNKNOWN (for example exceptions to the changed exit codes).

## Not done

- No human fact check. The review table is for that.
- No AWS environment, CodeBuild project, Kiro session or CDK/Terraform run was used: every CONTEXTUAL item lists that under `unverified_items`.
- Upstream numbers (for example approval cards per run) are the CHANGELOG's own and were not reproduced.

## Site preview data

`site-data/` is the `analyze-ingest` export of the two records (`preview_not_published` true, `published` false, `local_dry_run` true, `registry_overrides` lists the three sources enabled in memory). Use it for the local UI check in `docs/ops/ui-browser-check.md`. `publish-check` refuses it by design (`LOCAL_DRY_RUN`, and it lives under `docs/evidence`).

## Reproduce

```
PYTHONPATH=src python3 -m adp.cli analyze-prepare --package aidlc --out <TEMP outside git> --local-enable --select aidlc-release-v2.11.5 --select aidlc-release-v2.11.4 --max-input-chars 40000
# the agent writes <TEMP>/analysis-output/<update_id>.json (docs/ops/agentic-analysis-instructions.md)
PYTHONPATH=src python3 -m adp.cli analyze-ingest --package aidlc --out <TEMP> --local-enable
```

The result will differ if upstream `CHANGELOG.md` changed (compare `source_content_sha256`).

> **Also superseded** by `../../content-quality/aidlc-final/` (content quality, prompt v3).
