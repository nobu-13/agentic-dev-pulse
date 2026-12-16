# OPS integration: Remote CI Report

Status: PENDING. This file is filled after the branch is pushed. No GitHub Actions run existed for the local HEAD when it was written.

| Job | Run | Result |
|---|---|---|
| evidence-integrity | (to be filled) | (to be filled) |
| python | (to be filled) | (to be filled) |
| site | (to be filled) | (to be filled) |

Local results for comparison: `clean-checkout-report.md`.

## Remote CI results for PR #19 HEAD 849cdd2 (added by the final defect closure, C0)

This section is supplementary evidence. The text above is kept unchanged. Source: GitHub REST API (`gh api repos/nobu-13/agentic-dev-pulse/actions/runs/...`), read during FEAT-001. Head SHA of every run below: `849cdd2842a850ae269c9a38e62f84200c0996c9`.

### push run 49509673637 (event push, attempt 1): success

| Job | Job id | Result | Started (UTC) | Completed (UTC) |
|---|---|---|---|---|
| evidence-integrity | 152420833872 | success | 2026-12-15T09:37:39Z | 2026-12-15T09:37:59Z |
| python | 152420834129 | success | 2026-12-15T09:37:38Z | 2026-12-15T09:39:48Z |
| site | 152420833451 | success | 2026-12-15T09:37:38Z | 2026-12-15T09:41:00Z |

### pull_request run 49509684948 attempt 1: failure (site)

| Job | Job id | Result | Started (UTC) | Completed (UTC) |
|---|---|---|---|---|
| evidence-integrity | 152420873302 | success | 2026-12-15T09:37:42Z | 2026-12-15T09:37:54Z |
| python | 152420872678 | success | 2026-12-15T09:37:43Z | 2026-12-15T09:39:54Z |
| site | 152420873011 | failure | 2026-12-15T09:37:42Z | 2026-12-15T09:43:19Z |

The failing step of `site` in attempt 1 was `Run npm test`. The log was not analysed here. Attempt 2 passed on the same commit without a code change, so attempt 1 is recorded as a failure whose cause is not established (a flaky or environment related failure is possible, but this is not proven).

### pull_request run 49509684948 attempt 2: success

| Job | Job id | Result | Started (UTC) | Completed (UTC) |
|---|---|---|---|---|
| evidence-integrity | 152424719971 | success | 2026-12-15T09:37:42Z | 2026-12-15T09:37:54Z |
| python | 152424637059 | success | 2026-12-15T09:37:43Z | 2026-12-15T09:39:54Z |
| site | 152424633428 | success | 2026-12-15T09:43:49Z | 2026-12-15T09:48:06Z |

The `evidence-integrity` and `python` timestamps in attempt 2 equal those of attempt 1: GitHub re-ran only the failed job (`site`) and carried the two successful jobs over.

### Counts

Python job: 2827 passed, 2 skipped, 789 subtests (figures supplied by the orchestrator from the Python job log; this report did not re-read the log). In total 6 jobs succeeded across the push run and pull_request attempt 2 (3 + 3). The two skips are the allowed skips recorded in `clean-checkout-report.md`.

No Ledger entry was added or changed by this section.
