# WP9/WP10 resume: deliver Kiro `kiro-tag-v0.16.0` without re-analysis

Status: the Pilot 2 (run c, revision R1) analysis of `kiro-tag-v0.16.0` is persisted in the existing committed run-state store. No new store or ledger was added.

## What is persisted

`evidence/runs/kiro/kiro-tag-v0.16.0/65f28d9e/` (`65f28d9e` is the first 8 hex digits of the candidate content hash `65f28d9e199bea0e6bff43a03f2e32e56e4ae5163f814a743aebc20dec6155a5`). It was copied unchanged from `state-r1` of the Pilot 2 run (the output of `run-state-persist`, stage `INGESTED`, `human_approved: false`) and checked offline:

```
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python3 -m adp.cli run-state-verify --package kiro --state-root evidence/runs
```

Files: `input-manifest.json`, `agent-A-output.json`, `agent-B-output.json`, `integration-output.json` (revision 1), `record.json`, `gate-result.json`, `review-digest.json`, `state.json`. The record is REVIEW_REQUIRED; the Candidate Gate verdict is REVIEW (no BLOCK). Nothing here is a human approval.

## Why delivery was not executed

`deliver --execute` was refused once with `DELIVERY_GATE_BLOCKED HEAD_NOT_REMOTE_MAIN_TIP` because the branch HEAD is not the remote main tip. Nothing was written. Delivery can run only from a checkout whose HEAD is `origin/main`, so it has to wait until the branch is merged.

## Resume after the branch is merged: restore and deliver

The ingest output directory cannot be rebuilt for every entry (a kiro.dev web entry has no `manifest-rebuild`), so the files `deliver` needs are kept as one compact archive per set (no model call, no re-analysis, no absolute paths inside). The archives contain raw source text, so they are NOT in this public repository. They are stored only in the private repository `nobu-13/agentic-dev-pulse-private` under `kiro-backfill/wp10/` (branch `wp10-kiro-artifacts`, see its `README.md`). Fetch them from there first (access to that private repository is required):

| Set | Archive in the private repo (tar.gz, reproducible) | Run states (committed here) |
|---|---|---|
| v0.16.0 | `kiro-backfill/wp10/v0.16.0/analysis-archive.tar.gz` (about 290 KB) | `evidence/runs/kiro/kiro-tag-v0.16.0/65f28d9e` |
| batch 1 (cli-3-13, ide-1-7-54, web autonomous agent, tag v0.11.1) | `kiro-backfill/wp10/batch1/analysis-archive.tar.gz` (about 340 KB) | `evidence/runs/kiro/<update id>/<origin8>` for 7a9de846, 477a8f57, 44e21488, 511c26da |
| batch 2b (cli-3-11, cli-3-12, ide-1-7-43, web approve-for-me, web cloud-configuration, tags v0.14.1 and v0.14.3) | `kiro-backfill/wp10/batch2/analysis-archive.tar.gz` (about 490 KB) | fb194915, b593eb84, c47afcc0, 72305a8d, 1d48935a, 0bae2d86, a84ad2b5 |
| batch 2c (Models: claude-haiku-5-5, claude-fable-5-1-for-enterprise) | `kiro-backfill/wp10/batch2c/analysis-archive.tar.gz` (about 165 KB; `analyze/prepare-summary.json.orig` is the file before the divisions refresh) | 088e2414, 0562f236 |

Archive content: `analyze/` (analysis-input, analysis-output-a/b, integration-input/output, dual-final, gate-result, dual-run-manifest, manifests, kiro-target, prepare/ingest summaries, run/, site-data), `kiro-plan.json`, `manifests/`, `kiro-run-state.json`. `analyze/analysis-input/*.json` inside contain the kiro.dev entry page text and Crew CHANGELOG sections (raw source text). See section 1a.

Prerequisites: a clone whose HEAD is `origin/main` (otherwise `DELIVERY_GATE_BLOCKED HEAD_NOT_REMOTE_MAIN_TIP`), the branch with these files merged, a clone of the private repository `nobu-13/agentic-dev-pulse-private` (`$PRIV`) for the archives, GitHub access through the existing wrapper (`GitHubSourceClient`), a work directory outside the repo.

```
cd <clone at origin/main>
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src
python3 -m adp.cli run-state-verify --package kiro --state-root evidence/runs    # PASSED, 5 items
SET=batch1            # or v0.16.0
D=$(mktemp -d)        # scratch work directory
PRIV=<clone of nobu-13/agentic-dev-pulse-private, branch wp10-kiro-artifacts or its merge>
tar xzf $PRIV/kiro-backfill/wp10/$SET/analysis-archive.tar.gz -C $D
# dry run first (read-only, about 2.5 minutes because of the published-state reads)
python3 -m adp.cli deliver --package kiro --out $D/analyze --repo nobu-13/agentic-dev-pulse --manual-run --expect-dual \
  --state-keys-plan $D/kiro-plan.json --state-dir evidence/runs
# real delivery: one Draft PR per run
ADP_ENABLE_REMOTE_WRITES=1 python3 -m adp.cli deliver --package kiro --out $D/analyze --repo nobu-13/agentic-dev-pulse --manual-run --expect-dual \
  --state-keys-plan $D/kiro-plan.json --state-dir evidence/runs --execute
```

`deliver` creates at most one Draft PR per run (`SHARED_INDEX_ONE_PER_RUN`: all articles change `data/site-data/index.json`). In batch 1 the first accepted update (sorted order, `kiro-changelog-cli-3-13`) gets the PR and the other three come back `CARRIED_OVER`. Batch 2b and 2c behave the same (2b: `kiro-changelog-cli-3-11` first; 2c: `kiro-changelog-models-claude-fable-5-1-for-enterprise` first, haiku `CARRIED_OVER`). Delivering N articles needs N runs: merge the Draft PR (human review), update the clone to the new `origin/main`, restore again into a fresh `$D` and run the same command; the published-state read then sees the merged article. That second run is expected, not yet observed. Stop on any exit other than 0, any `STOP_STATE_STALE` or any REFUSED item. The Human gate and the Publication Gate are unchanged.

### Backfill DONE is not delivered

In `backfill-state.json` DONE means analysed and ingested (run state verified, gate not BLOCK). The state has no delivered status and the machinery cannot tell delivered from not delivered: delivery is visible only as a Draft PR and, after the merge, as `data/updates/<update id>/` on main. `backfill-status` now prints `done_means` with this wording (`backfill_kiro.DONE_MEANS`). Current state (`docs/ops/wp10-results/backfill-status.json`): 14 DONE (v0.16.0, v0.11.1, cli-3-13, ide-1-7-54, web autonomous agent, plus the 7 of batch 2b and the 2 Models items of batch 2c), 1 PREPARED (`kiro-changelog-ide-1-7-25`, DUAL_REFUSED, see section 8), 272 PENDING, 205 SKIPPED, 0 FAILED; none delivered.

## Verification status

- `run-state-verify` on `evidence/runs`: PASSED.
- Restore recipe checked in this sandbox (2026-12-19): both archives were extracted into a scratch directory and `deliver` DRY_RUN returned `DRY_RUN_OK`, gate REVIEW (batch 1: 1 DRY_RUN_OK and 3 CARRIED_OVER; v0.16.0: DRY_RUN_OK, branch `adp/kiro-tag-v0.16.0/65f28d9e`). The earlier `BAD_REPO_OR_REF` read failure did not recur. The Pilot 2 dry run itself (state-dir `state-r1`, same bytes) was `DRY_RUN_OK`, branch `adp/kiro-tag-v0.16.0/65f28d9e`, 11 files.

