# Scheduled Task definitions and runbook (inert)

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Nothing here is registered or enabled. `aidlc.json` and `kiro.json` in this directory are definitions only. Registering them is task T6.6 and needs a human, after the Ruleset recheck in `docs/ops/ruleset-recheck.md`. Of the 18 sources in `sources.json`, 4 `aidlc` sources are `enabled=true` (`aidlc-git-files`, `aidlc-pinned-files`, `aidlc-tags`, `aidlc-release-meta`) and 14 are `enabled=false`, so a registered `aidlc.json` task would collect from those 4 and `kiro.json` would collect nothing until a human enables Kiro sources through a reviewed PR.

## AI-DLC early operation (先行運用) and what it does not mean

An early operation of the AI-DLC package alone is possible: only `aidlc.json` would be registered by a human (T6.6, after the Ruleset recheck), and only AI-DLC sources would be enabled by a reviewed PR. `kiro.json` is not registered and stays `NOT_REGISTERED`; the Kiro Scheduled Task would fail daily until the ide, cli, web and powers divisions have sources or the package definition changes (decision pending, see `docs/design/phase-1/quality-integration/kiro-product-division.md`).

**An AI-DLC early operation does not satisfy the original MVP completion condition or the Public Beta start condition.** Both conditions need the two packages (AI-DLC and Kiro) implemented, a real-data pass for each, a Scheduled Task set up, and the other items in section 5 of `docs/design/phase-1/m1/requirements.md`. The Kiro Completeness Gate is not weakened to make AI-DLC alone look sufficient. Final human approval stays pending. Nothing in this repository records that approval.

## Run sequence (17 steps: 4 preflight and the 12-step dual-agent flow)

The paste-ready prompt is `run-prompt.md`. `aidlc.json` and `kiro.json` hold the same steps for machines (field `flow_step` marks the 12 flow steps, `dual_agent` holds the dual-agent rules and the role prompts). Method: Agent A and Agent B analyze independently, an Integration Agent compares and integrates, then deterministic validation. Design: `docs/design/phase-1/dual-agent/architecture.md`; agent instructions: sections I to L of `docs/ops/agentic-analysis-instructions.md`.

