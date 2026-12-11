# Batch N2 resume notes (v2.1.4, v2.1.5, v2.1.6)

Status: DONE. Operator finish and verify completed for all three versions (route NEW_ANALYSIS, state INGESTED_REVIEW_REQUIRED). Quality Gate verdict REVIEW for each (not BLOCK), record status REVIEW_REQUIRED, manifest-verify PASSED, no binding problems. Committed as 'batch N2: v2.1.4 v2.1.5 v2.1.6 (new analysis)'.

Route N, same as batch N1: the old A/B outputs were bound to an old-generator bundle that `manifest-build` refuses (NOT_REPRODUCIBLE), so a new independent Dual-Agent analysis was run (authorized by the user) on a new current-generator bundle at the pinned commit. Labels: NEW_ANALYSIS, never REUSED.

Agent A and Agent B outputs were written by separate fresh sub-agent sessions (not Kiro Web sessions) and collected with `dual-collect` and `dual-register-run`. Integration sessions (`kiro-subagent-n2-integration-<v>`) read only the integration workspace; `scripts/recovery_batch.py finish` collected and ingested them. Scratch files: the v2.1.6 integration agent attempted one failed write to a path in the filesystem root (refused, read-only filesystem, nothing read); the others reported none.

Display class: all three are Tag-only (TAG_ONLY, no GitHub Release; update ids `aidlc-tag-<v>`).

Persisted per version under `<v>/`: `agent-A-output.json`, `agent-B-output.json`, `integration-output.json`, `manifests/`, `record.json`, `ingest-result.json`, `dual-run-manifest.json`, `rebuild-report.json`. Bundles and workspaces stay outside the repo in /projects/sandbox/adp-recovery-work/N2 (never commit).

## Next
Batch N3 (v2.1.7, v2.2.0, v2.3.0), route NEW_ANALYSIS: see `../batch-N3/RESUME.md`.
