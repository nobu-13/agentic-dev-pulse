# WP4 design: pinning, inventory, division, scoped declaration

Inputs: `../wp1-1/completeness-design.md` (sections 3 to 6), `../wp1-1/product-taxonomy-v2.md`, `../wp1-1/work-packages-v2.md` (WP4 row). Synthetic data only. Nothing here touches a network.

## 1. Non-Git pinning (`kiro_pinning.py`)

A pin records one HTTP response of a non-Git source: `source_id`, `url` (https only, no credentials, no fragment), `content_sha256` (SHA-256 of the received body bytes, basis `RAW_BODY_BYTES`), `fetched_at` (UTC `YYYY-MM-DDTHH:MM:SSZ`), `etag`, `last_modified`, `http_status`. ETag and Last-Modified are transport hints. Identity and change detection use `content_sha256` only: a changed validator with an equal hash is `VALIDATORS_CHANGED_CONTENT_SAME`, an equal validator with a different hash is `CONTENT_CHANGED_VALIDATORS_SAME` (a server that lies about validators is visible). `conditional_headers(pin)` builds `If-None-Match` and `If-Modified-Since` for a later request; it performs no request. A pin never contains body text.

The input manifest (`adp-kiro-input-manifest/v1`, schema `schemas/kiro-input-manifest.schema.json`) lists pins sorted by `(source_id, url)` with `manifest_sha256` over the canonical JSON of the rest. It extends, and does not change, `adp-input-manifest/v1` (Git pinned AI-DLC manifests).

## 2. Taxonomy v2 and classification (`kiro_division.py`)

Candidate items: ide, cli, web, crew, extensions, models, powers, mobile, agents. Every item has class `UNKNOWN` because no human has classified them (`product-taxonomy-v2.md` section 6). Existing package divisions stay ide, cli, web, crew, powers. The four other items are never silently promoted to a division. A classified entry carries separate axes:

| Axis | Field | Rule |
|---|---|---|
| Official | `official_labels` | source-declared labels verbatim, never renamed. No labels: `UNKNOWN` |
| Functional | `related_items` | cross-product feature names found in text, `UNKNOWN` when none |
| Source | `source` | source id and entry kind, never a division |
| Product division | `division`, `division_reason` | declared product, reviewed label map, product token, else `unclassified` (`UNMAPPED_LABEL` or `NO_PRODUCT_EVIDENCE`) |

The label mapping file is a list of rows `{label, ui_category, approved_by, approved_at}`; a row mapping to a candidate item that is not a package division is rejected.

Record ids from WP3 depend on first-seen input order. Inventory building sorts entries by a fixed key before resolution, so the same entry set always yields the same ids (test `shuffle`).

## 3. Scope declaration and PARTIAL_SCOPE_DECLARED (`kiro_scope.py`)

States: `NO_DECLARATION` (existing behavior, AI-DLC), `DECLARATION_INVALID` (existing behavior), `PARTIAL_SCOPE_DECLARED`, `COMPLETE` (only when the division report says package complete, no declaration needed).

Two measures are reported in different fields and never merged:
- `scope_completeness`: COMPLETE when every approved scope division is COMPLETE (division report) for its declared window.
- `product_coverage`: counts of COVERED, NOT_COVERED, UNSUPPORTED_DECLARED, UNKNOWN over all nine items plus package divisions; `all_products_complete` is true only when every item is COVERED. It is false with any uncollected division and also while Extensions, Models, Mobile or Agents are UNKNOWN.

