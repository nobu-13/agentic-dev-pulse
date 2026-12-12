# WP9 regression results

Test target SHA (commit tested): `d8b7ff82cbd6156644051abda1561a0777b985e2` on branch `feat/phase1-autonomous-mvp`. The working tree was clean apart from the untracked, uncommitted `.agents/` task directory. This SHA is the code commit after the independent review fixes (attestation enforced at ingest and backfill-complete, evidence re-verification, `--expect-dual`, snapshot checks). The commits added after it contain only documents under `docs/` (this file and `docs/design/phase-1/dual-agent/final-report.md`) and one comment-only change to `src/adp/dual.py` (no behavior change; the full suite was rerun after it with the same result). Site checks (rows 2 to 4) were last run before these fixes at `81bfe3c`; the fixes change no site code (NOT rerun).

Label: VERIFIED means the command was run in this session and the output below is its result. Environment: Python 3, Node 22, `ASTRO_TELEMETRY_DISABLED=1`, `XDG_CONFIG_HOME=/tmp/xdg`. No browser test was rerun because WP9 touched no UI (NOT_EXECUTED by decision).

| # | Check | Command | Result | Status |
|---|---|---|---|---|
| 1 | Python full tests | `python3 -m pytest -q` | 1192 passed, 789 subtests passed, 0 failed | VERIFIED |
| 2 | Vitest full tests | `cd site && npm test` | 22 files, 305 tests passed | VERIFIED |
| 3 | Astro Check | `cd site && npx astro check` | 74 files, 0 errors, 0 warnings, 0 hints | VERIFIED |
| 4 | Astro Build | `cd site && npm run build` | 19 pages built, complete | VERIFIED |
| 5 | Agent A/B output validation | `python3 -m pytest -q tests/adp/test_adp_dual.py` | 65 passed | VERIFIED |
| 6 | Integration validation | same file as 5 (integration schema, comparison coverage, refusal cases) | included in the 65 | VERIFIED |
| 7 | Evidence validation | `python3 -m pytest -q tests/adp/test_adp_dual_wp5.py` (recomputes `metrics.json` from the committed WP5 evidence) | 3 passed | VERIFIED |
| 8 | HTTPS validation | `python3 -m pytest -q tests/adp/test_adp_https_urls.py` | 118 passed | VERIFIED |
| 9 | Prompt injection | `python3 -m pytest -q tests/adp/test_adp_prompt_injection.py` | 34 passed | VERIFIED |
| 10 | Historical inventory and pagination | `python3 -m pytest -q tests/adp/test_adp_inventory.py tests/adp/test_adp_pagination.py` | inventory 16 passed, pagination 36 passed | VERIFIED |
| 11 | Backfill resume and duplicate prevention | `python3 -m pytest -q tests/adp/test_adp_backfill.py` | 20 passed | VERIFIED |
| 12 | Quality Gate regression | `python3 -m pytest -q tests/adp/test_adp_gate.py` | 58 passed | VERIFIED |
| 13 | Publication Gate regression | `python3 -m pytest -q tests/adp/test_adp_publish_check.py` | 37 passed | VERIFIED |
| 14 | Scheduled Task definition consistency | `python3 -m pytest -q tests/adp/test_adp_scheduled_task.py` | 31 passed | VERIFIED |
| 15 | Whitespace check | `git diff --check` | no output, exit 0 | VERIFIED |

Notes:

- Rows 5 to 14 are subsets of row 1 and were run separately to show per-group counts. They are unit tests with fakes. None of them calls an external service or a model.
- Rows 5 and 6 test the validators on synthetic and committed data. They are not a check of the AI judgments in the real WP5 run (see the final report, section 4).
- The Scheduled Task consistency test checks the two JSON definitions, the prompt and the README against each other. It does not show that a Kiro Web Scheduled Task can start sub-agents (UNVERIFIED, NOT_EXECUTED).
- The independent Review Agent (v2) result: APPROVED, three non-blocking notes, 1192 tests.
