# Content quality improvement: evidence (run 1)

Status labels: VERIFIED (a command ran in this task), REPORTED, INFERENCE, UNKNOWN. Nothing here is human-approved.

## `verify-refs-existing-analyses.json`

Output of the read-only command (GET of `contents/CHANGELOG.md?ref=<commit>` through the eligible `aidlc-git-files` endpoint, nothing written to a remote, no Release Notes body, no kiro.dev):

```
PYTHONPATH=src python3 -m adp.cli verify-refs --package aidlc \
  --site-data docs/evidence/phase-1/operational-readiness/aidlc-final/site-data \
  --pin aidlc-release-v2.11.5=30d674ed196c7051222130ce344bf513c82eff2b \
  --pin aidlc-release-v2.11.4=61fdb122428d86b56b7e8d598787095f2c97d3e1 \
  --out docs/evidence/phase-1/content-quality/verify-refs-existing-analyses.json
```

Result (VERIFIED, 26 stored evidence references = 14 for v2.11.5 + 12 for v2.11.4): `MATCH` 14, `LINE_SHIFTED` 12, no `HASH_MISMATCH`, no `QUOTE_NOT_IN_LINE`.

| Version | Own commit | Stored line numbers vs own commit | Quote text | Pinning fields |
|---|---|---|---|---|
| v2.11.5 | `30d674ed196c7051222130ce344bf513c82eff2b` | all 14 equal | all 14 verbatim in the line | missing on all 14 (`url` points at `blob/main/CHANGELOG.md`, no `source_commit_sha`, no `blob_sha`) |
| v2.11.4 | `61fdb122428d86b56b7e8d598787095f2c97d3e1` | all 12 are exactly 100 lines too high (they were taken from the v2.11.5 commit file); correct lines in the JSON `correct_file_line` | all 12 verbatim in the line at the correct line | missing on all 12 |

So for run 2: all 26 references need the new pinning fields (they will come from a regenerated analysis under prompt v3, not from editing), and the 12 v2.11.4 line numbers must be recomputed at `61fdb122...` (the stored `source_line_sha256` values matched, so the line texts are unchanged). `review-table.md` of `operational-readiness/aidlc-final` uses the old line numbers for v2.11.4 and needs the same correction. The existing analysis outputs and site data were not changed in run 1.

Bundles and inputs stay outside git (temp directory). This directory holds only the report (identifiers, hashes and line numbers, no upstream text).

## Run 2: regenerated analyses (`aidlc-final/`)

`aidlc-final/` holds the prompt v3 analyses of v2.11.5 and v2.11.4, written by the Kiro agent after reading the full CHANGELOG sections and documentation supplements at each version's commit. All 118 stored references MATCH their pinned commits (`aidlc-final/verify-refs.json`). It supersedes `../operational-readiness/aidlc-final/` for review. Self-evaluation: 83 of 100 for both versions (target 90 not reached); see `aidlc-final/self-evaluation.md`. Not human-approved, not independently verified.