# WP10: coverage backfill (FEAT-003)

State of 2026-12-19. Nothing here publishes anything, registers a Scheduled Task or changes the Human gate. Python calls no model.

## 1. What was added

| Item | Where |
|---|---|
| Per-entry `.md` pages of kiro.dev entries are fetchable evidence (registry field `entry_pages`: one https prefix per source, `.md` only, no query or fragment, one GET each through the same `NetTransport`, Permission Gate, request budget and 403/429 stop; at most 25 pages per process) | `sources.json` (six kiro.dev sources), `net_transport.NetTransport(entry_prefixes=...)`, `kiro_cli.TransportClient`, `kiro_web.KiroWebAdapter.fetch_entry`, `kiro_web.build_entry_input`, `agentic.prepare` |
| Input Bundle of an entry: the page lines are `changelog_section` (source_kind WEB, locator `ENTRY.md:...`, no commit), `e2` is a pipeline status line (`web-entry-metadata:status-and-date`, never a quote), record `source_type` `changelog_page` or `blog_post`, evidence `source_kind` WEB | `kiro_web.build_entry_input`, `agentic.evidence_index` |
| Kiro backfill: inventory, state, batch, completion on the existing machinery | `backfill_kiro.py`, `adp.cli inventory --package kiro`, `backfill-init`, `backfill-run`, `backfill-complete`, `backfill-status` |
| Manual batch larger than 3 (1 to 25) | `kiro-run --manual-run --backfill-work-dir DIR` and the same flag of `run-targets-verify`; both need `--i-am-a-human-starting-a-historical-backfill` |
| Prompt corrections | `docs/ops/agentic-analysis-instructions.md` section U, `docs/ops/scheduled-task-parameters/kiro.json` `prompt_additions` |
| Request budget 10 to 60 | `docs/ops/scheduled-task-parameters/kiro.json`, `kiro_cli.DEFAULT_REQUEST_BUDGET`, the tests that pinned 10 |

### Terms of the entry pages

Same basis as the indexes (`docs/ops/wp9-kiro-terms-check.md` section 4): robots.txt allows `/changelog/` and `/blog/`, kiro.dev advertises the `.md` twin of every page, no explicit prohibition found. That is an owner decision (WP10 instruction), not permission from AWS, and whether the AWS Site Terms govern kiro.dev stays unconfirmed. Quotes stay at most 200 characters. The entry page text is not in this public repository: the restore archives that contain it are stored only in the private repository (section 1a).

### 1a. Raw source text is stored only in the private repository

The restore archives (`analysis-archive.tar.gz` per set and `pending-ide-1-7-25.tar.gz`) contain `analyze/analysis-input/<id>.json` with `changelog_section` (the kiro.dev entry page text, and the Crew CHANGELOG sections) and `analyze/integration-input/`. The analysis input needs the text for verbatim-quote verification, and a web entry cannot be rebuilt from a pin. This raw text is stored only in the private repository `nobu-13/agentic-dev-pulse-private` (`kiro-backfill/wp10/`), for analysis reuse. It is not in this public repository (the archives were removed from every commit before the push), it is not published on the site, and the site shows only articles with quotes of at most 200 characters.

This matches the `project_policy` of the kiro.dev sources (`no_full_reproduction`, no raw text redistributed). No permission is claimed: publication and redistribution permission stay `UNCONFIRMED`, and whether the AWS Site Terms govern kiro.dev is unconfirmed. The private copy is not for redistribution. The Crew CHANGELOG is Apache-2.0. For kiro.dev entries no explicit prohibition was found (robots.txt allows `/`, the AWS Site Terms do not name kiro.dev); the private storage is the owner's decision.

What the public run states hold: `evidence/runs/kiro/**` stores the eight standard files (text-free Input Manifest, agent outputs, integration output, record, gate result, review digest, state). They contain no `changelog_section` and no integration-input bundle; `run_state.ARTIFACTS` has no slot for a raw bundle, and `deliver` reads the bundle from the restored archive, not from the run state. Nothing was moved out of `evidence/runs`.

## 2. How the manual batch passes through the gates (item b)

`MAX_ANALYSES` stays 3 for every scheduled and every plain `kiro-run`. Only a human who starts the backfill gets a larger batch, and only through the backfill state:

1. `inventory --package kiro` builds the snapshot, `backfill-init` creates `backfill-state.json` (a COMPLETE snapshot is required, as for AI-DLC).
2. `backfill-run --batch-size N` (1 to 25) marks N PENDING items PREPARED and writes `batch.json` next to the state. A new batch is refused while the previous one still has PREPARED items.
3. `kiro-run --manual-run --backfill-work-dir W --i-am-a-human-starting-a-historical-backfill ...` uses exactly the ids of `batch.json` as targets (each must still be a NEW or CONTENT_UPDATE candidate with the same origin hash, otherwise `BACKFILL_BATCH_STALE`), sets the cap to the batch size and carries every other candidate over. Not retargeted: candidates outside the batch (so the committed v0.16.0 raises no `ANALYSIS_PROMPT_GENERATION_STALE` in a batch run).
4. Unchanged: Run State Decision, Permission Gate (PROCESS), request budget and 403/429 stop, `run-targets-verify` (it takes the same flags and checks `targets are inside the batch`), Agent A, Agent B and Integration agent, Quality Gate, Candidate Gate, Delivery Gate (at most 1 delivery per run), Human gate. The scheduled definition `docs/ops/scheduled-tasks/kiro.json` is still read and still limits a scheduled run to 3.
5. After `run-state-persist` of an item, `backfill-complete --version <update id> --out <runs root>` marks it DONE only when `run_state.verify_item` is clean, the stage is INGESTED and the gate verdict is not BLOCK (`candidate.publishable` stays false, `human_approval` NOT_GRANTED). A failed or INSUFFICIENT_SOURCES item becomes FAILED with the codes.

Status meaning in `backfill-state.json` for package kiro: PENDING collected, not analysed; PREPARED in the current batch or analysed once (RUN_STATE); DONE analysis persisted and verified; FAILED analysis or run state invalid or INSUFFICIENT_SOURCES; SKIPPED on purpose (`EXCLUDED:<plan reason>` or `DUPLICATE_OF:<update id>`). "Unobtainable" is FAILED (page 404) or EXCLUDED (`CHANGELOG_SECTION_NOT_FOUND`, a tag whose version has no technical basis).

## 3. Prompt corrections and the generation effect (item c)

Changed texts: `docs/ops/agentic-analysis-instructions.md` gets section U at the END (the file may only be appended to; `test_v3s_instructions_only_append_to_v3...` pins that) and `prompt_additions` of `docs/ops/scheduled-task-parameters/kiro.json` (Agent A and Integration sentences plus the reading list). Content: a pipeline status line (`e2`, any locator ending in `status-and-date`, the release classification) is cited only as a LINK or in classification wording and never as a QUOTE; every INFERENCE and CONTEXTUAL_IMPACT `basis` carries `basis_i18n` with ja and en. The Gate already blocked both (`QUOTE_NOT_VERBATIM`, `MISSING_LANGUAGE_FIELD`); the text now tells the agent first.

Generation effect, checked in `src/adp/generator_contracts.py`: the CURRENT prompt contract `prompt-contract-v3-u` is a frozen stamp (architecture simplification, Option B). Its instruction, run prompt and schema hashes are NOT compared with the files on disk, and a prompt edit needs no new generation. So the minimal choice was: **no new generation entry and no wire identifier change**. `kiro_dryrun.PROMPT_GENERATION` (`adp-kiro-analysis/v1|adp-kiro-analysis-input/v1|prompt-contract-v3-u`) is byte-identical before and after, and so are the committed v0.16.0 artifacts (nothing under `evidence/runs` was touched).

