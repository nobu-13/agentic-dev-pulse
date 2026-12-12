# Final re-review: deploy-time approval gate, contract v2 approval record, and the 34 registered records (PR #16)

Range `cbbaa0a..874dff7`, with focus on `696de67..874dff7` (f2f27e2 approval-check gate, 874dff7 closure evidence). Reviewer model: Claude (exact version UNKNOWN). Independent agent, not the agent that wrote the change.

This round closes the three blocking findings of the previous review and adds `adp approval-check`, a deploy gate that binds every `data/site-data` item to a human approval comment registered in `docs/approvals/registry.json`. The comment is read live from the GitHub API, and the approval target commit is fetched by SHA so the gate works in a shallow checkout. The gate does close the "edit the record and recompute every marker digest" gap. It binds only the record, though. For the 27 analyzed items, the reader-visible copy of the analysis in `labels.analysis` and the index display fields are checked by neither deploy gate. The data, both approval comments, contract v2 and the GA4 separation check out, and no forbidden action was taken.

Watch for: (confirmed) editing `labels.analysis.quick_summary` (the "Action needed" summary at the top of a detail page), `labels.analysis.sections`, or index `published_date`/`release_status`/`source_type` passes both `publish-check` and `approval-check --live` with no digest recomputed. Only the pytest byte-equal rebuild catches it, and that rebuild is not a required check on `main`. The closure evidence says "article body or evidence edited" is detected, which overstates this.

**Verdict**: NEEDS_CHANGES (requested scale: **CHANGES_REQUIRED**, 1 blocking, 5 non-blocking)

## High-level view

The three earlier blocking findings are resolved. The owner's PR comment 7640231883 now records the contract v2 decision; `closure/contract-approval-record.md` carries it, and the live comment matches the stored body hash. `state.json` and the proposal were updated in the previous round. `contract-change.md` exists. One small inconsistency remains: `state.json` still calls the contract decision "REPORTED: session chat" and nothing points it to the closure record.

Contract v2 only extends behavior. `APPROVED` is added next to `PUBLISHED` in `publish_check.py`, `metadata_only.py`, the Metadata-only schema, `load.ts` and `analytics.ts`. `preview.ts` rejects `APPROVED` the same way it rejects `PUBLISHED`. Every removed line is a `== "PUBLISHED"` test that became `in (APPROVED, PUBLISHED)`, and `APPROVED` adds requirements on top of the earlier ones: `approved_review_digest`, a marker that equals `record.approval`, and no `publication` field.

Both approval comments are recorded accurately: author, OWNER association, unedited, body SHA-256 equal to live. Each keeps its scope. The contract comment is deliberately left out of the registry, and a test proves that `approval-check` refuses it as a content approval. Nothing treats either comment as merge or deploy approval.

`data/` equals the 34 approved records. My own script compared each `data/site-data` record with `git show cbbaa0a:<record_path>`. All 34 are equal after reverting `approval`/`review_status`, plus recomputing `content_sha256` for the 7 Metadata-only records. Each reverted digest appears in the review package at `cbbaa0a`, and the `data/updates` store copies are equal. Index, detail files and manifest list the same 34 ids: 17 release, 10 Tag-only, 7 Metadata-only.

The approval gate runs before `npm ci`, the build and the upload. It fails closed on a network error, an unfetchable approval target and missing evidence. It works in a real depth-1 GitHub clone (reproduced) and reads its approvals from a registry rather than a fixed list. Its blind spot is the part of the published artifact that sits outside the record: `labels` and the index fields for analyzed items. The Metadata-only path already checks those against the record (`MO_INDEX_DIFFERS_FROM_RECORD`, `MO_DETAIL_DIFFERS_FROM_RECORD`); the analyzed path checks only 5 index fields and none of `labels.analysis`. Smaller hardening gaps: the registry accepts an empty `comment_must_contain`, and the `Total:` count check is a substring match.

Tests: pytest 1547 passed, 2 skipped (the closure artifact-hash test skips as expected, and an unrelated backfill skip). Vitest 381 passed. The new tests are meaningful and none is weakened. The past-evidence immutability test is still effective, and `docs/evidence` shows only additions (24 A). The suite has no test for tampering with `labels` or index display fields.

