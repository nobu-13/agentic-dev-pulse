# WP8 readiness checklist

Status: DRAFT. NOT APPROVED. NOT EXECUTED. H-1 UNAPPROVED. WP8 NOT APPROVED.

Superseded rule (WP8a): H-1 as a precondition for ACQUIRE, PROCESS and PUBLISH is retired by `docs/design/phase-2/collection-policy.md`. This does not mean any permission was obtained or recorded. The unconfirmed items stay listed in `docs/design/phase-2/source-classification.md`. The text below is the earlier permission-first rule, kept as history.

This checklist lists what must be true before WP8 (first real Kiro acquisition) can start. It approves nothing and checks no box on anyone's behalf. Status values were set by reading the repository at `c22d28e` (branch `feat/phase2-kiro-information-pipeline`) and by the local synthetic probes described in `real-transport-design.md` section 0.1. An agent may set `NOT_DONE`, `BLOCKED` or `UNKNOWN`. Only a human may move a human-approval item to `DONE`, by recording the decision in a place the human controls.

The existing drafts in `docs/design/phase-2/wp8-prep/` stay the detailed lists. This document references them and does not replace them. Section 6 lists where they are outdated by WP7.1.

Status values: `DONE`, `NOT_DONE`, `BLOCKED` (cannot start until another item is done), `UNKNOWN` (cannot be decided from the repository).

Owner values: **Owner** = the human repository owner. **Second human** = a person who did not write the item under review (approval separation, `APPROVAL_SELF_ATTESTED`). **Implementer** = the agent or developer who writes the change. **Reviewer** = an independent reviewer (agent or human) who is not the implementer.

## 1. Human approvals

| # | Item | Owner | Status | Evidence reference |
|---|---|---|---|---|
| H1 | H-1 decision recorded: rights basis for real Kiro sources, per stage (ACQUIRE, PROCESS, PUBLISH, REDISTRIBUTE) | Owner | NOT_DONE | `wp8-prep/human-approval-checklist.md` section A; `wp7-1/FINAL_REPORT_JA.md` section 9 item 1; `sources.json` has no `permission_evidence` for any `kiro-*` entry (VERIFIED) |
| H2 | Track B rights confirmation per source: written confirmation or a verified license/terms text for kiro.dev changelog feed, changelog page, blog feed, and the KiroCrew GitHub sources, each per stage | Owner | BLOCKED (on H1) | `wp8-prep/source-permission-checklist.md` sections 1-4; `wp1-1/terms-and-rights.md` sections 4, 6, 7 |
| H3 | Registry edit per source: permission states, ACQUIRE/PROCESS/PUBLISH evidence records (basis, scope, confirmed_at, expires_at, revoked), `enabled: true`, `robots_status` recorded, reviewed on its own PR | Owner | BLOCKED (on H2) | `wp8-prep/repository-governance-proposal.md` section 3; `sources.json` (all `kiro-*` `enabled: false`, VERIFIED) |
| H4 | Decide whether ACQUIRE evidence carries an `endpoints` list that binds the allowlist (design D3) | Owner | NOT_DONE | `real-transport-design.md` C1, section 9 D3 |
| H5 | Transport approval: reviewed `kiro_net` change merged, then a transport approval record (`adp-kiro-transport-approval/v1`, proposed) bound to `transport_digest`, `allowlist_digest`, H-1 reference, budgets and sources, written by a second human | Owner + Second human | BLOCKED (on T1, H1) | `real-transport-design.md` C9; binding method decision D2 |
| H6 | Budget approval: budget per source (`kiro_backfill.validate_budget`) and a separate approval record (`adp-kiro-backfill-approval/v1`) written by a human who did not write the budget | Second human | BLOCKED (on H3) | `wp8-prep/backfill-budget-proposal.md`; `docs/ops/kiro-operations-runbook.md` section 2; `src/adp/kiro_approval.py` |
| H7 | Scope declaration approved (`kiro_scope.approve`), digest recorded | Owner | BLOCKED (on pilot phase P2) | `wp8-prep/pilot-run-plan.md` phase P3 |
| H8 | Publication approval (separate decision after the pilot), including the REVIEW rule (design D4) | Owner | BLOCKED (on H7, T3) | `wp8-prep/publication-readiness-checklist.md`; `real-transport-design.md` section 8 |
| H9 | Repository governance decisions: required status check, CODEOWNERS for gate, transport, approval and registry paths, `require_code_owner_review` | Owner | NOT_DONE | `wp8-prep/repository-governance-proposal.md` section 2 (facts from 2026-12-12, may be stale) |
| H10 | Other design decisions D5 to D10 (redirect policy, TLS trust, GitHub auth, HTTP library, runner and egress allowlist, body retention) | Owner | NOT_DONE | `real-transport-design.md` section 9 |
| H11 | Phase 1.1 integration order and `docs/evidence/phase-1.1/` guard treatment (frozen vs append-only) | Owner | NOT_DONE | `wp7-1/FINAL_REPORT_JA.md` section 9 items 3-5; `wp7-1/phase1-1-conflict-matrix.md` section "Merge order" |
| H12 | WP7 final acceptance (browser verification result) | Owner | UNKNOWN | `wp7-1/FINAL_REPORT_JA.md` section 9 item 6; `wp7-1/browser-acceptance-report.md` |
| H13 | Japanese text reviewer named | Owner | NOT_DONE | `wp7-1/FINAL_REPORT_JA.md` section 9 item 8 |