What happens to `kiro-tag-v0.16.0` (origin hash `65f28d9e199bea0e6bff43a03f2e32e56e4ae5163f814a743aebc20dec6155a5`):
- Its record carries the stamp `prompt-contract-v3-u`, which is still CURRENT. It was written under the wording before section U (the two defects were fixed in Pilot 2 by the Integration revision R1). It is not re-analysed and stays valid for the Quality Gate, Candidate Gate and delivery.
- Unchanged existing rule, not caused by this change: a stored analysis whose generation was never recorded in the Kiro Run State of the session (`generations` in `kiro-run-state.json`, written only by an EXECUTE run) is read as `UNRECORDED_PROMPT_GENERATION`. A plain `kiro-run` in a fresh state root then proposes `ANALYSIS_PROMPT_GENERATION_STALE` for v0.16.0, a new target hash and a new analysis (the old directory stays untouched). Test `test_a_stored_analysis_without_a_generation_record_is_never_read_as_current` pins this. Therefore: do not put v0.16.0 into a batch and do not run a plain `kiro-run` expecting a delivery of it. Deliver it with the procedure above (section "Resume after the branch is merged"), which uses the stored state and `--state-keys-plan`. In the backfill state v0.16.0 is DONE (verified by `backfill-complete`), so no batch selects it again.
- A later change of the stamp (a new generation) WOULD stale it. If one is ever needed, the artifact has to be re-analysed or a documented decision taken first.

## 4. Inventory (item d)

Work directory `/projects/sandbox/wp10-work/inventory` (not in git): `plan.json` from a real `plan --package kiro --manual-run --request-budget 60` (initial_tag_pages 3), then `inventory --package kiro` (one CHANGELOG.md read through the Kiro transport, Run State requests: source_acquisition 20 of 60, plan 16 plus the CHANGELOG reads of the repeated command runs), then `backfill-init`, then `backfill-complete` for v0.16.0. Committed machine-readable results, `docs/ops/wp10-results/`:

| File | Content |
|---|---|
| `kiro-backfill-inventory.json`, `.md` | snapshot `adp-kiro-backfill-inventory/v1`: 492 candidates with decision, reason, origin hash, tier, duplicate and run state link; the Crew section map |
| `backfill/backfill-state.json` | the state to resume from (copy the directory to a work dir; `backfill-run` writes there) |
| `backfill-status.json` | `backfill-status` output at the time of the commit |

Plan 2026-12-19T16:57Z: 492 candidates, 304 NEW and 188 EXCLUDED, every REQUIRED source OK (`COLLECTION_PARTIAL` only because divisions without a source are not covered). The snapshot is COMPLETE.

`backfill-status` (286 + 1 DONE + 205 SKIPPED = 492; tiers STANDARD 287, METADATA_ONLY 205, DETAILED 0):

| Category | Candidates | PENDING | DONE | SKIPPED | Note |
|---|---|---|---|---|---|
| tag (Crew git tags) | 213 | 26 | 1 | 186 | 27 stable tags with a CHANGELOG section (v0.16.0 DONE); 98 insider, 74 rc without technical evidence, 10 unconfirmed product tags, 4 stable tags without a section |
| crew (kiro.dev entries) | 18 | 1 | 0 | 17 | 17 are DUPLICATE_OF their tag article; `kiro-changelog-crew-0-1` is PENDING because tag v0.1.0 has no CHANGELOG section |
| cli | 72 | 72 | 0 | 0 | |
| ide | 55 | 55 | 0 | 0 | |
| models | 42 | 42 | 0 | 0 | short entries: many will end as INSUFFICIENT_SOURCES (no technical basis for a title) |
| general | 29 | 29 | 0 | 0 | same |
| web | 27 | 27 | 0 | 0 | |
| blog | 25 | 25 | 0 | 0 | context, not release facts (see `sources.json`): lowest priority |
| extensions | 6 | 6 | 0 | 0 | |
| mobile | 3 | 3 | 0 | 0 | |
| file (CHANGELOG.md, README.md) | 2 | 0 | 0 | 2 | SUPPORTING_FILE_ONLY |

Tiers: the Added/Features rule of `backfill.classify_tier` finds no Crew section (they use topic headings), so Crew tags are STANDARD unless a breaking marker exists. Web entries are STANDARD until their page is read.

### The 28 Crew CHANGELOG.md sections (item d, mapping)

Result in `kiro-backfill-inventory.json` `crew_map` and `.md`. Summary:

| State | Count | Meaning |
|---|---|---|
| STABLE_TAG | 27 | section 0.1.2 to 0.16.0 each have a stable tag `vX.Y.Z` in the plan (all NEW) and are article targets, CHANGELOG section as evidence. 17 of them also have a kiro.dev Crew entry (duplicate, not a second article) |
| RC_ONLY | 1 | section 0.17.0 (lines 5 to 145, dated 2026-12-17): only `v0.17.0-rc.1` to `rc.3` exist, no stable tag; no article until `v0.17.0` is tagged (a prerelease needs its own technical evidence) |
| NO_TAG | 0 | every section has a tag |
| STABLE_TAG_NO_SECTION | 4 (no section) | stable tags v0.1.0, v0.1.1, v0.11.2 and v0.16.1 have no CHANGELOG section: EXCLUDED `CHANGELOG_SECTION_NOT_FOUND`; only v0.1.0 has a kiro.dev entry (`kiro-changelog-crew-0-1`, PENDING) |

So not all 28 sections give an article: 27 do (27 stable tags NEW), 1 does not yet (0.17.0). v0.16.1: the tag exists (plus rc.1), the CHANGELOG has no 0.16.1 section and kiro.dev has no entry, so there is no technical basis today. v0.17.0: section present, tag stable absent. Both turn into candidates by themselves when the CHANGELOG section (v0.16.1) or the stable tag (v0.17.0) appears: run `plan` again. The first heading dates (v0.17.0 2026-12-17) are CHANGELOG dates, not release dates.

## 5. Agent launch estimate (item e)

One article is Agent A, Agent B and the Integration agent: 3 launches. A validator or Quality Gate rejection may re-run a role once: up to 1 revision per role, so 3 to 6 launches (existing `backfill.DUAL_RUNS_PER_ANALYZED_VERSION` = 3). `backfill-status` prints the same numbers as `estimate`.

| Category | Articles | Launches min | Launches max |
|---|---|---|---|
| tag (Crew, 26 left) | 26 | 78 | 156 |
| crew entry | 1 | 3 | 6 |
| cli | 72 | 216 | 432 |
| ide | 55 | 165 | 330 |
| models | 42 | 126 | 252 |
| general | 29 | 87 | 174 |
| web | 27 | 81 | 162 |
| blog | 25 | 75 | 150 |
| extensions | 6 | 18 | 36 |
| mobile | 3 | 9 | 18 |
| **Total** | **286** | **858** | **1,716** |

Batches of 25 (the maximum): 12 batches, 72 to 150 launches each. Source requests per batch (measured with a batch of 6: plan 16, `kiro-run` bundle stage 22 = 16 collection + 1 pinned CHANGELOG + 5 entry pages): about 16 + 16 + N, so 57 for N = 25 plus one CHANGELOG read per Crew tag in the batch. Use a fresh state root per batch with `--request-budget 100`, or reuse one state root with the budget raised by the first process only. Credits stay NOT_MEASURED. Articles that end INSUFFICIENT_SOURCES still cost 3 launches. Sections above 20,000 characters (for example Crew 0.15.0, 307 lines) are cut by the input budget unless `analyze-prepare --max-input-chars` is used (existing behaviour: the bundle reports the unanalysed range and the agent must list it).

