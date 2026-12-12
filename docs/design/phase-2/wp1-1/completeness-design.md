# Completeness design (WP1.1)

Status: DESIGN_ONLY_NOT_APPROVED. The existing completeness gate is not loosened. This design adds an optional, explicit, human-approved scope declaration.

## 1. Two different questions

| | Scope completeness | Product coverage |
|---|---|---|
| Question | Within the scope we agreed to collect, did we collect everything? | Does the package cover every Kiro product? |
| Existing measure | `collect_package` and `completeness` in `src/adp/collection.py`: COMPLETE, COLLECTION_PARTIAL, COLLECTION_FAILED, NOT_ENABLED per source scope (VERIFIED in WP1) | `division.py` and `packages/kiro/package.json`: a division is COVERED only with an enabled source and a verified run. The package is COMPLETE only when every required division is COVERED (VERIFIED) |
| Kiro today | Crew sources only, disabled | ide, cli, web, powers: no source, NOT_COVERED. Mobile, Extensions, Models, Agents: not in the package file, class UNKNOWN (`product-taxonomy-v2.md`) |
| Can be true alone? | Yes: a window of one source can be collected completely | No: needs scope completeness for each division, plus the division list itself is not final |

The two must never be merged into one word. A report says both: "scope: COMPLETE for approved scope S" and "product coverage: N of M known items COVERED, K declared unsupported, J UNKNOWN".

## 2. Problem

The package state stays not COMPLETE while any required division lacks a source. Kiro may never have sources for every division at the same time, and some items (Mobile, Agents) may not even be products. Blocking all publication until total coverage would stop useful, approved output. Quietly removing divisions from the required list would hide the gap. Neither is acceptable.

## 3. Mechanism: scoped declaration

A package may carry a `scope declaration` file (proposed `packages/<id>/scope-declaration.json`, schema defined in a later WP, reviewed edit). It is opt-in per package. AI-DLC has none and keeps current behavior.

Content (fields, not final names):
- `approved_scope`: list of (division, source_id, time window or version range) that are in scope.
- `declared_unsupported`: list of products or items with a reason code (NO_SOURCE, TERMS_UNCONFIRMED, CLASS_UNKNOWN, NOT_YET_BUILT) and a review date.
- `approved_by`, `approved_at`, `digest` of the declaration, `valid_until`.
- `public_statement_ref`: the text the site shows (section 5).

### Conditions, all required

1. Every division of the package and every item of the taxonomy list is in exactly one of: approved_scope, declared_unsupported. Silent omission fails.
2. Every approved_scope source is enabled by the normal path (terms, gate, registry). The declaration never enables or approves a source, and cannot name a source whose permissions are UNCONFIRMED for the stage in use.
3. Scope completeness for every approved_scope entry is COMPLETE for the declared window. COLLECTION_PARTIAL, COLLECTION_FAILED or NOT_ENABLED in scope blocks, as today.
4. A human approved the declaration, the approval is bound to its digest, and it has not expired. Changing the file invalidates the approval.
5. A declared_unsupported item stays NOT_COVERED in the coverage report. It is never reported COVERED, never counted in a coverage ratio as covered, and never marked NOT_APPLICABLE.
6. The package state is `PARTIAL_SCOPE_DECLARED`, a new state that is not COMPLETE. COMPLETE is unchanged and still requires all required divisions COVERED.
7. Publication of records in scope is allowed to pass the package-level completeness check only. Every other check still applies: permission per stage, evidence anchors, quote limit, dedupe, human review.
8. The public site shows the declaration (section 5) next to the data.
9. A new division or a new source in the package, or an expiry, returns the package to the existing behavior until the declaration is re-approved.

## 4. What does not change

- `completeness.*` checks keep their identifiers and meaning. Only the package-level division check can consider a valid declaration, and only to avoid BLOCK for declared_unsupported items.
- Severity overrides in `packages/kiro/quality.json` are untouched.
- No downgrade of a failure caused by a source, window, hash or permission problem.
- RSS-only history never proves completeness (`backfill-design.md`). A declared window must be backed by the approved backfill, not by a feed.
- The gate is changed by an additive code path, so existing tests keep passing. Reclassification of Quality Gate to EXTEND is in `reuse-consistency-audit.md`.

## 5. Public statement

The site must show, next to Kiro data: the approved scope (products, window), the declared unsupported items with reasons, the date of the declaration, and the sentence that the list is not a complete record of Kiro changes. The UI task is in WP7. A page that shows Kiro updates without this statement fails the UI test.

## 6. Tests required later

| Test | Expected |
|---|---|
| No declaration, divisions uncovered | BLOCK as today |
| Valid declaration, one division unsupported | package PARTIAL_SCOPE_DECLARED, record not blocked by package completeness |
| Declaration omits a division | fail |
| Declaration names a source with UNCONFIRMED permission | fail |
| In-scope source COLLECTION_PARTIAL | BLOCK |
| Declaration edited after approval | approval invalid, BLOCK |
| Declaration expired | BLOCK |
| Declared unsupported item counted as covered | fail |
| AI-DLC package | no change, golden result identical |
| Site page without the statement | UI test fails |

## 7. Human decisions

1. Whether to adopt the declaration mechanism at all, or require full coverage.
2. Declaration validity period and who may approve.
3. Wording of the public statement.

## 8. Dependency on rights

Scope completeness for a kiro.dev source cannot be claimed before real collection is permitted. Until then the mechanism is exercised only with synthetic data in tests.
