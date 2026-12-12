# Deployment approval integrity (closure WP2, WP3)

Labels: VERIFIED, REPORTED, INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

## Problem closed

`publish-check` accepts a record edited after approval when every marker digest is recomputed (the marker is a claim in a file). Before this round only the pytest manifest check caught it, and `deploy-pages.yml` did not run it.

## Change

| File | Change |
|---|---|
| `src/adp/approval_check.py` (new) | the deploy gate: every `data/site-data` item must be covered by a registered approval (details below). Reuses `publish_check.review_digest` / `approved_review_digest`, `metadata_only.approved_review_digest` and the approval manifest format of `approved_content_bind.py` |
| `src/adp/cli.py` | `approval-check [--live] [--repo] [--registry]`, exit 1 on any problem |
| `docs/approvals/registry.json` (new) | one entry for the PR #16 content approval (comment 7637558439, target `cbbaa0a`, manifest path and SHA-256, 34 items) |
| `.github/workflows/deploy-pages.yml` | new step `approval-check --live` after `publish-check`, before `npm ci`, `npm run build` and `upload-pages-artifact`; build job permissions `contents: read`, `pull-requests: read` (read only); `GITHUB_TOKEN` passed to that step only. Trigger, `if:` conditions, deploy job and its permissions unchanged |
| `tests/adp/adp_helpers.py` | `registered_approval_only()` now uses `approval_check` (no longer tied to the PR #16 approval; review finding 7 of the earlier review resolved) |
| `scripts/approved_content_approval.py` | `--contract` mode for the contract approval comment |
| `docs/ops/publication-boundary.md`, `docs/ops/publication-runbook.md` | the gate, its codes and limits; Runbook step 11 names the step |

The Publication Gate, the schemas, the Quality Gate and the earlier evidence are unchanged.

## What the check binds

1. Registry entry: approval comment id and URL, body SHA-256, approver login, time, approval target commit, review package paths, manifest path and SHA-256, expected total, text the comment must contain.
2. Comment (live in the workflow; committed copy offline): registered approver, association OWNER, a User, not via an app; body hash equal; time equal; body names the target commit, `Total: <n>` and the scope strings.
3. Approval target commit: fetched by SHA when missing (shallow checkout), fail closed if not fetchable. For every manifest item the record at that commit has the manifest digest, and that digest is in the review package at that commit.
4. Every item: registered `approval_ref`, listed in that manifest, marker `approved_review_digest` = reviewed form of the current record = record at the approval target; `record.approval` = comment author and time.
5. Every analyzed item: the index item (without `human_review`) and the detail `labels` and keys equal what `sitedata.export_site_data` builds from the approved record (quick summary, sections, dates, release status, analysis state, reader source, last verified). Metadata-only items get the same comparison from `publish-check` (`MO_INDEX_DIFFERS_FROM_RECORD`, `MO_DETAIL_DIFFERS_FROM_RECORD`), except their "last verified" time, an input of that rebuild: `approval-check` requires it to be a UTC timestamp not in the future (`LAST_VERIFIED_INVALID`; an arbitrary past value remains possible). The index claims `whole_product_coverage: false` and `unofficial: true` are pinned (`INDEX_CLAIM`). Added after the first re-review found that these reader-visible fields outside the record were not checked at deploy time.
6. Registry entry shape: `package_paths` and `comment_must_contain` are non-empty lists of non-empty strings; all paths are plain repository-relative paths (no absolute path, no `..`); `Total: <n>` must match as a whole token.

Not a permanent fixed list: a later approval adds an entry and its manifest (VERIFIED with a synthetic two-approval repository). Withdrawn items may remain in a manifest. An item outside every registered approval is refused.

## Detection range and limits

| Change | Detected by | Label |
|---|---|---|
| article body or evidence in the record edited, all marker digests recomputed | `APPROVED_CONTENT_MISMATCH` (record at the approval target differs) | VERIFIED (test) |
| reader-visible site fields outside the record edited (detail `labels.analysis` quick summary or sections, index `published_date`, `release_status`, `analysis_state`, `last_verified_at`), or an extra detail key | `SITE_DATA_NOT_FROM_RECORD` | VERIFIED (tests; added in this round after the re-review) |
| Metadata-only "last verified" set in the future or not a timestamp; index `whole_product_coverage: true` or `unofficial: false` | `LAST_VERIFIED_INVALID`, `INDEX_CLAIM` | VERIFIED (added after the second re-review) |
| a later approval of an analyzed record through a new registry entry, and a site-field edit on it | passes; the edit gives `SITE_DATA_NOT_FROM_RECORD` | VERIFIED (synthetic git repository with a real v2 record) |
| registry entry with an empty scope list, a non-list, an absolute or `..` path; `Total: 340` for 34 | `REGISTRY_ENTRY`, `REGISTRY_PATH`, `MANIFEST_COUNT` | VERIFIED |
| item added outside the approval | `APPROVAL_NOT_REGISTERED`, `NOT_IN_APPROVAL_MANIFEST` | VERIFIED |
| manifest digest edited | `MANIFEST_HASH_MISMATCH`; with the registry hash updated too: `MANIFEST_DIGEST_MISMATCH` (record at the target commit) | VERIFIED |
| manifest, registry or comment evidence missing | `MANIFEST_MISSING`, `APPROVAL_REGISTRY_UNREADABLE`, `COMMENT_UNAVAILABLE` | VERIFIED |
| approval reference replaced by another real owner comment | `COMMENT_REF_MISMATCH`, `COMMENT_SCOPE`, `COMMENT_TIME`, `MANIFEST_COUNT` | VERIFIED (with the contract comment) |
| comment edited after registration | `COMMENT_BODY_CHANGED` | VERIFIED (hash test; live behavior INFERENCE) |
| comment by another account | `COMMENT_AUTHOR` | VERIFIED |
| API or network failure | `COMMENT_UNAVAILABLE`, fail closed | VERIFIED |
| approval target not in a shallow checkout | fetched by SHA; `APPROVAL_TARGET_UNAVAILABLE` when not fetchable | VERIFIED (synthetic and a real depth-1 clone from github.com) |
| failure stops the workflow | the step exits 1, has no `if:` or `continue-on-error`; build and upload come later in the same job; deploy `needs: build` | VERIFIED statically (`test_deploy_workflow_runs_approval_check_before_build_and_upload`); a real workflow run NOT_EXECUTED (deployment forbidden). That a failed step stops later steps is GitHub Actions behavior (REPORTED by its documentation) |

Not claimed:

- Someone who can merge changes to the registry, a manifest, `data/`, `approval_check.py` and the workflow together can defeat the check. Branch protection (ruleset `main-human-gate`) and the human PR review remain the authority.
- A forged approval would need a comment by the owner account; which person used the account is not proven.
- Offline mode (pytest in CI, local runs) trusts the committed comment evidence; only the deploy workflow reads the live comment.
- The approval target commit must stay fetchable from GitHub (branch, merge-commit history, or `refs/pull/16/head`).
- No signature or external trust anchor is used.
- Not compared: index `generated_at`, `warnings`, item order, extra index top-level keys, orphan detail files not in the index (none is rendered by the site; REPORTED by the second re-review, consistent with the loader code). A Metadata-only "last verified" time can be set to any past timestamp.
- An approval comment must contain `Total: <n>` as a whole token (a trailing period fails closed).
- `package_paths` is not required to be named in the comment text; it is pinned by the registry entry, reviewed in the PR, and read at the approval target commit.
- `pytest` in CI is not a required status check of the ruleset `main-human-gate` (it requires a PR and an approving review; REPORTED by the re-review agent); the deploy gate does not depend on it.
