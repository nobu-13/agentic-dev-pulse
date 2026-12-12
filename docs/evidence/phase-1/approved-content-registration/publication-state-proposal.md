# Publication state proposal (decision needed before WP2)

Status: SUPERSEDED. Written at commit `a192142` while stopped for a human decision; at that time nothing below was implemented. The owner rejected Option 1 and chose Option 2 as the base (REPORTED, session chat). What was implemented: `contract-change.md`. The text below is kept as written.

Labels: VERIFIED (read in code or schema at HEAD `cbbaa0a` plus this task's evidence commits), INFERENCE, UNKNOWN.

## 1. What the existing contract requires (VERIFIED)

| Where | Rule |
|---|---|
| `schemas/update-record-v2.schema.json` | `review_status` enum `REVIEW_REQUIRED`, `VALIDATION_FAILED`, `APPROVED`, `PUBLISHED`. `APPROVED` or `PUBLISHED` requires `approval` {`approved_by`, `approved_at`, `approval_ref`}. `PUBLISHED` also requires `publication` {`published_at`, `deployment_ref`}, each a non-empty string. |
| `schemas/metadata-only-record.schema.json` | `review_status` enum `REVIEW_REQUIRED`, `PUBLISHED` only. No `approval` and no `publication` field exist. Approval lives in the `human_review` marker. |
| `src/adp/publish_check.py` | the index item, the detail record and (Metadata-only) `metadata_only.publication_check` must be `PUBLISHED`; index `published: true`. `publication` is checked only through the schema: any non-empty string passes. Nothing reads its values. |
| `site/src/lib/load.ts` (`ADP_REQUIRE_PUBLISHED=1`), `site/src/lib/analytics.ts`, `site/src/lib/packages.ts` | every item must be `PUBLISHED`; analytics is armed only then. |
| `docs/ops/publication-boundary.md` | "Merge equals publication": the reviewer writes `PUBLISHED`, `approval` and `publication` in the PR branch, before merge and before deploy. |

Consequence: the 27 analyzed records can pass `publish-check` and the `ADP_REQUIRE_PUBLISHED=1` build only with `publication.published_at` and `deployment_ref` filled. Before merge and deploy, no true value exists. Option A (the approval time) was not approved. Any other string would be an invented fact. So **the existing contract has no state "approved and registered, not yet merged or deployed" that passes the Publication Gate.** The 7 Metadata-only records are not affected (no `publication` field).

## 2. The four states and where each is recorded

| State | Fact | Where it is recorded |
|---|---|---|
| HUMAN_APPROVED | PR #16 comment 7637558439 by `nobu-13`, 2026-12-11T22:47:20Z (VERIFIED, `approval-comment.json`) | `human_review` marker (index item and detail) and `record.approval` |
| Registered as official data | `data/` on `feat/phase1-autonomous-mvp`, `publish-check` PASSED | git history of the branch |
| Merged | PR #16 merged into `main` | GitHub only (not in `data/`) |
| Deployed | a `deploy-pages.yml` run on `main` | the Actions run (not in `data/`) |

## 3. Minimal options

### Option 1 (recommended): schema only, an explicit pending publication form

- Change: in `update-record-v2.schema.json`, `publication` accepts either the existing form {`published_at`, `deployment_ref`} (unchanged) or exactly `{"state": "PENDING_DEPLOYMENT"}` (`additionalProperties: false`, no date, no reference).
- Not changed: `publish_check.py`, the Metadata-only schema and check, the site loader, analytics enablement, deploy workflow.
- Tests to add: pending form accepted; pending form with any extra key (for example a date) rejected; empty `publication` rejected; existing form still accepted.
- Docs: the state table above in `publication-boundary.md`.
- Effect on the gate: every rule that `publish-check` actually verifies (marker, both digests, index and detail equality, record store, sources, Tag-only, duplicates) is unchanged. The only change is that a `PUBLISHED` record may state "deployment not yet recorded" instead of two unverified strings. INFERENCE: this does not weaken a verified guarantee, but it does loosen a required field, so it needs your approval.
- Limits: `review_status: PUBLISHED` and index `published: true` keep their existing meaning "cleared for publication by the gate when on main"; they do not mean "deployed". After the real deployment, the record keeps `PENDING_DEPLOYMENT`. Writing the real run later changes the Review Digest and needs a new human marker; otherwise the deploy run itself is the deployment record.

### Option 2: use the existing `APPROVED` status for registered, not deployed data

- Change: `publish_check.py`, `metadata_only.py` and its schema (add `APPROVED`), `site/src/lib/load.ts`, `analytics.ts`, `packages.ts`, `view.ts`, plus tests and docs. `PUBLISHED` would be reserved for data after deployment.
- Effect: clearer names, but about 7 files across Python and TypeScript, including the analytics enablement condition. Data on `main` still never becomes `PUBLISHED` without a later PR and a new marker.

### Option 3: no change

- Register the 27 analyzed records as `APPROVED` with `approval` (schema-valid, nothing invented). Metadata-only cannot be `APPROVED` (enum).
- Effect: `publish-check` refuses 27 items (`REVIEW_STATUS`) and the `ADP_REQUIRE_PUBLISHED=1` build fails, so WP3 and WP5 cannot pass and the merged data would not be deployable. Not recommended.

## 4. What happens after the decision

With Option 1: implement the schema change and its tests, then WP2 to WP8 as instructed; `publication` = `{"state": "PENDING_DEPLOYMENT"}` on the 27 analyzed records.
