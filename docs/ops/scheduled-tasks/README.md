# Scheduled Task definitions and runbook (inert)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Nothing here is registered or enabled. `aidlc.json` and `kiro.json` in this directory are definitions only. Registering them is task T6.6 and needs a human, after the Ruleset recheck in `docs/ops/ruleset-recheck.md`. All 17 sources in `sources.json` are still `enabled=false`, so a registered task would collect nothing until a human enables sources through a reviewed PR.

## AI-DLC early operation (先行運用) and what it does not mean

An early operation of the AI-DLC package alone is possible: only `aidlc.json` would be registered by a human (T6.6, after the Ruleset recheck), and only AI-DLC sources would be enabled by a reviewed PR. `kiro.json` is not registered and stays `NOT_REGISTERED`; the Kiro Scheduled Task would fail daily until the ide, cli, web and powers divisions have sources or the package definition changes (decision pending, see `docs/design/phase-1/quality-integration/kiro-product-division.md`).

**An AI-DLC early operation does not satisfy the original MVP completion condition or the Public Beta start condition.** Both conditions need the two packages (AI-DLC and Kiro) implemented, a real-data pass for each, a Scheduled Task set up, and the other items in section 5 of `docs/design/phase-1/m1/requirements.md`. The Kiro Completeness Gate is not weakened to make AI-DLC alone look sufficient. Final human approval stays pending. Nothing in this repository records that approval.

## Run sequence (14 steps, includes the agent analysis)

The paste-ready prompt is `run-prompt.md`. `aidlc.json` and `kiro.json` hold the same steps for machines.

| # | Step id | What |
|---|---|---|
| 1 | clone | Fresh clone every run. |
| 2 | sha_check | `git rev-parse HEAD` and `origin/main`. A mismatch stops (`FAILED_SHA_MISMATCH`). Then `adp.cli scheduled-check` verifies that `--repo` and the clone origin are the tracker repository of the definition (`FAILED_REPO_MISMATCH`). |
| 3 | registry_check | Preflight tests (`FAILED_PREFLIGHT`), read `sources.json`. A disabled REQUIRED source ends the run as NOT_ENABLED. |
| 4 | remote_state | `git fetch`, read `data/`, open PR and orphan branch sets (read only). |
| 5 | collect | `python3 -m adp.cli plan --package <id> --out <dir> --repo <owner/name> --data-dir data`. No update record is built. |
| 6 | decide | `plan-summary.json`. NO_UPDATES ends here (no prepare, no analysis). |
| 7 | analyze_prepare | `analyze-prepare --latest-stable <session_cap> --repo <owner/name>` (same remote state as `plan`). Bundles stay outside git. |
| 8 | agent_analysis | The Kiro Agent writes `analysis-output/<id>.json` per `docs/ops/agentic-analysis-instructions.md`. |
| 9 | claim_verification | Quote and structure cross-check by the same agent (not independent, not human). |
| 10 | analyze_ingest | Validation and record build. MISSING_OUTPUT or REJECTED is a failure. |
| 11 | quality_gate | Deliver only validated AGENT_INFERENCE records. |
| 12 | delivery | `adp.cli deliver --package <id> --out <dir> --repo <owner/name>`. Dry run by default (`DELIVERY_MODE: DRY_RUN` in the prompt). A real PR needs `--execute`, `ADP_ENABLE_REMOTE_WRITES=1` and a human who set `DELIVERY_MODE: EXECUTE`. Never push to main. See "Delivery step" below. |
| 13 | log | `adp.oplog.render_run_log` or `render_failure_issue`. |
| 14 | credit_record | `adp-credit-record/v1` line. |

Rules: `session_cap` is 3 analyses per run (never above `max_updates_per_session`); the rest stay PENDING. Published updates are never re-analyzed and history is never analyzed in bulk. `python3 -m adp.cli run` is not used in a scheduled task, because it builds DETERMINISTIC_TEMPLATE records. A template-only result is the failure `TEMPLATE_ONLY_RESULT`.

