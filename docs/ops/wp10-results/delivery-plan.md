# WP10 delivery plan: 275 DONE Kiro records in 11 reviewable Draft PRs

Status: plan and DRY RUN only. Nothing was pushed, no branch or PR was created, `--execute` was not used. The machine readable list (group, count, branch, archive dirs, update ids) is `docs/ops/wp10-results/delivery-groups.json`. No source text is in this file.

## 1. What the code does (constraints resolved)

Read from `src/adp/delivery.py`, `src/adp/delivery_run.py`, `src/adp/cli.py` (`_deliver`), `src/adp/kiro_cli.py` (`deliver_guard`, `plan_binding_problems`), `src/adp/trust.py` (`evaluate_delivery_gate`).

| Question | Answer from the code |
|---|---|
| One run directory per run? | `deliver --out DIR` read ONE restored archive (`ingest-summary.json` `accepted`). The 41 archives hold 1 to 20 records each, so one PR per archive would give about 40 PRs of 1 to 20 records. |
| Can `--update-id` select across archives? | No. `--update-id` only selects among the accepted records of the one `--out`. Change made now: `--also-out DIR` (repeatable, only with `--batch`, package kiro). The accepted records of the extra directories join the batch. Details in section 2. |
| Branch | `adp/batch-<n>/<hash8>`, a pure function of the sorted `update_id/content8` members (`delivery.batch_branch_name`). The same member set always gives the same branch, whatever the main state is. Rerunning a delivery whose branch exists is `STOPPED_BRANCH_EXISTS` (PENDING), never a second PR. |
| Several open PRs? | Not possible. `run_delivery` carries every delivery over (`CARRIED_OVER`, `SHARED_INDEX_OPEN_PR`, overall `PENDING`, exit 0, nothing written) while ANY other `adp/` branch has an open PR. Every PR rewrites the shared `data/site-data/index.json`, so the PRs are strictly sequential: one open batch PR at a time. |
| Conflicts on `index.json`? | None, because only one PR is open at a time and `build_files` reads the index of main at delivery time (`read_main_file("data/site-data/index.json")`) and adds the members to it. A PR created after the merge of the previous one is built on the new main index. No rebase and no regeneration of archives is needed. |
| Re-run needed after each merge? | Yes, one fresh `deliver` run per group (dry run, then `--execute`). The restored archives stay the same. The previous merge changes the index and the `published` set that the run reads. |
| Main tip check | `base_tip` is read from remote main at the start of the command and compared again just before the write. A moved main gives `STOPPED_BASE_MOVED` for every member and writes nothing. For `--execute` the Delivery Gate (`trust.evaluate_delivery_gate`, Runtime Gate) also needs the LOCAL checkout to be at the remote main tip (`HEAD_NOT_REMOTE_MAIN_TIP`), clean, and with code integrity. After each merge: `git fetch origin && git checkout main && git pull --ff-only`, then run the next group from that checkout. |
| Delivery Gate flags | `--execute`, `ADP_ENABLE_REMOTE_WRITES=1`, `--expect-dual`. There is no extra human flag on `deliver`. The Kiro contract also needs `--state-keys-plan` and, for a manual run, `--manual-run`. `--i-am-a-human-starting-a-historical-backfill` belongs to `backfill-run`, `backfill-complete` and `kiro-run --backfill-work-dir`, not to `deliver`. |
| All or nothing | One refused record (`REFUSED_RECORD`, others `NOT_ATTEMPTED`) delivers nothing. |
| Closed unmerged PR | The branch stays (orphan branch). A rerun gives `STOPPED_BRANCH_EXISTS` until a human deletes the branch. Not tried. |
| Run state files in the PR | `--state-dir evidence/runs` adds `evidence/runs/kiro/<id>/<hash8>/*` of every member. They must be in the checkout (they are committed on the feature branch, so they exist on main once PR #18 is merged). |

## 2. Code change made for this plan (minimal, tests in tests/adp)

`--also-out DIR` of `adp.cli deliver` and `extra_dirs` of `adp.delivery_run.run_delivery`.

- Only with `--batch` and package kiro. Otherwise `ALSO_OUT_NEEDS_BATCH` (CLI, exit 2) or `EXTRA_OUT_NEEDS_BATCH` (function).
- Each accepted record is checked against the directory that holds it: `record_problems`, dual evidence, prompt contract stamp, Kiro plan binding (`deliver_guard` checks `--out` and every `--also-out` against the one `--state-keys-plan`; the plans of all archives hold the same 492 candidates and hashes, except the excluded file candidate `kiro-file-readme.md`).
- An id accepted in several directories is delivered from the LAST directory given. This is how a `*-f4rev` revision archive supersedes the original archive. The result file lists `superseded_ids`.
- The Candidate Gate runs once over a temporary union of the SELECTED records only: `run/updates`, `prepare-summary.json` and `run/plan.json` of `--out`, with the candidate of each selected id taken from the plan of its own directory (decision NEW), every other NEW candidate set back to PENDING, counts recomputed, `limits.this_run` set to the selected ids and `effective_session_cap` raised to the size of the selection (each directory was analysed under its own cap; a delivery is not a session). Unselected records are left out because one that is already on main would only add a dedupe finding.
- Gate binding, already-on-main check, open-PR carry-over, main tip, read-back and post-check are the unchanged single-update code paths.
- The first directory (`--out`) supplies `prepare-summary.json` (division report) and `plan.json`. It must be a directory whose report covers the whole union (the Quality Gate check `completeness.failed` is BLOCK otherwise). `delivery-groups.json` lists it first. For `blog` the first directory must be `blog-sdm`: the reports of `s22-blocked` and `s23-blocked` did not cover two blog ids of the union.
- Tests: `tests/adp/test_adp_batch_delivery.py` (`test_extra_dirs_*`, `test_cli_refuses_also_out_*`), SimulatedRemote only.

This change must be on the main checkout the deliveries run from (it is in the PR #18 branch). The canary does not need it.

## 3. PR groups and DRY RUN results

Dry run: real read access (`GhApiClient`, `GhApiRemote` reads, main tip), no write. Gate verdict REVIEW for every group (as expected: every record is REVIEW_REQUIRED). Date of the dry runs: 2026-12-20, remote main `c9d9ba6`. Merge order is the order of the table.

| Order | Group | Records | Branch | Archive dirs (first = `--out`, rest = `--also-out`) | Dry run |
|---|---|---|---|---|---|
| 1 | canary: mobile 3 + extensions 6 | 9 | `adp/batch-9/d48f99cd` | `s18` (no `--also-out`, no `--update-id`) | DRY_RUN_OK |
| 2 | blog | 15 | `adp/batch-15/31f6e4f8` | `blog-sdm`, `s22-blocked`, `s23-blocked`, `s23b-r1`, `s22b-r2` | DRY_RUN_OK |
| 3 | web | 27 | `adp/batch-27/6fe27ef2` | `s14`, `s03`, `batch2`, `batch1` | DRY_RUN_OK |
| 4 | general | 29 | `adp/batch-29/0049e8e8` | `s16`, `s17`, `r02` | DRY_RUN_OK |
| 5 | crew (1 kiro.dev entry + 25 tags) | 26 | `adp/batch-26/2d064b92` | `s19`, `s20`, `s24`, `r01`, `r03`, `batch1`, `r04`, `tag-v0150`, `v0.16.0`, `batch2-f4rev`, `r01-f4rev`, `tag-v0160-r2` | DRY_RUN_OK |
| 6 | models-1 | 22 | `adp/batch-22/38e8d075` | `s04`, `batch2c` | DRY_RUN_OK |
| 7 | models-2 | 20 | `adp/batch-20/89c03c05` | `s15`, `s15-f4rev` | DRY_RUN_OK |
| 8 | ide-1 | 28 | `adp/batch-28/df3e3252` | `s10`, `s02`, `r01`, `r02`, `batch1`, `batch2-f4rev`, `s02-f4rev` | DRY_RUN_OK |
| 9 | ide-2 | 27 | `adp/batch-27/324db2ed` | `s12`, `s13`, `s11`, `s11-f4rev`, `s12-f4rev` | DRY_RUN_OK |
| 10 | cli-1 | 39 | `adp/batch-39/0274a4eb` | `s05`, `s06`, `s01`, `batch2`, `r01`, `batch1`, `s06-f4rev` | DRY_RUN_OK |
| 11 | cli-2 | 33 | `adp/batch-33/66a0da90` | `s07`, `s09`, `s08` | DRY_RUN_OK |

Total 275 records, each id in exactly one group (checked). Models 42 = 22 + 20, IDE 55 = 28 + 27, CLI 72 = 39 + 33. Every PR is 9 to 39 records, split along archive boundaries so that an original archive and its `*-f4rev` archive stay in one PR.

Why this order: the canary is the smallest and exercises the real `GhApiRemote` write path (branch, files, Draft PR, read-back, post-check) with a plain `--batch` of one directory. Blog is small and has the most Human Gate attention (15 articles from kiro.dev blog posts). The larger categories follow, CLI last because it is the largest.

Records with an archive copy that differs from the committed run state record only in `retrieved_at`: 28 (13 general records of `s17`, 12 blog records of `s22-blocked` and `s23-blocked`, 3 tags of `s24`). Checked: every other field is equal, so `content_sha256` and the analysis digest are equal too. The PR record carries the archive value, the PR state files under `evidence/runs` carry the later value. `model-cascade` uses `s23b-r1`, which is byte-equal to its run state.

## 4. Restore and deliver commands

Private repository `/projects/sandbox/adp-private`, branch `wp10-kiro-artifacts`. Archives: `kiro-backfill/wp10/<dir>/analysis-archive.tar.gz`. Each holds `analyze/`, `kiro-plan.json`, `manifests/`, `kiro-run-state.json` (top level of the tar).

```
PRIV=/projects/sandbox/adp-private/kiro-backfill/wp10
R=/projects/sandbox/wp10-delivery-restore        # scratch, holds raw text, delete when done
for d in s18 s24; do mkdir -p $R/$d && tar xzf $PRIV/$d/analysis-archive.tar.gz -C $R/$d; done
```

Which archive supersedes which: for the ids revised in WP10 (FEAT-004) the archives `s02-f4rev`, `s06-f4rev`, `batch2-f4rev`, `r01-f4rev`, `s11-f4rev`, `s12-f4rev`, `s15-f4rev` supersede the same ids in `s02`, `s06`, `batch2`, `r01`, `s11`, `s12`, `s15`. They are listed after the original in `--also-out` (or alone as the source of the id). `tag-v0150`, `blog-sdm` and `s23b-r1` hold one record each (v0.15.0 with the INPUT_BUDGET tail, `model-cascade` and `small-decision-models`). `s22-blocked` and `s23-blocked` hold the accepted blog records of the two blog batches whose other items were BLOCKed. `s22b-r1-pending` holds the refused hidden-defect-benchmarks analysis and is NOT delivered (superseded by `s22b-r2`, the WP11 revision with a summary under 1000 chars, one record, listed last in the blog group). `tag-v0160-r2` holds the WP11 revision of `kiro-tag-v0.16.0` (7 copied claims paraphrased) and supersedes `v0.16.0` in the crew group (`superseded_ids` of the result lists it; `_union_plan` takes the candidate of the directory that delivers the id, test `test_union_plan_takes_the_candidate_of_the_directory_that_delivers_the_id`). The branch name does not change for the revised v0.16.0 because it is derived from the pinned input hash, not from the revision. The mapping from id to archive was built by comparing each archive record with `evidence/runs/kiro/<id>/<hash8>/record.json`.

### Canary (group 1), dry run, exact command

```
cd /projects/sandbox/agentic-dev-pulse
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src
python3 -m adp.cli deliver --package kiro --batch --out $R/s18/analyze \
  --repo nobu-13/agentic-dev-pulse --manual-run --expect-dual \
  --state-keys-plan $R/s24/kiro-plan.json --state-dir evidence/runs
```

Expected: `package=kiro mode=DRY_RUN delivery=DRY_RUN_OK gate=REVIEW results=9`, branch `adp/batch-9/d48f99cd`, exit 0.

### Any other group

The tool `deliver_group.sh` (private repository `kiro-backfill/wp10/tools/`, copy in `/projects/sandbox/wp10-step2-tools/`) restores the archives of the group and builds the command from `delivery-groups.json`: `deliver_group.sh GROUP dry` or `deliver_group.sh GROUP execute`. The command it runs is, for group 3 (`web`):

```
python3 -m adp.cli deliver --package kiro --batch --repo nobu-13/agentic-dev-pulse --manual-run --expect-dual --state-dir evidence/runs \
  --out $R/s14/analyze --also-out $R/s03/analyze --also-out $R/batch2/analyze --also-out $R/batch1/analyze \
  --state-keys-plan $R/s24/kiro-plan.json  --update-id <id 1> ... --update-id <id 27>
```

`--update-id` lists every id of the group (from `delivery-groups.json`), because a directory such as `batch1` or `r01` also holds ids of other categories. A dry run takes 3 to 4 minutes (many GitHub reads). A single `REMOTE_READ_FAILED` happened once (group 5); rerun.

### Execute (after the human gives the go)

```
export ADP_ENABLE_REMOTE_WRITES=1
deliver_group.sh canary execute      # same command plus --execute
```

The output must show `delivery=DELIVERED` and a PR URL. The PR is a Draft with the PR_MERGE marker for every record. Check with `gh api repos/nobu-13/agentic-dev-pulse/pulls/<n>` (draft true, head `adp/batch-9/d48f99cd`) and the changed files (3 per record: `data/updates/<id>/<hash8>/data.json`, `data/site-data/updates/<id>.json`, run state files under `evidence/runs/kiro/<id>/<hash8>/`, plus the shared `data/site-data/index.json`).

## 5. Sequence for one PR (repeat for groups 1 to 11)

1. `git fetch origin && git checkout main && git pull --ff-only` (local HEAD equals remote main tip; required by the Delivery Gate).
2. `deliver_group.sh GROUP dry` must print DRY_RUN_OK (after a merge it re-reads main, the new index and `published`). Any `PENDING` with `CARRIED_OVER` means another `adp/` PR is still open: stop.
3. `deliver_group.sh GROUP execute` with `ADP_ENABLE_REMOTE_WRITES=1`. One Draft PR.
4. Human Gate: review and merge the PR (the merge is the approval of ALL records in it; to drop one record, see the PR body). CI must pass.
5. Next group.

If main moved between the dry run and the write, the run stops with `STOPPED_BASE_MOVED` and writes nothing: repeat from step 1. If a PR is closed without merge, delete its branch before a rerun.

## 6. After the merge of PR #18: compatibility checks

PR #18 (`feat/phase2-kiro-information-pipeline` into `main`) is open. `origin/main` (`c9d9ba6`) is an ancestor of the branch, so a plain merge does not bring in other code. If the merge commit or a later main commit changes prompts, contracts or the Kiro pipeline, run these before the first delivery:

```
cd <checkout of main after the merge>
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src
python3 - <<'PY'
from adp import kiro_dryrun as D, generator_contracts as G
print(D.PROMPT_GENERATION)                       # expected: adp-kiro-analysis/v1|adp-kiro-analysis-input/v1|prompt-contract-v3-u
print(G.current_prompt_contract()["generation"]) # expected: prompt-contract-v3-u
PY
python3 -m adp.cli run-state-verify --package kiro --state-root evidence/runs     # PASSED for 275 items
python3 -m pytest -q tests/adp                                                   # all of it
python3 -m pytest -q tests/adp/test_adp_kiro_generation.py tests/adp/test_adp_scheduled_definition_generations.py \
  tests/adp/test_adp_prompt_contract_applicability.py tests/adp/test_adp_revision_contract.py tests/adp/test_adp_wp8a_title_prompt_contract.py \
  tests/adp/test_adp_wp8b_scheduled_params.py tests/adp/test_adp_kiro_cli_run.py tests/adp/test_adp_batch_delivery.py
deliver_group.sh canary dry                                                       # DRY_RUN_OK
```

How each failure shows up:

- `PROMPT_CONTRACT_STALE` or `GC.ContractError` on any `deliver` (also dry run): the current generation is not intact. Stop.
- `ANALYSIS_PROMPT_GENERATION_STALE:<id>` (`plan_binding_problems`, reported as `KIRO_DELIVERY_CONTRACT`): the generation of the records (`kiro-target/<id>.json` `prompt_generation`, now `adp-kiro-analysis/v1|adp-kiro-analysis-input/v1|prompt-contract-v3-u`) differs from the current one. The records must then be re-analysed under the new generation (`run-state-decide`, section 6 of `docs/ops/wp9-wp10-resume.md`); delivering them is refused by design.
- `PROMPT_CONTRACT_STAMP` (`record_problems`): the stamp of a record is unknown, older or altered.
- `RECORD_HASH_IS_NOT_THE_ORIGIN:<id>`, `NOT_IN_PLAN:<id>`, `ANALYSIS_NOT_FOR_THIS_PLAN:<id>`: the shared plan (`s24/kiro-plan.json`, 492 candidates) no longer matches the records. Rebuild the plan with `plan --package kiro --manual-run` and compare the candidate hashes with `delivery-groups.json` ids.
- `STATE_*` reason codes: `evidence/runs/kiro/<id>/<hash8>` is incomplete or inconsistent; `run-state-verify` shows which.

The full test run on this branch before the plan: see section 12 of `docs/ops/wp9-wp10-resume.md`.

## 7. Not covered

- The 217 SKIPPED items are not in any PR. `kiro-blog-hidden-defect-benchmarks` is DONE since WP11 (extra Integration revision approved by the owner on 2026-12-20) and is in the blog group.
- `kiro-tag-v0.15.0` (unanalyzed disclosed range, lines 408-548) is in group 5 and needs an explicit look by the reviewer. `kiro-tag-v0.16.0` no longer copies CHANGELOG sentences over 200 chars (WP11 revision, `tag-v0160-r2`).
- Blog scope wording: `scope-policy.json` and `scope-declaration.json` still list the `blog` division as `declared_unsupported` NOT_YET_BUILT (no approved window, the feed is LIMITED). This stays true after the blog PR merges: the posts are published, the division is still not a complete scope. Change the wording only if the owner approves a blog scope window.
- Nothing was merged or executed. The real write path (`GhApiRemote` write, Delivery Gate) is first exercised by the canary.