## 6. Resume instructions

```
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src
W=<fresh work dir>; mkdir -p $W/kiro-state && cp -r evidence/runs $W/kiro-state/runs
cp -r docs/ops/wp10-results/backfill $W/backfill                       # the state (or backfill-init again from kiro-backfill-inventory.json)
H=--i-am-a-human-starting-a-historical-backfill
# 1. a fresh plan (16 source requests), the batch, then the run
python3 -m adp.cli plan --package kiro --out $W/plan --repo nobu-13/agentic-dev-pulse --data-dir data --scheduled-definition docs/ops/scheduled-tasks/kiro.json --state-root $W/kiro-state --request-budget 100 --manual-run
python3 -m adp.cli backfill-run --work-dir $W/backfill --snapshot docs/ops/wp10-results/kiro-backfill-inventory.json --batch-size 10 $H        # --version <id> (repeatable) picks items
python3 -m adp.cli kiro-run --plan $W/plan/plan.json --state-root $W/kiro-state --scheduled-definition docs/ops/scheduled-tasks/kiro.json --mode DRY_RUN --out $W/kiro-out --manual-run --backfill-work-dir $W/backfill $H
# 2. Agent A, Agent B, Integration agent, dual-ingest, run-state-persist (docs/ops/scheduled-run-state.md), per item
# 3. python3 -m adp.cli backfill-complete --work-dir $W/backfill --version <update id> --out <runs root> $H
# 4. python3 -m adp.cli backfill-status --work-dir $W/backfill
```
`backfill-run` needs `--snapshot` to be the file `backfill-init` used (its sha256 is checked). If the plan shows another origin hash for a batch item, `kiro-run` refuses with `BACKFILL_BATCH_STALE`: start a new work dir from a new inventory. After a batch, copy the new `backfill-state.json` into `docs/ops/wp10-results/backfill/` and commit it so the next session can resume.

Order suggestion: Crew tags first (CHANGELOG evidence at a pinned commit, the best-tested path), then cli, ide, web, models, general, extensions, mobile, blog last.

### What is NOT exercised yet

- The Input Bundle of an entry page builds, validates and becomes a record in tests (`tests/adp/test_adp_wp10_entry_pages.py`) and was built for real from kiro.dev for a CLI, IDE, Web, Models and Blog entry (a `kiro-run` DRY_RUN with a batch of 6, 22 bundle-stage requests). No agent has analysed a web bundle, and `dual-ingest`, `manifest-rebuild` (stored manifests of a WEB bundle), the Candidate Gate and `deliver` have not run on a web entry. The first web article is the test; expect small fixes there.
- `input_manifest.rebuild_bundle` knows git pins only. A RESUME of a web entry bundle is not supported yet: re-run `kiro-run` for it instead.

## 7. Request budget and test count (item f)

`docs/ops/scheduled-task-parameters/kiro.json` `request_budget.value` was 10 (the Pilot 1 cap) while a plan alone costs 16 source requests (35 for plan plus a bundle stage with 3 tag analyses). It was raised to 60 for WP9/WP10 and is now split (WP10 acceleration step 1): the daily scheduled values are `request_budget.value` 40 (35 measured for a plan plus 3 analyses), `packages/kiro/package.json` `max_updates_per_session` 5 and `initial_tag_pages` 1 (the pre-WP9 values; the definition session_cap stays 3); `kiro_cli.DEFAULT_REQUEST_BUDGET` is 40. The backfill values live apart: `packages/kiro/package.json` `backfill` (`max_updates_per_session` 300, `initial_tag_pages` 3, read by `adp.package.run_view` only for manual runs: `plan`/`analyze-prepare` with `--manual-run` or without `--scheduled-definition`, and `kiro-run --backfill-work-dir`), a documentation copy in `docs/ops/scheduled-task-parameters/kiro.json` `backfill`, and `--request-budget 100` on the command line of a backfill plan or `kiro-run` (a batch of 10 costs about 16 + 16 + 10 = 42 source requests). The value is the source-acquisition hard limit only. No Scheduled Task was registered or enabled.

Test count: collected tests per commit (`pytest --collect-only`): 97af330 6,473; 5162f1b 6,473; 2c22959 6,484; 277eff1 6,510; this change 6,543 (full run: 6,542 passed, 1 skipped, 789 subtests passed). The count never decreased in git history, so no test was deleted. A reported "6,387 passed" against 6,483 is a smaller run than the full suite (for example a deselected or interrupted run), not a removal: only the full command `python3 -m pytest -q` (testpaths `scripts/poc-04d/tests tests`) counts, and it reports the whole figure.

## 8. Batch 2 findings (partial batches, Models, ide-1-7-25)

- Partial batches: when `dual-ingest` accepts fewer ids than the plan's `limits.this_run`, `agentic.narrow_plan` now drops the refused ids from `this_run` (they become PENDING). Before, `schema.plan` BLOCKed with `LIMITS_THIS_RUN_INVALID` and hid every other check. With no accepted output at all, `this_run` is left as planned and the Gate still BLOCKs.
- Models entries (`kiro-changelog-models-*`) had no division of their own (scope policy: NOT_YET_BUILT), so under EVIDENCE_BASED publishability the Gate BLOCKed their records with `completeness.failed` ("update is not publishable by its own evidence"). Resolved in WP10 batch 2c, see "Models division" below. Their A/B/Integration outputs had been kept in `wp10-work/batch2b-9items-block`.
- `kiro-changelog-ide-1-7-25` (optional REVIEW follow-up, not hidden) was DUAL_REFUSED at `dual-integration-prepare`: Agent B output contains the text `kiro://` (specific_changes[6], [7]), which the URL validator refuses (scheme is not https). Every role has exactly one validator-feedback revision. A fresh Agent B (not this session) must revise `analysis-output-b/kiro-changelog-ide-1-7-25.json`: write the deep links as inline code without a URL scheme form the validator reads as a URL (for example describe the `kiro.mcp/add` deep link in words), keep everything else, re-run the validator, then `dual-register-run --role B`, `run-state-persist`, `dual-integration-prepare`, the Integration agent, `manifest-bind`, and `dual-ingest` as in batch 2.

The state needed for that follow-up is stored in the private repository as `kiro-backfill/wp10/batch2/pending-ide-1-7-25.tar.gz` (analysis input, Agent A and B outputs, target, manifest, dual run manifest, the `dual-integration-prepare.json` refusal, the PREPARED run state `ed560ce8`). The item stays PREPARED in the backfill state (not DONE, not FAILED).

## 9. Batch 2b and 2c results (owner instruction: all Kiro categories, quality bar unchanged, no new audit machinery)

### Models division

`packages/kiro/package.json` gets a `models` division (`required_for_package` true, `verified_in_phase1` false, `evidence_reviewable` true like ide, cli and web) that holds the source `kiro-changelog-md` (changelog.md, models.md, crew.md, govcloud.md); the source left `package_wide_source_ids`. `adp.division.KNOWN_DIVISIONS` lists `models`. `scope-policy.json` and `scope-declaration.json` (re-derived with `generate_declaration`, new digests) add `models` to the package snapshot and the approved scope (`APPROVED_BACKFILL`, 2025-01-01 to 2026-12-31) on the basis of the owner's WP9 instruction (all Kiro categories are collected, collection-first). No permission from AWS is claimed and no gate changed: Quality Gate, Candidate Gate, Delivery Gate, Human gate and the source checks of `review_eligible` are as before.

