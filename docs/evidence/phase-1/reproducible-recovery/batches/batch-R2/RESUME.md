# Batch R2 resume notes (v1.0.0, v1.0.1, v2.7.0)

Status: batch R2 COMPLETE. v1.0.0, v1.0.1, v2.7.0 INGESTED (formal ingest with manifest required, Quality Gate REVIEW, record REVIEW_REQUIRED). Committed locally as 'batch R2: v1.0.0 v1.0.1 v2.7.0'. Not pushed.

Integration sessions: kiro-subagent-r2-integration-<version>, model UNKNOWN. These were separate fresh sub-agent sessions run by the same orchestrating system, not separate Kiro Web sessions. No deviations were reported by the agents. Per-version hashes and digests are in batch-state.json. Next: batch R3 (v2.8.0 v2.8.1 v2.8.2).

Route R: Agent A/B outputs are reused (input_sha256 bound to the rebuilt bundle hash, validated at registration). The Integration output was written by an independent agent session that read only its own workspace. No earlier new-route Integration evidence exists for these versions.

Work root (outside the repo): /projects/sandbox/adp-recovery-work/R2 (bundles/ holds CHANGELOG excerpts, never commit). Per version: `<work>/<version>/{manifests,rebuilt,run,workspaces/integration}`.

## Resume rule
Versions with state INGESTED are skipped. If a work dir is lost, re-run `recovery_wp1_restore.py --versions ... --bundle-dir`, then `recovery_batch.py manifest` (--max-input-chars 40000) and `prepare`.