| # | Step id | Flow step | What |
|---|---|---|---|
| 1 | clone | | Fresh clone of the latest main at run time into the persistent `<WORK>/clone` under the workspace (never /tmp). The only run parameter is `WORKSPACE`, defined at the top of the prompt; no commit SHA, profile or handoff recipient is typed by a human. A failed clone stops the run with `FAILED_PREFLIGHT`. |
| 2 | sha_check | | SHA check and Runtime Gate, before any other repository Python. `git rev-parse HEAD` must equal `origin/main` (`FAILED_SHA_MISMATCH`); HEAD is kept as `TARGET_SHA`. `adp.cli trust-check --runtime` reads the numeric repository id and the main tip by REST GET and passes only if the repository is the tracker, HEAD equals the REST main tip, the clone is not shallow, `git fsck` passes and the tree is clean (`FAILED_TRUST`). The old `scheduled-check` (origin URL host) and the gateway profile are not in the normal path. The gate never marks the API endpoint as verified (`NOT_VERIFIABLE`). Any other identity mismatch is `FAILED_REPO_MISMATCH`. |
| 3 | registry_check | | No full pytest. `adp.cli ci-status --sha <TARGET_SHA>` reads the check runs `publication-check`, `python` and `site` of exactly that commit. `CI_PASSED` continues; `CI_FAILED`, `CI_NOT_RUN`, `CI_PENDING` and `CI_TIMEOUT` stop with `FAILED_PREFLIGHT` and the exact state. Then `sources.json` is read: a disabled REQUIRED source ends the run with `NOT_ENABLED`. |
| 4 | remote_state | | `git fetch`, read `data/`, open PR and orphan branch sets (read only). The run state is seeded outside the clone into `<WORK>/state` (`git archive HEAD evidence/runs`) and checked with `run-state-verify`; every `--state-root` and `--state-dir` names `<WORK>/state`, so the clone stays clean for `CLEAN_TREE`. |
| 5 | collect | 1 | `python3 -m adp.cli plan --package <id> --out <dir> --repo <owner/name> --data-dir data --scheduled-definition docs/ops/scheduled-tasks/<id>.json`. Deterministic. No update record is built. |
| 6 | detect | 2 | `adp.cli run-state-decide --plan <dir>/plan/plan.json --state-root <WORK>/state --out <dir>/run-decision.json --scheduled-definition docs/ops/scheduled-tasks/<id>.json`, then `plan-summary.json`. NO_UPDATES ends here: no bundle, no Agent A, Agent B or Integration Agent. |
| 7 | analyze_prepare | 3 | `analyze-prepare --run-decision <dir>/run-decision.json --repo <owner/name> --scheduled-definition docs/ops/scheduled-tasks/<id>.json` for ANALYZE items only (skipped, with `dual-prepare`, when the decision holds only RESUME items; plus `--select <update_id> --run-decision <dir>/run-decision.json` for RESUME items), then `dual-prepare`, then `run-targets-verify` (exit 1: `FAILED_VALIDATION`, exit 2: `FAILED_PREFLIGHT`). `analyze-prepare` exit 2: `FAILED_PREFLIGHT` for a refused decision or definition, `FAILED_VALIDATION` for a candidate changed after the decision. All of this runs before the delegation check and before any role starts. The targets are never reselected. Bundles stay outside git. The sub-agent delegation check runs here (`FAILED_SUBAGENT_UNAVAILABLE`). |
| 8 | agent_a | 4 | Sub-agent run A writes `analysis-output-a/<id>.json`. Validator check first, then `dual-register-run --role A` (`FAILED_AGENT_A`). |
| 9 | agent_b | 5 | Sub-agent run B writes `analysis-output-b/<id>.json`, same rules, no knowledge of A (`FAILED_AGENT_B`). |
| 10 | verify_agents | 6 | `dual-integration-prepare` verifies both results. One validator-feedback revision per role is allowed. A REFUSED update stops the run (`FAILED_VERIFICATION`). |
| 11 | integration | 7 | Sub-agent run Integration writes `integration-output/<id>.json`, then `dual-register-run --role INTEGRATION` (`FAILED_INTEGRATION`). |
| 12 | dual_ingest | 8 | `dual-ingest --package <id> --out <dir> --repo <owner/name>`: deterministic validation and record build. A refused update is a failure (`FAILED_VALIDATION`). |
| 13 | quality_gate | 9 | Deliver only validated AGENT_INFERENCE records. BLOCK: no handoff, failure report. |
| 14 | delivery | 10 | `adp.cli deliver --package <id> --out <dir> --repo <owner/name> --expect-dual --state-dir <WORK>/state`. The CLI default is a dry run (`DELIVERY_MODE: DRY_RUN`). After a passed dry run the scheduled task runs the same command with `--execute` and `ADP_ENABLE_REMOTE_WRITES=1` (`SCHEDULED_MODE=EXECUTE`; `delivery.scheduled_mode` in the definitions). The command first evaluates the Delivery Gate (`trust.evaluate_delivery_gate`: Runtime Gate again, `--execute`, `ADP_ENABLE_REMOTE_WRITES=1`, `--expect-dual`); a blocked gate exits 2 with `DELIVERY_GATE_BLOCKED` and writes nothing (`FAILED_TRUST`). The result is a Draft PR (typed `draft=true`). One update per run; others are `CARRIED_OVER`. An unfinished branch of the same delivery is completed by the next run. Never push to main. The encrypted Handoff is a recovery path only. See "Delivery step" below. |
| 15 | human_gate | 11 | Nothing is approved by the run. AI records stay REVIEW_REQUIRED without a marker. The run reads the CI result of the Draft PR head SHA (`ci-status --pr`). `CI_PENDING`, `CI_NOT_RUN` and `CI_TIMEOUT` keep the Draft PR and stop; `CI_FAILED` keeps it and stops. A human reviews the Draft PR, marks it ready and merges. |
| 16 | log | 12 | `adp.oplog.render_run_log` or `render_failure_issue`. |
| 17 | credit_record | 12 | `adp-credit-record/v1` line. |

Failure codes (the same list is in the prompt and in `dual_agent.failure_codes` of both definitions): `FAILED_SHA_MISMATCH`, `FAILED_REPO_MISMATCH`, `FAILED_PREFLIGHT`, `NOT_ENABLED`, `FAILED_REMOTE_STATE`, `COLLECTION_FAILED`, `FAILED_SUBAGENT_UNAVAILABLE`, `FAILED_AGENT_A`, `FAILED_AGENT_B`, `FAILED_VERIFICATION`, `FAILED_INTEGRATION`, `FAILED_VALIDATION`, `TEMPLATE_ONLY_RESULT`, `FAILED_DELIVERY`, `FAILED_TRUST`, `FAILED_HANDOFF`.

Dual-agent rules:

