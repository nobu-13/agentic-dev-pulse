# WP8 Human Approval Checklist

Status: DRAFT. NOT APPROVED. NOT EXECUTED. H-1 UNAPPROVED.

Superseded rule (WP8a): H-1 as a precondition for ACQUIRE, PROCESS and PUBLISH is retired by `docs/design/phase-2/collection-policy.md`. This does not mean any permission was obtained or recorded. The unconfirmed items stay listed in `docs/design/phase-2/source-classification.md`. The text below is the earlier permission-first rule, kept as history.

WP8 execution and approval are not granted. This is a preparation document only. It is a design document, not evidence, and it is not registered in the ledger. Nothing here enables a source, registers a Scheduled Task, sends a request, or changes a repository setting. Nothing is approved by writing it down, and a human must record any approval elsewhere, outside this document.

Every box is unchecked on purpose. A human checks a box only by recording the decision in a place the human controls. An agent must not check any box.

## A. H-1 and rights basis

- [ ] H-1 decision recorded by the owner (current state: UNAPPROVED, no basis recorded).
- [ ] Rights basis is one of `LICENSE`, `SERVICE_TERMS`, `WRITTEN_PERMISSION` (`PERMITTING_BASIS` in `permission_gate.py`). A risk acceptance (`HUMAN_DECISION`) alone is not a basis and cannot grant rights.
- [ ] Per stage: ACQUIRE, PROCESS, PUBLISH, and REDISTRIBUTE (or an allowed `NOT_APPLICABLE` with the three conditions of `terms-and-rights.md` section 3).

## B. Source enablement

- [ ] Reviewed `sources.json` edit sets the permission fields and evidence for the exact source. Until then entries stay `UNCONFIRMED` and disabled.
- [ ] `robots_status` recorded for the exact path, as one input and not as a license.

## C. Budget

- [ ] Backfill budget approved, with approver, approval date and expiry (`backfill-budget-proposal.md`).

## D. Code

- [ ] Real transport change reviewed and merged (does not exist today).
- [ ] Stop rules (403, 429, terms change) confirmed in code and tests.

## E. Scope and publication

- [ ] Scope declaration approved by a human (`kiro_scope.approve`), digest recorded.
- [ ] Publication Readiness Checklist passed.

## F. Operations

- [ ] Scheduled Task registration decided separately. Not part of the pilot.
- [ ] Rollback Plan read and accepted.
- [ ] Repository governance items decided.

## G. Sign-off

Approver name, date and expiry are written by the human, not here. Left blank: approver `____`, date `____`, expiry `____`.