GA4 separation is intact, and no forbidden action was found. `main` is at `25e9e17`, PR #16 is an open draft and unmerged, `sources.json` is unchanged, no deploy-pages run exists, and the only deployment predates the range (2026-12-10, sha `04798d4`).

<details>
<summary>Issues (6)</summary>

1. **Analyzed labels and index display fields unbound in the deploy path (blocking)**: `labels.analysis` (quick_summary, sections, note, model) and index `published_date`, `release_status`, `source_type`, `analysis_state`, `analysis_origin`, `last_verified_at` can be edited with both deploy gates passing. In `approval_check` (or `publish_check`), require the detail `labels` and the index item minus `human_review` to equal what `sitedata.export_site_data` produces from the record, matching the Metadata-only path. Add a tamper test, and correct the detection table in `closure/deployment-approval-integrity.md`.
2. **Empty or non-list `comment_must_contain` accepted (non-blocking)**: `[]` passes the required-field check, and a string would be checked one character at a time. Require a non-empty list of non-empty strings.
3. **`Total:` count is a substring match (non-blocking)**: `"Total: 3"` matches a body that says `Total: 34`. Match `Total: <n>` as a whole token (regex with a boundary).
4. **Registry paths unconstrained (non-blocking)**: `manifest`, `comment_evidence` and `package_paths` accept absolute or `../` paths, and `package_paths` is not tied to the comment text. Require repo-relative paths. Optionally, require the package path in `comment_must_contain` for future approvals.
5. **`state.json` contract decision not pointed to the closure record (non-blocking)**: it still says "REPORTED: session chat". Since past evidence is immutable, add a closure-level note or state file that supersedes the field and links `closure/contract-approval-record.md`.
6. **Closure artifact hashes not yet written (non-blocking, expected)**: `test_closure_evidence_artifact_hashes` skips until `closure/artifact-sha256.txt` exists. Write it in the final evidence commit and confirm the test runs.

</details>

<details>
<summary>Details</summary>

## Earlier blocking findings

The contract decision is now a GitHub artifact. Comment 7640231883 was GET-checked live: `nobu-13`, User, OWNER, no app, `created_at == updated_at` (2026-12-12T00:37:43Z), body SHA-256 `18e13b58…` equal to `closure/contract-approval-comment.json`. The comment approves Option 2, the four independent facts, the limited Schema/Gate/Loader/Analytics changes and "must not be weakened". It also limits itself to the contract: "does not authorize additional content approval, merge, deployment, or Scheduled Task activation." The record and the evidence JSON (`scope` field, `derived_fields: null`) say the same.

`publication-state-proposal.md` is marked SUPERSEDED, and `contract-change.md` exists, so the reference in `publication-boundary.md:31` resolves. `state.json` (status `COMPLETE_WAITING_FOR_HUMAN_MERGE_DECISION`) is current except for the `contract_decision` field (non-blocking, issue 5). The `--contract` mode of `scripts/approved_content_approval.py` pops `scope` in content mode so the earlier `approval-comment.json` stays byte-identical. That file is pinned by the earlier `artifact-sha256.txt`, and the pin test passes.

## Contract v2: extension only

The removed lines in `publish_check.py` and `metadata_only.py` are the `== "PUBLISHED"` tests and nothing else. `APPROVED` records must carry `approval` (schema `allOf`/`if` for Metadata-only, existing v2 schema rule for analyzed records). They must not carry `publication` (`APPROVED_WITH_PUBLICATION`). The marker's `reviewed_by/reviewed_at/approval_ref` must equal `record.approval`, and `approved_review_digest` must equal the digest of the reviewed form. `PUBLISHED` keeps the earlier rules and verifies `approved_review_digest` when present. `load.ts` and `analytics.ts` require the APPROVED marker fields on index and detail. `preview.ts` rejects `APPROVED` in preview data. I found no relaxation.

## Approval gate topology

```
deploy-pages.yml (main, workflow_dispatch, ADP_PAGES_DEPLOY_ENABLED)
  publish-check ──► approval-check --live ──► npm ci ─► build ─► test ─► upload ─► deploy (needs: build)
                         │
     registry.json ──────┤ entry: comment id/url/body sha, approver, time, target sha, manifest + sha, must_contain
     GitHub API (GET) ───┤ comment: OWNER User, no app, body sha, time, target sha + "Total: n" + scope strings
     git fetch by SHA ───┤ target commit: manifest digest == record at target, digest in review package
     data/site-data ─────┘ item: marker ref registered, in manifest, reviewed form == marker == target record,
                                 record.approval == comment author/time
```

