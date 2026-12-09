# AI-DLC v2.11.5 and v2.11.4: fact-checked analysis (operational readiness)

Date: 2026-12-09. Labels: VERIFIED (run in this task), REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED. **Nothing here is human-approved and nothing is independently verified.** Fact accuracy stays `UNCONFIRMED_PENDING_HUMAN_REVIEW`. Review table for a human: [`review-table.md`](review-table.md).

This supersedes `../../pre-acceptance/aidlc-final/` for review (that directory stays as history, with its own tests).

## What was done

- The Kiro agent of this session (model name **UNKNOWN**, not exposed) re-read the full CHANGELOG sections with the lines around each quote, compared every claim with its context, and corrected the analysis. Python selected candidates, rebuilt the bundles, validated and merged; no model was called by Python.
- Upstream is pinned by commit SHA (VERIFIED, `input-manifest.json` `pins`): v2.11.5 `30d674ed196c7051222130ce344bf513c82eff2b`, v2.11.4 `61fdb122428d86b56b7e8d598787095f2c97d3e1`. `CHANGELOG.md` was fetched with `contents/CHANGELOG.md?ref=<commit SHA>` (eligible sources `aidlc-tags`, `aidlc-git-files`; no Release Notes body, no kiro.dev). The file the analysis input was built from equals the file at the v2.11.5 commit (blob `b3c43106fee7f61059d694e47f7d94497fcf907b`). The v2.11.4 section is byte-identical at the v2.11.4 commit (blob `44dead06e5e437f87f14c7a416951693f61b78c4`), where it sits 100 lines higher.
- 15 changes (CORRECTED 10, ADDED 3, REMOVED 2) are listed in `review-table.md` with the upstream line that justifies each. Claims that did not match their context were corrected (plugin sync scope, update offer scope, plugin rebuild audience, `doctor --json` overstated, `infra` plan apply stage, Kiro harness wording, integration-branch rule condition). Claims without enough support were removed or made UNKNOWN.
- Validation: `analyze-ingest` ACCEPTED both outputs, Quality Gate REVIEW (only `review.unknowns`). Quotes: v2.11.5 14 quotes, 1,246 characters; v2.11.4 12 quotes, 1,453 characters (limit 1,500 per record, 200 per quote, none unused or duplicate). VERIFIED (`ingest-summary.json`, `gate-result.json`; counted by `tests/adp/test_adp_operational_readiness.py`).
- Claim check: Python checks that each quote is verbatim in a bundle line. The reading of each claim against its context was done by the same agent. NOT_INDEPENDENT, not a human check.

## Input reproducibility

The bundles are in a temp area outside git. `input_sha256` covers `prepared_at`, so a rebuilt bundle gets another hash for identical text (VERIFIED: the hashes of the pre-acceptance run were not reproducible; `source_content_sha256` and ranges were). The upstream text is pinned by the commit SHAs above instead.

## Site preview data

`site-data/` is the `analyze-ingest` export (`preview_not_published` true, `published` false, `local_dry_run` true). `publish-check` refuses it by design. Use it for the local UI check: `docs/ops/ui-browser-check.md`.

## Reproduce

```
PYTHONPATH=src python3 -m adp.cli analyze-prepare --package aidlc --out <TEMP outside git> --local-enable --select aidlc-release-v2.11.5 --select aidlc-release-v2.11.4 --max-input-chars 40000
# the agent writes <TEMP>/analysis-output/<update_id>.json (docs/ops/agentic-analysis-instructions.md)
PYTHONPATH=src python3 -m adp.cli analyze-ingest --package aidlc --out <TEMP> --local-enable
```

## Not done

No human fact check. No AWS environment, CodeBuild project, Kiro session or CDK/Terraform run. Upstream measurements (seconds, approval cards) were not reproduced.

## Superseded (content quality, run 2)

**SUPERSEDED for review by `../../content-quality/aidlc-final/`** (prompt v3, commit-pinned references, own-commit line numbers, change coverage, documentation supplements). This directory stays as history and its tests still apply. Known defects of this analysis: all 26 references lack pinning fields and the 12 v2.11.4 line numbers are 100 too high (see `../../content-quality/verify-refs-existing-analyses.json`).
