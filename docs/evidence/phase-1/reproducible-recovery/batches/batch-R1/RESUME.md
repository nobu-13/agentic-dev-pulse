# Batch R1 resume notes (v2.12.0, v0.1.7, v0.1.8)

Status: batch R1 COMPLETE. v2.12.0, v0.1.7, v0.1.8 INGESTED (formal ingest with manifest required, Quality Gate REVIEW, record REVIEW_REQUIRED). Committed locally as 'batch R1: v2.12.0 v0.1.7 v0.1.8'. Not pushed.

Integration sessions: kiro-subagent-r1-integration-<version>, model UNKNOWN. These were separate fresh sub-agent sessions run by the same orchestrating system, not separate Kiro Web sessions. Deviations noted by agents: the v2.12.0 agent ran an ls at the repo root and used /tmp/zz_b.txt as scratch. Per-version hashes and digests are in batch-state.json. Next: batch R2 (v1.0.0 v1.0.1 v2.7.0).

Route R: Agent A/B outputs are reused (input_sha256 bound to the rebuilt bundle hash, validated at registration). A new Integration output must be written by an independent agent session that reads only its own workspace. The earlier Integration outputs of v2.12.0 and v0.1.7 were derived by an operator from the old output; they are superseded in this revision and the old evidence stays unchanged. v0.1.8 has no earlier new-route record.

Work root (outside the repo): /projects/sandbox/adp-recovery-work/R1 (bundles/ holds CHANGELOG excerpts, never commit). Per version: `<work>/<version>/{manifests,rebuilt,run,workspaces/integration}`.

## Resume rule
Versions with state INGESTED are skipped. If a work dir is lost, re-run `recovery_wp1_restore.py --versions ... --bundle-dir`, then `recovery_batch.py manifest` (--max-input-chars 40000) and `prepare`.