Validation (all required, codes are stable strings): every item in exactly one of approved_scope or declared_unsupported (`ITEM_OMITTED`, `ITEM_DUPLICATED`, `ITEM_UNKNOWN`); approved item must be a package division whose collection state is COMPLETE (`IN_SCOPE_NOT_COMPLETE`, `ITEM_NOT_A_DIVISION`); its sources belong to it and are OK (`SOURCE_NOT_IN_DIVISION`, `SOURCE_NOT_OK`); each source is PERMITTED at ACQUIRE, PROCESS and PUBLISH by the WP2 permission gate (`SOURCE_PERMISSION_NOT_PERMITTED`); window basis must be `APPROVED_BACKFILL` or `INCREMENTAL_FROM_BASELINE`, never a feed (`WINDOW_BASIS_INVALID`); the digest matches and the approval is bound to it (`DIGEST_MISMATCH`, `APPROVAL_MISSING`, `APPROVAL_DIGEST_MISMATCH`); not expired (`DECLARATION_EXPIRED`); the package snapshot equals the current divisions and sources (`PACKAGE_CHANGED`); the division report has a collected base (`BASE_NOT_COMPLETE`: a source failure or partial source anywhere, including package wide sources, is not waivable).

## 4. Publication contract and the Quality Gate

`gate.py` is not edited, `LOCKED_BLOCK` is unchanged and `run_gate` called directly still BLOCKs a partial package with records. `run_gate_scoped` calls `run_gate` first, then, only when the declaration is valid, the plan states COLLECTION_PARTIAL while every required source in the plan is OK and exhaustive, the division report base state is COMPLETE, the plan package matches, and every record has an in-scope division and date, it marks exactly two failed package-level checks as WAIVED (`completeness.partial` with `package_state=COLLECTION_PARTIAL`, and the `completeness.failed` finding "records present although package_state=COLLECTION_PARTIAL"). Every other check (permission per stage, schema, evidence anchors, quote limit, dedupe, stability, parity, review) keeps its result and severity. The verdict is recomputed with the same rule as the gate. Any record outside the approved scope, any failed source and any invalid declaration leave the gate result untouched. The wrapper result carries `scope_declaration` data (state, waived check ids, declaration digest) so a reader can see the waiver. `publication_contract` names the required public statement (approved scope, declared unsupported with reasons, declaration date, the sentence that the list is not a complete record of Kiro changes); the page rendering is WP7.

## 5. Versionless plan reuse

`plan.build_plan` needs only `update_id`, `content_sha256`, `canonical_key`, `kind`, `version` (may be None). A versionless Kiro record maps to a `feed` candidate with `version=None`; `verify_plan` passes. Findings (tested): NEW, UNCHANGED and CONTENT_UPDATE work from the content hash. The WP3 slug key includes the title slug, so a title edit of a versionless entry without guid or entry URL yields a new record id (NEW with the old one unchanged) instead of CONTENT_UPDATE; only body edits are CONTENT_UPDATE. A guid or entry URL keeps the id across title edits. This is recorded as a residual risk.

## 5a. Review round 1 changes

`run_gate_scoped` no longer takes a `record_scope` argument. Scope is derived from the run on disk: each `updates/*.json` record must have a plan candidate with the same `update_id`, every source in its `source_references` and in the candidate `source_ids` must be an approved source owned by the approved division in the report, and its `published_date.value` must lie inside the window of each of those sources. A candidate with an unapproved source blocks the waiver even without a record file. The division report is bound to the plan: the report's sources and their statuses must equal the plan's required sources, the report `package_state` must equal the plan's, and the report base state must be COMPLETE (`REPORT_NOT_FOR_THIS_RUN` otherwise). A malformed plan or report yields the gate's own BLOCK result with reason `PLAN_UNREADABLE` or no waiver, never an exception. Pin URLs with a query string are rejected, because no planned Kiro source needs one and a token there would be written to manifests. `kiro_division.verify_inventory` checks an inventory for schema, record shape, order, counts, classification axes and `inventory_sha256`.

Approval provenance: the digest and approval detect edits only. `approved_by` is not authenticated. A declaration must be loaded from a reviewed, committed path; this is part of the publication contract and stays tied to human decision 1 (approval workflow).

`run_gate_scoped` has no production caller yet. Partial-scope publication is a data contract until WP7 wires it; existing consumers treat any result other than PASSED as failed, which is safe.

## 6. Out of scope

Real sources, UI (WP7), analysis prompts (WP5), run state (WP6), declaration approval workflow and validity period (human decisions 1 and 2 of `completeness-design.md` section 7).