## 2. Technical prerequisites

| # | Item | Owner | Status | Evidence reference |
|---|---|---|---|---|
| T1 | Real transport implemented per `real-transport-design.md` C1-C11 (`kiro_net`, `require_approved_transport`), synthetic tests of section 5 passing, independent review with zero Critical/Major | Implementer + Reviewer | NOT_DONE (design only) | `real-transport-design.md`; current boundary `src/adp/kiro_transport.py` accepts only issued synthetic transports (VERIFIED) |
| T2 | GitHub adapter connected end to end in the dry run with a synthetic GitHub transport; `resume` kept on page ≥ 2 403; rate-limit, pagination, conditional GET and dedupe tests of design section 7.8 | Implementer + Reviewer | NOT_DONE | VERIFIED: the dry run does not call `github_entries` (`kiro_dryrun.METHOD_PARSER`); VERIFIED: page-2 403 loses Retry-After (`real-transport-design.md` 7.1) |
| T3 | REVIEW refusal: step 15 refuses unless the on-disk gate verdict is `PASS` (`GATE_REVIEW_REFUSED`), not waivable by `PARTIAL_SCOPE_DECLARED`, mutation-pinned | Implementer + Reviewer | NOT_DONE | VERIFIED today: REVIEW completes with a preview byte-identical to PASS (`real-transport-design.md` 8.1) |
| T4 | Conditional GET: transport accepts `If-None-Match` / `If-Modified-Since`; 304 handled only with a verified pin | Implementer | NOT_DONE | VERIFIED: no header argument in the transport; 304 is `HTTP_ERROR` |
| T5 | Static network boundary test over `src/adp/kiro_*.py` and a test that no Kiro module references `GhApiClient` | Implementer | NOT_DONE | existing test covers `kiro_transport` only (`tests/adp/test_adp_wp71_permission.py` line 536, VERIFIED) |
| T6 | `kiro.json` Scheduled Task definition fixed to the Kiro run state (the fixes listed in runbook section 8). Stays `NOT_REGISTERED` | Implementer + Owner | NOT_DONE | `docs/ops/kiro-operations-runbook.md` section 8 |
| T7 | Phase 1.1 integration done: Phase 1.1 merged first, Phase 2 re-verified on an integration branch (full suite, strict evidence guard, site tests) | Owner + Implementer | NOT_DONE | `wp7-1/phase1-1-conflict-matrix.md` ("Integration is not verified") |
| T8 | Evidence governance integrated: guard treatment of `docs/evidence/phase-1.1/` decided and implemented; WP8 evidence path `docs/evidence/phase-2/wp8/` and ledger entries defined; request log review step (design C11) | Owner + Implementer | NOT_DONE | `wp7-1/FINAL_REPORT_JA.md` section 9 item 4; `real-transport-design.md` C11 |
| T9 | XR-2 v2 open Minor 1: labels before the claim ("Tokyo: …", "Kiro (Enterprise) …") still give product-wide GA. Resolve or accept | Implementer or Owner (acceptance) | NOT_DONE | `wp7-1/xr2-review.md` "v2 open Minor items" item 1 |
| T10 | XR-2 v2 open Minor 2: `build_input` splits sentences on a single newline. Resolve or accept | Implementer or Owner | NOT_DONE | same, item 2 |
| T11 | XR-2 v2 open Minor 3: fail-closed rules turn common product-wide GA wording into UNKNOWN. Tune with real data after H-1, or accept | Owner | BLOCKED (tuning needs real data, H1) | same, item 3; `wp7-1/FINAL_REPORT_JA.md` section 9 item 7 |
| T12 | WP7.1 residual risk: identity depends on batch order across URL change and GUID regeneration (D16). Accept or fix | Owner | NOT_DONE | `wp7-1/FINAL_REPORT_JA.md` section 7; `wp7-1/identity-stability-report.md` |
| T13 | WP7.1 residual risk: in-process monkeypatching can bypass checks; approval is a label check, not a signature. Accept, or adopt D2(b) and the runner egress allowlist | Owner | NOT_DONE | `wp7-1/permission-boundary-report.md` section 8 |
| T14 | WP7.1 residual risk: browsers not verified (real devices, Safari, Firefox, screen readers) | Owner | NOT_DONE | `wp7-1/FINAL_REPORT_JA.md` section 7 |
| T15 | Dry-run known limits addressed for a real run: `min_delay_seconds` applied with a real clock; the identity map saved at step 7 even when a later step refuses | Implementer | NOT_DONE | `src/adp/kiro_dryrun.py` docstring "Known limits"; `wp7-1/synthetic-e2e-report.md` last paragraph |
| T16 | Budget model accepts GitHub sources (relative `repos/...` paths; today `validate_budget` requires `https://` pages) | Implementer | NOT_DONE | `src/adp/kiro_backfill.py` `validate_budget` (VERIFIED) |
| T17 | Full test suite green on the integration branch (WP7.1 recorded 3228 passed, 1 skipped at `6ac5255`; not re-run here) | Implementer | UNKNOWN | `wp7-1/xr2-review.md`; this session ran 265 targeted tests, all passed |
| T18 | Safe re-analysis path when the Prompt generation is updated (extract affected Records, re-analyse under the new generation, Revision Provenance, no reuse of old approvals, old Artifacts kept). Human decision item 21 | Implementer + Owner | NOT_DONE | `wp7-2/human-decision-package.md` item 21; `wp7-2/deferred-risk-register.md` R2 |
| T19 | Binding of the Prompt generation value to the Artifact Hash; Gate and approval bound to the new hash | Implementer + Reviewer | NOT_DONE | `wp7-2/deferred-risk-register.md` R3 |
| T20 | Independence of re-analysis verified through an approved trust anchor (until then independence is not proven) | Owner + Reviewer | NOT_DONE (anchor unapproved) | `wp7-2/deferred-risk-register.md` R4 |
| T21 | Verification that writes Evidence (for example `approved_content_build_verify.py`) runs only in an isolated worktree | Implementer | NOT_DONE | `wp7-2/CLOSEOUT_REPORT_JA.md` section 5 |
| T22 | Full regression (Python, Site, mutation) after the Phase 1.1 formal integration | Implementer | NOT_DONE | `wp7-2/CLOSEOUT_REPORT_JA.md` section 4 |
| T23 | Browser acceptance in the final integrated environment (macOS and Windows stay NOT_EXECUTED) | Owner + Implementer | NOT_DONE | `wp7-2/deferred-risk-register.md` R5, R6 |

