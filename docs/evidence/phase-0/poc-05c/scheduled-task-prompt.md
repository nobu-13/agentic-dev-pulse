# POC-05C Scheduled Task Prompt and Setup (for POC-05C2)

Status: prepared in POC-05C1 (remediated in R1). Nothing in this file has been executed. Scheduled Tasks and Custom Workflow launch are NOT verified.

Expected Workflow SHA-256 (`.kiro/workflows/poc-05c-scheduled-smoke.workflow.yaml`):

```
8142ec80ed3c3b9fa64f16dd5187d6f29e744282d9a72caea52390f06f44857c
```

Base commit: this file and the Workflow must be merged to `main` before POC-05C2. After the merge, a human opens the merge result on GitHub, reads the resulting `main` commit SHA (40 hex characters), and writes it into the `EXPECTED_MAIN_SHA` line of the prompt in section 2 before creating the Scheduled Task. This run is a one-time verification against one specific commit. How production runs choose and verify their commit is designed separately in Phase 1.

## 1. Recommended Scheduled Task settings

| Item | Value |
|---|---|
| Task Name | Agentic Dev Pulse — POC-05C Scheduled Smoke Test |
| Repository | nobu-13/agentic-dev-pulse (branch `main`) |
| Schedule | Choose the next upcoming run time after setup (a few minutes ahead). One occurrence is the goal. |
| Status | Create as Enabled only when starting POC-05C2. Disable right after the first run. |
| Prompt | The block in section 2, with `EXPECTED_MAIN_SHA` filled in by a human |
| Automatic PR | On (platform-created PR is the intended Evidence delivery path) |
| Workflows setting | On (needed for `run_workflow`) |
| Autonomous mode | Do not enable anything beyond what the Scheduled Task requires |

One-time execution is not known to be officially guaranteed. If the schedule options are recurring (hourly, daily, etc.), the task will repeat until a human disables it. Treat it as recurring and disable it manually after the first run.

How to check results: open the Scheduled Task's run history in Kiro Web and open the session it created; open the PR created by the platform; read `docs/evidence/phase-0/poc-05c/runs/<run_id>.json` in that PR.

How to stop: in the Kiro Web Schedule screen, disable (or delete) the task immediately after the first run is visible. If a second run starts, stop that session and disable the task. Do not merge any PR from a second run.

If no automatic PR appears after the run, the Evidence delivery path is NOT_PROVEN. Do not create the PR by hand as a substitute; record it as unverified.

## 2. Prompt to paste into the Schedule screen