General, Extensions and Mobile have no index of their own (`extensions.md`, `mobile.md` and `general.md` do not exist), so their entries only appear in `changelog.md`, which is the same source `kiro-changelog-md`. The validator allows a source in exactly one division (`DIVISION_SOURCE_SHARED`), so those entries are judged under the `models` division by their own page evidence. `extensions` and `mobile` stay declared unsupported taxonomy items in the scope declaration (NOT_YET_BUILT, they have no division of their own); `powers` and `agents` stay NO_SOURCE.

### General, Extensions and Mobile divisions (FEAT-002)

General, Extensions and Mobile entries are no longer reported under Models. `packages/kiro/package.json` `category_divisions` names `general`, `extensions` and `mobile` with the source `kiro-changelog-md` and an update id prefix (`kiro-changelog-<category>-`); `division.update_review` reports an entry under that division and keeps the source owner in `source_divisions`. The source is still held by the `models` division only (`DIVISION_SOURCE_SHARED` unchanged), `review_eligible`, the division report sources, the approved scope (`scope-policy.json`, `scope-declaration.json`, digests) and every gate are unchanged. Candidate content hashes do not include the category, so no record, update id or hash changes: none of the 14 DONE items is a General, Extensions or Mobile entry (they are crew tags, cli, ide, web and 2 models entries), so nothing needs a re-ingest. The site label table gets `general` (Extensions, Mobile and Models existed).

Powers: kiro.dev has no `powers.md` or `general.md` index (HTTP 404), robots.txt allows `/changelog/` and blog paths (it disallows `/launch/powers/add` only), the `kirodotdev/powers` repository has 0 releases and 0 tags and its commits are per-power catalog changes, not a changelog. So Powers has no source of its own and stays NOT_COVERED as a division. In the 492 collected candidates one entry mentions Powers in its id (`kiro-changelog-web-iam-roles-and-authorize-powers-for-third-party-services`): it is a Web entry and stays Web, listed under `powers_mentions` (the inventory has ids only, not titles, so mentions are matched on the id slug).

Counts of the 492 candidates (`backfill_kiro.division_counts`, also `counts.by_division` of new inventories): ide 55, cli 72, web 27, crew 233 (18 kiro.dev entries, 213 git tags, 2 supporting files), models 42, general 29, extensions 6, mobile 3, powers 0, blog 25, other 0 = 492.

### Results

| Batch | Items | Candidate Gate | Delivery DRY_RUN | Backfill |
|---|---|---|---|---|
| 2b | cli-3-11, cli-3-12, ide-1-7-43, web approve-for-me, web cloud-configuration, tag v0.14.1, tag v0.14.3 | REVIEW (no BLOCK) | DRY_RUN_OK for `kiro-changelog-cli-3-11`, the other six CARRIED_OVER (`SHARED_INDEX_ONE_PER_RUN`) | 7 DONE |
| 2c | models claude-haiku-5-5, claude-fable-5-1-for-enterprise | REVIEW (no BLOCK) | DRY_RUN_OK for fable-5-1, haiku-5-5 CARRIED_OVER | 2 DONE |
| refused | ide-1-7-25 | none (DUAL_REFUSED at `dual-integration-prepare`) | none | PREPARED |

Batch 2c was built as a copy of batch 2 before the ingest with only the two Models ids (agent outputs untouched), with `prepare-summary.json` `divisions` refreshed from a `kiro-run` DRY_RUN in a separate directory (`batch2c/refresh`), then `dual-ingest`, `run-state-persist`, `deliver` (dry run) and `backfill-complete`. The item states are `evidence/runs/kiro/<update id>/<origin8>` (`run-state-verify` PASSED for 14 items), nothing is a human approval (`human_approved` false).

Optional REVIEW follow-ups (REVIEW is not BLOCK; none is hidden):
- Restore check (2026-12-19): the batch 2b and 2c archives (from the private repository) were extracted into scratch directories and `deliver` DRY_RUN with `--state-dir evidence/runs` returned `DRY_RUN_OK`, gate REVIEW (2b: 1 DRY_RUN_OK and 6 CARRIED_OVER; 2c: 1 DRY_RUN_OK and 1 CARRIED_OVER).
- `kiro-changelog-ide-1-7-25`: needs a fresh Agent B revision (see section 8), then the steps listed there.
- `kiro-tag-v0.14.3`: the Gate reports `phase11.aws_impact_class_mismatch` (REVIEW); an Integration revision of the `aws_impact_class` is possible before a human reviews it.
- Other REVIEW findings per item are in the committed `gate-result.json` and `review-digest.json` of each run state.


## 10. Batched delivery: several gate-passed records in ONE Draft PR (Historical Backfill)

Finding: no existing mechanism did this. `deliver` put one update in a Draft PR and carried every other record of the run over (`SHARED_INDEX_ONE_PER_RUN`), because each update PR rewrites the shared `data/site-data/index.json` and two open PRs would conflict. AI-DLC Phase 1.1 delivered its history by hand with `delivery-check` (one PR per update, `--update-id` there only picks the delivery set). `--update-id` of `delivery-check` is unchanged.

Design (`adp.cli deliver --package kiro --batch [--update-id ID ...]`, Kiro only; any other package is refused with `BATCH_ONLY_FOR_KIRO`; `--update-id` without `--batch` is refused with `UPDATE_ID_NEEDS_BATCH`):
- Selection: the accepted records of the run directory, or the repeated `--update-id` values (all must be accepted, no repeats, at least two). Default without `--batch`: unchanged, one update per run.
- One branch `adp/batch-<n>/<hash8>` (`adp.delivery.batch_branch_name`, a pure function of the sorted `update_id/content8` members, so a rerun finds the same branch and is `PENDING`, never a second PR). It matches the existing branch pattern, so `guard_branch` and every path guard apply as before.
- One index: each record is built with `build_files` on the index of the previous one, so the shared `index.json` is written once and holds every member. Per record: record file, detail file, run-state files (`--state-dir`).
- Unchanged per record: `record_problems` (validated agent analysis, REVIEW_REQUIRED, dual evidence, prompt contract stamp, no synthetic with `--execute`), the run-wide Candidate Gate and Quality Gate (Dedup included), the Gate binding (`gate_binding_problem` is checked for EVERY member), the already-on-main re-check for every member, the open-PR carry-over (any open `adp/` PR carries the whole batch over), Kiro `deliver_guard` (PUBLISH permission, plan binding), the Delivery Gate for `--execute` and `ADP_ENABLE_REMOTE_WRITES=1`.
- Main tip: `base_tip` is compared with the remote main tip as before; a moved main gives `STOPPED_BASE_MOVED` for every member and writes nothing. `HEAD_NOT_REMOTE_MAIN_TIP` of the Delivery Gate is evaluated by `evaluate_delivery_gate` exactly as before and is not touched.
- All or nothing: one refused record (`REFUSED_RECORD`, the others `NOT_ATTEMPTED`) or one failed check delivers nothing. The result file carries `batch: {branch, members}` and one result per record with the shared branch and PR URL.
- Human Gate: the PR is a Draft with the PR_MERGE marker per record; the merge is the human approval of ALL records in it. The PR body lists each record and how to drop one.
- Limits: the Candidate Gate judges the whole run directory, so a BLOCK on an unselected record also blocks the batch (build the run directory with only the batch members). While a batch PR is open, the planner sees its members as not open (the branch name carries no update id); the open-PR rule still carries every delivery over. `docs/ops/scheduled-task-parameters/kiro.json` `max_deliveries` is the scheduled-run limit and is not changed; a batch is a manual backfill action (`--manual-run`).
- Tests: `tests/adp/test_adp_batch_delivery.py` (SimulatedRemote only, no `gh`).

