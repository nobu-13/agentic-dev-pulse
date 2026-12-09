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

## Human runbook (operational readiness, WP5)

This section is the hub for daily operation and maintenance with Kiro Web and GitHub only. It lists what a **human** does. Nothing below was executed: no Scheduled Task is registered or run, no PR is delivered, no source is enabled, Pages, Discussions and giscus are off. Command names and flags were checked against `src/adp/cli.py` (`run`, `plan`, `analyze-prepare`, `analyze-ingest`, `deliver`, `publish-check`, `scheduled-check`). The 14 steps above stay the single description of one run.

| # | Situation | What the human does | Details |
|---|---|---|---|
| 1 | Register a Scheduled Task | After all of: (a) Draft PR #16 reviewed and merged by a human, because every run clones the default branch and `sha_check` compares `HEAD` with `origin/main`, so a task cannot use code that is not on `main`; (b) the Ruleset recheck, `docs/ops/ruleset-recheck.md`, all rows PASS; (c) a reviewed PR that enables only the sources of one package (for AI-DLC: `aidlc-tags` and `aidlc-release-meta` are REQUIRED; set `enabled`, `enabled_at`, `enabled_by` yourself, never an agent). Then in Kiro Web create the task, paste `run-prompt.md` with `<PACKAGE>` and `<OWNER/NAME>` replaced, and take the schedule from the definition (`aidlc.json` proposes `0 21 * * *` UTC; final value is yours). Keep `DELIVERY_MODE: DRY_RUN`. The Kiro Web screens and field names are UNKNOWN to this repository | `aidlc.json`, `kiro.json`, `run-prompt.md`. Do not register `kiro.json` (it fails daily until the package definition is decided) |
| 2 | First run | Start it once by hand if Kiro Web offers that (UNKNOWN), or wait for the schedule. Expect `UPDATES` because `data/` holds no published record yet; at most 3 updates are analyzed (`session_cap`), the rest stay PENDING. Read the final output line, `plan-summary.json`, `ingest-summary.json`, `delivery-result.json` (`DRY_RUN_OK` per update). Nothing is written to GitHub in dry run | Steps 5 to 12 |
| 3 | Regular run | Once a day at most. Look at the run log and credit record, not at every file. A human acts only on a failure Issue, a Pull Request, or a state that repeats | Steps 13, 14 |
| 4 | No new information | Valid only when the package state is COMPLETE and every REQUIRED source is OK (`NO_UPDATES`). The run writes the log and the credit record and ends; no PR, no Issue. If `NO_UPDATES` appears while a REQUIRED source is disabled or failed, that is a defect; stop the task | Outcome table above |
| 5 | Collection failed | A failure Issue is opened by the run (`render_failure_issue`). Read the code (`FAILED_SHA_MISMATCH`, `FAILED_REPO_MISMATCH`, `FAILED_PREFLIGHT`, `NOT_ENABLED`, `FAILED_REMOTE_STATE`, `COLLECTION_FAILED`, `TEMPLATE_ONLY_RESULT`, `FAILED_DELIVERY`). HTTP 403 and 429 are never retried or worked around; treat them as a trigger to re-evaluate the source. After three consecutive failures review the source. Re-running is safe | Recovery below |
| 6 | Review the analysis | Open the delivery PR. The record is `AGENT_INFERENCE`, `REVIEW_REQUIRED`, `human_review` absent. Check FACT quotes against the upstream release (the same-agent claim check in step 9 is not a fact check), the INFERENCE and UNKNOWN labels, ja/en agreement, and that no AWS-environment verification is claimed. Use the table method of `docs/evidence/phase-1/operational-readiness/aidlc-final/review-table.md` | `docs/ops/agentic-analysis-instructions.md`, `docs/design/phase-1/pre-acceptance/quote-policy.md` |
| 7 | Check and merge the PR | One PR per update with three files (`data/updates/<id>/<hash8>/data.json`, `data/site-data/updates/<id>.json`, `data/site-data/index.json`). Add the reviewer edits (they are manual), run `PYTHONPATH=src python3 -m adp.cli publish-check` on the branch (must print PASSED), then merge under branch protection. Two open delivery PRs conflict on `index.json`: merge one, then re-run the task for the other. Merge equals publication of the data, not of the site. Agents never approve or merge | `docs/ops/publication-boundary.md` |
| 8 | Update published data | Data changes only by a merged PR. A real PR needs a human who changed `DELIVERY_MODE` to `EXECUTE`, set `ADP_ENABLE_REMOTE_WRITES=1` in the task environment, and confirmed that the Kiro Web agent may create branches and PRs (UNKNOWN). The real GitHub PR path has never run | Delivery step above |
| 9 | Update GitHub Pages | Human only: enable Pages in repository settings (T4.7), set the repository variable `ADP_PAGES_DEPLOY_ENABLED=true`, start `deploy-pages` with `workflow_dispatch` on `main`. The workflow runs `publish-check`, then the build with `ADP_REQUIRE_PUBLISHED=1`, and refuses unpublished data. Unset the variable to stop deploys | `.github/workflows/deploy-pages.yml`, `docs/ops/publication-boundary.md` |
| 10 | Correct wrong information | A reader opens the "Correction or deletion request" Issue (`.github/ISSUE_TEMPLATE/correction-request.yml`). A maintainer checks it against the official source and fixes the record in a PR (edit `data/updates/<id>/<hash8>/data.json` and `data/site-data/updates/<id>.json` together, update the `human_review` digests with the `publication-boundary.md` command, run `publish-check`). Do not set `removed` or `corrected` on a published item: `publish-check` then rejects the whole data directory (`REMOVED_OR_CORRECTED`). To take an item down, remove its index item and detail file in a PR; keep the `data/updates` record so the next run does not propose it again (INFERENCE, untested). **If it is the last published item**, the index would be empty, and an empty index is rejected (`EMPTY_INDEX`), which would leave the withdrawn page on the deployed site. Use the reviewed withdrawal instead: set `items: []`, `withdrawn_all: true` and the `withdrawal` block (reason, previous published ids, one record per id), delete every `data/site-data/updates/*.json`, and let the reviewer add `withdrawal.human_review` with `reviewed_index_sha256` (steps and helper commands: `docs/ops/publication-boundary.md`, "Withdrawing every published item"). Then run `publish-check --previous-index <deployed index>` and start the manual deploy; the deployment replaces the old pages (a real deployment is NOT_EXECUTED). A correction workflow with a visible correction note is not built | `docs/community/policy.md` |
| 11 | Manage comments | Comments are off. To enable (human, T6.7), follow `docs/ops/discussions-giscus-setup.md`. After that, maintainers moderate in GitHub Discussions (hide or delete comments that break `docs/community/policy.md`). No automation reads comments. Behavior of giscus here is UNKNOWN | `docs/ops/discussions-giscus-setup.md` |
| 12 | Add a new package | See the checklist below | below |
| 13 | Record credit use | Step 14 writes `adp-credit-record/v1`. Record `credits_consumed` only when Kiro Web shows a number (`REPORTED_BY_PLATFORM`); otherwise `null` and `NOT_MEASURED`. Do not estimate. Whether Kiro Web exposes credits to the agent is UNKNOWN. A human may keep a monthly total from the Kiro Web usage screen | Credit consumption log below |