- **Sub-agent delegation is UNVERIFIED.** Whether a Kiro Web Scheduled Task can start separate sub-agent runs is UNVERIFIED until a real Scheduled Task run confirms it. If delegation is unavailable the run stops with `FAILED_SUBAGENT_UNAVAILABLE` after the bundle is built and before any role starts. There is no fallback to one agent writing two analyses, to a single-agent result, or to the `DETERMINISTIC_TEMPLATE` path.
- **Models.** Kiro Web Autonomous does not let a task select a model. No model is required and no model name is guessed: `model.name` is the platform-visible name or `UNKNOWN`. Process independence (separate runs, attested by the operator) is the only independence claimed. Model, agent and context independence are not guaranteed.
- **Validator first.** Agent A and Agent B run the deterministic validator check on each output they write (`adp.agentic.validate_analysis_output`, command in the prompt) and fix it until it passes. The orchestrator repeats the check before `dual-register-run`. The run id, hash and URL checks follow in `dual-integration-prepare`.
- **No cross reading.** A sub-agent gets only its own role prompt. No role reads the output, prompt or run id of another role. The program detects a copied run id and later edits (hash freeze), not reading.
- **Human Gate.** `HUMAN_APPROVED` is never set, no `human_review` marker is written, and `fact_accuracy` stays `UNCONFIRMED_PENDING_HUMAN_REVIEW`.
- **Per-run maximum.** `session_cap` stays 3 and `packages/*/package.json` is unchanged. WP5 (`docs/design/phase-1/dual-agent/wp5-comparison.md`, section 6) measured about 34 minutes and 5 agent invocations for 2 updates, Kiro credits are NOT_MEASURED and no quality gain was confirmed, so there is no basis to raise it. Each role handles all selected updates in one run. Re-evaluate after one real Scheduled Task run that reports credits and time.

Rules: `session_cap` is 3 analyses per run (never above `max_updates_per_session`); the rest are carried over (`limits.carried_over`; run-state action SKIP_NOT_PLANNED, detail CARRIED_OVER_SESSION_CAP) and a later run picks them up. Only candidates beyond the system maximum are PENDING with SESSION_LIMIT. Code enforcement: steps 5, 6 and 7 pass `--scheduled-definition docs/ops/scheduled-tasks/<id>.json`, which reads `session.session_cap` (3) and exits 2 on a missing, unreadable, other-package or invalid definition, on a conflicting `--session-cap`, or on a plan that exceeds it; the run then stops with `FAILED_PREFLIGHT`. The system maximum is 5 (`max_updates_per_session`); the manual path (手動経路) without a definition may use up to 5, but the Scheduled Task never does. The check reads the plan and bundle hashes and does not count later agent runs. The executed commit (`git rev-parse HEAD`) is recorded in the operations log. Published updates are never re-analyzed and history is never analyzed in bulk. `python3 -m adp.cli run` is not used in a scheduled task, because it builds DETERMINISTIC_TEMPLATE records. A template-only result is the failure `TEMPLATE_ONLY_RESULT`.

| Outcome | Action |
|---|---|
| UPDATES, gate PASS or REVIEW | One Draft Pull Request per run (Delivery Gate first), then the CI result of its head SHA. Never push to main. |
| UPDATES, gate BLOCK | No PR. Failure report (local file only). |
| NO_UPDATES | Log and credit record only. No analysis (no Agent A, Agent B or Integration Agent). Valid only if state is COMPLETE and all REQUIRED sources are OK. |
| COLLECTION_FAILED | Failure report (local file only). A REQUIRED source failure is never NO_UPDATES. |
| Partial (some REQUIRED failed) | Same as COLLECTION_FAILED. AUXILIARY failures are logged only. |
| NOT_ENABLED | Log only. |

`plan`, `analyze-prepare` or `dual-ingest` exiting 2 with `remote published state unreadable` is `FAILED_REMOTE_STATE`: failure report (local file), log, credit record. No analysis and no fallback to the local `data/`.

## Delivery step (step 14)

`adp.cli deliver` reads what `dual-ingest` wrote (`ingest-summary.json`, `run/updates/*.json`), re-runs the Quality Gate over `run/`, re-reads main, branches and open PRs (read only), then calls the existing delivery code (`delivery.deliver`). It writes `delivery-result.json` in `--out`. The default is a dry run. Writes need all of: `--execute`, `ADP_ENABLE_REMOTE_WRITES=1`, a passed Delivery Gate (`--expect-dual` included), and records from a run without `--local-enable` (local dry-run data and synthetic records are refused for `--execute`).

The PR payload (one PR per update_id) is the record `data/updates/<id>/<hash8>/data.json`, the site-data detail `data/site-data/updates/<id>.json` and the merged `data/site-data/index.json`. It is a merge-gated record: the delivery code (`delivery_run.build_files`, not the AI) writes the `PR_MERGE` marker, and the human merge into main is the only approval (`docs/ops/publication-boundary.md`).

| Per-update state | Meaning | Exit |
|---|---|---|
| DRY_RUN_OK | dry run passed all re-checks, nothing written | 0 |
| DELIVERED | branch written (or an unfinished branch completed), read back equal, one Draft PR | 0 |
| CARRIED_OVER | shared `data/site-data/index.json`: one update per run, or another `adp/` PR is open; nothing was created | 0 |
| STOPPED_ALREADY_PUBLISHED, STOPPED_BRANCH_EXISTS, STOPPED_PR_EXISTS, STOPPED_BASE_MOVED | PENDING: nothing was created | 0 |
| REFUSED_GATE, REFUSED_INPUT, REFUSED_RECORD | Gate BLOCK, bad payload, or record not a validated AGENT_INFERENCE draft | 1 |
| FAILED_READBACK, FAILED_UNEXPECTED_PATHS, DUPLICATE_PR_DETECTED, FAILED_REMOTE | a branch may exist (`branch_may_exist`); no retry, a human decides | 1 |
| NOT_ATTEMPTED | an earlier record failed | 1 |