## 11. WP10 Step 2 (2026-12-20): batched backfill with independent agents

### Method

- One shared plan, 25 batches: `s01` to `s20`, `s24` and the rework batches `r01` to `r04`, of 10 to 22 items each. `s01` to `s04` were wave 1.
- Per batch three independent agent launches: Agent A, Agent B and Integration. Each launch handled all ids of its batch.
- Validator-feedback revisions per role: Agent A one launch (`r01`), Agent B one launch (`r01`), Integration three launches (`r02`, `r03`, `r04`).
- DONE means analysed and ingested. The Quality Gate verdict was REVIEW in every case, no BLOCK was persisted and nothing was delivered.
- Batch delivery: `deliver --package kiro --batch` returned `DRY_RUN_OK` for every batch. `--execute` is impossible before the merge (`HEAD_NOT_REMOTE_MAIN_TIP`).
- Parameter `kiro-run --max-input-chars N` (1000 to 60000, default unchanged) reads a CHANGELOG section above the default 30,000 chars whole. It was used for Crew tags v0.13.0 (41k), v0.14.0 (56k), v0.7.0 (38k) and v0.8.0 (33k). The manifests record `max_input_chars` (pass the same value to `manifest-build`). Tests: `tests/adp/test_adp_wp10_max_input_chars.py`.
- A section longer than the 60000 ceiling (Crew tag v0.15.0, 101,745 chars) is read as far as the budget allows, and the rest stays an INPUT_BUDGET unanalyzed range of the bundle and of the record. `manifest-build --allow-input-budget-tail` (with `--max-input-chars`) issues the manifest for such a bundle: the analyzed range and the section range are both hashed from the pinned file and the rebuild must still reproduce the bundle. Without the option a truncated bundle is refused as before. The bundle generator is unchanged (no new generation). Tests: `tests/adp/test_adp_wp10_input_budget_tail.py`.

### Counts reconciled to 492 (updated after FEAT-003: 274 DONE, 1 PENDING) (`backfill-status --work-dir docs/ops/wp10-results/backfill`)

| Status | Count | Detail |
|---|---|---|
| DONE | 274 | cli 72, ide 55, web 27, models 42, general 29, extensions 6, mobile 3, crew entry 1, tags 25, blog 14 |
| SKIPPED | 217 | METADATA_ONLY: crew 17, files 2, tags 188 (186 excluded, v0.1.3 and v0.7.2 INSUFFICIENT_SOURCES), blog 10 (DUPLICATE_OF a changelog article) |
| PENDING | 1 | blog 1 (`kiro-blog-hidden-defect-benchmarks`) |
| FAILED | 0 | |
| PREPARED | 0 | |

`docs/ops/wp10-results/backfill-status.json` holds this output.

### Blog division, duplicates and the 4 PENDING items (WP10 final, FEAT-002)

Owner decision: a `blog` division (approach a). `packages/kiro/package.json` `divisions.blog` holds `kiro-blog-feed` (the source left `package_wide_source_ids`), `evidence_reviewable` true, `verified_in_phase1` false, `required_for_package` false. The source role stays AUXILIARY (blog is context, a blog outage never makes the package COLLECTION_PARTIAL, `sources.json` is unchanged, so no source or content hash changes). `adp.division.KNOWN_DIVISIONS` lists `blog`, and `_evidence_eligible` judges a division that has no REQUIRED source by the sources it holds (all must be OK; none means not eligible, so Powers stays closed). The Quality Gate then no longer BLOCKs a blog record with `completeness.failed`; each post is judged by its own page evidence. The site label table gets `blog` (Blog, ブログ).

Publishability decision: a blog post is a product-news article, not a release fact. The article states what the post says. Every Quality Gate, Candidate Gate, Delivery Gate and Human gate is unchanged, nothing is a human approval, and this is not permission from AWS.

Scope: `scope-policy.json` and `scope-declaration.json` (re-derived with `generate_declaration`, new digests) add `blog` to the package snapshot, as `declared_unsupported` NOT_YET_BUILT, not as an approved window. The feed returns only the latest posts (LIMITED scope), so the division can never be COMPLETE and `validate_declaration` would reject it as an approved scope (`IN_SCOPE_NOT_COMPLETE`). The declaration therefore stays valid and no waiver is added. In backfill runs that waiver was never applied (`REQUIRED_SOURCE_NOT_HEALTHY`).

Re-ingest: the 24 archived analyses (`s22-blocked`, `s23-blocked`) were restored, Agent A, Agent B and Integration outputs were validated again with the existing validators (all pass, nothing re-run), the `divisions` report of `prepare-summary.json` was moved from "package wide" to the `blog` division (the same derivation `kiro-run` makes, no network), then `manifest-bind`, `dual-ingest`, `run-state-persist`, `deliver` DRY_RUN, `backfill-complete`. Gate verdict REVIEW for every item (`completeness.partial`, certainty parity, unknowns, `aws_impact_class_mismatch`, and for some `content.*_candidate` findings), no BLOCK.

Duplicates: a blog post that restates a changelog entry whose article is DONE (same announcement within days, same availability, plans, numbers and actions) is not published twice. The new command `backfill-skip --code DUPLICATE_OF --ref <DONE update id> --note ...` ends such an item as SKIPPED with `error` DUPLICATE_OF:<id>, a note and no run state (the dual analysis stays in the private restore archive, so it can be re-evaluated: set the item PENDING and run a new batch). The existing identity code (`kiro_dedupe`) compares feed entries by URL, guid, version and slug, and a blog URL never equals a changelog URL, so it cannot see this relation. The decision was made by comparing the generated records (title, summary, claims) with the DONE changelog articles.

| Blog post | DUPLICATE_OF |
|---|---|
| `kiro-blog-android` | `kiro-changelog-mobile-kiro-mobile-for-android` |
| `kiro-blog-ergo` | `kiro-changelog-models-amazon-ergo-preview` |
| `kiro-blog-fable-5-2` | `kiro-changelog-models-claude-fable-5-2-for-enterprise` |
| `kiro-blog-grok-4-7` | `kiro-changelog-models-grok-4-7-now-available-in-kiro` |
| `kiro-blog-kiro-for-vs-code` | `kiro-changelog-extensions-kiro-for-vs-code` |
| `kiro-blog-kmux-and-themes` | `kiro-changelog-cli-3-12` |
| `kiro-blog-memory` | `kiro-changelog-general-memory-across-devices` |
| `kiro-blog-remote-workspaces` | `kiro-changelog-ide-1-5` |
| `kiro-blog-enterprise-management` | `kiro-changelog-general-enterprise-management-generally-available` |
| `kiro-blog-private-networks` | `kiro-changelog-general-connect-cloud-sessions-to-your-vpc` |

Blog DONE (12): 1m-evals-lessons, agents-run-for-days, balancing-safety-autonomy, conductor-mode, crew-bots, crew-for-teams, introducing-approve-for-me, kirobench, memory-evals, software-factory-human-attention, unfamiliar-codebase, validation-agent.

