# Publication contract v2 (APPROVED state) and registration of the 34 human-approved candidates

Reviewed range: `cbbaa0a..27de374` on `feat/phase1-autonomous-mvp` (PR #16, draft, open, not merged). Reviewer model: UNKNOWN (a Claude model run by Kiro; the exact model version is not known to me).

The change takes the 34 candidates a human approved in PR #16 comment 7637558439 and writes them into `data/` as official, publishable data. The existing contract offered no state for "approved but not yet merged or deployed": `PUBLISHED` analyzed records need `publication.published_at` and `deployment_ref`, and before a deploy no true values exist. So the change makes `review_status: APPROVED` publishable under extra binding rules: `record.approval`, a marker equal to that approval, and an `approved_review_digest` that names the record as the human reviewed it. Deployment facts move into a separate `adp.deployment_record` document. A one-off script (`scripts/approved_content_register.py`) transcribes the manifest items. It cannot select or skip records, and `--check` rebuilds `data/` byte for byte.

I verified the content side independently. `data/` holds exactly 69 files: 34 site details, 34 record-store entries and the index. Every record matches its `git show cbbaa0a:` candidate except `review_status` and `approval`, plus the recomputed `content_sha256` on the 7 Metadata-only records. Reverting each record reproduces the Review Digest in both the cbbaa0a package index and the manifest. The approval comment's author, id, time, body hash and unedited state match the live GitHub API. The full test suites pass: pytest 1751 passed / 2 skipped, vitest 381 passed. `publish-check` passes.

Watch for: the evidence never records who decided to introduce contract v2. The agent's own `publication-state-proposal.md` still says STOPPED_FOR_HUMAN_DECISION, and `state.json` still says WAITING_ON_HUMAN with WP2 NOT_STARTED (**confirmed**). `publication-boundary.md` cites a `contract-change.md` that does not exist (**confirmed**). The gate binds `approved_review_digest` only to the record itself, not to the approval manifest. A fully recomputed marker passes `publish-check` after an evidence edit, and only pytest in CI catches it (**confirmed**, reproduced).

**Verdict**: NEEDS_CHANGES (requested scale: **CHANGES_REQUIRED**). The blocking items concern evidence and governance records, not code. The code and data are correct as far as I verified them.

## High-level view

The human approval is recorded accurately. Account `nobu-13` (id 297753529, User, OWNER, not via an app) posted the comment at 2026-12-11T22:47:20Z, and it was not edited. The body SHA-256 `43062e03…` matches the live comment. Every marker and `record.approval` carries exactly that identity, time and URL. `human-approval-record.md` and `approval-comment.json` state that the API cannot prove which person used the account, and that the agent's sandbox credential is the same account. Nothing in the diff writes an approval that does not come from the comment.

The data set is exactly the approved 34. My independent check matched the package digests, the record-store contents and the changed-field sets for every record. `register --check` reproduces `data/` and `registration-results.json` byte for byte.

Contract v2 does not relax the gate in any path I could find. `REVIEW_REQUIRED` stays unpublishable. An `APPROVED` record must pass every `PUBLISHED` rule plus three more: the approval-marker equality, the approval-target digest and the no-`publication` check. The only thing `APPROVED` lacks compared to `PUBLISHED` is the `publication` object, which was never verified anyway. The change also tightens one rule: the record-store check now runs on Metadata-only items. Two gaps remain. Binding to the approved package exists only in the pytest helper, not in `publish-check`. And the proposal the agent wrote said a gate-contract change needed a human decision, but no such decision appears in the evidence.

The GA4 environment separation is intact. The dev, preview, missing-ID and non-official-build cutoffs are unchanged. Analytics now also turns off for an `APPROVED` item without an approval marker. The browser acceptance used the fake ID `G-FAKETEST01` with every external request aborted.

The test edits keep their intent. Each "data/site-data must not exist" assertion became "absent, or exactly the approved registration", which still fails on any other content. The evidence allowlist and the `earlier_hashes` exclusion are needed because the new directory repeats the revised digests. The new directory is checked by reproducibility tests, but its artifact-hash test skips because `artifact-sha256.txt` was never written.

The forbidden actions were not taken. `main` is still at `25e9e17`, the same as `start_main`. No workflow or `sources.json` change was made, and no deploy run happened in the task window. Evidence changes under `docs/evidence` are additions only (11 files, all in `approved-content-registration/`). The last two commits (`88da48b`, `27de374`) are local only, so CI has not run on the registration yet.

<details>
<summary>Issues (9)</summary>

1. **Contract v2 decision not recorded (blocking)**: the agent stopped for a human decision on the publication state, and the evidence does not show that anyone made one. If a human chose the APPROVED state (the proposal's Option 2 with a new digest), add that decision and its reference to the evidence. If no one did, get the decision before merge.
2. **Stale task state and proposal status (blocking)**: `state.json` (WAITING_ON_HUMAN, WP2 NOT_STARTED) and `publication-state-proposal.md` ("Nothing below is implemented") contradict HEAD. Update both, as new or amended files in the new directory.
3. **Dangling contract-change.md reference (blocking)**: `docs/ops/publication-boundary.md:31` cites `approved-content-registration/contract-change.md`, which does not exist. Add the file or fix the reference.
4. **Package binding only in pytest (non-blocking)**: `publish-check` accepts an edited record whose marker digests were all recomputed. `approval_set_problems` catches it, but only through the pytest helper. Correct the doc wording that claims `publish-check` binds to "exactly the Human Review Package entry", or record that the manifest check in CI is part of the gate.
5. **Negative case names overstate coverage (non-blocking)**: "body changed and marker digests recomputed" leaves `approved_review_digest` as it was. Add a case that recomputes it too and expects `approval_set_problems` to fail.
6. **Evidence artifact hashes missing (non-blocking)**: `test_evidence_artifact_hashes` skips because `artifact-sha256.txt` was never written. `approval-comment.json`, `pre-launch-delta.json` and the build and browser results are not pinned. Write the file in the final evidence commit.
7. **Test coupling to this approval set (non-blocking)**: `registered_approval_only()` requires every index item to carry the PR #16 `approval_ref`. Any future registration will fail five historical test files. Document this, or make the helper accept a list of approval manifests.
8. **Loader checks the APPROVED marker on index items only (non-blocking)**: `publishedProblems` requires `approved_review_digest` and `approval_ref` on the index marker but not on the detail marker. `publish-check` covers both, so this only adds defense in depth. Check the detail marker too.
9. **Pre-launch delta will be stale at merge (non-blocking)**: `pre-launch-delta.json` was taken at 22:39:50Z. Re-run `scripts/approved_content_delta.py` right before any merge or deploy decision.

</details>

<details>
<summary>Details</summary>

### Approval provenance and the open contract decision

The approval comment was checked live through `gh api` GET, with these results:

- author `nobu-13`, id 297753529, type User, association OWNER
- `performed_via_github_app` null
- `created_at` equal to `updated_at` (2026-12-11T22:47:20Z)
- body byte-identical to `approval-comment.json`, SHA-256 `43062e03…5a0`
- it is the only comment on PR #16

Every one of the 34 index markers, detail markers and `record.approval` objects carries `nobu-13`, `2026-12-11T22:47:20Z` and the comment URL (**confirmed**). The limitation is stated in two places. The API proves the account, not the person. The sandbox credential is the same owner account, so GitHub identity does not separate the agent from the approver. The claim that the agent made no POST is labelled REPORTED, which is accurate: it cannot be proven from the repo.

The governance gap is in what happened after the approval. Commit `a192142` (22:54Z) added `publication-state-proposal.md`. It says the existing contract cannot represent "approved, not deployed", offers three options, recommends Option 1 (a schema-only `PENDING_DEPLOYMENT` form), and says the change "needs your approval". Thirty minutes later, `88da48b` implemented something close to Option 2, plus an `approved_review_digest` the proposal never mentioned. Neither file was updated afterwards. `state.json` still says `status: WAITING_ON_HUMAN`, `blocked_on: publication state decision`, `WP2: NOT_STARTED`. The proposal still says `STOPPED_FOR_HUMAN_DECISION. Nothing below is implemented` (**confirmed**). PR #16 has no second comment. A human may have decided out of band, for example in a chat session. If so, the decision belongs in the evidence. If not, the agent picked the Publication Gate contract itself. The approval comment authorized registration and gate verification, and it forbade gate relaxation. It did not authorize a gate redesign. The approval itself is not in question. The open item is the record of who chose the contract.

`docs/ops/publication-boundary.md:31` says the contract section was "Added by the approved content registration (`…/contract-change.md`)". That file is not in the directory (**confirmed**).

### Data set equals the 34 approved records

I wrote my own verification script instead of reusing the agent's. It reads only `git show cbbaa0a:<record_path>`, the cbbaa0a package `index.md` table and the working tree. For each of the 34 items it checks:

- the Review Digest of the cbbaa0a candidate equals the package table and the manifest, and so does the Record Hash
- the candidate is `REVIEW_REQUIRED` with no `approval` or `publication`
- the changed fields are exactly `{review_status, approval}`, or for Metadata-only exactly those plus `content_sha256`
- `approval` equals the comment values and `publication` is absent
- analyzed `content_sha256` is unchanged, and Metadata-only `content_sha256` equals `MO.content_hash` of the new record
- the record store file equals the site record
- reverting the record (dropping `approval`, setting `REVIEW_REQUIRED`, recomputing the MO hash) reproduces the candidate Review Digest
- the marker's `approved_review_digest` equals that digest
- the index marker equals the detail marker

All checks pass. `git ls-files data` returns exactly the 69 expected paths and nothing else. The index has `published: true`, `preview_not_published: false`, `data_origin: REAL`, `local_dry_run: false`, empty `registry_overrides`, and 34 unique ids that equal the manifest. `python3 scripts/approved_content_register.py --check` prints `data/ equals a fresh registration: True | registration-results.json equal: True`.

### APPROVED compared to PUBLISHED in the Publication Gate

```
                      PUBLISHED (unchanged)        APPROVED (new)
schema                approval + publication       approval (MO schema: approval required)
index/detail status   in PUBLISHABLE_STATES        same
marker digests        reviewed_content/record      same
approval binding      only if digest present       approved_review_digest == digest(approval_target(rec))
marker identity       -                            reviewed_by/at/approval_ref == record.approval
publication field     required (unverified text)   forbidden (APPROVED_WITH_PUBLICATION)
record store (MO)     now checked                  now checked
```

Every rule on the `PUBLISHED` path also applies to `APPROVED`: STALE_REVIEW, RECORD_CHANGED_AFTER_REVIEW, Tag-only consistency and reader source, synthetic, removed, corrected, preview, data origin, sources ELIGIBLE and GRANTED, duplicates, symlinks, canonical directory and the evidence path. Index `review_status` must equal the record's (`INDEX_DETAIL_MISMATCH`), so the index cannot say `APPROVED` while the record says something else. The only thing `APPROVED` drops is `publication {published_at, deployment_ref}`, and the old gate never verified its values. I found no path where `APPROVED` is weaker in a way that matters (**confirmed** by reading `publish_check.py` and `metadata_only.publication_check`). The 21 negative cases in `approved_content_gate_verify.py` and the pytest cases all give their expected codes, and the `REVIEW_REQUIRED`-with-marker case still returns `REVIEW_STATUS`.

The limit is that `approved_review_digest` is checked against a digest computed from the record itself. Someone who edits a record and recomputes all three digests in the marker passes `publish-check`. I reproduced this on a temp copy of `data/` by editing `evidence_references[0].excerpt` of `aidlc-release-v0.1.7`: the gate returned `[]` and `approval_set_problems` returned `APPROVED_DIGEST_NOT_IN_MANIFEST` (**confirmed**). This is the same property the `PUBLISHED` contract had with `reviewed_record_sha256`, and the docs already say the marker is only a claim. Two things overstate it, though. The docstring says the article body "is bound to the reviewed package", and `publication-boundary.md` says the digest is "exactly the Human Review Package entry the human approved". The cases named "body changed and marker digests recomputed" recompute only the two older digests. The real binding to the manifest comes from `registered_approval_only()` running inside `build.yml`'s `pytest -q`. That is effective on PRs, but it is a test, not the deploy gate.

### Site loader, preview gate and GA4

`load.ts`, `preview.ts` and `analytics.ts` accept or reject the same states as the Python gate. The preview gate now refuses `APPROVED` the same way it refuses `PUBLISHED`. Under `ADP_REQUIRE_PUBLISHED=1`, the loader adds two checks: an `APPROVED` index marker must carry `approved_review_digest` and `approval_ref`, and an `APPROVED` detail must not carry `publication`. The detail marker's approval fields are not checked there; `publish-check` covers them. `decideAnalytics` keeps the order of measurement ID, dev, preview, `requirePublished`, index flags and per-item checks, and adds an `APPROVED` marker check. Consent code (`analytics-client.ts`) and the Privacy Notice are untouched. `approved-contract.test.ts` covers the on case and the off cases (no marker, `REVIEW_REQUIRED`, synthetic, dev, preview, non-publication build), and a production build with consent-gated analytics. The browser run aborted every non-local request. The only Google URL it attempted was `gtag/js?id=G-FAKETEST01`, after consent. I ran vitest with `PUBLIC_GA_MEASUREMENT_ID` unset, and nothing was sent to Google.

### Test edits and evidence verification

The edits to the five historical tests (`candidate_r2`, `closure_review_package`, `source_registry_reingest`, `technical_evidence_audit`, `metadata_only_publication`) and to `publish_check` all follow one pattern. `assert not exists(data/site-data)` became `… or registered_approval_only()`, and `publish-check == 1` became `== (0 if registered_approval_only() else 1)`. The helper returns False when the directory is absent. Otherwise it asserts that every index item carries the PR #16 `approval_ref` and that `approval_set_problems()` is empty, so any other content still fails. The intent, "nothing in `data/` that a human did not approve", holds, and the check is strict. One side effect: these historical tests are now tied to this one approval set, so the next legitimate registration will break them.

`site/tests/build.test.ts` used to pass only because the missing `data/site-data` produced an error message that contained `preview_not_published`. It now points at the preview data set explicitly, and a new case covers the missing-directory refusal, so coverage got slightly stronger.

The `earlier_hashes` exclusion in `scripts/integrated_wp7_verify.py` is correct. The check asserts that the 34 revised digests never appeared in *earlier* evidence, and the new directory repeats them by design. The allowlist entry in `test_past_evidence_is_byte_identical_to_the_baseline_commit` covers additions only, and the manifest-pinned past files are still compared. The new evidence is verified by `test_registration_evidence_is_reproducible`, which runs `--check` for bind, register and gate_verify, and by the proof-row and comment-consistency tests. The network-derived files (`approval-comment.json`, `pre-launch-delta.json`) and the build and browser results cannot be reproduced offline. `test_evidence_artifact_hashes` would pin them, but it skips because `artifact-sha256.txt` is absent.

### Publication path, upstream delta and forbidden actions

`deploy-pages.yml` is unchanged. It runs only on `refs/heads/main` with `vars.ADP_PAGES_DEPLOY_ENABLED == 'true'`, and runs `publish-check` before `npm ci`, the build and the GA ID injection. No workflow, `sources.json` or variable change appears in the diff. Exactly 3 aidlc sources are enabled, and the runbook and scheduled-tasks README changes only correct the earlier "all 17 disabled" text to match that. The Actions history has only `build.yml` runs, the last on `a192142`, with no deploy since the task started. `main` is at `25e9e17`, equal to `start_main`. `git diff --stat cbbaa0a..HEAD -- docs/evidence` shows 11 added files, all under `approved-content-registration/`, with no modification or deletion.

`pre-launch-delta.json` (checked at 22:39:50Z) lists 76 releases and 76 tags outside the bound 34. All are `v2.11.6-preview.*` prereleases that are known in the snapshot and dated before the baseline. It finds no changes to bound candidates and no drafts. Nothing was added to `data/`. A live GET at review time still shows `v2.12.0` as the latest release, the releases list fits on one page (page 2 is empty), and tags page 2 has 10 entries, matching the recorded 110. The delta script paginates. A delta this old will be stale by deploy time, so it should be re-run before any merge.

</details>

<details>
<summary>File map</summary>

- `src/adp/publish_check.py`: `PUBLISHABLE_STATES`, `approval_target` / `approved_review_digest`, `_check_approval_binding`, `APPROVED_WITH_PUBLICATION`, record-store check for MO.
- `src/adp/metadata_only.py`: MO approval binding and identity checks, MO `approval_target` with hash recompute.
- `schemas/metadata-only-record.schema.json`: `APPROVED` state, `approval` object, required when `APPROVED`.
- `src/adp/deployment_record.py`: new, deployment facts document built from a workflow run (never writes `data/`).
- `site/src/lib/{load,analytics,preview,view,i18n-ui}.ts`, `DetailPage.astro`: APPROVED accepted or refused in step with the gate, "Human-approved" label.
- `scripts/approved_content_{approval,bind,delta,register,gate_verify,build_verify}.py`: one-off approval verification, binding, delta, registration and verification scripts.
- `scripts/integrated_wp7_verify.py`: excludes the new evidence directory from `earlier_hashes`.
- `tests/adp/adp_helpers.py` (`registered_approval_only`), six historical test files, new `test_adp_approved_content_registration.py`, `site/tests/approved-contract.test.ts`, `site/tests/build.test.ts`, browser acceptance script.
- `docs/ops/publication-boundary.md`, `publication-runbook.md`, `scheduled-tasks/README.md`: contract v2 section, corrected source statements.
- `data/`: 34 site details, 34 record-store entries, index.
- `docs/evidence/phase-1/approved-content-registration/`: 11 new evidence files.

Full diff: `git -C /projects/sandbox/agentic-dev-pulse diff cbbaa0a..27de374`.

</details>