Exit 2 means the command could not start: remote state unreadable (`FAILED_REMOTE_STATE`), `REMOTE_WRITES_NOT_ENABLED`, unreadable input. The command stops after the first failed record. `tests/adp/test_adp_delivery_run.py` pins the agreement between this table, the prompt, the definitions and the CLI.

Synthetic dry-run evidence: `docs/evidence/phase-1/quality-integration/scheduled-task-dry-run.md`.

## WP-OPS-07 operation (Draft PR delivery, no per-run human input)

Normal path: the task clones the latest main, passes the Runtime Gate (`trust-check --runtime`), checks the CI of `TARGET_SHA` (`ci-status`), plans at most 3 new updates from the 4 enabled AI-DLC sources, runs Agent A, Agent B and the Integration Agent as separate sub-agent runs, validates, and delivers ONE Draft PR through `adp.cli deliver --execute`. It then reads the CI result of the PR head SHA and stops. `NO_UPDATES` is a normal end. No commit SHA, gateway profile, GPG handoff, Mac step or full pytest is part of the normal path. The Handoff (`docs/ops/human-handoff-runbook.md`) stays as a recovery path.

What is not verified (known limit, accepted, never described as verified): the authenticity of the gateway behind `gh api`. The Delivery Gate checks that the clone, the REST repository id (1486524687) and the REST main tip agree. `api_endpoint_verification` stays `NOT_VERIFIABLE`. Also unverified until the first manual run: the write permissions of the task identity (git refs POST, contents PUT, pulls POST), whether creating the PR starts the `build` checks, sub-agent availability and a direct github.com clone.

Several updates: every update PR rewrites the shared `data/site-data/index.json`. One run delivers one update. The other accepted updates and every update while another `adp/` PR is open get `CARRIED_OVER` (nothing written) and are picked up by a later run, after the open PR is merged. A human never reconciles the index by hand. A combined PR was not built because it needs a new payload and review format.

Recovery of an unfinished delivery: the branch is created first and the files are written one by one. A rerun completes the same branch when it has no PR of any state, is not behind main and holds only files of the same delivery (already written files are not written again), then opens the one Draft PR. Any other existing branch is `STOPPED_BRANCH_EXISTS`: a human decides. No second PR, no force push, no branch deletion by the task.

CI: `adp.cli ci-status` matches check runs to one SHA. `CI_PASSED`, `CI_FAILED`, `CI_NOT_RUN`, `CI_PENDING` and `CI_TIMEOUT` are different results. `CI_PENDING`, `CI_NOT_RUN` and `CI_TIMEOUT` keep the Draft PR and stop. An earlier commit's success is never reused.

Human setup (after this change is merged): (1) confirm the Ruleset `main-human-gate` is active; (2) run the first manual run below once, watched; (3) in the Kiro Web form paste `registration-prompt.md` and set the schedule; (4) enable the schedule only after the checklist passed; (5) keep `enabled: false` in the definitions until a separate reviewed PR changes it.

First manual run checklist: the Runtime Gate passes in the real environment; `ci-status --sha` reports `CI_PASSED` for TARGET_SHA; sub-agents start (else `FAILED_SUBAGENT_UNAVAILABLE`); the dry run shows `DRY_RUN_OK`; the Delivery Gate passes; the branch and Draft PR are created (permission check); the PR is a Draft with base main and only `data/` and `evidence/` paths; `publication-check`, `python` and `site` start for the PR head SHA; the report shows every field of the output format with `NOT_MEASURED` where nothing was measured; no push to main, no approval, no merge happened.

## Product parameters (Kiro)

`run-prompt.md`, `aidlc.json` and `kiro.json` are the common definition and are not changed by the Kiro parameters (their role prompts are unchanged; a property test checks the AI-DLC execution contract and that loading Kiro parameters does not change the AI-DLC effective definition), so the AI-DLC run is unchanged. The Kiro article title instruction is a Kiro-only `prompt_additions` entry in the parameter file. What is specific to package kiro lives in `docs/ops/scheduled-task-parameters/kiro.json` (status `NOT_REGISTERED`, `enabled: false`; it registers and enables nothing): the state root `<WORK>/kiro-state` (name `kiro-*`, required by `plan`, `analyze-prepare` and `kiro-run` for package kiro), the CLI arguments, the execution order, the limits (3 analyses, 1 delivery, `NO_UPDATES` is a normal end) and the gates that stay (Runtime Gate, Decision, run-targets-verify, independent Agent A and B, Integration, Quality, Candidate, Delivery). A Kiro run applies it on top of the common steps; where a step names `<WORK>/state` or omits `--state-root`, the Kiro run uses the parameter.