## 3. Operational

| # | Item | Owner | Status | Evidence reference |
|---|---|---|---|---|
| O1 | Runbook updated for the real transport: transport approval record, request log review, operator stop file, host-level 403/429 stop, redirect review code | Implementer + Owner | NOT_DONE | `docs/ops/kiro-operations-runbook.md` (section 1 still says "marked `simulated = True`", outdated, see section 6) |
| O2 | Rollback plan extended: revoke the transport approval, create the operator stop file, discard partial bodies, delete fetched bodies on request | Owner | NOT_DONE | `wp8-prep/rollback-plan.md`; `real-transport-design.md` C8, C11 |
| O3 | Monitoring for a pilot session: who watches, what is read after each session (state, request log, rate-limit headers), alert on any `BLOCKED_*` | Owner | NOT_DONE | no monitoring design exists in the repository (VERIFIED by reading the runbook and wp8-prep) |
| O4 | Stop procedure: how a human stops a running session (Ctrl-C behaviour is documented; operator stop file proposed) and how the stop is recorded | Owner | NOT_DONE | runbook section 4 `INTERRUPTED`; `real-transport-design.md` C8 |
| O5 | Runner chosen, egress allowlist configured and tested without a real request (for example a refused connection to a non-allowed address) | Owner | UNKNOWN | `real-transport-design.md` C10, D9 |
| O6 | Pilot date, approver identity and exact page URLs decided | Owner | NOT_DONE | `wp8-prep/pilot-run-plan.md` section 6 |
| O7 | Scheduled Task stays `NOT_REGISTERED`, `enabled: false` during the pilot | Owner | DONE for the current state (pinned by `tests/adp/test_adp_wp71_ops.py`); must stay so | `docs/ops/scheduled-tasks/kiro.json` |

