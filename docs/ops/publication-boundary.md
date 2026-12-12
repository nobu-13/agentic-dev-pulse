# Publication boundary

Status: IMPLEMENTED_PENDING_HUMAN_REVIEW. Nothing is deployed. No Pages, Discussions or Scheduled Task is enabled. `data/` on the PR #16 branch holds 34 human-approved records (`APPROVED`), not merged.

## From collection to the published page (who does what)

Merge equals publication: the delivery Pull Request carries the exact files that land on `main`. Nothing else generates `data/site-data/`.

| # | Step | Command and actor | Output |
|---|---|---|---|
| 1 | Collect | `adp.cli plan --repo <o/n>` (Scheduled Task agent, read only) | `plan.json`; remote `main`, open PRs and branches are read, a read failure stops the run |
| 2 | Agentic analysis | `analyze-prepare --repo`, the Kiro agent writes `analysis-output/<id>.json`, `analyze-ingest --repo` | validated records under `<out>/run/updates/` (REVIEW_REQUIRED, AGENT_INFERENCE), preview `site-data/` |
| 3 | Quality Gate | inside `analyze-ingest`; `deliver` runs it again over the same records | PASS or REVIEW continues, BLOCK stops |
| 4 | PR delivery | `adp.cli deliver --repo <o/n>` (dry run) or `--execute` with `ADP_ENABLE_REMOTE_WRITES=1` (only after a human enabled it) | branch `adp/<id>/<hash8>` and one PR with three files: `data/updates/<id>/<hash8>/data.json`, `data/site-data/updates/<id>.json`, `data/site-data/index.json` (main's index plus this item). Draft state: `preview_not_published` true, `published` false, no `human_review` |
| 5 | Human review in the PR | the reviewer edits the branch (below), then runs `publish-check` on it | the marker with the digests, written by the reviewer only |
| 6 | Merge | a human, under branch protection | `main` holds the reviewed `data/` |
| 7 | Deploy | `deploy-pages.yml` (manual, `ADP_PAGES_DEPLOY_ENABLED`), `publish-check` then `npm run build` with `ADP_REQUIRE_PUBLISHED=1` | GitHub Pages (human action, not enabled) |
| 8 | UI | Astro site reads `../data/site-data` | ja/en, filters, detail with FACT, INFERENCE, UNKNOWN |

Reviewer edits in the PR branch (edit the same record in both places, `publish-check` rejects a difference with `RECORD_STORE_MISMATCH`):

1. `data/updates/<id>/<hash8>/data.json` and the `record` in `data/site-data/updates/<id>.json`: `review_status` `PUBLISHED`, plus `approval` (`approved_by`, `approved_at`, `approval_ref`) and `publication` (`published_at`, `deployment_ref`), as the schema requires.
2. Detail: `labels.preview_not_published` false. Index: `published` true and `preview_not_published` false (first publication), the item `review_status` `PUBLISHED`.
3. Add the same `human_review` marker to the index item and the detail (digests below, computed after the last edit).
4. `PYTHONPATH=src python3 -m adp.cli publish-check` on the PR branch must print PASSED. Merging a PR that skips these steps publishes nothing: `publish-check` fails closed and the deploy workflow stops before the build.

Tests: `tests/adp/test_adp_delivery_run.py` (`test_pr_content_becomes_publishable_only_after_the_human_edits_it`, the payload has no marker, a later edit is refused). Known gaps: no helper command writes the reviewer edits (they are manual on purpose; a helper that takes the reviewer name from the human is a possible follow-up); two open delivery PRs both change `index.json` and the second one conflicts when the first is merged (re-run after the merge); the real GitHub PR path has only run against fake remotes (NOT_EXECUTED).

## Publication contract v2: approval, registration, merge and deployment are separate facts

Added by the approved content registration (`docs/evidence/phase-1/approved-content-registration/contract-change.md`). The earlier `PUBLISHED` contract below is unchanged and still accepted.

| Fact | Where it is recorded | Changes an approval digest? |
|---|---|---|
| Human approval | `record.approval` {`approved_by`, `approved_at`, `approval_ref`} and the `human_review` marker on the index item and the detail | it is the approval |
| Registration as official data | the record in `data/updates/<id>/<hash8>/data.json` and `data/site-data/` with `review_status: APPROVED`, `publish-check` PASSED | no |
| Merge into `main` | git and the pull request | no |
| Deployment | the `deploy-pages.yml` Actions run and its `github-pages` deployment; optionally a deployment record built by `adp.deployment_record` from that run (suggested `docs/ops/deployments/<run_id>.json`) | no: it is never written into `data/` |

`review_status: APPROVED` is publishable (`publish-check`, `ADP_REQUIRE_PUBLISHED=1`, analytics enablement) only when every rule of the `PUBLISHED` path holds and, in addition:

- the record has `approval` (schema; Metadata-only schema gained the same field and the `APPROVED` state) and no `publication` (`APPROVED_WITH_PUBLICATION`): an approved record never claims a deployment;
- the marker carries `approval_ref`, and `reviewed_by`, `reviewed_at`, `approval_ref` equal `record.approval` (`APPROVAL_MARKER_MISMATCH`);
- the marker carries `approved_review_digest`, equal to `publish_check.approved_review_digest(record)` (Metadata-only: `metadata_only.approved_review_digest`): the Review Digest of the record with `review_status: REVIEW_REQUIRED` and without `approval` and `publication`, which for an unedited record equals the Review Digest of the Human Review Package entry the human approved (`APPROVAL_TARGET_MISMATCH`). A change of the article body or its evidence is refused when only `reviewed_record_sha256` is recomputed. It is not refused by `publish-check` when `approved_review_digest` is recomputed too: the marker stays a claim in a file. The binding to the approved package is `adp approval-check` (below), which `deploy-pages.yml` runs before the build and the artifact upload, and which CI runs offline on every PR through pytest.

### Deploy gate: approval-check

`PYTHONPATH=src python3 -m adp.cli approval-check --live` (module `adp.approval_check`) refuses the deployment unless every item of `data/site-data` is covered by a registered human approval:

- Registry `docs/approvals/registry.json` (one entry per approval comment): `approval_ref`, `comment_id`, `comment_body_sha256`, `approver_login`, `approved_at`, `approval_target_head`, `package_paths`, `manifest` and `manifest_sha256`, `expected_total`, `comment_must_contain`.
- The comment, read live from the GitHub REST API (`pull-requests: read`, nothing written): author is the registered approver with association OWNER, a User, not posted by an app; body SHA-256 equals the registry (an edit or a replacement is refused); time equals `approved_at`; the body names the target commit, `Total: <manifest size>` and the scope strings.
- The approval target commit, fetched by SHA when the checkout is shallow (`git fetch --depth=1 origin <sha>`); if it cannot be read the check fails closed. Each manifest item's record at that commit has the manifest's Review Digest, and that digest appears in the review package files at that commit.
- Each item: its marker `approval_ref` names a registered approval, the item is in that manifest, and the marker `approved_review_digest`, the reviewed form of the current record and the record at the approval target agree; `record.approval` equals the comment's author and time.

Not a fixed list: a later approval adds a registry entry and its manifest; withdrawn items may stay in a manifest. Codes: `APPROVAL_NOT_REGISTERED`, `NOT_IN_APPROVAL_MANIFEST`, `APPROVED_CONTENT_MISMATCH`, `APPROVAL_IDENTITY_MISMATCH`, `MANIFEST_MISSING`, `MANIFEST_HASH_MISMATCH`, `MANIFEST_DIGEST_MISMATCH`, `MANIFEST_COUNT`, `NOT_IN_REVIEW_PACKAGE`, `APPROVAL_TARGET_UNAVAILABLE`, `COMMENT_UNAVAILABLE`, `COMMENT_AUTHOR`, `COMMENT_BODY_CHANGED`, `COMMENT_TIME`, `COMMENT_SCOPE`, `COMMENT_REF_MISMATCH`, `APPROVAL_REGISTRY_UNREADABLE`. Tests: `tests/adp/test_adp_approval_check.py`.

Limits: whoever can merge a change to the registry, a manifest, `data/`, this check and the workflow together can defeat it; branch protection and the human PR review remain the authority. A forged approval needs a comment by the owner account, whose operator is not proven. The approval target commit must stay fetchable on GitHub (keep the branch or merge with a merge commit; GitHub also keeps `refs/pull/<n>/head`). Offline mode (CI, local) trusts the committed comment evidence instead of the API. No signature system is used.

`REVIEW_REQUIRED` is never publishable. For `PUBLISHED` items `approved_review_digest` is optional and verified when present. `index.published: true` keeps its existing meaning ("this data set is cleared for publication by the gate when it is on main"); it does not mean deployed. `ADP_REQUIRE_PUBLISHED=1` keeps its name and means "require officially publishable, human-approved data". The synthetic preview refuses `APPROVED` as it refuses `PUBLISHED`.

## Rule

The repository `data/` directory on `main` is the only canonical published source. Its site data lives in `data/site-data/` (`adp-site-data/v1`). Validation output, run directories and everything under `docs/evidence/` are never published. The site build default (`docs/evidence/.../site-data`) is a preview for local work only.

## Positive evidence

Publishability is decided by evidence that something is published, never by the absence of `preview_not_published`.

| Where | Required |
|---|---|
| `data/site-data/index.json` | `published: true`, `preview_not_published: false`, `data_origin: REAL` |
| each index item | `review_status: PUBLISHED`, `data_origin: REAL`, `human_review` with `decision: APPROVED`, `reviewed_by`, `reviewed_at`; not removed or corrected |
| each `updates/<id>.json` | record passes the v2 schema, `review_status: PUBLISHED` (schema then requires `approval` and `publication`), not synthetic, not removed, not corrected, `labels.preview_not_published: false`, `human_review` marker |
| sources of each record | registered, `ELIGIBLE`, `publication_permission.state` GRANTED |

The exporter (`sitedata.export_site_data`) always writes `published: false` and never writes `human_review`. Only a human-reviewed change to `data/` sets them. The only approval recorded so far is the PR #16 comment for 34 records (see the contract v2 section).

## What the human_review marker does and does not prove

A `human_review` marker is a JSON object in a file. The marker does not prove that a human approved the content: anyone who can commit to `data/` can write the same fields, and `publish-check` cannot tell who wrote them. The check only proves that the marker is well formed and bound to this exact content. The authority stays with the existing mechanism: `main` is the canonical source, changes reach `main` only through a pull request that a human approves under branch protection, and the Human Gate decides publication. No Trusted Anchor (signed approval) is built or planned in Phase 1. The PR #16 approval comment proves which GitHub account posted it and when, not which person used the account.

## Reviewed content equals published content

The marker carries two digests, written by the human reviewer's change and checked by `publish-check`:

| Field | Must equal | Catches |
|---|---|---|
| `reviewed_content_sha256` | `record.content_sha256` (existing field, hash of the normalized source content) | the source article was updated after review (re-review needed) |
| `reviewed_record_sha256` | `sha256(canonical_json(record))`, from `adp.publish_check.review_digest` | any edit of the record (title, summary, analysis, references) after review |

The index item marker and the detail marker must be identical, and the index item `title`, `summary`, `version`, `source_url` and `review_status` must equal the detail record. A mismatch yields `MARKER_MISMATCH`, `INDEX_DETAIL_MISMATCH`, `STALE_REVIEW` or `RECORD_CHANGED_AFTER_REVIEW`. To compute the digest after the final edit:
`PYTHONPATH=src python3 -c "import json,sys; from adp.publish_check import review_digest as d; print(d(json.load(open(sys.argv[1]))['record']))" data/site-data/updates/<id>.json`.
The site loader check (`ADP_REQUIRE_PUBLISHED`) does not verify the digests; `publish-check` runs first in the workflow and is authoritative. Corrected or removed records (`removed`, `corrected`, `correction`) are rejected, so a correction or deletion takes the item off the next publication.

## Withdrawing every published item

Wrong information must not stay on the deployed site just because the last article was withdrawn. Three states look alike ("nothing to show") and are kept apart by `publish-check`:

| State | Index | Result |
|---|---|---|
| 1. Before the first publication | `data/site-data/index.json` does not exist | `NO_PUBLISHED_INDEX`, fail closed (unchanged) |
| 2. Reviewed withdrawal of every published item | `items: []`, `withdrawn_all: true`, `withdrawal` block, no `updates/*.json` | accepted when every condition below holds |
| 3. Anything else with zero items, or malformed data | an empty index without `withdrawn_all`, an unreadable or wrong-schema index, a broken `withdrawal` | rejected (`EMPTY_INDEX`, `INDEX_UNREADABLE`, `INDEX_SCHEMA`, `WITHDRAWAL_*`) |

Conditions of state 2 (all checked by `publish_check._check_withdrawal`): `published: true`, `preview_not_published: false`, `data_origin: REAL`; `withdrawal.reason` and `withdrawn_at`; `withdrawal.previous_published_ids` (non-empty, unique) listing what was withdrawn; `withdrawal.withdrawals[]` with one `{update_id, reason, withdrawn_at}` per previous id; `withdrawal.human_review` with `decision: APPROVED`, `reviewed_by`, `reviewed_at` and `reviewed_index_sha256` equal to `publish_check.withdrawal_digest(index)` (the digest of the index without that one field, so a later edit is detected, `WITHDRAWAL_STALE_REVIEW`); with `--previous-index`, the previous ids equal the items of the currently deployed index. An index that lists items together with `withdrawn_all` is rejected (`WITHDRAWAL_WITH_ITEMS`). The marker is a claim in a file, like every `human_review` marker: it proves binding to this index, not who wrote it. Branch protection and the Human Gate stay the authority.

Draft helper (no marker is written): `PYTHONPATH=src python3 -c "import json,sys; from adp.publish_check import prepare_withdrawal as p; print(json.dumps(p(json.load(open('data/site-data/index.json')), 'REASON', '2030-01-01T00:00:00Z'), indent=2, ensure_ascii=False))"`. After the reviewer's last edit: `... from adp.publish_check import withdrawal_digest as d; print(d(json.load(open('data/site-data/index.json'))))` and write the value into `withdrawal.human_review.reviewed_index_sha256`.

Site and deploy: with `ADP_REQUIRE_PUBLISHED=1` the loader accepts zero items only for `withdrawn_all` with a reason, previous ids and a marker (the digest is checked by `publish-check`, which runs first). The home page then shows the withdrawn notice (en and ja) and no detail pages are built. `deploy-pages.yml` uploads the whole `site/dist`, so the deployment replaces the stale pages; the workflow itself needed no change. A later delivery PR that adds a new item drops `withdrawn_all` and `withdrawal` from the merged index. The `data/updates/<id>/<hash8>/data.json` records stay as the dedupe store. Not executed: a real deployment (NOT_EXECUTED). Tests: `tests/adp/test_adp_withdrawal.py`, `site/tests/build.test.ts`.

## Metadata-only items (facts only, no analysis)

`publish-check` also accepts an item whose `record_kind` is `METADATA_ONLY` (`adp.metadata_only`). Such an item is judged by its own rules (`publish_check._check_metadata_only`), never by the analyzed-record rules, which are unchanged. An item or detail that looks like a Metadata-only record (the index `record_kind`, the detail label `record_kind`, or a `metadata_only_record` key) is always routed there, so it cannot be admitted through the analyzed path.

| Condition | Where it is checked | Rejection code (prefix `MO_` when it comes from `metadata_only.publication_check`) |
|---|---|---|
| dedicated schema, no analysis content at any depth, `analysis_state: NOT_ANALYZED` | `metadata_only.validate_record` | `MO_SCHEMA`, `MO_ANALYSIS_CONTENT_PRESENT`, `MO_TREATED_AS_ANALYZED`, `MO_CONTENT_HASH` |
| permitted source: registered, `ELIGIBLE`, `publication_permission` GRANTED, belongs to the record's package | `metadata_only.gate_check` | `MO_UNKNOWN_SOURCE`, `MO_SOURCE_NOT_ELIGIBLE`, `MO_PUBLICATION_NOT_GRANTED`, `MO_SOURCE_PACKAGE_MISMATCH` |
| official source URL: https, host `github.com`, inside a repository of the registered source, naming this commit (`commit/<sha>`) or this version (`releases/tag/<version>`, `tree/<version>`) | `metadata_only.gate_check` | `MO_OFFICIAL_URL`, `MO_OFFICIAL_URL_VERSION_COMMIT` |
| the reason the version cannot be analyzed (`reason_not_analyzable`, code and detail) | schema | `MO_SCHEMA` |
| `review_status: PUBLISHED` | `metadata_only.publication_check` | `MO_REVIEW_STATUS`, index `REVIEW_STATUS` |
| human approval: an APPROVED marker (`reviewed_by`, `reviewed_at`) on index item and detail, identical | `publish_check` | `NO_HUMAN_REVIEW`, `MO_NO_HUMAN_REVIEW`, `MARKER_MISMATCH` |
| approval target hash: marker `reviewed_content_sha256` equals the record's publication hash (`metadata_only.content_hash`, which covers `review_status`) | `publication_check` | `MO_STALE_REVIEW` |
| accurate version and commit: the marker carries `reviewed_version` and `reviewed_commit_sha`, equal to the record | `publication_check` | `MO_VERSION_NOT_ATTESTED`, `MO_COMMIT_NOT_ATTESTED` |
| the index item, detail record and labels equal what the record produces (`site_item`, `site_detail`: fixed non-AI wording), no extra detail keys | `publish_check` | `MO_INDEX_DIFFERS_FROM_RECORD`, `MO_DETAIL_DIFFERS_FROM_RECORD`, `MO_DETAIL_EXTRA_KEYS`, `MO_RECORD_KIND`, `MO_NO_RECORD` |
| one published item per package and version (also across analyzed and Metadata-only items) | `publish_check` | `DUPLICATE_VERSION` |
| optional: `--inventory-snapshot PATH` cross-checks version, commit, classification, `github_release_exists` and the Release date against the inventory snapshot | `metadata_only.verify_against_snapshot` | `SNAPSHOT_*` |

The detail file for publication is `metadata_only.publication_detail(record, retrieved_at, human_review)`: the site detail plus `metadata_only_record` and `human_review`. It builds a file and approves nothing. Without `--inventory-snapshot`, the truth of version and commit rests on the reviewer's marker (`reviewed_version`, `reviewed_commit_sha`), which is a claim in a file like every marker. The seven committed candidates (v0.1.0 to v0.1.6) are `REVIEW_REQUIRED` without a marker, so `publish-check` rejects them (`tests/adp/test_adp_metadata_only_publication.py`).

Tag-only consistency (tightening only; nothing is relaxed): a Tag-only Metadata-only record must state `github_release_exists` false and an unknown date, and the site wording says that no GitHub Release exists. An analyzed Tag-only record must carry the same `release_classification` in the record, the index item and the detail labels, `github_release_exists` false, a null `published_date`, and must not be presented as a stable, prerelease or draft Release (`TAG_ONLY_INCONSISTENT`). Whether Tag-only items are shown at all remains a human decision.

## Commands

- `python3 -m adp.cli publish-check` checks the repository `data/` directory. Exit 1 lists every rejection. `--dir` must still resolve to the repository `data/`. A hidden test-only flag allows other directories for fixtures, and only takes effect when `ADP_TEST_ALLOW_ANY_DIR=1` is also set. An empty `items` list is rejected unless the index is a reviewed withdrawal of every published item (section "Withdrawing every published item"). `--previous-index PATH` (optional) names the index that is currently deployed; a withdrawal must then list exactly its items. The site loader's `ADP_REQUIRE_PUBLISHED=1` check is a secondary gate (markers and labels only); `publish-check` is authoritative for the source registry, canonical directory and symlinks. Paths under `docs/evidence` are rejected even with that flag.
- Site build: `ADP_REQUIRE_PUBLISHED=1` reads `../data/site-data` by default and fails unless the same positive evidence holds.

## Workflow `deploy-pages.yml`

- Trigger is `workflow_dispatch` only. Both jobs run only when `vars.ADP_PAGES_DEPLOY_ENABLED == 'true'` and `github.ref == 'refs/heads/main'`.
- `publish-check` runs before `npm run build`. The repository variable `ADP_SITE_DATA_DIR` is no longer used.
- No push or schedule trigger, no environment dump. Enabling Pages stays a human action (T4.7).

## Status labels

- Python tests (`tests/adp/test_adp_publish_check.py`) and site tests (`site/tests/build.test.ts`): VERIFIED by local runs.
- A real deployment, and the content of a future `data/site-data`: NOT_EXECUTED.
- `data/site-data` holds the 34 records approved in the PR #16 comment (`review_status: APPROVED`, registered 2026-12-11, not merged, not deployed); `publish-check` passes on the PR branch. Before that registration it did not exist and `publish-check` failed by design.

## Preview deployment is not publication

The SYNTHETIC preview (`deploy-preview-pages.yml`, runbook `docs/ops/pages-preview-runbook.md`) can show invented data on GitHub Pages for design and function acceptance. It is not publication. It never uses real data, never runs through `publish-check`, never sets `ADP_REQUIRE_PUBLISHED`, and the build refuses `ADP_PREVIEW_DEPLOY=1` together with `ADP_REQUIRE_PUBLISHED=1`. Every rule above stays unchanged: a real publication still needs the reviewed `data/` on `main`, `publish-check` PASSED and `deploy-pages.yml`. Both workflows share the concurrency group `pages`, so they never run at the same time.