Applying the parameters: `python3 -m adp.cli scheduled-compose --package kiro --work <WORK> [--out <dir outside the repository>]` reads the common `run-prompt.md` and the parameter file and prints the effective state root, the arguments of `plan`, `analyze-prepare` and `kiro-run`, and (with `--out`) writes `agent-prompt.md` and `integration-prompt.md` with the Kiro additions appended. Nothing is copied by hand. A wrong `--state-root` or `--request-budget` is refused (exit 2); `--package aidlc` returns the common prompts unchanged. It registers nothing. A Kiro run passes the `--out` directory as `--composed` to `plan`, `analyze-prepare`, `kiro-run` and `deliver`, and these commands refuse (exit 2, reason code, nothing requested) a missing compose, another state root or budget, or prompts without the additions; `--manual-run` is the explicit manual mode (the Pilot). See `run_parameters.product_parameters` in `kiro.json`.

Request budget: ONE Run budget (`--request-budget`, 40 for the daily run; the manual backfill passes its own value) is the SOURCE-ACQUISITION hard limit (requests to the Kiro source repositories). It is not a limit on all requests. `state_check` and `delivery` requests are counted apart, and agent launches and credits are separate figures: `kiro-run.json` `usage_report` has `source_acquisition_hard_limit`, `source_acquisition_requests`, `state_check_requests`, `delivery_requests`, `agent_launches` (`--agent-launches`) and `credits` (`--credits`), each `NOT_MEASURED` unless measured. It is stored in the Kiro Run State by the first process that sends a request. A later CLI process cannot expand it: a different value is refused (`BUDGET_CONFLICT`), and no value means the stored one. Requests are counted in three classes: `source_acquisition`, `state_check` (own repository) and `delivery`. A class nobody measured is `NOT_MEASURED`, never 0. `kiro-run.json` shows `request_scopes` (measured and not measured classes). The `API_REQUESTS` item of the 14-item report is a number only when all three classes are measured, else `NOT_MEASURED`. No new ledger or file is added: the count and the 403/429 stop live in the existing Kiro Run State.

## Failure logging

Use `adp.oplog.render_run_log` and `render_failure_issue`. They print whitelisted codes only and redact secrets, e-mail addresses and local paths. Never paste source text, tokens or an environment dump into a log or failure report.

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

This section is the hub for daily operation and maintenance with Kiro Web and GitHub only. It lists what a **human** does. Nothing below was executed: no Scheduled Task is registered or run, no PR is delivered, no source is enabled, Pages, Discussions and giscus are off. Command names and flags were checked against `src/adp/cli.py` (`run`, `plan`, `analyze-prepare`, `dual-prepare`, `dual-register-run`, `dual-integration-prepare`, `dual-ingest`, `deliver`, `publish-check`, `scheduled-check`). The 17 steps above stay the single description of one run.

