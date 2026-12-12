# Batch R5 resume notes (v2.11.1, v2.11.2, v2.11.3)

Status: batch R5 COMPLETE. v2.11.1, v2.11.2, v2.11.3 INGESTED (formal ingest with manifest required, Quality Gate REVIEW, record REVIEW_REQUIRED). Committed locally as 'batch R5: v2.11.1 v2.11.2 v2.11.3'. Not pushed.

Integration sessions: kiro-subagent-r5-integration-<version>, model UNKNOWN. These were separate fresh sub-agent sessions run by the same orchestrating system, not separate Kiro Web sessions. Per-version hashes and digests are in batch-state.json. Next: batch R6 (v2.11.4 v2.11.5).

Deviations reported by the agents (recorded in batch-state.json, none changed the checks or the outcome):
- v2.11.1: left cmp-4 UNRESOLVED (MINOR), downgraded to UNKNOWN unknowns-5; one CONTRADICTION cmp-14 resolved.
- v2.11.2: left 1 SEMANTIC_PARITY warning (39 number-format differences, judged same meaning); did not copy Agent B's evidence id e67 (explained); read a platform tool-output spill file containing only its own output.
- v2.11.3: read a platform tool-output spill file containing only its own output.

Route R: Agent A/B outputs are reused (input_sha256 bound to the rebuilt bundle hash, validated at registration). The Integration output was written by an independent agent session that read only its own workspace. No earlier new-route Integration evidence exists for these versions.

Work root (outside the repo): /projects/sandbox/adp-recovery-work/R5 (bundles/ holds CHANGELOG excerpts, never commit). Per version: `<work>/<version>/{manifests,rebuilt,run,workspaces/integration}`.

Checks before commit: credential pattern scan of batch-R5 found nothing. Longest verbatim run between FACT claim text (en) and cited source lines (dual_pilot_metrics.verbatim_proxy, informational): v2.11.1 191 chars (33 words; 5 claims with a run of 25 words or more), v2.11.2 199 chars (32 words; 10 claims), v2.11.3 199 chars (35 words; 15 claims); none over the 200 character quote limit.

## Resume rule
Versions with state INGESTED are skipped. If a work dir is lost, re-run `recovery_wp1_restore.py --versions ... --bundle-dir`, then `recovery_batch.py manifest` (--bundle, --max-input-chars 40000) and `prepare`.