| Item | Status | Reason and next step |
|---|---|---|
| `kiro-blog-hidden-defect-benchmarks` | PENDING | Stuck REFUSED at ingest: Integration summary > 1000 chars, even after the Integration revision was used (the one validator-feedback revision is spent). Needs a new Integration run with a shorter summary. |
| `kiro-blog-model-cascade` | DONE | Agent B revision (paraphrase), new Integration run, ingested. Gate REVIEW: `completeness.partial`, `quality.certainty_parity`, `review.unknown_status`, `review.unknowns`. |
| `kiro-blog-small-decision-models` | DONE | Ingested with the larger input budget (bundle 61,882 bytes). Gate REVIEW: `completeness.partial`, `content.overclaim_candidate`, `quality.certainty_parity`, `review.unknown_status`, `review.unknowns`. |
| `kiro-tag-v0.15.0` | DONE | The section has 101,745 chars. It was read with `--max-input-chars 60000` and `manifest-build --allow-input-budget-tail`. Unanalyzed disclosed range: lines 408-548 (41,866 of 101,745 chars, INPUT_BUDGET). Gate REVIEW: `completeness.partial`, `content.dangerous_recommendation`, `content.enja_semantic_candidate`, `content.pipeline_term_exposed`, `content.summary_mandatory_action_missing`, `phase11.aws_impact_class_mismatch`, `quality.certainty_parity`, `quality.conditions`, `review.unknown_status`, `review.unknowns`. |
| `kiro-tag-v0.1.3` | SKIPPED, INSUFFICIENT_SOURCES | No CHANGELOG section at the tag commit. Re-evaluate if evidence appears (`backfill-skip` note). |
| `kiro-tag-v0.7.2` | SKIPPED, INSUFFICIENT_SOURCES | The section is only the line "A small fix." Agent A, Agent B and Integration agree. Re-evaluate if a fuller section appears. |

### Agent output rules and copy findings

- Every launch carried a COPYING LIMIT paragraph: paraphrase, no copied source sentence above 200 chars. Integration was told to paraphrase.
- `copycheck` found copied sentences above 200 chars in the intermediate outputs of Agent A and Agent B.
- Copies remaining in published records (Human Gate note, accepted): `kiro-changelog-cli-2-29` (`claims[1].text.en`, 212 chars) and `kiro-changelog-ide-0-11` (226 chars) overlap the raw source by more than 200 contiguous characters after whitespace normalization. This was measured by the `copycheck` of the private corpus (the raw source is not in this repository). Each is a single sentence in an analysis claim. Both are hash-bound run states and are not edited. Further ones already existed from Step 1.
- ja/en mismatches (Human Gate list, run states not edited): a mechanical comparison of backticked identifiers and numbers over all 245 new records found 6 of 5349 claims. Real omissions in ja: `kiro-tag-v0.10.0` `how-to-use-4` (`HTTPS_PROXY`, `NODE_EXTRA_CA_CERTS`), `kiro-changelog-ide-1-0-89` `how-to-use-3` (the year 2026), `kiro-changelog-ide-1-3-11` `unknowns-2` (version 1.3.11, ja says "this version"), `kiro-changelog-models-glm-5-now-available-in-kiro` `unknowns-2` (the name GLM-5, ja refers to the explanation). Not a mismatch in meaning: `kiro-changelog-cli-3-7` `specific-changes-9` (`:<digits>` written as `:<数字>`), `kiro-tag-v0.12.1` `compatibility-2` ("more than 20" and "21 件以上").
- Common Quality Gate REVIEW reasons are certainty parity, unknowns and `aws_impact_class_mismatch`. They go to the Human Gate.

### Integration validator-feedback revisions (FEAT-004)

The copy and ja findings above were sent back to the Integration agent once (role INTEGRATION, `dual-register-run --revision`, session label `wp10-f4-<batch>-integration-revision`). The feedback held only ids, json paths, lengths and the missing identifiers or numbers. Agent A and Agent B outputs were not revised. Each revised record keeps its update id and origin hash, so its run state dir `evidence/runs/kiro/<id>/<origin8>` was replaced in place (one dir per id, the old dir is kept outside the repository). The records get new content and record hashes and show `INTEGRATION: 1` revision.

| Batch | Update id | Finding fixed |
|---|---|---|
| `s06` | `kiro-changelog-cli-2-29` | copy of 212 chars |
| `s02` | `kiro-changelog-ide-0-11` | copy of 226 chars |
| `batch2` | `kiro-changelog-ide-1-7-43`, `kiro-tag-v0.14.1`, `kiro-tag-v0.14.3` | copies (1, 4 and 2 claims) |
| `r01` | `kiro-tag-v0.10.0` | `how-to-use-4` ja identifiers |
| `s11` | `kiro-changelog-ide-1-0-89` | `how-to-use-3` ja year |
| `s12` | `kiro-changelog-ide-1-3-11` | `unknowns-2` ja version |
| `s15` | `kiro-changelog-models-glm-5-now-available-in-kiro` | `unknowns-2` ja name |

- Gate results: all 9 items REVIEW (no BLOCK, no REFUSED), delivery dry run DRY_RUN_OK, backfill state DONE (only `finished_at` changed). `backfill-status`: 274 DONE, 1 PENDING (unchanged).
- Exception `kiro-tag-v0.16.0`: not revised. Its Integration output already used the one validator-feedback revision per role (session `pilot2-run-c-integration-r1`). Its 7 claims with copies over 200 chars stay as a Human Gate item.
- Copy and ja scan over all 274 DONE records, before and after: copied claims over 200 chars went from 16 in 6 records to 7 in 1 record (`kiro-tag-v0.16.0`). ja omissions went from 5 records to 1 (`kiro-tag-v0.12.1` `compatibility-2`, not a defect).
- `s15` needed `restate` once: its first ingest was interrupted, and the retry hit `run-state-persist` ARTIFACT_CONFLICT.
- Archives are in the private repository under `kiro-backfill/wp10/<batch>-f4rev/`.

### Driver command `restate`

`driver.sh restate NAME` (private tools) handles a role revision registered after a run state already stored the earlier output (`run-state-persist` ARTIFACT_CONFLICT) or after an in-place ingest. It builds a fresh run dir and state root from the pre-ingest inputs, keeps the old copies as `*-pre-revision`, and the next step is `integ-ingest NAME` (registration is skipped because the roles are COMPLETED), then `finalize`. Archives of the last items are in the private repository under `kiro-backfill/wp10/blog-sdm`, `s23b-r1` and `tag-v0150`.

### Restore

Each batch has an archive in the private repository: `kiro-backfill/wp10/<batch>/analysis-archive.tar.gz` for `s01` to `s20`, `s24` and `r01` to `r04`. Restore an archive and run `deliver --package kiro --batch --update-id ...` as in section 10. `kiro-changelog-ide-1-7-25` is DONE through `r01`; its earlier pending archive is superseded.

### Resume (remaining work)

The batch driver lives outside the repository. The command sequence is the one in section 6:
1. Prepare the work dir (`kiro-state/runs` from `evidence/runs`, `backfill` from `docs/ops/wp10-results/backfill`), then `plan --package kiro ... --manual-run`.
2. `backfill-run --work-dir ... --snapshot docs/ops/wp10-results/kiro-backfill-inventory.json --batch-size N --version <id>` for the chosen items, then `kiro-run ... --mode DRY_RUN --backfill-work-dir ...` (add `--max-input-chars N` for a section above 30,000 chars).
3. Agent A, Agent B and Integration launches per batch, then `dual-ingest` and `run-state-persist`.
4. `backfill-complete --work-dir ... --version <id> --out <runs root>` per item, then `backfill-status`.
5. After the merge: `deliver --package kiro --batch` (dry run first, then `--execute` with the Delivery Gate satisfied).
6. Copy the new `backfill-state.json` and `backfill-status.json` into `docs/ops/wp10-results/` and commit.

## 12. WP10 final state, delivery plan and remaining work (2026-12-20)