Several paths fail closed (confirmed by reading and by test or reproduction). An exception from the comment source yields `COMMENT_UNAVAILABLE`, then `APPROVAL_INVALID` for every item. A missing target commit is fetched with `git fetch --depth=1 origin <sha>`, and `APPROVAL_TARGET_UNAVAILABLE` follows if that fails. I reproduced both outcomes: a depth-1 clone of the branch from github.com fetched `cbbaa0a` and passed live, and a depth-1 clone with an unreachable origin failed with 35 problems. Unexpected shapes (missing `comment_evidence`, malformed manifest items) raise, which exits non-zero and still stops the job. The step has no `if:` and no `continue-on-error`, and the build job's token is `contents: read`, `pull-requests: read`.

Several of the requested bypass probes do not get through (confirmed). An item whose marker lacks `approval_ref` hits `APPROVAL_NOT_REGISTERED`, so legacy `PUBLISHED` items without a registered approval are refused. A registry entry with an empty `approval_ref` fails `REGISTRY_ENTRY`, and its items get `APPROVAL_INVALID`. Pointing a manifest `uid` at another record's `record_path` does not help: `publish-check` enforces `record.update_id == uid`, and `update_id` is inside the digest. A comment from another repository cannot match, because `approval_ref` includes the repository path and is compared with the API's `html_url`.

Future approvals work through the registry, as the synthetic two-approval tests show. Unapproved additions are refused (`NOT_IN_APPROVAL_MANIFEST`). Withdrawn manifest items are allowed. The stated limits are accurate: someone who can merge changes to the registry, the code and the workflow together defeats the gate; the operator of the owner account is not proven; offline mode trusts the committed copy; there is no signature. Nothing claims tamper-proofing against someone who controls all of these.

## Reader-visible content outside the record (blocking)

`approval-check` compares only `approved_review_digest(record)` with the record at the approval target. `publish-check` binds just `title`, `summary`, `version`, `source_url` and `review_status` of an analyzed index item to the record, and it checks `labels` only for preview, origin, dry-run and Tag-only fields. The site renders more than that. `labels.analysis.quick_summary` (text and `action_needed`) and `labels.analysis.sections` drive the top of the detail page through `quickSummary()` and `agenticSections()` in `site/src/lib/analysis.ts`. `labels.analysis.note`, `model` and `accuracy` appear in `DetailPage.astro:340-349`. The index's `published_date`, `release_status` and `source_type` feed the cards and filters (`UpdateCard.astro:39-59`, `UpdatesPage.astro:29`). `labels.analysis` is a copy of `record.source_metadata.analysis` made by `sitedata.export_site_data`, and nothing checks that the copy still matches the record.

I ran tamper cases on a temp copy of `data/` and on a full clone of HEAD (confirmed):

```
labels.analysis.quick_summary[0] text -> "TAMPERED: no action needed.", action_needed NONE
    publish-check PASS | approval-check PASS (offline and --live)
labels.analysis.sections.compatibility -> []
    publish-check PASS | approval-check PASS
index published_date -> 2030-01-01, release_status -> prerelease
    publish-check PASS | approval-check PASS
record claim edited + every marker digest recomputed (control)
    publish-check PASS | approval-check APPROVED_CONTENT_MISMATCH
```

These edits need no digest recomputation, so the gap is wider than the one this round closed. In the clone, only `test_registration_evidence_is_reproducible[approved_content_register]` failed: the byte-equal rebuild from `cbbaa0a`. That test runs in `build.yml` on PRs. The `main-human-gate` ruleset (read via the API) requires a PR and one approving review but no status checks, so a red build does not block a merge. The rebuild is also tied to this one approval and does not extend to future registry entries. The root cause in `publish_check._check_binding` predates this PR. It is in scope here for two reasons: this round adds a deploy gate whose stated job is to bind each published item to its approval, and `closure/deployment-approval-integrity.md` lists "article body or evidence edited → `APPROVED_CONTENT_MISMATCH`, VERIFIED".

