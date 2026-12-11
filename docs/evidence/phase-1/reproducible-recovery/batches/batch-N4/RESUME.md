# Batch N4 resume notes (v2.6.18)

Status: DONE. Operator finish and verify completed (route NEW_ANALYSIS, state INGESTED_REVIEW_REQUIRED). Quality Gate verdict REVIEW (not BLOCK), record status REVIEW_REQUIRED, manifest-verify PASSED, no manifest or binding problems. The Integration session `kiro-subagent-n4-integration-v2.6.18` was a separate fresh sub-agent session (not a Kiro Web session); agent-check passed with no warnings; it saw a truncated-output spill path and did not open it, no rule deviations. A and B outputs were written by separate fresh sub-agent sessions (`kiro-subagent-n4-agentA-v2.6.18`, `kiro-subagent-n4-agentB-v2.6.18`; model UNKNOWN), agent-check passed, no deviations. Persisted under `v2.6.18/`: `agent-A-output.json`, `agent-B-output.json` (canonical hashes equal dual-run-manifest.json), `integration-output.json`, `manifests/`, `record.json`, `ingest-result.json`, `dual-run-manifest.json`, `rebuild-report.json`. This was the last batch; see `../RESUME-ALL.md`.

Route N, same as batches N1 to N3: the old A/B outputs are bound to an old-generator bundle that `manifest-build` refuses (NOT_REPRODUCIBLE), so a new independent Dual-Agent analysis is run (authorized by the user). A NEW Input Bundle was built with the current generator through `analyze-prepare` (formal registry, Contents API at the fixed commit, blob SHA checked, `--max-input-chars 40000`). The manifest was built and verified (PASSED), `manifest-rebuild` reproduces the hash (MATCH), and the dual run id is dual-a734a97ff73b. Fixed commit fbb1460c5225657dac7f5a025657785751b41634, CHANGELOG blob 3c4953bf3c4653d2efa6b295bb258be8cf023838.

Work root (outside the repo): /projects/sandbox/adp-recovery-work/N4. Bundles hold CHANGELOG excerpts: never commit.

Display class: repo logic classifies v2.6.18 as Tag-only (TAG_ONLY; update id `aidlc-tag-v2.6.18`).

## Workspaces
- v2.6.18 A: /projects/sandbox/adp-recovery-work/N4/v2.6.18/workspaces/agent-A
- v2.6.18 B: /projects/sandbox/adp-recovery-work/N4/v2.6.18/workspaces/agent-B

## Integration workspace
- /projects/sandbox/adp-recovery-work/N4/v2.6.18/workspaces/integration

## Next
None. All 27 versions are done. See `../RESUME-ALL.md` and `../overall-state.json`.

## Resume rule
`prepare-new` refuses an existing `<work>/<v>/run`. If a work dir is lost, build a new one with `prepare-new v2.6.18 --work <new dir>`.