## 4. Evidence

| # | Item | Owner | Status | Evidence reference |
|---|---|---|---|---|
| E1 | H-1 decision record location defined and referenced from the transport approval (`h1_decision_ref`) | Owner | NOT_DONE | `real-transport-design.md` C9 |
| E2 | Rights confirmations stored privately; only the scope summary committed after the owner agrees | Owner | NOT_DONE | `wp8-prep/source-permission-checklist.md` section 4 |
| E3 | Request log format and storage under the Kiro state root; review before anything moves to `docs/evidence/phase-2/wp8/`; no real source body committed | Implementer + Owner | NOT_DONE | `real-transport-design.md` C11 |
| E4 | Ledger entries for WP8 evidence appended, never editing earlier entries | Implementer | NOT_DONE | `docs/evidence/phase-2/ledger.json`; `wp8-prep/rollback-plan.md` section 4 |
| E5 | Mutation results for the new guards (transport, REVIEW refusal, GitHub budget hook) recorded like the XR-2 guard flips | Reviewer | NOT_DONE | `wp7-1/xr2-review.md` mutation table |
| E6 | Synthetic-only test evidence for every control in `real-transport-design.md` section 5, and the list of untestable-before-H-1 items (section 5.1) carried into the pilot plan as items to observe in phase P1 | Implementer | NOT_DONE | `real-transport-design.md` 5, 5.1 |

## 5. Start condition

WP8 may start only when H1, H2, H3, H5, H6, T1, T3, T7, T8, O1, O2, O4, E1 and T18 to T23 are `DONE`, and every other item is `DONE` or explicitly accepted by the Owner as a recorded residual risk. Today none of the required items is `DONE`. WP8 cannot start.

