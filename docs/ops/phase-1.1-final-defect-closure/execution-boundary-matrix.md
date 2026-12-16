# Execution Boundary matrix (C1.1)

Scope: the call path of one Scheduled Task run at HEAD `849cdd2`, from Decision generation to delivery. This file is an investigation record. It changes no behaviour. Line numbers refer to the files at that commit.

Method: each command and function was read, then `src/adp` was searched for every consumer of `run-decision`, `run-targets-verify`, `run_decision`, `validate_decision` and `receipt`. Only enforcement that exists in code is listed as enforced. Everything else is marked as not enforced.

## 1. Boundary classes

| Class | Meaning |
|---|---|
| PY | Python code refuses or fails when the condition does not hold. A caller cannot skip it by choosing not to run another command. |
| PY-LOCAL | Python checks the condition only when the caller runs that command (or passes an optional argument). Nothing downstream requires that it was run. |
| KIRO | The condition holds only if the Kiro Agent follows `docs/ops/scheduled-tasks/run-prompt.md`. No code checks it. |
| EXT | The launch of an AI sub-agent happens outside this repository. Python cannot start, observe or verify it. |
| REG | Artifact registration or delivery rejects the artifact after the fact. |

## 2. Matrix

| # | Step | Where | Class | What is enforced | What is not enforced |
|---|---|---|---|---|---|
| 1 | Decision generation (`run-state-decide`) | `src/adp/cli.py:487` (`_run_state`), `src/adp/run_state.py:380` (`decide`), outcome at `run_state.py:453-468`, `plan_sha256` at `run_state.py:471` | PY-LOCAL | Limits of the plan are re-checked against the definition's cap (`decide`, `LIM.check_plan_limits`). The decision records `plan_sha256`, per-item `candidate_content_sha256`, `effective_session_cap`. | The output `run-decision.json` is a plain unsigned JSON file. No code records that it was produced by `decide`. A hand written file that has the right shape passes `validate_decision`. |
| 2 | `validate_decision` | `src/adp/run_state.py:476-515` | PY-LOCAL | Schema, package, outcome `AI_ANALYSIS_NEEDED`, items, `analyze_or_resume` equals the items needing AI, hash shapes, cap equals the definition's cap, `len(aor) <= cap`. | Shape check only. It does not bind the decision to a plan (done separately in step 4), to a producer, or to a run. |
| 3 | `analyze-prepare --run-decision` | `src/adp/cli.py:803-856` (`_agentic`), `_decision_for` at `cli.py:732-736`, `agentic.prepare` at `src/adp/agentic.py:1153`, `expected_hashes` at `agentic.py:1185-1192` | PY | With `--scheduled-definition` the command refuses without `--run-decision` (`cli.py:814`), refuses `--run-decision` without a definition (`cli.py:817`), refuses `--latest-stable` with it (`cli.py:820`), refuses ids outside `analyze_or_resume` (`cli.py:833`), and `prepare` refuses a candidate whose content hash changed since the decision. Nothing is written on refusal. | Without `--scheduled-definition` and without `--run-decision` the command is the manual path and is accepted. A caller that omits both is not a Scheduled Task run as far as Python can tell. The decision file is not stamped with the bundles that result. |
| 4 | `run-targets-verify` | `src/adp/cli.py:284-285` (dispatch), `cli.py:739-800` (`_run_targets_verify`) | PY-LOCAL | Exit 0, 1 or 2. It checks that the decision names the same package and plan hash as the plan, that every target hash equals the plan's candidate hash, that no id is both ANALYZE and RESUME, that the target count is within the cap, and that the bundles in `--analyze-dir` and `--resume-root` are exactly the approved ids with matching content hashes. | **It writes no file and returns only an exit code and stdout/stderr text. No other command reads its result.** `grep` over `src/adp` finds no consumer of it: `dual-register-run`, `dual-integration-prepare`, `dual-ingest`, `analyze-ingest` and `deliver` do not ask whether it ran, passed, or ran against the bundles that are now being ingested. The only requirement that it runs before any role starts is `run-prompt.md:60` (KIRO). A run that skips it, or ignores exit 1 or 2, is not stopped by Python. |
| 5 | `dual-prepare` | `src/adp/cli.py:710-722` (`_dual_local`), `src/adp/dual.py:161` | PY | Refuses a second manifest over an existing one (immutable run), refuses an empty `analysis-input/`, refuses bundles with a bad schema, a mismatching id, or a forbidden source. | It prepares every bundle found in `analysis-input/`. It does not look at the decision. Targets that were not approved are only excluded because `analyze-prepare` did not write their bundle. |
| 6 | AI start (Agent A, Agent B, Integration) | `run-prompt.md:61` (delegation check), `run-prompt.md:62`, `run-prompt.md:63` (Agent B), `run-prompt.md:67` (Integration) | KIRO + EXT | Nothing in Python. | Python never starts or observes a model. The decision to start a role, the choice of a sub-agent, its separation, its model, and whether `run-targets-verify` passed first are decided by the Kiro Agent and the Kiro platform. This repository cannot make them happen or prove that they did not happen. |
| 7 | Sub-agent output check | validator one-liner at `run-prompt.md:65`, `src/adp/agentic.py:495` (`validate_analysis_output`) | KIRO then PY | The validator function is deterministic code. | That the Agent ran it before registering is KIRO (`run-prompt.md:62`: "you run the check again yourself"). |
| 8 | `dual-register-run` | `src/adp/cli.py:717-719`, `src/adp/dual.py:266-300` (`register_run`) | PY-LOCAL | Role and status valid, the run is `PLANNED` (no re-registration), Integration only after A and B are `COMPLETED`, a FAILED run needs a failure text, a COMPLETED run needs at least one parseable output file, output hashes and model names are frozen. | **It does not check any run-targets-verify result or any decision.** It does not check that the registered outputs belong to approved targets (the targets are implied by the bundles in the directory). `session_ref` is "an opaque label ... Python cannot check it" (`dual.py:269-270`). |
| 9 | `dual-integration-prepare` | `src/adp/cli.py:723-731`, `src/adp/dual.py:506` | PY | Builds `integration-input/` only for updates whose A and B outputs verify. A bad update gets no integration input. | No decision or receipt check. |
| 10 | `analyze-ingest` / `dual-ingest` | `src/adp/cli.py:803` (`_agentic`), `dual-ingest` at `cli.py:894-896`, `src/adp/dual.py:768` (`dual_ingest`), `src/adp/agentic.py:1239` (`ingest`) | PY (hashes, schema, quotes, attestation), PY-LOCAL (manifest) | `dual_ingest` runs `verify_dual` (`dual.py:699`) per update, requires `attestation_problems` empty (`dual.py:749-762`, applied at `dual.py:793`: all three runs COMPLETED with distinct non-empty `session_ref` labels), and runs the current prompt contract check (`agentic.py:1245`). | The Reproducible Input Manifest requirement is applied **only when `--input-manifest-dir` is given** (`dual.py:781-783`, `cli.py:161`). With the option absent the manifest check is skipped. No decision, no run-targets-verify receipt and no check that the directory contains only approved targets. The attestation is a label check ("It cannot show that the runs were really separate", `dual.py:750-751`). |
| 11 | Candidate Gate | `src/adp/candidate_gate.py` (`run_candidate_gate` called at `src/adp/agentic.py:1288`), `phase11_checks` at `candidate_gate.py:145`, `apply_phase11` at `candidate_gate.py:178` | PY | Quality Gate verdict BLOCK/REVIEW/PASS over the built records, including the prompt contract stamp (`prompt_contract_problem`, `candidate_gate.py:68`). | Judges records, not the run path. It cannot tell that the targets were approved by `run-state-decide`. |
| 12 | Delivery (`deliver`) | `src/adp/delivery_run.py:111-133` (`record_problems`), `delivery_run.py:135` (`run_delivery`), run-state files at `delivery_run.py:187`, `src/adp/dual.py:818` (`delivery_problems`), `src/adp/run_state.py:348` (`delivery_files`) | REG | A record is delivered only if it is validated AI analysis (`NOT_VALIDATED_AGENT_ANALYSIS`), its analysis digest matches, its prompt contract stamp is current (`PROMPT_CONTRACT_STAMP`), it is `REVIEW_REQUIRED`, and, for a dual directory, the dual evidence verifies (`DUAL_*` codes, with `--expect-dual`). With `--state-dir` the committed run state must be complete and consistent (`STATE_*`). `execute` is refused for synthetic or local dry-run data. | Delivery does not check that the targets were approved by a decision, nor that `run-targets-verify` ran. `--expect-dual` and `--state-dir` are optional arguments. `DELIVERY_MODE` is a line in the prompt (KIRO). |
| 13 | ANALYZE items | `run-prompt.md:56`, `run-prompt.md:59` | KIRO + PY | `analyze-prepare` (row 3) enforces the id set and hashes when called as the prompt says. | The prompt tells the Agent to call `dual-prepare` only when the decision has an ANALYZE item (`run-prompt.md:56`). Python does not check it. |
| 14 | RESUME items | `run-prompt.md:59`, `src/adp/cli.py:514` (`run-state-restore` branch), `src/adp/run_state.py:300` (`restore`), `run_state.py:227` (`persist`) | KIRO + PY | `analyze-prepare --select <id> --run-decision` (row 3), `manifest-rebuild` mismatch fails, `run-state-restore` refuses state whose candidate hash differs. | The Agent must run the roles named in `next_actions` and only those (KIRO). |
| 15 | Scheduled definition and origin | `src/adp/cli.py:286-298` (`scheduled-check`), `src/adp/scheduled.py:49-103` | PY-LOCAL | Definition target and actual `origin` are compared; the current prompt contract is required. | Runs only when the Agent calls `scheduled-check` (a preflight step in the prompt). |

