# Kiro operational design

Status: DESIGN_ONLY_NOT_APPROVED. No Scheduled Task is registered by WP1 and `docs/ops/scheduled-tasks/kiro.json` stays `NOT_REGISTERED`, `enabled: false` (VERIFIED).

## Scheduled task (proposal)

Definition already exists (cron `0 21 * * *` UTC, session cap 3, dual-agent required, no single-agent or template fallback). Registration is a human action after the Ruleset recheck and after WP6 acceptance. Time must not coincide with the AI-DLC task (see concurrency).

## AI-DLC concurrency

Two tasks on one repository can race. Rules: fresh clone each run (existing); the SHA check against origin/main stays; Kiro and AI-DLC runs use different branches and different data paths; Kiro run time is offset from AI-DLC by at least the 95th percentile run time plus margin (value UNKNOWN until measured). A run that sees another run's open branch for the same package stops.

## Credit and cost

Each Kiro run uses Agent A, Agent B, Integration per analyzed update, at most 3 updates per run. Estimated agent calls per run: at most 9 plus review (INFERENCE). Credit budget is a human decision; NO_UPDATES ends the run before any agent runs (existing).

## PR conflicts

One PR per run per package; files touched are limited to `data/` records for that package and the index. `data/site-data/index.json` is shared with AI-DLC, so the Kiro run rebases on origin/main before opening the PR and the plan aborts on index conflict (FAILED_CONFLICT). Never force-push; never push to main.

## Run state separation

`evidence/runs/` (missing at start SHA, VERIFIED) holds per-package run state: `evidence/runs/kiro/` separate from `aidlc`. Scheduled-run-state doc rules apply. WP6 creates the layout with a test that a Kiro run never writes AI-DLC state.

## Stop and escalation

HTTP 403/429, permission change, schema failure, hash mismatch, and dual-agent unavailability stop the run with named codes and a report; no retry loop.