## 6. Where the wp8-prep drafts are outdated by WP7.1

| Draft | Statement | What changed in WP7.1 | Label |
|---|---|---|---|
| `pilot-run-plan.md` section 2 item 4 | "`kiro_backfill` accepts only a transport marked `simulated = True` today" | `kiro_backfill` calls `kiro_transport.require_synthetic`, an identity check against the issue table of `synthetic_transport(...)`; the `simulated` attribute decides nothing | VERIFIED (`src/adp/kiro_backfill.py` `run_backfill`, `_fetch_page`) |
| `docs/ops/kiro-operations-runbook.md` section 1 | same `simulated = True` sentence | same | VERIFIED |
| `pilot-run-plan.md` phase P0 | "Run `run_backfill` with the simulated transport" | `run_backfill` also needs a verified approval record (`approval=`), refused with `APPROVAL_MISSING` otherwise; the transport must come from `synthetic_transport(...)` | VERIFIED |
| `human-approval-checklist.md` section C | "Backfill budget approved, with approver, approval date and expiry" | The budget's own `approver` is its author. Approval is a separate `adp-kiro-backfill-approval/v1` record bound to the budget digest and the ACQUIRE evidence digest, by a different human (`APPROVAL_SELF_ATTESTED`) | VERIFIED (`src/adp/kiro_approval.py`) |
| `backfill-budget-proposal.md` section 2 | `approver`, `approved_on` filled by a human, "The approver is never an agent" | Still true for the record, but the decisive approval is the separate record; `approver`, `approved_on`, `expires_on` are excluded from the budget digest | VERIFIED |
| `backfill-budget-proposal.md` section 1 | `pages` "must be in the registry endpoints" | The dry run requires the budget pages to equal the plan endpoints exactly (`BUDGET_PAGES_MISMATCH`); `validate_budget` accepts only `https://` pages, so GitHub sources cannot have a budget yet | VERIFIED (`kiro_dryrun._step2`, `kiro_backfill.validate_budget`) |
| `human-approval-checklist.md` section D | "Real transport change reviewed and merged (does not exist today)" | Still true. The approval mechanism is now proposed in `real-transport-design.md` C9 | VERIFIED (no real transport) |
| `publication-readiness-checklist.md` "Data and quality" | "The scoped quality gate passes with no non-waivable failure" | The dry run completes and writes a preview on REVIEW; nothing enforces "passes". Add the REVIEW rule (T3) | VERIFIED (probe) |
| `publication-readiness-checklist.md` section 1 | describes `build_view` only | The site now also refuses synthetic views in official builds and non-`example.invalid` hosts in preview builds (`site/src/lib/product-view.ts`) | VERIFIED by reading |
| `repository-governance-proposal.md` section 2 | Kiro paths for CODEOWNERS: `permission_gate.py`, `kiro_backfill.py`, `kiro_scope.py`, `kiro_view.py`, `sources.json`, `kiro.json` | Add `kiro_transport.py`, `kiro_feed.py` (`request` is the only transport path), `kiro_approval.py`, `schemas/kiro-backfill-approval.schema.json`, `kiro_dryrun.py`, and the future `kiro_net.py` and transport approval schema | INFERENCE (from where WP7.1 put the checks) |
| `source-permission-checklist.md` section 1 | All stages "UNCONFIRMED today" | True for the kiro.dev sources and `kiro-crew-release-notes`. `kiro-crew-git-tags`, `kiro-crew-release-meta`, `kiro-crew-git-files` have ACQUIRE/PROCESS/PUBLISH `GRANTED` in `sources.json` but no evidence and `enabled: false`, so the gate refuses them (`SOURCE_DISABLED`) | VERIFIED (`sources.json`) |
| `rollback-plan.md` section 2 | Fetch-only rollback | No step for revoking a transport approval or stopping a running session; see O2, O4 | INFERENCE |
