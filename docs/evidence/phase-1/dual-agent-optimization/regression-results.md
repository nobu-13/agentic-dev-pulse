# Regression results (limited, WP7)

Test target: `e68b95672835f10e5c7530a3934a2d3fec1a4970` on branch `feat/phase1-autonomous-mvp` (working tree clean). Later commits add only documents. Label VERIFIED: the command was run in this session and the result below is its output. UI code was not changed, so Vitest, Astro Check, Astro Build and browser tests were NOT_EXECUTED by decision.

| # | Check | Command | Result | Status |
|---|---|---|---|---|
| 1 | Python full tests | `python3 -m pytest -q -p no:cacheprovider` | 1242 passed, 789 subtests passed, 0 failed | VERIFIED |
| 2 | Dual-agent validation (A/B and integration validation) | `... tests/adp/test_adp_dual.py` | 65 passed | VERIFIED |
| 3 | New: coverage, integration checks, workspaces, backfill fixes | `... tests/adp/test_adp_dual_optimization.py` | 42 passed | VERIFIED |
| 4 | Evidence validation: pilot evidence reproduces its metrics, outputs validate, hashes link | `... tests/adp/test_adp_dual_optimization_evidence.py` | 8 passed | VERIFIED |
| 5 | Evidence validation: WP5 evidence | `... tests/adp/test_adp_dual_wp5.py` | 3 passed | VERIFIED |
| 6 | Backfill | `... tests/adp/test_adp_backfill.py` | 20 passed | VERIFIED |
| 7 | Inventory | `... tests/adp/test_adp_inventory.py` | 16 passed | VERIFIED |
| 8 | Quality Gate | `... tests/adp/test_adp_gate.py` | 58 passed | VERIFIED |
| 9 | Publication Gate | `... tests/adp/test_adp_publish_check.py` | 37 passed | VERIFIED |
| 10 | Scheduled Task consistency | `... tests/adp/test_adp_scheduled_task.py` | 31 passed | VERIFIED |
| 11 | Agentic validator, prompt injection, HTTPS | `... test_adp_agentic.py test_adp_prompt_injection.py test_adp_https_urls.py` | 41, 34, 118 passed | VERIFIED |
| 12 | Past evidence unchanged | `... test_adp_technical_evidence_audit.py test_adp_pre_acceptance.py` | 63 passed | VERIFIED |
| 13 | Whitespace | `git diff --check` | no output, exit 0 | VERIFIED |

Changes to existing tests (all to allow the new evidence directory, or because the checklist grew): `test_adp_dual.py` (SC12 is now the last checklist item; the backfill completion test uses the section hash), `test_adp_technical_evidence_audit.py` and `test_adp_pre_acceptance.py` (the new evidence directory is an allowed new path, like the earlier dual-agent directory). No existing assertion on Gate behavior, the Publication Gate or past evidence bytes was relaxed.

The baseline before the work was 1192 passed at `6e8f94c`.

Notes: rows 2 to 12 are subsets of row 1 run separately for per-group counts. They use fakes and committed files, no model and no external service. They show the validators and checks behave as written, not that the analyses are correct.