### Final state (`backfill-status --work-dir docs/ops/wp10-results/backfill`, 492 items)

- DONE 274: CLI 72, IDE 55, Web 27, Models 42, General 29, Extensions 6, Mobile 3, Blog 14, Crew 26 (1 kiro.dev entry and 25 tags).
- SKIPPED 217: 205 metadata-only, 10 blog DUPLICATE_OF a changelog article, 2 tags INSUFFICIENT_SOURCES (`v0.1.3`, `v0.7.2`).
- PENDING 1: `kiro-blog-hidden-defect-benchmarks`. It was refused at ingest: the Integration summary was over 1000 characters after the one Integration revision was used. The unfinished analysis is archived in the private repository at `kiro-backfill/wp10/s22b-r1-pending/analysis-archive.tar.gz`. It needs a Human Gate decision (accept as SKIPPED, or allow one more revision).
- Gate verdict REVIEW for all 274 (REVIEW_REQUIRED, no human approval).
- Known exceptions that the reviewer of the delivery PRs must look at: `kiro-tag-v0.16.0` has 7 claims that copy Apache-2.0 CHANGELOG sentences over 200 characters (its Integration revision was already used). `kiro-tag-v0.15.0` has a disclosed unanalyzed range (lines 408-548, 41,866 of 101,745 characters).
- Preview results: `docs/ops/wp10-results/preview-check.md`.
- Verification at the end of this step: `python3 -m pytest -q` 6599 passed, 1 skipped; `run-state-verify --package kiro --state-root evidence/runs` PASSED.

### Delivery (not executed)

`docs/ops/wp10-results/delivery-plan.md` and `docs/ops/wp10-results/delivery-groups.json`: 11 Draft PRs (canary 9, blog 14, web 27, general 29, crew 26, models 22 and 20, ide 28 and 27, cli 39 and 33), all DRY_RUN_OK against the real remote (main `c9d9ba6`). Batch delivery is all-or-nothing per run directory and one open `adp/` PR carries every other delivery over, so the PRs are created and merged one at a time; each needs a fresh `deliver` run from a checkout at the remote main tip. For a group that spans several restored archives, `deliver --batch` got `--also-out DIR` (repeatable; a later directory wins for an id it also holds, which is how `*-f4rev` archives supersede the originals; `tests/adp/test_adp_batch_delivery.py`). Restore and commands: `deliver_group.sh GROUP dry|execute` in the private repository `kiro-backfill/wp10/tools/`.

### Resume steps

1. Merge PR #18. Run the checks of section 6 of `delivery-plan.md` (prompt generation, `run-state-verify`, tests that pin the generation, canary dry run).
2. Human decision on `kiro-blog-hidden-defect-benchmarks` (and, if wanted, on the two exceptions above before their PR).
3. For each group in order: dry run, `--execute` with `ADP_ENABLE_REMOTE_WRITES=1`, human review and merge, fetch main, next group. Start with the canary.
4. After the last merge: `backfill-status` and a check that `data/site-data/index.json` on main holds 274 Kiro items; delete the restore scratch directory `/projects/sandbox/wp10-delivery-restore` (raw text).

### Driver issue fixed: merge-state reset `finished_at`

Every work-dir state holds old copies of earlier items, so each later `merge-state` overwrote `finished_at` of earlier targets in the public state. `driver.sh merge-state NAME...` now merges only the ids listed in the work dir's `ids.txt` (the state file and the id list are passed as `state.json|ids.txt`). Copies: `/projects/sandbox/wp10-step2-tools/driver.sh` and `kiro-backfill/wp10/tools/driver.sh` of the private repository.

## 13. WP11 Task A (2026-12-20): two owner-approved extra Integration revisions

Owner instruction (WP11/WP12): approve one additional Integration revision for `kiro-blog-hidden-defect-benchmarks` (summary within 1000 chars) and for `kiro-tag-v0.16.0` (paraphrase the 7 claims that copy CHANGELOG text over 200 chars, regardless of the Apache-2.0 licence). Both exceed the revision count of one per role this once only. The global limit is not changed: `dual.py` (`_revise_run`) and `backfill.py` (`revise_item`) have no revision count check, so no override flag was needed. Each `revisions` entry names the owner approval in its reason ("Owner approved an extra revision on 2026-12-20 per the WP11/WP12 instruction"). No Agent A or Agent B re-analysis, no new gate.

| Item | Revision | Result |
|---|---|---|
| `kiro-blog-hidden-defect-benchmarks` | `INTEGRATION` revision 2 (session label `wp11-hd-r2-integration-revision`), feedback: `final_output.summary.en` 1011 chars, limit 1000. Edited: en summary now 986 chars, ja 461 chars (one phrase removed in both). | ingested, Gate REVIEW (`completeness.partial`, `quality.certainty_parity`, `review.unknown_status`, `review.unknowns`), DONE, new run state `evidence/runs/kiro/kiro-blog-hidden-defect-benchmarks/8655d83c`, archive `kiro-backfill/wp10/s22b-r2` |
| `kiro-tag-v0.16.0` | `INTEGRATION` revision 2 (session label `wp11-tag-v0160-r2-integration-revision`), feedback: 7 json paths with overlap lengths 229 to 391 (`security_considerations[0]`, `specific_changes[6, 18, 19, 22, 24, 26]`). The en texts were paraphrased; ids, code, numbers and conditions kept; ja unchanged (same meaning). | `copycheck` on the integration output: 0 hits over 200 chars (the intermediate Agent A/B outputs keep their copies and were not revised). Gate REVIEW (`completeness.partial`, `quality.certainty_parity`, `quality.conditions`, `review.unknown_status`, `review.unknowns`), run state `kiro-tag-v0.16.0/65f28d9e` replaced in place (new content and record hashes), archive `kiro-backfill/wp10/tag-v0160-r2` |

Recipe used (the same as `driver.sh restate`): new run dir from the pre-ingest inputs of the latest state (`v0.16.0` archive; hidden-defect: `s22b-r1-pending` overlaid on the other 12 ids of `s22-blocked`, because `dual-register-run --revision` needs every registered output file of the run), fresh manifest copy, `manifest-bind`, fresh state root, `dual-register-run --revision`, then `dual-ingest`, `run-state-persist`, `backfill-complete`, `merge-state`. For the hidden-defect run the dir was narrowed to its one id after the revision. For `kiro-tag-v0.16.0` the scratch copy of the backfill state was reset to PREPARED (a DONE item with a `run_state` candidate cannot take `backfill-complete --revision`); `merge-state` copied the DONE item into the public state. The v0.15.0 note and the other 273 records are unchanged. v0.12.1 ja/en mismatch (`compatibility-2`) is accepted by the owner.

Counts: `backfill-status` DONE 275, SKIPPED 217, PENDING 0, FAILED 0 (492). Blog 15 articles, Crew 26, total 275.

Delivery: `deliver_group.sh crew dry` DRY_RUN_OK for 26 records (REVIEW), `superseded_ids` lists `kiro-tag-v0.16.0` (delivered from `tag-v0160-r2`); `deliver_group.sh blog dry` DRY_RUN_OK for 15 records, branch `adp/batch-15/31f6e4f8`. `delivery-groups.json` and `delivery-plan.md` are updated. New tests: `test_union_plan_takes_the_candidate_of_the_directory_that_delivers_the_id` (`test_adp_batch_delivery.py`) and `test_the_no_required_source_rule_is_general_but_only_blog_uses_it_in_the_kiro_package` (`test_adp_wp10_blog_division.py`, restriction: only `blog` holds sources without a REQUIRED one).
