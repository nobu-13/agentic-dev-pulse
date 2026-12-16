# Operations and recovery runbook

Roles: the scheduled task creates PRs only. A human reviews and merges. Deployment follows the merge (when enabled). Every rollback is `git revert` through a reviewed PR.

Emergency stop for everything that publishes: set repository variable `ADP_AUTO_DEPLOY` to `disabled` (or delete it). To stop article creation, disable the Kiro Web scheduled task.

| Case | Where to check | Likely cause | Rerun | Fix | Emergency stop | Recovery |
|---|---|---|---|---|---|---|
| Scheduled task did not run or failed | Kiro Web task history; failure Issue the task opens | task disabled, auth expired, remote state unreadable (`FAILED_REMOTE_STATE`) | run the task manually with DELIVERY_MODE DRY_RUN first | renew auth, enable the task | disable the task | nothing was published; the next run detects the same targets |
| Generation failure (analysis output invalid) | task report, `analyze-ingest` exit code | schema or Quality Gate finding, source fetch problem | rerun the task; RESUME picks up the stored checkpoint | fix the input or leave the update pending | disable the task | no PR was created for the failed update |
| Quality Gate failure | `gate` output, PR checks | MUST_FIX finding in the record | rerun after the cause is fixed | edit nothing by hand in a merged article; open a new PR | none needed (blocked before merge) | the record stays a draft |
| PR creation failure | task report (`REFUSED_*`, `STOPPED_*`) | branch or PR exists, base moved, token scope | rerun after the human closes the old branch or PR | resolve the state named in the report | disable the task | no partial publication; the run state shows the stopped item |
| CI failure (`build` red) | Actions tab, job logs of `publication-check`, `python`, `site` | publish-check refusal, protected file edit, test failure, site build error | push a fix to the PR branch | fix the cause named in the log | do not merge | a red PR cannot publish (once the human made `python`, `publication-check` and `site` required checks; UNKNOWN today) |
| Deploy failure | Actions run `auto-deploy-pages`, jobs `build` and `deploy` | publish-check, site build, Pages permission, environment protection | re-run failed jobs, or dispatch `deploy-pages` | fix the named step | `ADP_AUTO_DEPLOY` not `enabled` | the previous site stays online (deploy-pages replaces the site only on success) |
| Wrong article published | the live page; the merged PR | a reviewer missed an error | none | open a PR that reverts the merge commit (`git revert -m 1 <sha>` for a merge commit) | `ADP_AUTO_DEPLOY` not `enabled` while the revert is prepared; merge the revert, then re-enable | the auto deploy publishes the revert; record the cause in the Issue |
| Duplicate article | `publish-check` code `DUPLICATE_UPDATE_ID` or `DUPLICATE_VERSION`; `run-state-decide` skip reasons | two PRs for one version, state lost | none | close the duplicate PR; if merged, revert it | disable the task | dedupe uses the committed run state and `data/`; verify after the revert |
| Source fetch failure | task report, `FAILED_REMOTE_STATE`, `verify-refs` output | GitHub API error, rate limit, source moved | rerun later | none in the repository; check the source registry if the source was removed | disable the task | nothing is published from a failed fetch |
| Smoke test red after deploy | `deploy-smoke FAILED` in the run | Pages propagation delay, base path error | rerun the job; open the site | revert the PR if the site is broken | `ADP_AUTO_DEPLOY` not `enabled` | revert and let the deploy publish it |

## Checks after any recovery

1. `PYTHONPATH=src python3 -m adp.cli publish-check --merge-context main` passes on `main`.
2. The live site lists the expected articles.
3. `docs/approvals/registry.json`, `docs/evidence/phase-0` and `phase-1`, and the approved records are unchanged (`publication-check` enforces this on every PR).

## Correcting an existing article

1. Create a branch from `main`. Prepare the corrected record: copy the published record, change the text, set `supersedes_content_sha256` to the published `content_sha256`, set a new `content_sha256` and add `source_metadata.content_revision` (`kind`, `finding_ids`). `scripts/apply_candidates_to_data.py` does this for the canonical candidate set of `docs/ops/phase-1.1-final-defect-closure/canonical-candidate-registry.json` (`--check` reports UPDATED, UNCHANGED and METADATA_ONLY counts and writes nothing when everything is applied). For a single hand-made correction, follow the same file layout: the new `data/updates/<id>/<newhash8>/data.json`, the detail `data/site-data/updates/<id>.json` and the item in `data/site-data/index.json`. The parent file stays.
2. Run `PYTHONPATH=src python3 -m adp.cli publish-check --dir data --merge-context pr --base-ref origin/main` and `python3 -m adp.cli approval-check`.
3. Open the PR. Do not claim an approval in the record or the PR text. The review and the merge are the approval.

