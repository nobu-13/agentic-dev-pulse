# Batch N3 resume notes (v2.1.7, v2.2.0, v2.3.0)

Status: DONE. Operator finish and verify completed for all three versions (route NEW_ANALYSIS, state INGESTED_REVIEW_REQUIRED). Quality Gate verdict REVIEW for each (not BLOCK), record status REVIEW_REQUIRED, manifest-verify PASSED, no manifest or binding problems. Committed as 'batch N3: v2.1.7 v2.2.0 v2.3.0 (new analysis)'.

A and B outputs were written by separate fresh sub-agent sessions (`kiro-subagent-n3-agentA-<v>`, `kiro-subagent-n3-agentB-<v>`) and collected with `dual-collect`, `dual-register-run` and `dual-integration-prepare`. Integration sessions (`kiro-subagent-n3-integration-<v>`) were separate fresh sub-agent sessions (not Kiro Web sessions), read only the integration workspace, and `scripts/recovery_batch.py finish` collected and ingested them. The v2.2.0 integration agent saw a truncated-output spill path and did not open it; the others reported no deviations.

Route N, same as batches N1 and N2: the old A/B outputs are bound to an old-generator bundle that `manifest-build` refuses (NOT_REPRODUCIBLE), so a new independent Dual-Agent analysis is run (authorized by the user). Per version a NEW Input Bundle was built with the current generator through `analyze-prepare` (formal registry, Contents API at the fixed commit, blob SHA checked, `--max-input-chars 40000`). The manifest was built and verified, `manifest-rebuild` reproduces the hash (MATCH), and a new dual run id was created. A and B workspaces hold only the bundle, a worksheet, `INSTRUCTIONS.md`, the schema, the role brief and an empty `output/`.

Work root (outside the repo): /projects/sandbox/adp-recovery-work/N3. Bundles hold CHANGELOG excerpts: never commit.

Display class: repo logic classifies all three as Tag-only (TAG_ONLY), including v2.2.0 (update ids `aidlc-tag-<v>`). Classification not changed.

Persisted per version under `<v>/`: `agent-A-output.json`, `agent-B-output.json` (raw files; canonical hashes equal those in `dual-run-manifest.json`, file hashes in batch-state.json), `integration-output.json`, `manifests/`, `record.json`, `ingest-result.json`, `dual-run-manifest.json`, `rebuild-report.json`. batch-state.json `ab_outputs` points to these committed files.

## Workspaces
- v2.1.7 A: /projects/sandbox/adp-recovery-work/N3/v2.1.7/workspaces/agent-A, B: .../agent-B
- v2.2.0 A: /projects/sandbox/adp-recovery-work/N3/v2.2.0/workspaces/agent-A, B: .../agent-B
- v2.3.0 A: /projects/sandbox/adp-recovery-work/N3/v2.3.0/workspaces/agent-A, B: .../agent-B

## Notes
- v2.2.0 Agent B left one SEMANTIC_PARITY warning (10 ja/en number-format differences, 5 shown), judged same meaning.
- v2.1.7 Agent B wrote and deleted an empty /tmp/x (nothing read). Others reported no deviations. Agents saw platform tool-output spill paths but did not open them.
- Independence check (cross-text search): only source quotes, schema constants and the bundle hash are shared; recorded only. Claim text overlap A/B is 0.0 for all three. `manifest_rebuild` in batch-state.json equals rebuild-report.json (MATCH for all three).

## Next
Batch N4 (v2.6.18 only), route NEW_ANALYSIS: operator prepare-new, then A/B sessions, collect, Integration, finish, verify. See `../batch-N4/RESUME.md`.

## Resume rule
`prepare-new` refuses an existing `<work>/<v>/run`. If a work dir is lost, build a new one with `prepare-new <v> --work <new dir>`.
