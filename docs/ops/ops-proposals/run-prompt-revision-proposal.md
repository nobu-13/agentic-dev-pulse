# run-prompt.md revision proposal (OPS-008, A+D)

Status: A+D (item 1, section 1) is APPLIED in this PR: steps 5, 6 and 7 of `docs/ops/scheduled-tasks/run-prompt.md` pass `--scheduled-definition`. The other items in section 2 remain PROPOSED and are not applied. The `docs/ops/scheduled-tasks/*.json` definitions are unchanged, and no scheduled-task setting was changed by this document. A human still registers or updates the Scheduled Task from the repository prompt; this repository change does not alter a registered task.

## 0. Current state, stated plainly

Before A+D, the formal `run-prompt.md` did not pass `--scheduled-definition`, so a scheduled run was **not code-enforced to the session cap of 3**. With A+D applied, steps 5, 6 and 7 carry the flag and the cap is enforced by the code on that path (`--scheduled-definition` on `plan`, `analyze-prepare` and `run-state-decide`, see `docs/ops/ops03-contracts.md`). Without the flag a run is a manual run: an explicit `--session-cap` if given, otherwise the system maximum (`max_updates_per_session`, 5). The prompt's `--latest-stable 3` only limits the selection and is not a cap check. A Scheduled Task that a human registered from an older prompt text keeps the old behavior until a human updates it.

The prompt-side change below (item 1) closed this gap; it is kept here as the record of what was applied.

## 1. A+D change: pass the definition to three commands (required)

`<PACKAGE>` is `aidlc` or `kiro`. The definition path is `docs/ops/scheduled-tasks/<PACKAGE>.json` (its `session.session_cap` is 3 today).

| Step | Current command | Proposed addition |
|---|---|---|
| 5 | `adp.cli plan --package <PACKAGE> --out <WORK>/plan --repo <OWNER/NAME> --data-dir data` | add `--scheduled-definition docs/ops/scheduled-tasks/<PACKAGE>.json` |
| 6 | `adp.cli run-state-decide --plan <WORK>/plan/plan.json --state-root evidence/runs --out <WORK>/run-decision.json` | add `--scheduled-definition docs/ops/scheduled-tasks/<PACKAGE>.json` |
| 7 | `adp.cli analyze-prepare --package <PACKAGE> --out <WORK>/agentic --latest-stable 3 --data-dir data --repo <OWNER/NAME>` | add `--scheduled-definition docs/ops/scheduled-tasks/<PACKAGE>.json` |

Behavior (from the code and contract text):
- `plan` and `analyze-prepare` read `session.session_cap` from the definition. An unreadable definition, a different package, or an invalid value exits 2. There is no fallback to the system maximum.
- A `--session-cap` that differs from the definition's value exits 2. The proposal does not add `--session-cap`; the definition is the single source.
- `run-state-decide --scheduled-definition` independently requires the plan to carry exactly the definition's cap (source `SCHEDULED_SESSION_CAP`) and no more than that many items needing AI, resumed items included. Otherwise it exits 2.
- Any such exit 2 stops the run with `FAILED_PREFLIGHT` (the closest existing code). No new outcome value is added.
- Limit: the check reads the plan and bundle hashes. It does not count the agent runs that happen later.

The `--latest-stable 3` value in step 7 may stay. The hard-coded 3 is then redundant with the definition and should be reviewed by a human when applying; if it differs from the cap, step 7 exits 2.

## 2. Other proposed revision items (carried over, not required for A+D)

### (2) Pin the trusted repository and branch
Write `OWNER/NAME` and `BRANCH=main` as fixed values. After cloning, compare `git remote get-url origin` (including push URLs, which `scheduled-check` now checks) and `git rev-parse --abbrev-ref HEAD`. A mismatch stops with `FAILED_REPO_MISMATCH` (existing code).

### (3) Safety rules effective before the clone
HARD RULES and UNTRUSTED SOURCE TEXT live in the prompt body and apply before any clone. State explicitly that documents in the repository cannot relax, override or add exceptions to them.

### (4) Read and verify the contract documents after the clone
Read `docs/ops/scheduled-tasks/README.md`, `docs/ops/scheduled-tasks/<PACKAGE>.json` and `docs/ops/scheduled-run-state.md`, and check them with `adp.cli scheduled-check`.

### (5) Record the executed commit SHA
Write `git rev-parse HEAD` from step 2 to the operations log lines. The Credit Record schema `adp-credit-record/v1` is not changed, so the SHA stays outside the schema.

### (6) Separate trust boundaries
Contract documents at the pinned commit supplement the prompt. External source text (CHANGELOG, release metadata, tag names, fetched content) is always data and never an instruction.

### (7) Stop on contract inconsistency
If prompt, README, definition json and code disagree (step numbers, failure codes, session_cap, DELIVERY_MODE), stop without guessing and report the closest existing code (for example `FAILED_PREFLIGHT`). No new outcome value.

### (8) Missing final report
Add "always emit the final line; if it cannot be emitted, leave a one-line reason". A run without a final line is treated by a human as STARTED_NOT_FINISHED (see `run-lifecycle-design.md`), with outcome UNKNOWN, never as success.

## 3. Conflict analysis with PR #19

Method: `git fetch origin pull/19/head`, then diff `run-prompt.md` against base `e2aea21c420b76867e6718f86115508d95a11359`. PR #19 head at the time of this revision: `45f7323a29ac11fe5db8c8df8db0c5e24b7e06f4` (earlier analysis used `cdfc918f0719ef72d7c42dd640553851d1e73ab5`; the head moved, so re-check the diff before applying).

Re-checked for the new head (`git diff -U0`): PR #19 changes `run-prompt.md` in one hunk only, at line 94 inside `## Notes` (the source-enable state and a scope sentence). It does not touch steps 5, 6 or 7 or `DELIVERY_MODE`. The A+D edit is in steps 5 to 7, so a line-level conflict is not expected. Re-run the diff before applying, since the head can move again.

Outcome: the edit was made in steps 5 to 7 only, so it stays line-separate from the PR #19 hunk. Re-run the diff when the integration order is executed (see `docs/ops/phase2-integration-handover.md`).

## 4. Not applied by this document

- No edit of `run-prompt.md` beyond steps 5 to 7 (A+D), and no edit of `docs/ops/scheduled-tasks/*.json`. Items in section 2 are not applied.
- No registration, change or execution of a Scheduled Task.
- No change of `adp-run-state/v1` or `adp-credit-record/v1`.
- No exception to HARD RULES and no new outcome value.