| # | Situation | What the human does | Details |
|---|---|---|---|
| 1 | Register a Scheduled Task | After all of: (a) Draft PR #16 reviewed and merged by a human, because every run clones the default branch and `sha_check` compares `HEAD` with `origin/main`, so a task cannot use code that is not on `main`; (b) the Ruleset recheck, `docs/ops/ruleset-recheck.md`, all rows PASS; (c) a reviewed PR that enables only the sources of one package (for AI-DLC: `aidlc-tags` and `aidlc-release-meta` are REQUIRED; set `enabled`, `enabled_at`, `enabled_by` yourself, never an agent). Then in Kiro Web create the task, paste `run-prompt.md` with `<PACKAGE>` and `<OWNER/NAME>` replaced, and take the schedule from the definition (`aidlc.json` proposes `0 21 * * *` UTC; final value is yours). Keep `DELIVERY_MODE: DRY_RUN`. The Kiro Web screens and field names are UNKNOWN to this repository | `aidlc.json`, `kiro.json`, `run-prompt.md`. Do not register `kiro.json` (it fails daily until the package definition is decided) |
| 2 | First run | Start it once by hand if Kiro Web offers that (UNKNOWN), or wait for the schedule. Expect `UPDATES` because `data/` holds no published record yet; at most 3 updates are analyzed (`session_cap`) by Agent A, Agent B and the Integration Agent. If the platform cannot start separate sub-agent runs, expect `FAILED_SUBAGENT_UNAVAILABLE` (UNVERIFIED until this first run), the rest stay PENDING. Read the final output line, `plan-summary.json`, `ingest-summary.json`, `delivery-result.json` (`DRY_RUN_OK` per update). Nothing is written to GitHub in dry run | Steps 5 to 15 |
| 3 | Regular run | Once a day at most. Look at the run log and credit record, not at every file. A human acts only on a failure report, a Pull Request, or a state that repeats | Steps 16, 17 |
| 4 | No new information | Valid only when the package state is COMPLETE and every REQUIRED source is OK (`NO_UPDATES`). The run writes the log and the credit record and ends; no PR, no Issue. If `NO_UPDATES` appears while a REQUIRED source is disabled or failed, that is a defect; stop the task | Outcome table above |
| 5 | Collection failed | The run renders a failure report (`render_failure_issue`, rendering only) into `<WORK>/failure-report.md` and the final report. It never opens an Issue; a human may do so by hand. Read the code (`FAILED_SHA_MISMATCH`, `FAILED_REPO_MISMATCH`, `FAILED_PREFLIGHT`, `NOT_ENABLED`, `FAILED_REMOTE_STATE`, `COLLECTION_FAILED`, `FAILED_SUBAGENT_UNAVAILABLE`, `FAILED_AGENT_A`, `FAILED_AGENT_B`, `FAILED_VERIFICATION`, `FAILED_INTEGRATION`, `FAILED_VALIDATION`, `TEMPLATE_ONLY_RESULT`, `FAILED_DELIVERY`, `FAILED_TRUST`, `FAILED_HANDOFF`). HTTP 403 and 429 are never retried or worked around; treat them as a trigger to re-evaluate the source. After three consecutive failures review the source. Re-running is safe | Recovery below |
| 6 | Review the analysis | Open the delivery PR. The record is `AGENT_INFERENCE`, `REVIEW_REQUIRED`, `human_review` absent. Check FACT quotes against the upstream release (the validator check and the Integration Agent's re-verification are AI checks, not a human fact check), the INFERENCE and UNKNOWN labels, ja/en agreement, and that no AWS-environment verification is claimed. Use the table method of `docs/evidence/phase-1/operational-readiness/aidlc-final/review-table.md` | `docs/ops/agentic-analysis-instructions.md`, `docs/design/phase-1/pre-acceptance/quote-policy.md` |
| 7 | Check and merge the PR | One PR per update with three files (`data/updates/<id>/<hash8>/data.json`, `data/site-data/updates/<id>.json`, `data/site-data/index.json`). Add the reviewer edits (they are manual), run `PYTHONPATH=src python3 -m adp.cli publish-check` on the branch (must print PASSED), then merge under branch protection. Two open delivery PRs conflict on `index.json`: merge one, then re-run the task for the other. Merge equals publication of the data, not of the site. Agents never approve or merge | `docs/ops/publication-boundary.md` |
| 8 | Update published data | Data changes only by a merged PR. A real PR needs a human who changed `DELIVERY_MODE` to `EXECUTE`, set `ADP_ENABLE_REMOTE_WRITES=1` in the task environment, and confirmed that the Kiro Web agent may create branches and PRs (UNKNOWN). The real GitHub PR path has never run | Delivery step above |
| 9 | Update GitHub Pages | Human only: enable Pages in repository settings (T4.7), set the repository variable `ADP_PAGES_DEPLOY_ENABLED=true`, start `deploy-pages` with `workflow_dispatch` on `main`. The workflow runs `publish-check`, then the build with `ADP_REQUIRE_PUBLISHED=1`, and refuses unpublished data. Unset the variable to stop deploys | `.github/workflows/deploy-pages.yml`, `docs/ops/publication-boundary.md` |
| 10 | Correct wrong information | A reader opens the "Correction or deletion request" Issue (`.github/ISSUE_TEMPLATE/correction-request.yml`). A maintainer checks it against the official source and fixes the record in a PR (edit `data/updates/<id>/<hash8>/data.json` and `data/site-data/updates/<id>.json` together, update the `human_review` digests with the `publication-boundary.md` command, run `publish-check`). Do not set `removed` or `corrected` on a published item: `publish-check` then rejects the whole data directory (`REMOVED_OR_CORRECTED`). To take an item down, remove its index item and detail file in a PR; keep the `data/updates` record so the next run does not propose it again (INFERENCE, untested). **If it is the last published item**, the index would be empty, and an empty index is rejected (`EMPTY_INDEX`), which would leave the withdrawn page on the deployed site. Use the reviewed withdrawal instead: set `items: []`, `withdrawn_all: true` and the `withdrawal` block (reason, previous published ids, one record per id), delete every `data/site-data/updates/*.json`, and let the reviewer add `withdrawal.human_review` with `reviewed_index_sha256` (steps and helper commands: `docs/ops/publication-boundary.md`, "Withdrawing every published item"). Then run `publish-check --previous-index <deployed index>` and start the manual deploy; the deployment replaces the old pages (a real deployment is NOT_EXECUTED). A correction workflow with a visible correction note is not built | `docs/community/policy.md` |
| 11 | Manage comments | Comments are off. To enable (human, T6.7), follow `docs/ops/discussions-giscus-setup.md`. After that, maintainers moderate in GitHub Discussions (hide or delete comments that break `docs/community/policy.md`). No automation reads comments. Behavior of giscus here is UNKNOWN | `docs/ops/discussions-giscus-setup.md` |
| 12 | Add a new package | See the checklist below | below |
| 13 | Record credit use | Step 17 writes `adp-credit-record/v1`. Record `credits_consumed` only when Kiro Web shows a number (`REPORTED_BY_PLATFORM`); otherwise `null` and `NOT_MEASURED`. Do not estimate. Whether Kiro Web exposes credits to the agent is UNKNOWN. A human may keep a monthly total from the Kiro Web usage screen | Credit consumption log below |

## Adding a new package (checklist)

Package-specific data lives in `sources.json`, `packages/<id>/` and `docs/ops/scheduled-tasks/<id>.json`. The common modules in `src/adp` carry no per-package logic (VERIFIED by `tests/adp/test_adp_extensibility.py`, which also loads a synthetic package from a temporary directory). The few Kiro-named items and where a new package may need a change are listed in `docs/design/phase-1/quality-integration/kiro-product-division.md`.

1. Eligibility review first: terms, license, robots, API rules, per source, in the style of `docs/design/phase-1/m1/source-eligibility.md`. Unknown stays UNKNOWN.
2. Add sources to `sources.json` with `package_id` set and `enabled: false`, `reeval_due` set. Never enable them in the same change.
3. Add `packages/<id>/package.json` and `quality.json` (`source_ids`, `prerelease_policy`, `max_updates_per_session`, `whole_product_coverage: false` unless proven). Declare `divisions` only if the product has parts; a new division name needs `KNOWN_DIVISIONS` in `src/adp/division.py` extended.
4. Add `docs/ops/scheduled-tasks/<id>.json` as `NOT_REGISTERED`, copied from an existing definition; update `scheduled-check` expectations only if the tracker repository changes.
5. Add tests for the package; run `python3 -m pytest -q`. Check that the analysis contract (`aws_developer_impact`, AWS wording) fits the new package's audience.
6. State in the PR what the package does not cover. Human review, then separately: enable sources (reviewed PR), Ruleset recheck, register the task.

## Reproducible Input Manifest and run state (WP8)

Every run starts from a fresh clone, so nothing in a temp directory of an earlier run is used. Step 6 runs `adp.cli run-state-decide`: with nothing new or changed (published content hash, open PR or orphan branch, deferred, or complete committed state) the outcome is NO_AI_ANALYSIS and no role starts. A new update gets a Reproducible Input Manifest right after `dual-prepare` and a checkpoint after each registered role (`run-state-persist`). A resumed update is rebuilt from its manifest (`manifest-rebuild`, `run-state-restore`) and runs only the roles still missing. `dual-ingest` runs with `--input-manifest-dir`. `deliver --state-dir evidence/runs` puts the persisted state into the delivery PR. No failure code was added: a corrupt or stale state stops with `FAILED_VALIDATION`. Nothing here registers a Scheduled Task. See `docs/ops/scheduled-run-state.md`.

## READ_ONLY_POLICY (WP-OPS-05.3)

Under `DELIVERY_MODE: DRY_RUN` and under any provisional or unattested gateway path the run makes no Git push, no GitHub API POST, PUT, PATCH or DELETE, no Issue, Pull Request, comment or review creation or update, no branch creation or deletion, no workflow change or dispatch, no GitHub Integration direct operation, and no sub-agent does any of these. This is a policy, not a platform permission: `READ_ONLY_PERMISSION` cannot be guaranteed because the GitHub App has read and write permission. Application code enforces it only for `adp.cli` paths. Post-run GET checks only detect observable changes and are not proof that no remote write happened. See `docs/ops/trust-boundary.md`.

Note: `kiro.json` stays `NOT_REGISTERED` and `enabled: false`. `tests/adp/test_adp_wp71_ops.py` asserts that it is not in the registered list. This checks the static repository definitions only and cannot prove what is registered in Kiro Web. WP8-A connected the Kiro pipeline through an explicit manual path (`adp.kiro_pipeline`), not through a Scheduled Task.

## Unified daily task (WP12)

One Scheduled Task, `Agentic Dev Pulse - Daily Update`, replaces the AI-DLC-only task. Definition: `daily.json` (`adp-scheduled-task-definition/v3`, `NOT_REGISTERED`, `enabled: false`), cron `0 21 * * *` UTC = 06:00 JST. Paste-ready contract: `daily-run-prompt.md`. Registration text: `daily-registration-prompt.md`. `aidlc.json`, `kiro.json` and the parameter files stay the package sub-definitions, so a package runs the same commands and caps as before. No new scheduler, gate, ledger, receipt or trust anchor.

Packages and sources: `python3 -m adp.cli scheduled-daily-plan --work <WORK>` lists every `packages/*/package.json` (order from `package_order`, then by name) with its sub-definition, session cap, state root, request budget and composed commands. A new package joins the run by existing and by having `docs/ops/scheduled-tasks/<package>.json`; without it that package alone ends `FAILED` with `DEFINITION_MISSING`. Each package collects from its enabled sources in `sources.json`. `trust-check --runtime` and `scheduled-check` accept `daily.json` as `--definition` (it has the same `repository` block).

Budgets (per package, unchanged): AI-DLC session cap 3 (system maximum 5), no request budget. Kiro session cap 3 (maximum 5), source-acquisition request budget 40 (parameter file), 1 delivery per run. Revision of fixable article defects stays within the existing limits. Historical backfill settings (`scheduled-task-parameters/kiro.json` `backfill`) are separate and never inherited.

What runs in parallel: verified in the repository, package work directories and state roots are separate (`<WORK>/state`, `<WORK>/kiro-state`), so package-level detect and analysis may run as independent sub-agent runs. NOT verified: that the Kiro Scheduled Task environment runs several packages at once. The parallel unit the definitions already rely on is Agent A and Agent B as separate sub-agent runs. The agent runs packages as independent sub-agents if it can, otherwise one after another in one turn; outcomes and caps are identical. Delivery is always serial.

Per-package outcomes: `NO_UPDATES` (no AI analysis: no analyze-prepare, no Agent A, B or Integration), `SUCCESS_DRAFT_PR_READY`, `CI_PENDING`, `CI_FAILED`, `CARRIED_OVER`, `FAILED` (with its failure code) and `INCOMPLETE`. A failure of a source or package gives that package `FAILED` and the others continue (`adp.scheduled_params.run_daily` pins this contract with fake runners).

One open PR constraint (verified in code): it is global, not per package. `remote_state` collects every open `adp/` branch of the repository (`open_prs`), and `delivery_run.run_delivery` carries every update over (`SHARED_INDEX_OPEN_PR`) while any other `adp/` PR is open, and all but one in the same run (`SHARED_INDEX_ONE_PER_RUN`), because every update PR rewrites `data/site-data/index.json`. Order: `package_order` is aidlc, then kiro, so the existing AI-DLC delivery goes first and is never displaced. If AI-DLC opened a PR, the Kiro update is `CARRIED_OVER`; if a PR from an earlier day is still open, both are. Carry-over needs no new storage: the update is neither published nor in an open PR, so the next plan marks it NEW again, and the run state (`evidence/runs`, `docs/ops/scheduled-run-state.md`) lets it resume. Kiro with 3 analyses per run and one PR per day clears its queue as the owner merges the PRs; the observation below shows whether the queue grows.

Report: one combined report. A header (`TARGET_SHA`, packages, start and end), a section per package (the 14 items of `run-prompt.md`; for Kiro also `kiro-run.json` `usage_report`) and an OVERALL block (`OVERALL_OUTCOME`, `PACKAGE_OUTCOMES`, `DRAFT_PR_URLS`, `CARRIED_OVER_IDS`, `AI_ANALYSES_RUN`, `ELAPSED_TIME`, `CREDITS`, `REMAINING_ISSUES`). The run log and credit record of steps 16 and 17 are written per package.

### Switch-over (owner actions; agents do none of them)

1. Merge PR #18 (and this branch's PR) into main.
2. Run the Kiro canary delivery once by hand (existing manual flow, `docs/ops/kiro-operations-runbook.md`) and check the Draft PR.
3. Register the unified task: name `Agentic Dev Pulse - Daily Update`, cron `0 21 * * *` UTC (06:00 JST), prompt from `daily-registration-prompt.md`.
4. In the same maintenance window, and outside 20:30 to 21:30 UTC, disable or delete the old AI-DLC-only task. Only one task may exist at 21:00 UTC: with both enabled a package would run twice, with neither one the run is missed. Enable the unified task before 20:30 UTC or after 21:30 UTC only if the old one is already disabled; the first unified run is the next 21:00 UTC.
5. After that run, read the report: both packages have a section (`PACKAGE_OUTCOMES` lists aidlc and kiro), the AI-DLC outcome matches what the old task would report, and no second PR exists.
6. Observe 7 days (below).

Rollback: re-enable the old AI-DLC-only task and disable the unified one, again outside 20:30 to 21:30 UTC. No data change is needed; carried-over Kiro updates stay unpublished and unharmed.

### 7-day observation (from the existing reports only)

Per day and package: run success rate (outcome not FAILED), updates detected (`NEW_UPDATES_DETECTED`), new articles generated (`ANALYZED_IDS`), duplicates (`DEDUPED_EXCLUDED` and any second PR for one update), Quality Gate result, Draft PR delivery result and CI, number of AI analyses on NO_UPDATES days (must be 0), elapsed time, credits (`NOT_MEASURED` unless the platform shows them) and the human work (PRs merged, manual fixes, `CARRIED_OVER_IDS` backlog). No new measurement or audit tooling is added.
