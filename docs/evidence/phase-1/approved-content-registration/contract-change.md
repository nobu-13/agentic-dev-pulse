# Publication contract v2: change record

Labels: VERIFIED (read in code or executed in this task), REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

## Decision (who decided)

- The agent stopped twice before changing the contract (`publication-state-proposal.md`, commit `a192142`).
- The project owner then rejected Option 1 and instructed, in the Kiro Web session chat (2026-12-11, after 22:54Z): use Option 2 (the existing `APPROVED` state) as the base, keep approval and publication facts separate, never invent publication or deployment facts, and approved "limited Schema, Publication Gate, Loader and Analytics changes" without relaxing the approval checks. REPORTED: the decision exists in the session chat, not as a GitHub artifact. Recommended: the owner confirms it in a PR #16 comment before merge.
- The `approved_review_digest` marker field is the agent's design within that instruction (requirement: "承認時のReview Digestとの対応" provable for all 34).

## State transitions

Before (contract v1):

```
REVIEW_REQUIRED --(human edits PR: PUBLISHED + approval + publication + marker)--> PUBLISHED (publishable)
```

`publication.published_at` and `deployment_ref` had to be written before merge and deploy, so they could only be guesses.

After (contract v2, v1 still accepted):

```
REVIEW_REQUIRED --(human approval, recorded as approval + marker)--> APPROVED (publishable, registered in data/)
APPROVED --(merge)--> git fact only (record unchanged)
APPROVED --(deploy-pages.yml run)--> Actions run and github-pages deployment (record unchanged); optional deployment record
                                     built by adp.deployment_record outside data/
PUBLISHED (v1) stays valid for existing data.
```

| Fact | Recorded in | Changes the approval digest |
|---|---|---|
| Human approval | `record.approval`, `human_review` marker | it is the approval |
| Registration | `data/updates/...`, `data/site-data/...` | no |
| Merge | git, PR | no |
| Deployment | Actions run, GitHub deployment, optional `docs/ops/deployments/<run_id>.json` | no (tested: `test_deployment_record_is_independent_of_the_approval_digest`) |

## Changed files

| File | Change |
|---|---|
| `src/adp/publish_check.py` | `PUBLISHABLE_STATES = (APPROVED, PUBLISHED)`; `approval_target`, `approved_review_digest`; `_check_approval_binding`; `APPROVED_WITH_PUBLICATION`; record-store check also for Metadata-only (tightening) |
| `src/adp/metadata_only.py` | `publication_check` accepts `APPROVED` with the same binding; `approval_target`, `approved_review_digest` |
| `schemas/metadata-only-record.schema.json` | `review_status` enum + `APPROVED`; optional `approval` object; required when `APPROVED` |
| `schemas/update-record-v2.schema.json` | unchanged (already had `APPROVED` requiring `approval`) |
| `src/adp/deployment_record.py` | new: deployment facts from a real workflow run, never written into `data/` |
| `site/src/lib/load.ts` | `ADP_REQUIRE_PUBLISHED=1` accepts `APPROVED` only with marker `approved_review_digest` and `approval_ref` (index and detail) and no `publication` |
| `site/src/lib/analytics.ts` | enablement accepts `APPROVED` only with an APPROVED marker carrying `approved_review_digest`; all other conditions unchanged |
| `site/src/lib/preview.ts` | the synthetic preview refuses `APPROVED` as it refuses `PUBLISHED` |
| `site/src/lib/view.ts`, `i18n-ui.ts`, `DetailPage.astro` | display "Human-approved" / "人間承認済み" for `APPROVED` (never "Published") |
| `.github/workflows/*` | unchanged |

## Gate difference (APPROVED versus PUBLISHED)

| Rule | PUBLISHED (v1, unchanged) | APPROVED (v2) |
|---|---|---|
| schema | `approval` + `publication` | `approval`, no `publication` (`APPROVED_WITH_PUBLICATION`) |
| marker decision, `reviewed_by`, `reviewed_at` | required | required |
| `reviewed_content_sha256`, `reviewed_record_sha256` | required, checked | required, checked |
| marker equals `record.approval` | not checked | `APPROVAL_MARKER_MISMATCH` |
| `approved_review_digest` | checked when present | required, `APPROVAL_TARGET_MISMATCH` |
| STALE, record store, Tag-only, synthetic, preview, sources, duplicates, canonical dir | all | all (same code path) |
| `REVIEW_REQUIRED` | refused | refused |

What APPROVED does not have: the `publication` strings, which v1 never verified. No rule of v1 was removed (VERIFIED: all 1714 earlier Python tests and 370 earlier Vitest tests pass unchanged except the six state assertions listed in `regression-results.md`).

Documented limit (VERIFIED by `test_edit_with_every_marker_digest_recomputed_is_caught_by_the_manifest_check`): a writer who edits a record and recomputes every marker digest passes `publish-check`, as in v1. The approval manifest cross-check (`approval_set_problems`) catches it and runs in CI through pytest; `deploy-pages.yml` does not run it. Branch protection and the human PR review stay the authority.

## Digest effect

| Kind | Fields changed by registration | Record Hash | Review Digest |
|---|---|---|---|
| Analyzed (27) | `review_status`, `approval` | unchanged (`content_sha256` is the source content hash) | changes; `approved_review_digest` equals the approved Review Digest |
| Metadata-only (7) | `review_status`, `approval`, `content_sha256` | changes (the MO publication hash covers `review_status`); reverted form reproduces the approved Record Hash | changes; `approved_review_digest` equals the approved Review Digest |

Per-record before and after values: `approval-manifest.json` (approved) and `registration-results.json` (before, after, `approved_review_digest`, changed fields, proofs).