| Outcome | Action |
|---|---|
| UPDATES, gate PASS or REVIEW | Branch and Pull Request. Never push to main. |
| UPDATES, gate BLOCK | No PR. Failure Issue. |
| NO_UPDATES | Log and credit record only. No analysis. Valid only if state is COMPLETE and all REQUIRED sources are OK. |
| COLLECTION_FAILED | Failure Issue. A REQUIRED source failure is never NO_UPDATES. |
| Partial (some REQUIRED failed) | Same as COLLECTION_FAILED. AUXILIARY failures are logged only. |
| NOT_ENABLED | Log only. |

`plan` or `analyze-prepare` exiting 2 with `remote published state unreadable` is `FAILED_REMOTE_STATE`: failure Issue, log, credit record. No analysis and no fallback to the local `data/`.

## Delivery step (step 12)

`adp.cli deliver` reads what `analyze-ingest` wrote (`ingest-summary.json`, `run/updates/*.json`), re-runs the Quality Gate over `run/`, re-reads main, branches and open PRs (read only), then calls the existing delivery code (`delivery.deliver`). It writes `delivery-result.json` in `--out`. The default is a dry run. Writes need all of: `--execute`, `ADP_ENABLE_REMOTE_WRITES=1`, and records from a run without `--local-enable` (local dry-run data and synthetic records are refused for `--execute`).

The PR payload (one PR per update_id) is the record `data/updates/<id>/<hash8>/data.json`, the site-data detail `data/site-data/updates/<id>.json` and the merged `data/site-data/index.json`. It is an unreviewed draft: no `human_review` marker is written. A human adds it in the PR (`docs/ops/publication-boundary.md`).

| Per-update state | Meaning | Exit |
|---|---|---|
| DRY_RUN_OK | dry run passed all re-checks, nothing written | 0 |
| DELIVERED | branch written, read back equal, one PR | 0 |
| STOPPED_ALREADY_PUBLISHED, STOPPED_BRANCH_EXISTS, STOPPED_PR_EXISTS, STOPPED_BASE_MOVED | PENDING: nothing was created | 0 |
| REFUSED_GATE, REFUSED_INPUT, REFUSED_RECORD | Gate BLOCK, bad payload, or record not a validated AGENT_INFERENCE draft | 1 |
| FAILED_READBACK, FAILED_UNEXPECTED_PATHS, DUPLICATE_PR_DETECTED, FAILED_REMOTE | a branch may exist (`branch_may_exist`); no retry, a human decides | 1 |
| NOT_ATTEMPTED | an earlier record failed | 1 |

Exit 2 means the command could not start: remote state unreadable (`FAILED_REMOTE_STATE`), `REMOTE_WRITES_NOT_ENABLED`, unreadable input. The command stops after the first failed record. `tests/adp/test_adp_delivery_run.py` pins the agreement between this table, the prompt, the definitions and the CLI.

Synthetic dry-run evidence: `docs/evidence/phase-1/quality-integration/scheduled-task-dry-run.md`.

## Failure logging

Use `adp.oplog.render_run_log` and `render_failure_issue`. They print whitelisted codes only and redact secrets, e-mail addresses and local paths. Never paste source text, tokens or an environment dump into a log or Issue.

## Recovery

- Re-running is safe when `--repo` and `--data-dir` are given (the CLI then reads `data/` and the open PR and branch sets, read-only). The plan marks an update with an open PR or existing branch as PENDING, so no second PR is created.
- A leftover branch is reported as `ORPHAN_BRANCH`. A human decides whether to delete it.
- HTTP 403 and 429 are not retried or worked around. They are re-evaluation triggers for the source.
- Three consecutive failures: a human reviews the source.

## Credit consumption log

One JSON line per run, appended to the run log, format `adp-credit-record/v1`:

```json
{"schema_version": "adp-credit-record/v1", "run_id": "aidlc-20270101t210000z", "package": "aidlc", "started_at": "2027-01-01T21:00:00Z", "ended_at": "2027-01-01T21:04:10Z", "outcome": "NO_UPDATES", "credits_consumed": null, "credits_source": "NOT_MEASURED", "synthetic": true}
```

`credits_consumed` is a number only when `credits_source` is `REPORTED_BY_PLATFORM`. Otherwise it is `null` and the source is `NOT_MEASURED`. The example above is SYNTHETIC.

## Not verified

The real behavior of a registered Scheduled Task (clone permissions, credit reporting, time limits) is UNKNOWN until a human registers one. Nothing in this directory was executed against a scheduler.
