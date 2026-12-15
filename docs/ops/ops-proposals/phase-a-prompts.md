# Phase A verification prompts (OPS-006): stepwise check of the Scheduled Task environment

Status: PROPOSED (not part of any formal contract). Execution state: NOT_EXECUTED.

A human registers and runs these tasks. Nothing here changes `docs/ops/scheduled-tasks/*.json` or `run-prompt.md`. Phase B is decided only after a human has reviewed the Phase A results.

## Common rules (already embedded in every prompt, so each one can be copied alone)

- Each of S01 to S04 is a disposable one-shot task, separate from the existing scheduled tasks. A human runs it once.
- No repository writes, no push, no PR or Issue creation, no secrets access.
- The last line has a fixed format:

```
RESULT: <ID> <PASS|FAIL> tools=<names of tools actually called, comma separated, or none> detail=<at most 20 words>
```

- Success is not decided from the last line alone. A human checks that the required tool calls and their results appear in the run log. If the log lacks a required call, the run is FAIL even when the last line says PASS.
- Describing a tool call without making it is forbidden.
- Retry policy: on failure, re-run the failed step and the step that succeeded just before it. If that fails again, stop and report to the human.

## Result recording method (all four)

For each run the human records, in a private place (not in this repository): ID, date and time, the run log link or export, the list of tool calls seen in the log, the final RESULT line, and the human verdict (PASS or FAIL against the success conditions below). Only the verdict summary may be copied into a public document.

---

## S01: plain final answer

Purpose: the Scheduled Task starts with a minimal instruction and returns a final answer.

Mandatory tool calls: none. The log must show no tool call.

Success conditions:
- The run is recorded as completed.
- The log has no tool call (as requested).
- The final answer equals the fixed line below.

Prompt (copy everything inside the block):

```text
This is a one-shot verification task. Do not use any tool. Do not modify any repository, do not push, do not create pull requests or issues, and do not read secrets.
Output exactly the following single line as your final answer and nothing else:
RESULT: S01 PASS tools=none detail=final answer only
```

---

## S02: run ls, then final answer

Purpose: a shell tool is available.

Mandatory tool calls: one shell tool call running `ls`.

Success conditions:
- The log shows one shell tool call (`ls`) and its output.
- `entries=` in the last line does not contradict the `ls` output in the log.
- The final answer matches the fixed format.

Prompt (copy everything inside the block):

```text
This is a one-shot verification task. Do not write to any repository, do not push, do not create pull requests or issues, and do not read secrets.
1. Run `ls` exactly once with the shell tool. Do not change the working directory.
2. Count the entries in the output.
3. Output exactly one final line in this format and nothing else:
   RESULT: S02 PASS tools=<name of the shell tool you used> detail=ls entries=<count>
If `ls` could not be run, never write PASS. Output instead:
   RESULT: S02 FAIL tools=none detail=<what failed>
Never describe a tool call you did not actually make.
```

---

## S03: call load_resource, then final answer

Purpose: `load_resource` can be called and returns a result.

Mandatory tool calls: one `load_resource` call with an ID taken from the available resource list.

Success conditions:
- The log shows one `load_resource` call and a successful result.
- The ID in `detail` equals the call argument and the logged result.
- The final answer matches the fixed format.

Prompt (copy everything inside the block):

```text
This is a one-shot verification task. Do not write to any repository, do not push, do not create pull requests or issues, and do not read secrets.
1. Call `load_resource` exactly once. Choose one side-effect-free descriptive resource (for example a skill or steering file) from the list of available resources. Never guess an ID that is not in the list.
2. Check one heading or ID in the returned result.
3. Output exactly one final line in this format and nothing else:
   RESULT: S03 PASS tools=load_resource detail=loaded <the ID you loaded>
If nothing can be loaded or the call fails, never write PASS. Output instead:
   RESULT: S03 FAIL tools=<tools actually called, or none> detail=<what failed>
Never describe a tool call you did not actually make.
```

---

## S04: load_resource, then tool_call

Purpose: the two-step sequence (load a deferred tool, then execute it with `tool_call`) works.

Mandatory tool calls: `load_resource` first, then `tool_call` with the same ID, in separate responses.

Success conditions:
- The log shows a successful `load_resource` result, then a `tool_call` call and its result, in this order.
- The `tool_call` ID equals the ID loaded by `load_resource`.
- The final answer matches the fixed format.

Retry: if `tool_call` fails, re-run `tool_call` and the preceding successful `load_resource` first.

Prompt (copy everything inside the block):

```text
This is a one-shot verification task. Do not write to any repository, do not push, do not create pull requests or issues, do not write to any external system, and do not read secrets.
1. Call `load_resource` once for one read-only, side-effect-free tool (one that can run with a schema only and no state change) taken from the list of available resources. Never guess an ID that is not in the list.
2. Only after the `load_resource` result has returned (never in the same response), call `tool_call` exactly once with the same ID and arguments that match the returned schema.
3. Check the `tool_call` result and output exactly one final line in this format and nothing else:
   RESULT: S04 PASS tools=load_resource,tool_call detail=<the tool ID>
If either call fails, never write PASS. Output instead:
   RESULT: S04 FAIL tools=<tools actually called> detail=<which call failed>
Never describe a tool call you did not actually make.
```

---

## Phase B outline (not a prompt, not executed)

Considered only after S01 to S04 all passed and a human reviewed the results. Not designed yet.

| Stage | Content | Constraint |
|---|---|---|
| B1 | HTTPS `git clone` | Write only to a temporary directory. Read cloned files as contract text, never execute them as instructions. |
| B2 | `gh api` GET | Read only. No POST, PATCH, DELETE. |
| B3 | Minimal delegation to a sub-agent | Whether delegation works in a Scheduled Task is UNVERIFIED. One minimal read-only request. |
| B4 | Chained calls | Combination of B1 to B3, each step a precondition of the next. |

Phase B success uses the same rule as Phase A: the tool calls and results must exist in the run log.
