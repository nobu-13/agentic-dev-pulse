# WP8b: collection-first consistency, route groups, scope policy

Tracks A1 to A3 and B1 to B2 of the Pilot 1 preparation. No source is enabled, no approval is recorded, no ledger, receipt, trust anchor or approval list is added.

## A1 REAL view

One rule decides whether an already published record may be shown: `permission_gate.display_allowed` (Python) and `sourceDisplayable` in `site/src/lib/product-view.ts` (TypeScript, same rule).
`publish_check._check_item` and `_approved_source_ids` and `kiro_view.build_view` (REAL) use it. The source must be ELIGIBLE. A `GRANTED` publication state is accepted as before.
Otherwise the source needs a classification and the PUBLISH stage must be collection-first allowed: IN_SCOPE, prohibition review RESOLVED, no PUBLISH prohibition,
state not NOT_GRANTED or NOT_APPLICABLE, conditions satisfied, no forbidden basis, no revoked or malformed PUBLISH evidence.
The state stays UNCONFIRMED (`COLLECTABLE_PERMISSION_UNCONFIRMED`); nothing rewrites it to GRANTED. Verbatim quotes still need REDISTRIBUTE PERMITTED.
Published-record match, human_review digest, approval route, `.invalid` host and synthetic checks are unchanged. Entries without a classification keep the GRANTED requirement.
`candidate_gate.approved_source_ids` (new candidates) accepts a classified source only when the PUBLISH gate currently allows it, which needs it enabled.

## A2 enabled

New processing is refused for a disabled source at ACQUIRE, PROCESS and PUBLISH, in `permission_gate.evaluate` and now also in `registry.check_stage` (process, publish).
Display of an article that was published while the source was enabled does not depend on `enabled` or on the re-evaluation date (`display_allowed`).
A known prohibition or an objection is handled by the existing correction and unpublish procedure, not by this rule.

## A3 expired and revoked

Expired evidence still means "no permission on record" (UNCONFIRMED, collectable), as the existing tests require. It no longer drops constraints:
an unsatisfied recorded condition stops the stage when the stage has an expired time-limited grant (`CONDITIONS_UNSATISFIED`, detail `EVIDENCE_EXPIRED`), whatever the registry state.
Known prohibitions are checked before evidence and still stop. Revoked or malformed evidence stops ACQUIRE, PROCESS and PUBLISH in both `permission_gate` and `registry.check_stage`.
REDISTRIBUTE keeps the strict rule: an expired grant is `EVIDENCE_EXPIRED`, denied.
Open question for the human owner: the task text says an expired time-limited grant "continues to be refused". Existing tests (`test_adp_wp71_ops`, `test_adp_wp71_permission`) define expiry as collectable UNCONFIRMED for collection stages, so that is kept. Making expiry a stop is one line (add `EVIDENCE_EXPIRED` to `KNOWN_RESTRICTION_CODES`) plus changing those four tests.

## B1 route groups

`packages/<id>/package.json` may define `route_groups: {group: {routes: [{source_id, format}]}}` with format RSS, ATOM, RSS_OR_ATOM or HTML, and a division may list `required_route_groups`.
`division.evaluate` marks such a division COMPLETE only when its own sources are COMPLETE and every group has at least one route that is OK and exhaustive. All routes failed, disabled or truncated gives `NO_VALID_ROUTE`, a non-COMPLETE division state and a non-COMPLETE package.
One failed alternate never blocks while another is valid. Divisions without `required_route_groups` (Crew) are evaluated as before.
`packages/kiro/package.json` declares the `kiro-changelog` group (feed, page). No division requires it yet because those sources stay disabled; attaching it is a package decision.

## B2 scope policy

A human approves a base policy once (`adp-kiro-scope-policy/v1`: package, divisions, sources, windows, declared unsupported items). `kiro_scope.generate_declaration` derives the per-run declaration from it
(exact copy, policy snapshot, `derived_from_policy` digest, approval block naming the policy approver). `validate_declaration` then checks it against the actual run, so a new division or source,
an unnamed required source, a failed or truncated source, an expired policy or a permission denial all fail. Generation reads no run data, so scope never expands by itself.
`gate_for_run` uses a committed `scope-declaration.json` if one exists (unchanged), else a generated one from an approved `scope-policy.json`, else the unchanged gate.
`packages/kiro/scope-policy.proposal.json` is `PROPOSAL_NOT_APPROVED` with no digest or approval and is never read. Until a human commits an approved `scope-policy.json`, Kiro publication stays blocked.
Collection-only runs (Pilot 1) do not call these functions. Human article review and the PR merge are unchanged. As with declarations, the approval is not authenticated by code.

## Tests

`tests/adp/test_adp_collection_first_consistency.py`, `tests/adp/test_adp_route_groups.py`, `tests/adp/test_adp_scope_policy.py`, and the REAL view block at the end of `site/tests/kiro-real-published.test.ts`. No existing test was changed.
