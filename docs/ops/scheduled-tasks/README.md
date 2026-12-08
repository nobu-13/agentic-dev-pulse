# Scheduled Task definitions and runbook (inert)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Nothing here is registered or enabled. `aidlc.json` and `kiro.json` in this directory are definitions only. Registering them is task T6.6 and needs a human, after the Ruleset recheck in `docs/ops/ruleset-recheck.md`. All 17 sources in `sources.json` are still `enabled=false`, so a registered task would collect nothing until a human enables sources through a reviewed PR.

## Run sequence

1. Clone the tracker repository fresh.
2. SHA check: record `git rev-parse HEAD` and `git rev-parse origin/main`. A mismatch stops the run (`FAILED_SHA_MISMATCH`).
3. Preflight tests (`python3 -m pytest -q`). A failure stops the run (`FAILED_PREFLIGHT`).
4. `python3 -m adp.cli run --package <id> --out <dir> --repo <owner/name> --data-dir data`.
5. Branch on `run-summary.json` outcome:

| Outcome | Action |
|---|---|
| UPDATES, gate PASS or REVIEW | Branch and Pull Request. Never push to main. |
| UPDATES, gate BLOCK | No PR. Failure Issue. |
| NO_UPDATES | Log only. Valid only if state is COMPLETE and all REQUIRED sources are OK. |
| COLLECTION_FAILED | Failure Issue. A REQUIRED source failure is never NO_UPDATES. |
| Partial (some REQUIRED failed) | Same as COLLECTION_FAILED. AUXILIARY failures are logged only. |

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
