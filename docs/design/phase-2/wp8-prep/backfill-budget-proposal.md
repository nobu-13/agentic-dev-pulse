# WP8 Backfill Budget Proposal

Status: DRAFT. NOT APPROVED. NOT EXECUTED. H-1 UNAPPROVED.

WP8 execution and approval are not granted. This is a preparation document only. It is a design document, not evidence, and it is not registered in the ledger. Nothing here enables a source, registers a Scheduled Task, sends a request, or changes a repository setting. Nothing is approved by writing it down, and a human must record any approval elsewhere, outside this document.

Grounding: `src/adp/kiro_backfill.py` (`BUDGET_FIELDS`, `validate_budget`, `run_backfill`), `docs/ops/kiro-operations-runbook.md`, `docs/design/phase-2/wp1-1/backfill-design.md`.

## 1. Required fields

`validate_budget` requires: `budget_id`, `source_id`, `pages` (exact URLs, which must be in the registry endpoints), `max_requests_total`, `max_requests_per_session`, `max_pages`, `batch_size`, `max_sessions`, `min_delay_seconds`, `max_retries`, `max_analysis_per_session`, `approver`, `approved_on`, `expires_on`, `terms_ref`. Dates are `YYYY-MM-DD`. The numeric fields are integers. A missing or unknown field is refused.

## 2. Proposed starting values (a proposal, not decided)

| Field | Proposed | Reason |
|---|---|---|
| `max_pages` | 3 | Small pilot, fewest URLs that show paging |
| `batch_size` | 1 | One page per session, human reads each result |
| `max_sessions` | 3 | One session per page |
| `max_requests_per_session` | 2 | One page plus one retry |
| `max_retries` | 1 | Every attempt counts against the budget and passes the gate again |
| `max_requests_total` | 6 | `max_sessions` times `max_requests_per_session` |
| `min_delay_seconds` | 10 | Conservative, to be confirmed against the rights holder's stated rate. UNKNOWN until they state one |
| `max_analysis_per_session` | 0 | No AI on real text until PROCESS is `PERMITTED` and a human agrees |
| `expires_on` | approval date plus 14 days | Short expiry forces a re-decision |

`budget_id`, `approver`, `approved_on`, `terms_ref` and `pages` are left empty. A human fills them. The approver is never an agent.

## 3. Rules

- 403 and 429 are never retried. After a block a human calls `acknowledge_block`, not on the same day.
- A new budget needs a new budget id and a new state root (`kiro-` prefix, outside `data/` and Phase 0 and 1 evidence).
- Reaching the last page does not prove completeness. `completeness` stays `NOT_ASSERTED`.
- The window basis for a scope declaration is `APPROVED_BACKFILL` or `INCREMENTAL_FROM_BASELINE` (`kiro_scope.WINDOW_BASES`).

## 4. Open items

The real rate limit, total number of changelog pages, and whether the rights holder accepts any backfill are UNKNOWN.