The Metadata-only path already shows the fix: for analyzed items, the index item minus `human_review` and the detail `labels` must equal what `export_site_data` produces from the record. Done in `approval_check`, the fix also covers future approvals. Add tamper tests for `labels.analysis` and an index display field, and add a closure note that corrects the detection table.

## Registry hardening (non-blocking)

`_entry_problems` treats a field as missing only when it is `None` or `""`. An empty `comment_must_contain` list therefore passes (confirmed by reading). The check then rests on the target SHA and `Total: n` appearing in some owner comment, which a non-approval comment such as a review request could satisfy. A string value would be iterated one character at a time. The count check `("Total: %d" % n) in body` is a substring test, so a 3-item manifest matches a body that says `Total: 34` (confirmed by reading; the registered entry is unaffected). `manifest` and `comment_evidence` are joined to the repo root with `os.path.join`, which accepts absolute and `../` paths. `package_paths` can name any file at the target commit. All of these sit behind PR review of the registry and the pinned `manifest_sha256`, so they are hardening items rather than open bypasses.

## Tests and evidence integrity

The new tests exercise real failure paths. They cover the digest-recompute attack (which `publish-check` is asserted to accept, and approval-check refuses), unregistered and unmanifested items, an unmarked item, missing registry/manifest/evidence, the registry pinning the manifest hash, the contract comment used as a replacement reference, an edited body, a foreign author, a network failure, step ordering and permissions in the workflow, the CLI exit code, synthetic two-approval and withdrawal cases, and shallow clones with and without an origin. `registered_approval_only()` now delegates to `approval_check`. That removes the coupling to PR #16 (earlier finding 7), and allowing withdrawn items is a deliberate change. The old helper did not check `labels` either, so nothing was lost there. The only change to the past-evidence test is the added allowed directory `approved-content-registration/`. `git diff --name-status cbbaa0a..HEAD -- docs/evidence` shows 24 A and nothing else. `test_closure_evidence_artifact_hashes` skips until `closure/artifact-sha256.txt` is written (issue 6). Not tested: tampering with `labels` or index display fields, an empty `comment_must_contain`, path traversal in registry paths.

## GA4 and forbidden actions

`deploy-preview-pages.yml`, `build.yml` and `analytics-site.ts` are unchanged in the range. `PUBLIC_GA_MEASUREMENT_ID` is set only in the production build step. `analytics.ts` stays off unless every item is `APPROVED` with a marker digest or `PUBLISHED`, and `preview.ts` refuses `APPROVED` data. The live checks were GET-only. `main` is `25e9e17` (`git ls-remote`). PR #16 is open, draft and unmerged at `874dff7`. The Actions history shows only `build` runs (green on `874dff7`; `649811d` failed and `696de67` fixed it). The single deployment is from 2026-12-10 on sha `04798d4`, before the range. `sources.json` is unchanged. Known accepted items (Featured card height 3.5px over budget, no sitemap, the pre-launch delta re-run) are not reported.

</details>

<details>
<summary>File map</summary>

`src/adp/approval_check.py` (new): the deploy gate: registry, live or evidence comment, target fetch by SHA, per-item binding. `src/adp/cli.py`: the `approval-check [--live] [--repo] [--registry]` subcommand. `docs/approvals/registry.json` (new): entry `phase1-aidlc-34`. `.github/workflows/deploy-pages.yml`: the approval-check step before `npm ci`, plus build-job permissions. `scripts/approved_content_approval.py`: `--contract` mode. `tests/adp/test_adp_approval_check.py` (new): gate tests. `tests/adp/adp_helpers.py`: `registered_approval_only()` via `approval_check`. `tests/adp/test_adp_approved_content_registration.py`: closure artifact-hash test (skips for now). `docs/ops/publication-boundary.md`, `docs/ops/publication-runbook.md`: gate description and limits. `docs/evidence/phase-1/approved-content-registration/closure/*` (new): contract approval comment and record, deployment approval integrity, tamper results. The earlier range (`cbbaa0a..696de67`) adds `data/` (69 files) and the contract v2 code in `publish_check.py`, `metadata_only.py`, the schema, `load.ts`, `analytics.ts` and `preview.ts`.

Full diff: `git diff cbbaa0a01367e494cf1a5603d8486521b2f5565f..874dff7` in `/projects/sandbox/agentic-dev-pulse`.

</details>