## Adding a new package (checklist)

Package-specific data lives in `sources.json`, `packages/<id>/` and `docs/ops/scheduled-tasks/<id>.json`. The common modules in `src/adp` carry no per-package logic (VERIFIED by `tests/adp/test_adp_extensibility.py`, which also loads a synthetic package from a temporary directory). The few Kiro-named items and where a new package may need a change are listed in `docs/design/phase-1/quality-integration/kiro-product-division.md`.

1. Eligibility review first: terms, license, robots, API rules, per source, in the style of `docs/design/phase-1/m1/source-eligibility.md`. Unknown stays UNKNOWN.
2. Add sources to `sources.json` with `package_id` set and `enabled: false`, `reeval_due` set. Never enable them in the same change.
3. Add `packages/<id>/package.json` and `quality.json` (`source_ids`, `prerelease_policy`, `max_updates_per_session`, `whole_product_coverage: false` unless proven). Declare `divisions` only if the product has parts; a new division name needs `KNOWN_DIVISIONS` in `src/adp/division.py` extended.
4. Add `docs/ops/scheduled-tasks/<id>.json` as `NOT_REGISTERED`, copied from an existing definition; update `scheduled-check` expectations only if the tracker repository changes.
5. Add tests for the package; run `python3 -m pytest -q`. Check that the analysis contract (`aws_developer_impact`, AWS wording) fits the new package's audience.
6. State in the PR what the package does not cover. Human review, then separately: enable sources (reviewed PR), Ruleset recheck, register the task.
