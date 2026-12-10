# Evidence: dual-agent optimization pilot

New evidence directory (past evidence was not modified). Design and reports: `docs/design/phase-1/dual-agent-optimization/`.

| Path | Content |
|---|---|
| `inventory/` | Fresh Inventory Snapshot and report (2026-12-10T08:51:05Z, COMPLETE) |
| `backfill/` | `backfill-state-final.json` (both items DONE), `backfill-state-failed-first-pass.json` (the pass that exposed defect 1), `backfill-transcript.txt` (init, run, simulated interruption and resume, complete, duplicate run, refused re-init, status, dry-run delivery), work items |
| `pilot/<version>/` | For v2.12.0 and v2.10.0: `analysis-input` (bundle), `analysis-output-a`, `analysis-output-b`, `integration-input`, `integration-output`, `dual-final`, `record` (the record built by `dual-ingest`), manifest, ingest and gate summaries, delivery dry run, and `workspace/<role>/` (ROLE_BRIEF, WORKSPACE.json with file hashes, worksheet) |
| `prompts/` | The exact prompts given to the six sub-agent runs and their templates |
| `timing/` | Orchestrator time stamps (`T-*`). Agent-reported stamps are in `metrics-config.json` |
| `wp6/` | Publication target table (34) and the tag-only CHANGELOG evidence |
| `metrics-config.json`, `metrics.json` | Inputs and output of `scripts/dual_pilot_metrics.py`; `scripts/dual_pilot_make_config.py` writes the config |

Not in the evidence: the INSTRUCTIONS.md copies handed to the agents (their sha256 is in each `WORKSPACE.json`), and the work directories. No credential, token or environment value is stored.
Everything is an unpublished pilot candidate. It carries `fact_accuracy: UNCONFIRMED_PENDING_HUMAN_REVIEW`, was not delivered and is not approved.
