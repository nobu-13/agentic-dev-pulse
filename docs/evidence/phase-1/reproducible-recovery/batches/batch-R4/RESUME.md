# Batch R4 resume notes (v2.9.0, v2.10.0, v2.11.0)

Status: batch R4 COMPLETE. v2.9.0, v2.10.0, v2.11.0 INGESTED (formal ingest with manifest required, Quality Gate REVIEW, record REVIEW_REQUIRED). Committed locally as 'batch R4: v2.9.0 v2.10.0 v2.11.0'. Not pushed.

Integration sessions: kiro-subagent-r4-integration-<version>, model UNKNOWN. These were separate fresh sub-agent sessions run by the same orchestrating system, not separate Kiro Web sessions. Per-version hashes and digests are in batch-state.json. Next: batch R5 (v2.11.1 v2.11.2 v2.11.3).

Deviations reported by the agents (recorded in batch-state.json, none changed the checks or the outcome):
- v2.9.0: touched /tmp/x with no effect.
- v2.10.0: none.
- v2.11.0: left 1 SEMANTIC_PARITY warning (agent judged same meaning); tried writing and removing /tmp/x and saw 'git status' output; touched /tmp/x with no effect.

Route R: Agent A/B outputs are reused (input_sha256 bound to the rebuilt bundle hash, validated at registration). The Integration output was written by an independent agent session that read only its own workspace. No earlier new-route Integration evidence exists for these versions.

Work root (outside the repo): /projects/sandbox/adp-recovery-work/R4 (bundles/ holds CHANGELOG excerpts, never commit). Per version: `<work>/<version>/{manifests,rebuilt,run,workspaces/integration}`.

Checks before commit: credential pattern scan of batch-R4 found nothing. Longest verbatim run between FACT claim text (en) and cited source lines (dual_pilot_metrics.verbatim_proxy, informational): v2.9.0 140 chars (22 words), v2.10.0 168 chars (16 words), v2.11.0 181 chars (34 words; 3 claims with a run of 25 words or more); none over the 200 character quote limit.

## Resume rule
Versions with state INGESTED are skipped. If a work dir is lost, re-run `recovery_wp1_restore.py --versions ... --bundle-dir`, then `recovery_batch.py manifest` (--bundle, --max-input-chars 40000) and `prepare`.