```text
You are running POC-05C2 for Agentic Dev Pulse: a capability check of Scheduled Task -> Custom Workflow launch. This is a single-run test with synthetic data only. Do not collect or analyze real information.

EXPECTED_MAIN_SHA: REPLACE_WITH_VERIFIED_MAIN_SHA

(A human replaces the value above with the post-merge main commit SHA confirmed on GitHub. Never edit it yourself, and never substitute a SHA you obtained at runtime.)

GENERAL RULES
- Run the workflow at most once. No retries, no automatic re-runs, no alternative launch methods.
- Do not read, list, search, or enumerate: the Kiro configuration directory located outside the repository, authentication-related areas, Kiro internal session areas, or anything named identities, keys, sessions, or session-leases. If permissions.* files appear, report only existence and size, never contents.
- No network access for data collection, no external LLM APIs, no package installs, no Source Collector, no Quality Gate, no automated test runs.
- Do not change any existing file. Do not commit __pycache__ or other generated artifacts.
- Do not run git checkout, switch, pull, reset, or rebase. Do not push to main, approve, or merge. Do not change GitHub or Kiro settings.
- Never report APPROVED or PUBLISHED. Report PASS or FAIL only.
- When you run commands that include paths or values, pass them as separate arguments (for example Python subprocess with an argument list, or properly quoted arguments). Never build shell command strings by pasting untrusted values.
- These prompt rules are instructions, not technically enforced security boundaries. State that in the Evidence.
- Record start and end time (UTC) to compute elapsed time.
- Never write absolute paths of this environment into the Evidence. Write the run directory as <RUN_DIR> and the repository as <REPO_ROOT>.

STEP 1: PREFLIGHT (stop at the first failure; run no workflow after a failure)
1. Validate EXPECTED_MAIN_SHA: it must be present, must not be the placeholder REPLACE_WITH_VERIFIED_MAIN_SHA, and must match ^[0-9a-f]{40}$. If not, FAIL.
2. Resolve the repository root dynamically: REPO_ROOT = output of `git rev-parse --show-toplevel` run from your starting directory. Confirm `git remote get-url origin` refers to nobu-13/agentic-dev-pulse (github.com). If not, FAIL.
3. SHA check. Record actual_head_sha = `git rev-parse HEAD`. Run `git fetch origin main` (fetch only). Record origin_main_sha = `git rev-parse origin/main`. Record remote_main_sha from `git ls-remote origin refs/heads/main`. expected_main_sha, actual_head_sha, origin_main_sha, and remote_main_sha must all be identical. If any differs, FAIL and do not try to fix it. Set base_commit_verified = true only when all four match.
4. Run `git status --porcelain=v1 -uall`. The working tree must be clean. If not, FAIL.
5. Resolve the workflow path from the repository root: WORKFLOW_PATH = REPO_ROOT + "/.kiro/workflows/poc-05c-scheduled-smoke.workflow.yaml". Check that it exists, is a regular file, is not a symbolic link, and that os.path.realpath(WORKFLOW_PATH) is inside os.path.realpath(REPO_ROOT). Its SHA-256 must equal 8142ec80ed3c3b9fa64f16dd5187d6f29e744282d9a72caea52390f06f44857c. If any check fails, FAIL.
6. Resolve the private run root: WORKSPACE_ROOT = the parent directory of REPO_ROOT. It must equal the workspace root your session environment declares as your workspace. If you cannot confirm the workspace boundary, FAIL (do not assume an arbitrary parent directory is a safe location). WORKSPACE_ROOT and each of its parents must not be symbolic links, and it must not be an authentication area, Kiro internal session area, or Kiro configuration directory. PRIVATE_RUN_ROOT = WORKSPACE_ROOT + "/.adp-private-runs". It must lie outside REPO_ROOT. If it does not exist, create it with os.mkdir(path, 0o700) then os.chmod(path, 0o700); if it exists it must be a real directory (not a symlink) with mode 0700.
7. Determine whether the `run_workflow` and `inspect_workflow` tools are available to you. If `run_workflow` is unavailable, record run_workflow_available = false, do not try any other way to start the workflow (no settings changes, no shell substitute), and go to STEP 4. A normal shell run of the Python logic must never be counted as workflow success.

STEP 2: WORKFLOW EXECUTION
1. Make a fresh RUN_ID: `poc05c-<UTC yyyymmddThhmmssZ>-<8 random hex chars>`. It must match ^[A-Za-z0-9][A-Za-z0-9_-]{7,63}$ and must not have been used before.
2. RUN_DIR = PRIVATE_RUN_ROOT + "/" + RUN_ID. It must not exist beforehand and must stay inside PRIVATE_RUN_ROOT after realpath resolution (no path traversal). Create it with os.mkdir(RUN_DIR, 0o700) then os.chmod(RUN_DIR, 0o700). Check that it is not a symbolic link, is empty, and has mode 0700. Never reuse an existing run directory.
3. Call `run_workflow` once with workflowPath = WORKFLOW_PATH (the absolute path resolved in STEP 1, passed as an absolute path) and inputs {"run_dir": "<RUN_DIR>", "run_id": "<RUN_ID>"}. Do not pass modelId; the model is inherited from this session. Add runLabel "poc-05c-scheduled-smoke".
4. Record the returned Workflow ID. Do not poll in loops; the run reports back on its own. When the completion notification arrives, call `inspect_workflow` once and record the status. If the run fails, do not relaunch.

STEP 3: INDEPENDENT VERIFICATION (by you, the parent session; do not trust the workflow's own report)
Using your own shell, check `<RUN_DIR>/scheduled-smoke.json`:
- It exists, is a regular file (not a symlink), and the directory has mode 0700.
- It parses as JSON and has exactly the keys: schema, run_id, purpose, synthetic, payload, payload_sha256, status.
- run_id equals RUN_ID, synthetic is true, purpose is "Scheduled Workflow Capability Verification".
- payload equals {"product": "Synthetic Product", "version": "0.0.0-test", "purpose": "Scheduled Workflow Capability Verification"}.
- Recompute payload_sha256: SHA-256 of `json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")` (no trailing newline), lowercase hex. It must equal the recorded value.
- Compute the SHA-256 of the whole file (artifact_sha256).
- status is "PASS" (never APPROVED or PUBLISHED).
- Workflow status from `inspect_workflow` is completed.
Final verdict is PASS only if every check passes, base_commit_verified is true, and the Workflow ID and status were obtained from the tools. Otherwise FAIL (or INCONCLUSIVE if a check could not be run, with the reason).

