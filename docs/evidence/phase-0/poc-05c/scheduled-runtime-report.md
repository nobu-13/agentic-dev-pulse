# POC-05C Scheduled Runtime Report

Repository: `nobu-13/agentic-dev-pulse`
Baseline `main` SHA: `a59ddc2999e7815aed475894dfaac48e690f9307`
Scope: Phase 0 closure documentation only. No new verification was run to produce this report.

## 0. How to read this report

Every statement carries one of these labels.

| Label | Meaning |
|---|---|
| **VERIFIED** | Checked directly against the repository or GitHub while writing this report. |
| **REPORTED** | Taken from the POC execution reports supplied to this closure task. The raw logs are not in the repository and were not re-checked. |
| **INFERENCE** | Reasoning from the facts above. Not tested. |
| **UNKNOWN / UNVERIFIED** | Not determined. Must not be treated as a guarantee. |

No log, measurement, or timestamp in this report was generated or estimated by the author. Values come from the execution reports or from GitHub as noted.

## 1. Summary

| Area | Result |
|---|---|
| Scheduled Task automatic start | PASS (REPORTED) |
| Scheduled Task automatic repository fetch | FAIL (REPORTED), root cause UNKNOWN |
| Manual Cloud Session: Autonomous run and repository fetch | PASS (REPORTED) |
| Manual Cloud Session: Custom Workflow run | PASS (REPORTED) |
| Autonomous mode with Workflow tools | Not available (REPORTED) |
| Scheduled Task launching a Custom Workflow directly | Not adopted for Phase 1 |
| Workaround: explicit `git clone` of a public repository | PASS (REPORTED, POC-05C3-G) |
| Workaround: Sub-agent delegation from Autonomous | PASS (REPORTED, POC-05C4-A) |
| Automatic PR collection by the platform | FAIL (REPORTED, POC-05C4-A) |

## 2. Repository fetch in Scheduled Tasks

### 2.1 Reported results

- The Scheduled Task started automatically at the scheduled time. PASS (REPORTED).
- The Scheduled Task session did not obtain the repository automatically. FAIL (REPORTED).
- The GitHub App's access permission for the target repository was confirmed as configured (REPORTED).
- A manually started Cloud Session ran in Autonomous mode and obtained the repository. PASS (REPORTED).

### 2.2 Isolation attempts

The failure was reproduced under each of these changes (REPORTED):

| Variation | Failure reproduced |
|---|---|
| Repository name removed from the prompt | Yes |
| Workflows setting turned OFF | Yes |
| A different repository | Yes |
| An existing Scheduled Task | Yes |

### 2.3 Conclusion

- Root cause: **UNKNOWN**.
- INFERENCE: because the failure did not depend on the prompt, the Workflows setting, the repository, or the task instance, the cause is probably in how Scheduled Task sessions are set up and not in this project's configuration. This was not confirmed. It may be a platform limitation, a platform defect, or an account or setup condition that was not examined.
- Phase 1 must not depend on automatic repository fetch (see `design-handoff.md`).

## 3. Workflow compatibility

### 3.1 Reported results

- A Custom Workflow ran in a manually started Cloud Session. PASS (REPORTED).
- In Autonomous mode, the Workflow-related tools were not available (REPORTED).
- Instructions inside the session also stated a constraint on using Autonomous mode and Workflows together (REPORTED).

### 3.2 Related repository facts

- VERIFIED: `.kiro/workflows/poc-05c-scheduled-smoke.workflow.yaml` exists on `main`. Its SHA-256 is `8142ec80ed3c3b9fa64f16dd5187d6f29e744282d9a72caea52390f06f44857c`. This matches the value recorded in `scheduled-task-prompt.md`.
- VERIFIED: `scheduled-task-prompt.md` states that nothing in it was executed when written. It defines `run_workflow_available: false` as a valid outcome.
- The prompt and Workflow in the repository were the planned test for this capability. This report does not contain a run record from that test in the repository. The outcome in 3.1 comes from the execution reports.

### 3.3 Decision

- Launching a Custom Workflow directly from a Scheduled Task is **not adopted** for Phase 1.
- Compatibility may improve in the future. Phase 1 should be designed so that it can adopt Workflows later without redesign, but must not require them.

## 4. Repository bootstrap workaround (POC-05C3-G)

Explicit `git clone` of the public repository, reported results:

| Check | Result |
|---|---|
| Fetch `main` | PASS (REPORTED) |
| HEAD SHA matches the expected value | PASS (REPORTED) |
| Working tree check | PASS (REPORTED) |
| Instruction files fetched | PASS (REPORTED) |

Limits:
- UNVERIFIED: private repositories. The reported test used a public repository.
- UNVERIFIED: whether the clone path stays available across runs and over time.

## 5. Sub-agent delegation (POC-05C4-A)

- Manual clone: PASS (REPORTED).
- Delegation from Autonomous mode to a `coder` Sub-agent: PASS (REPORTED).
- Evidence generation: PASS (REPORTED).
- Automatic PR collection by the platform: **FAIL** (REPORTED). Because of this failure, delivery has to be done explicitly (see `rest-api-delivery-report.md`).

## 6. Runtime tooling (POC-05C4-B)

| Item | Result |
|---|---|
| `git` 2.50.1 | AVAILABLE (REPORTED) |
| `gh` 2.95.0 | AVAILABLE (REPORTED) |
| GitHub REST API read | PASS (REPORTED) |
| Dedicated repository setup tool | UNAVAILABLE (REPORTED) |
| Dedicated push / PR creation tool | UNAVAILABLE (REPORTED) |

## 7. Cross-check with repository evidence

| Claim | Check | Result |
|---|---|---|
| `main` is at `a59ddc2…` | `HEAD`, `origin/main`, and `git ls-remote` all equal the expected SHA | VERIFIED |
| Working tree was clean at start | `git status --porcelain` was empty | VERIFIED |
| PR #4 merged, created by `kiro-agent[bot]`, 2 files, merge commit `e597d9f3ab54b56c8d628ba7095960e04378b7d1` | GitHub REST API | VERIFIED |
| PR #4 files are the Workflow YAML and `scheduled-task-prompt.md` | GitHub REST API | VERIFIED |
| PR #5 merged at 2026-12-07T20:51:26Z with merge commit `a59ddc2…` | GitHub REST API | VERIFIED |
| `api-pr-smoke.json` is the only file in PR #5 | GitHub REST API | VERIFIED |

Nothing in the repository contradicts the reported results. Most Scheduled Task results in sections 2 to 6 have no raw log in the repository. They rest on the execution reports.

## 8. Final judgment (runtime portion)

- Scheduled Task auto-start is usable.
- Scheduled Task repository auto-fetch is not usable, and the cause is unknown.
- Custom Workflow launch from a Scheduled Task is not adopted.
- A bootstrap by explicit `git clone` works for a public repository.
- Platform automatic PR collection is not usable.

## 9. Unresolved items

- Root cause of the repository auto-fetch failure.
- Behavior with private repositories.
- Stability of the bootstrap path over repeated scheduled runs.
- Credit consumption of a production run (see `rest-api-delivery-report.md` for the single measured smoke run).
- A full run from schedule to official-source collection, analysis, quality check, and PR creation has not been performed.
