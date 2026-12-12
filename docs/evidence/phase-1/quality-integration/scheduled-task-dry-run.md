# Scheduled Task dry run (WP5), SYNTHETIC

Data origin: SYNTHETIC (example-org, fake GitHub client). No scheduler was used. No Scheduled Task is registered. No network call and no model call. Labels: VERIFIED (observed in this run), NOT_EXECUTED (not run).

## Observed (VERIFIED, synthetic data, `pipeline.plan_only`, `agentic.prepare`, `agentic.ingest`)

| Case | Command equivalent | Result |
|---|---|---|
| Updates exist | `adp.cli plan` | outcome UPDATES, package_state COMPLETE, to_process 1 (`syn-release-v1.1.0`), `template_records_written` 0. Only `plan.json` and `plan-summary.json` written. |
| Same data, update already published | `adp.cli plan` with published data | outcome NO_UPDATES, to_process 0, files written: `plan.json`, `plan-summary.json`. No `analysis-input` directory. By the flow rule the run ends here, so `analyze-prepare` is not called and no analysis happens. |
| Updates, agent step skipped | `analyze-prepare` then `analyze-ingest` | selected 1, ingest result MISSING_OUTPUT, accepted 0, no record file, exported_items 0, no delivery. The CLI exits non-zero. No file contains DETERMINISTIC_TEMPLATE. |
| Session cap | `analyze-prepare --latest-stable 2` with 3 candidates and cap 2 | 2 selected, 1 PENDING with `NOT_SELECTED_FOR_AGENTIC_ANALYSIS`. `--latest-stable 3` over the cap raises an error. |
| Real registry, no local enable | `adp.cli plan --package kiro` | state NOT_ENABLED, outcome COLLECTION_FAILED, to_process 0 (all 17 sources are disabled). No request was made. |

The template path is not reachable from `plan`: tests replace `adp.analysis.build_record` with a function that raises and the flow still passes.

## Not shown

- NOT_EXECUTED: a real agent analysis inside a scheduled task, delivery to a real branch or PR, credit reporting by the platform, scheduler clone permissions and time limits. All UNKNOWN until a human registers the task.
- Fact accuracy of any analysis is not measured here. This note does not record any human approval.

Tests: `tests/adp/test_adp_scheduled_task.py`.