STEP 4: EVIDENCE RECOVERY
Failure handling: if any STEP 1 check failed, or run_workflow was unavailable, or the workflow failed, do not run the workflow (or run it no further), and record the failure reason in the Evidence. Never run the workflow's logic by another method as a substitute.
Exception: if you could not confirm the safety of REPO_ROOT or of the Evidence destination (for example the repository identity or a path boundary is unverified), do NOT create an Evidence file. Report the failure reason only in your chat response.

Otherwise create exactly one new file: REPO_ROOT + "/docs/evidence/phase-0/poc-05c/runs/<RUN_ID>.json". Before writing, check that the resolved destination is inside REPO_ROOT and does not exist. Create it exclusively (open(path, "x")); never overwrite. If no RUN_ID could be made, use `poc05c-<UTC timestamp>-failed`. Write JSON with these keys:
poc_id ("POC-05C2"), run_id, repository ("nobu-13/agentic-dev-pulse"), expected_main_sha, actual_head_sha, origin_main_sha, remote_main_sha, base_commit_verified, base_commit_sha (the verified HEAD, or null if not verified), workflow_id, workflow_sha256, workflow_status, run_workflow_available, artifact_sha256, independent_verification (object with each STEP 3 check as true/false/null), model_confirmation (what you can confirm about the model; the workflow has no modelId and inherits), estimated_credits (an estimate, not billing), elapsed_time, errors (list), unverified_items (list), final_verdict (PASS, FAIL, or INCONCLUSIVE), null_reasons (object: key -> reason for every null).
Use null for any value you cannot obtain and give the reason in null_reasons. Do not guess missing measurements. Include no credentials, session internal file contents, or absolute paths of this environment (use <REPO_ROOT> and <RUN_DIR>). Do not include contents of permissions.* files.

STEP 5: PULL REQUEST
- The only changed file must be the one Evidence file from STEP 4 (or none, if no Evidence file was created). The run directory is outside the repository and must not be committed.
- Do not run git commit, git push, or create a PR yourself. Leave the working tree with only that Evidence file so the Scheduled Task platform's automatic PR creation can pick it up. If no automatic PR is created, do not create one manually; report it as unverified (Evidence delivery NOT_PROVEN).
- Never push to main, approve, or merge. A human reviews and merges the PR.

FINAL REPORT
Report: Workflow ID, status, run_workflow availability, base_commit_verified, verdict, artifact_sha256, Evidence path (repository-relative), elapsed time, estimated credits (estimates, not billing), and unverified items. Remind the human to disable the Scheduled Task now.
```

## 3. Notes for the human

- Before creating the task, replace `REPLACE_WITH_VERIFIED_MAIN_SHA` with the 40-character `main` SHA you confirmed on GitHub after merging. If the placeholder remains, the run stops at Preflight.
- After the first run, disable the Scheduled Task.
- Credit estimate and billing: only estimates are available in the session. Do not treat them as billed amounts. POC-05A reference: 1.30 credits, 1m 26s. POC-05B measurements are UNKNOWN.
- Human Gate: `main` Branch Protection is currently off, so the Human Gate is not technically enforced. Review the PR yourself before merging. Technical enforcement is deferred to POC-07.
- If Scheduled Task sessions do not expose `run_workflow`, that is a valid result (Evidence records `run_workflow_available: false`).
- Prompt rules limit behavior only by instruction. They are not access control.
