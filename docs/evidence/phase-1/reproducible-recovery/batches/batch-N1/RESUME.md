# Batch N1 resume notes (v2.1.1, v2.1.2, v2.1.3)

Status: DONE. Operator finish and verify completed for all three versions (route NEW_ANALYSIS, state INGESTED_REVIEW_REQUIRED). Quality Gate verdict REVIEW for each (not BLOCK), record status REVIEW_REQUIRED, manifest-verify PASSED, no binding problems. Committed as 'batch N1: v2.1.1 v2.1.2 v2.1.3 (new analysis)'.

Route N: the old A/B outputs were bound to an old-generator bundle that `manifest-build` refuses (NOT_REPRODUCIBLE), so a new independent Dual-Agent analysis was run (authorized by the user) on a new current-generator bundle at the pinned commit. Labels: NEW_ANALYSIS, never REUSED.

Agent A and Agent B outputs were written by separate fresh sub-agent sessions (not Kiro Web sessions) and collected with `dual-collect` and `dual-register-run`. Integration sessions (`kiro-subagent-n1-integration-<v>`) read only the integration workspace; `scripts/recovery_batch.py finish` collected and ingested them. Scratch files: the v2.1.3 integration agent wrote and deleted /tmp/x (it contained only its own workspace input data); the others reported none.

Display class: all three are Tag-only (TAG_ONLY, no GitHub Release; update ids `aidlc-tag-<v>`), as in the committed old records.

Persisted per version under `<v>/`: `agent-A-output.json`, `agent-B-output.json`, `integration-output.json`, `manifests/`, `record.json` (ingested candidate), `ingest-result.json` (Quality Gate result and Review Digest), `dual-run-manifest.json`, `rebuild-report.json`. Bundles and workspaces stay outside the repo in /projects/sandbox/adp-recovery-work/N1 (never commit).

## Next
Batch N2 (v2.1.4, v2.1.5, v2.1.6), route NEW_ANALYSIS: see `../batch-N2/RESUME.md` (operator prepare-new, then A/B sessions, collect, Integration, finish, verify).