### Update validator codes (`publish-check --base-ref`)

| Code | Meaning | Fix |
|---|---|---|
| `UPDATE_BASE_UNAVAILABLE` | the base ref is not in the checkout | fetch it (`git fetch origin main`) |
| `UPDATE_UNSUPPORTED` | metadata-only record | not updatable with the current schema |
| `UPDATE_IDENTITY_CHANGED` | update id, version, commit or source of the item changed | keep the identity |
| `UPDATE_STALE_PARENT` | the parent is not the record published on the base | rebase and chain on the current content hash |
| `UPDATE_PARENT_MISMATCH` | `supersedes_content_sha256` is not the base content hash | set it to the published hash |
| `UPDATE_PARENT_NOT_PUBLISHED` | `data/updates/<id>/<parent8>/data.json` is missing or differs on the base | restore the parent file |
| `UPDATE_NO_CONTENT_CHANGE` | only markers or hashes changed | change the reader-visible content or drop the edit |
| `UPDATE_NOT_MERGE_GATED` | no `PR_MERGE` marker | use the merge-gated marker |
| `UPDATE_REVISION_INFO` | `content_revision` with `kind` and `finding_ids` missing or invalid | add the reason |
| `UPDATE_RECORD_STORE` | `data/updates` record missing or different from the record | write both files from one source |
| `UPDATE_QUALITY_GATE` | the Candidate Gate BLOCKs the new record | fix the named code |

`approval-check` reports `REGISTERED_ITEM_RELABELLED` when an already registered item gets a merge marker without a valid `supersedes` chain, and `SITE_DATA_NOT_FROM_RECORD` when the index or labels of a merge-gated item differ from its record.

## Candidate Build (review build of the candidates)

`python3 scripts/phase1_1_review_build.py --out <empty dir outside the repository>` builds a preview of the registry canonical candidates (34 articles: 27 technical candidates, 7 metadata-only from the published data; v0.1.8 is the final-release text). Add `--data-only` to export the site data and skip `npm run build`, `--keep` to keep a temporary output. `--candidates-dir DIR` reads `DIR/*/record.candidate.json` instead (used by the vitest rendering tests with the fixed WP9 set). The output is never published and is not a Pages artifact. The official build (`ADP_REQUIRE_PUBLISHED=1`, `data/site-data`) does not read candidates.

## PR review and merge

A human reviews the diff of the changed articles (EN and JA against the cited source), the three CI jobs and the Candidate Build. A human merges into `main`. The agent never merges. Review notes to hand to the human and the Kiro Crew:

- Three JA claims quote English product messages verbatim inside 「」: v2.11.1, v2.11.2 and v2.12.0. Decide whether the quote may stay in English.
- The aws_impact check reports REVIEW warnings (not BLOCK): v2.11.1 (aws-developer-impact-1) and v2.11.2 (aws-developer-impact-2, compatibility-2, how-to-use-4). The claims are declared DIRECT while the text reads as context.

## First publication check

After the first merge with `ADP_AUTO_DEPLOY` enabled: open the Actions run `auto-deploy-pages` and read the smoke test result. Open the live site in EN and JA and compare one updated article (for example v0.1.8) with the merged text. Confirm that GA4 is absent (`PUBLIC_GA_MEASUREMENT_ID` unset). Record the result in the PR.

## Rolling back a wrong article update

- Option 1, revert PR: `git revert -m 1 <merge sha>` through a reviewed PR restores the parent detail and index. The revert also deletes the new `data/updates/<id>/<newhash8>/data.json`, and the protected-history step of `build.yml` refuses D on `data/updates` (`git diff --diff-filter=MDRT`). So a plain revert of an update PR is expected to fail that step. It works only if the human first decides on an explicit exception. On local synthetic data the revert of an update merge was measured: the protected-history command lists `data/updates/<id>/<newhash8>/data.json`, so `build.yml` would fail, and `publish-check --base-ref` also reports `UPDATE_STALE_PARENT` for the restored detail.
- Option 2, new chained update (recommended): prepare a new record whose `supersedes_content_sha256` is the content hash of the wrong update (the currently published revision) and whose text is the corrected or the previous text. It passes `publish-check --base-ref` like any update, adds only files under `data/updates`, and keeps the whole history. Review and merge it like any update.
- Measured on local synthetic data (no production article touched): update A merged, update B still on the old parent is rejected against the latest base (`UPDATE_STALE_PARENT`), B chained on A is accepted, and a recovery update C chained on the current revision passes `publish-check --base-ref`, keeps every earlier `data/updates` revision (4 of 4), adds only new files, and an official-mode build shows the recovered text and none of the wrong text. No rollback tool was added.
- A wrong NEW article (not an update) is still rolled back with a revert PR, as in the table above.