## 3. Summary of what Python does and does not enforce

Python-enforced regardless of what the caller does:

- Candidate set stays within the decision once `analyze-prepare --run-decision` is used (row 3).
- Immutable dual run manifest, run registered once, Integration after A and B (rows 5, 8).
- Output hashes, schema, quotes, URL and reference checks, attestation labels (rows 7 to 10).
- Record validity, Candidate Gate, prompt contract stamp, REVIEW_REQUIRED, dual evidence, committed run state at delivery (rows 11, 12).

Not enforced by Python (gaps):

1. **`run-targets-verify` has no durable result and no consumer.** Its pass or fail exists only as an exit code. `dual-register-run`, `dual-ingest` and `deliver` cannot tell whether it ran, whether it passed, or whether the bundles they now see are the bundles it checked (rows 4, 8, 10, 12). This is the gap that FEAT-003 (verification receipt and enforcement) addresses.
2. The decision file is not bound to a producer or a run. It is validated for shape and against the plan hash only inside `run-targets-verify` (rows 1, 2, 4).
3. The Manifest requirement in `dual-ingest` is optional by argument (row 10).
4. `analyze-prepare` without `--scheduled-definition` is a valid manual path. Python cannot distinguish a Scheduled Task run from a manual run (row 3).
5. The order of steps (decision, prepare, verify, AI start, register, ingest, deliver) is a prompt instruction, not a state machine in code (rows 6, 13, 14).
6. `session_ref` and the "separate run" claim are labels (rows 8, 10).

Uncontrollable from this repository (EXT):

- Whether an AI sub-agent was started at all, how many, with which model, from which context, and whether the Agent started one before `run-targets-verify` passed (row 6). Python sees only the files the roles left behind.

## 4. What this matrix does not claim

- It does not claim that a receipt or enforcement exists today. None exists.
- It does not claim that a Scheduled Task was run. No real AI run and no Scheduled Task run was made for this investigation.
- It did not execute any of the commands above against real data. It is a read-only code trace.
