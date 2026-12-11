# Batch R6 resume notes (v2.11.4, v2.11.5)

Status: batch R6 COMPLETE. v2.11.4 and v2.11.5 INGESTED (formal ingest with manifest required, Quality Gate REVIEW, record REVIEW_REQUIRED). Committed locally as 'batch R6: v2.11.4 v2.11.5'. Not pushed.

Integration sessions: kiro-subagent-r6-integration-<version>, model UNKNOWN. These were separate fresh sub-agent sessions run by the same orchestrating system, not separate Kiro Web sessions. Per-version hashes and digests are in batch-state.json. Next: batch N1 (v2.1.1 v2.1.2 v2.1.3), route N (new independent Dual-Agent analysis).

Deviations reported by the agents (recorded in batch-state.json, none changed the checks or the outcome):
- v2.11.4: 1 SEMANTIC_PARITY warning left (digit vs number word, judged same meaning); 1 CONTRADICTION resolved (final text uses "may"); 2 UNSUPPORTED items dropped; wrote and deleted a scratch file output/.tmp in its workspace; read a platform tool-output spill file containing only its own output.
- v2.11.5: 1 SEMANTIC_PARITY warning left (digit vs number word, judged same meaning); read a platform tool-output spill file containing only its own output.

Route R: Agent A/B outputs are reused (input_sha256 bound to the rebuilt bundle hash, validated at registration). The Integration output was written by an independent agent session that read only its own workspace. No earlier new-route Integration evidence exists for these versions.

Work root (outside the repo): /projects/sandbox/adp-recovery-work/R6 (bundles/ holds CHANGELOG excerpts, never commit). Per version: `<work>/<version>/{manifests,rebuilt,run,workspaces/integration}`.

Checks before commit: credential pattern scan of batch-R6 found nothing. Longest verbatim run between FACT claim text (en) and cited source lines (dual_pilot_metrics.verbatim_proxy, informational): v2.11.4 200 chars (36 words; 31 claims with a run of 25 words or more), v2.11.5 196 chars (35 words; 19 claims); none over the 200 character quote limit.

## Resume rule
Versions with state INGESTED are skipped. If a work dir is lost, re-run `recovery_wp1_restore.py --versions ... --bundle-dir`, then `recovery_batch.py manifest` (--bundle, --max-input-chars 40000) and `prepare`.
