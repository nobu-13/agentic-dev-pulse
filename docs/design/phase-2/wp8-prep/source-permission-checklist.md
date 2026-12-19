# WP8 Source Permission Checklist

Status: DRAFT. NOT APPROVED. NOT EXECUTED. H-1 UNAPPROVED.

Superseded rule (WP8a): H-1 as a precondition for ACQUIRE, PROCESS and PUBLISH is retired by `docs/design/phase-2/collection-policy.md`. This does not mean any permission was obtained or recorded. The unconfirmed items stay listed in `docs/design/phase-2/source-classification.md`. The text below is the earlier permission-first rule, kept as history.

WP8 execution and approval are not granted. This is a preparation document only. It is a design document, not evidence, and it is not registered in the ledger. Nothing here enables a source, registers a Scheduled Task, sends a request, or changes a repository setting. Nothing is approved by writing it down, and a human must record any approval elsewhere, outside this document.

Grounding: `src/adp/permission_gate.py` (four stages, fail closed, only `PERMITTED` allows), `docs/design/phase-2/wp2/design.md` and `truth-table.md`, `docs/design/phase-2/wp1-1/terms-and-rights.md`.

## 1. Per source and per stage

Complete one table per source. All values are UNCONFIRMED today unless stated in `sources.json`. Do not copy the design position of `terms-and-rights.md` as a finding.

| Stage | Registry state | Basis | Evidence record valid, in scope, not expired, not revoked | Gate result |
|---|---|---|---|---|
| ACQUIRE | UNCONFIRMED | none | no | not evaluated for real |
| PROCESS | UNCONFIRMED | none | no | not evaluated for real |
| PUBLISH | UNCONFIRMED | none | no | not evaluated for real |
| REDISTRIBUTE | NOT_APPLICABLE only if the three conditions hold | | | |

Sources to cover: kiro.dev changelog page, kiro.dev RSS or Atom, kiro.dev blog, KiroCrew GitHub.

## 2. Checks that must be answerable

- [ ] Which terms govern kiro.dev (AWS Site Terms, other terms, a content license) is UNCONFIRMED today.
- [ ] The basis is written confirmation from the rights holder that covers the stage, or a license text verified to govern that exact source.
- [ ] A robots.txt Allow and an RSS feed are not treated as a license.
- [ ] A `CONDITIONAL` state is `UNCONFIRMED` until every recorded condition is satisfied.
- [ ] Gate denial codes that must not appear for the pilot: `FORBIDDEN_BASIS`, `ROBOTS_DISALLOWED`, `EVIDENCE_MISSING`, `EVIDENCE_MALFORMED`, `EVIDENCE_REVOKED`, `EVIDENCE_OUT_OF_SCOPE`, `BASIS_MISSING`, `BASIS_ROBOTS_OR_ENDPOINT_ONLY`, `BASIS_HUMAN_DECISION_ONLY`, `REEVAL_OVERDUE`, `SOURCE_DISABLED`, `SOURCE_NOT_ELIGIBLE`.
- [ ] `kiro_scope` required stages ACQUIRE, PROCESS and PUBLISH each return `PERMITTED` for every source named in a scope declaration.

## 3. Written request items (from `terms-and-rights.md` section 4)

Automated retrieval; machine and AI processing; publication of summaries with quotes of at most 200 characters and Japanese summary translation; bounded historical retrieval and rate; non-commercial treatment; revocation notice; governing terms.

## 4. Record keeping

Response date, channel, person or ticket id, exact scope, expiry. Keep in a private note, commit only the scope summary after the owner agrees. Contact channels in `terms-and-rights.md` section 7 are unverified candidates.

## 5. Not covered

Later changes to terms, local law, GitHub terms for KiroCrew content, and third party content inside changelog entries are NOT_EXECUTED.
