# WP6 report: Historical Backfill (27 analyzed versions, 7 Metadata-only)

Labels: VERIFIED (code, test, command or file), REPORTED (stated by a sub-agent or the orchestrator, not platform-verified), INFERENCE, UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

Evidence: `docs/evidence/phase-1/backfill-readiness/backfill/` (v2.12.0 stays in `wp4-rev1/`). `index.json` lists every file with its sha256. `metrics.json` is recomputed by `scripts/backfill_wp6_metrics.py` (`tests/adp/test_adp_backfill_wp6_evidence.py`). Resume record: `RESUME.md`. Progress: `PROGRESS.md`.

## 1. Result

- VERIFIED: the backfill state holds 34 items, all DONE, none FAILED, none PENDING. Snapshot sha256 `4bb07d976a7f1cc4528866f8fbf90075d6294684a93aba0b76eac6341a4b283b`. Next targets: none.
- 27 analyzed versions (DETAILED 16, STANDARD 11): Quality Gate REVIEW for every one, no BLOCK check failed. Every record has `review_status` `REVIEW_REQUIRED` and `fact_accuracy` `UNCONFIRMED_PENDING_HUMAN_REVIEW`.
- 7 Metadata-only versions (v0.1.0 to v0.1.6): facts candidates without AI, `gate_check` PASS, `publishable` false, human approval NOT_GRANTED.
- Nothing was published, delivered, merged or approved. `HUMAN_APPROVED` was not set, `data/site-data/` was not written, no external LLM API was used, nothing was pushed.
- Human fact checking of the analyses was NOT_EXECUTED. Whether the claims are true is UNKNOWN. Gate REVIEW means "a human must look", not "correct".

## 2. Execution

Environment: Agent A, Agent B and Integration were separate `subagent_coder` invocations, model UNKNOWN (REPORTED by the orchestrator; the platform did not report a model). Python only ran the deterministic commands (`scripts/backfill_batch.py`: `prepare`, `integrate`, `finish`, `status`, `metadata`, `prepare-agent-revision`, `reset-failed`). `dual-ingest --local-enable` and `deliver --expect-dual --local-enable` were dry runs (`DRY_RUN_OK` for all 27 versions in `delivery-result.json`, and the WP4 `delivery-dry-run.json` for v2.12.0); no branch or PR was created.

Order (VERIFIED, `order_targets` in `scripts/backfill_batch.py`): latest formal (v2.12.0, finished in WP4 with one Integration revision), other formal newest first, Tag-only newest first, Metadata-only. Batches of at most 3 versions, state saved after every version (`backfill-complete`):

| batch | created (UTC) | versions |
|---|---|---|
| WP4 | 2026-12-11 00:23 | v2.12.0 (not repeated) |
| 1 | 00:58:24 | v2.11.5, v2.11.4, v2.11.3 |
| 2 | 01:23:02 | v2.11.2, v2.11.1, v2.11.0 |
| 3 | 01:37:13 | v2.10.0, v2.9.0, v2.8.2 |
| 4 | 01:52:25 | v2.8.1, v2.8.0, v2.7.0 |
| 5 | 01:58:13 | v1.0.1, v1.0.0, v0.1.8 |
| 6 | 02:04:46 | v0.1.7, v2.6.18, v2.3.0 |
| 7 | 02:15:50 | v2.2.0, v2.1.7, v2.1.6 |
| 8 | 02:20:54 | v2.1.5, v2.1.4, v2.1.3 |
| 9 | 02:26:26 | v2.1.2, v2.1.1 |
| Metadata-only | 02:35:56 | v0.1.0 to v0.1.6 (`metadata --record-state`) |

Orchestrator stamps: `orchestrator-stamps.txt` (18 stamps). Wall time from the first batch to the Metadata-only step is about 1 h 38 min (INFERENCE from the manifests and state). Manifests: `batches/batch-N-manifest.json`.

Duplicate analysis: none. A DONE version is never prepared again (VERIFIED in `scripts/backfill_batch.py`, tested). v2.11.3 was FAILED once and recovered; its A and B outputs were revised in place, not re-run from scratch.

## 3. Reuse decision

The pilot result for v2.10.0 is NOT_REUSED. It was written under older instructions (before the verbatim, own-wording, reference-unit, MINOR-reason and ja/en parity rules, instruction revision `665828375454`), and the WP4 re-run of v2.12.0 showed that output of that kind does not meet the final quality conditions (21 of 94 FACT claims over 200 consecutive source characters before revision). v2.10.0 was analyzed again in batch 3 under `e77c86c9da5e`. The v2.12.0 re-analysis from WP4 (after Integration revision 1, all nine conditions MET) is used as is and was not repeated.

## 4. Stop conditions encountered

| version | condition | handling |
|---|---|---|
| v2.11.3 | FAILED: `INTEGRATION_PREPARE_REFUSED`. Agent A and Agent B contained scheme strings (`http://`, `https://`) in code spans that the Integration preparation counts as URLs (rule 5) | Cause: `agent-check` did not apply the URL rule of `integration-prepare` (fixed in `d42393c`). In-place validator-feedback revision of A and B (`prepare-agent-revision`), FAILED reason kept in `failure_history`. Integration ran under `e77c86c9da5e` while A and B ran under `95de5d2281ba`: the mix was accepted explicitly and is recorded in the manifest. Recovered, DONE, Gate REVIEW |
| v2.6.18, v2.3.0 | FAILED: `COLLECTION_FAILED ... not a NEW/CONTENT_UPDATE candidate: aidlc-release-<v>`. Tag-only versions had been given a formal update id | Collection itself was healthy. Tag-only candidates now use `aidlc-tag-<v>` (fixed in `a2c67b5`); `reset-failed` put both back to PENDING, the FAILED reason is kept. Recovered, DONE, Gate REVIEW |
| v2.11.0, v2.11.1, v2.11.2 | Prepared under instruction sha `95de5d2281ba`; the instructions changed to `e77c86c9da5e` (`d42393c`) before any agent output existed | `prepare` rebuilt the three workspaces (old roots kept as `workspace-stale-95de5d2281ba`, no output was touched). All three then ran under `e77c86c9da5e` |
| none | credit shortage, platform session limit, source terms or access problem, BLOCK gate | not encountered. Credits are NOT_MEASURED, so a credit shortage could not have been observed from the numbers |

## 5. Tooling defects found and fixed during the run (VERIFIED from `git log` and tests)

| commit | defect or addition |
|---|---|
| `0328f55` | batch helper introduced (prepare, integrate, finish, status, metadata) |
| `d42393c` | `agent-check` did not apply the URL rule of `integration-prepare` (v2.11.3); `prepare-agent-revision` recovery path added |
| `7857be6` | instruction sha256 per role was not recorded; stale workspaces without output are rebuilt; mixed instructions are refused unless `--accept-instruction-mix` |
| `a2c67b5` | Tag-only update ids (`aidlc-tag-<v>`), TAG_ONLY classification carried into record and site data, precise collection failure labels, `reset-failed` |
| this work package | PROGRESS.md gets a history section (failed or revised versions) and says when nothing is left to resume; `scripts/backfill_wp6_collect.py`, `backfill_wp6_metrics.py`, `backfill_wp6_tagonly_check.py` added |

## 6. Instruction versions per version

`docs/ops/agentic-analysis-instructions.md` revisions: `665828375454` (8fe8137, baseline); `43f0d17ef407` (981d5f5, rules 10 to 13: own wording, reference units, MINOR reason, ja/en parity); `95de5d2281ba` (5c47282, rule 9: verbatim run warning hint); `e77c86c9da5e` (d42393c, rule 5: scheme strings in code spans count as URLs).

| versions | A / B / Integration |
|---|---|
| v2.12.0 | `43f0d17ef407` for all three; Integration revision 1 under `95de5d2281ba` |
| v2.11.5, v2.11.4 | `95de5d2281ba` for all three |
| v2.11.3 | A and B `95de5d2281ba`, Integration `e77c86c9da5e` (mix accepted, see section 4) |
| the other 23 versions (v2.11.2 down to v0.1.7) | `e77c86c9da5e` for all three |

The exact sha256 per role and version is in `index.json` (`instructions_sha256`) and in `PROGRESS.md`. The prompts are in `versions/<v>/prompts/`.

## 7. Evidence kept and decisions

Per analyzed version (`versions/<v>/`): `record.json` (the publication candidate; its `content_sha256` is in `index.json`), `integration-output.json` (holds the final output and the A/B comparison), `agent-a-output.json`, `agent-b-output.json`, `gate-result.json`, `ingest-summary.json`, `dual-ingest-summary.json`, `dual-run-manifest.json` (run registrations: hashes, session refs, `model_name` UNKNOWN), `delivery-result.json` (dry run), `prepare-summary.json`, `work-item.json`, `timings.json`, `result.json`, `prompts/`. Also `backfill-state-final.json`, `batches/`, `AGENT-NOTES.md`, `orchestrator-stamps.txt`, `metrics.json`, `source-measures.json`, `tag-only-release-status.json`, `metadata-only/`.

Decisions:

- **A/B outputs and the Integration output are kept.** They are the verification record of the dual analysis: the registered output hashes are checked against them, the comparison counts (contradictions, unsupported) come from the Integration output, and a reviewer can see what each agent said. They contain only quotes within the 200-character limit and the 1,500-character budget, like the WP4 evidence. The cost is about 7 MB in total (INFERENCE from `du`).
- **Input bundles are not committed.** They hold the raw CHANGELOG section, and the human decision is "no raw source bodies". The bundle file sha256 and `input_sha256` are in `index.json` and `source-measures.json`. No exception to `tests/adp/test_adp_pre_acceptance.py` was needed, and a test checks that no `analysis-input` directory exists under the backfill evidence.
- **Consequence for verification:** measures that need the source text (FACT claims over 200 consecutive characters, HIGH priority units, broad references, REFERENCE_UNIT_WITHOUT_CLAIM, review queue, units total) cannot be recomputed from git alone. They were computed once from the bundles and stored in `source-measures.json`. The test recomputes everything else from the evidence and cross-checks the overlap with the record (units total, MINOR units, quality flags by code). It recomputes `source-measures.json` only when the work tree is present (otherwise the test is skipped). Those numbers are VERIFIED at generation time and not recomputable from the repository alone.
- **Not committed:** the work tree's derived `site-data` (the Tag-only check exports site data in memory from the committed record), run plans, workspaces, temp files, credentials.
- v2.12.0 is referenced from `wp4-rev1/` (not copied); past evidence is untouched.

## 8. Metrics (computed values VERIFIED; claim kinds, comparison counts and seconds REPORTED)

Totals over 27 versions (`metrics.json`):

| Measure | Value |
|---|---|
| Final claims (FACT / INFERENCE / UNKNOWN) | 1,112 (907 / 96 / 109) |
| Units cited / total | 553 / 586; MINOR 33 (every MINOR group has a reason in ja and en); NOT_ANALYZED 0 |
| HIGH priority units | 317; not analyzed 0; marked MINOR 1 (v2.8.1, flag `IMPORTANT_UNIT_MARKED_MINOR`) |
| FACT claims over 200 consecutive source characters | 0 of 907 |
| Units cited only through a broad reference | 0 |
| REFERENCE_UNIT_WITHOUT_CLAIM | 0 |
| ja/en parity flags (negation / condition / hedge / certainty) | 118 / 92 / 53 / 40 |
| Contradictions found by Integration / unsupported dropped | 10 / 5 |
| Gate verdict | REVIEW 27, BLOCK 0; reason codes: `review.unknowns` 27, `quality.certainty_parity` 25, `quality.conditions` 20, `review.unknown_status` 10 (Tag-only) |
| Review queue (P1 / P2 / P3 / P4) | 191 / 380 / 360 / 0 = 931 entries |
| Agent seconds (REPORTED by the agents) | A 3,861; B 3,174; Integration 6,124; revisions 75; total 13,234 (about 3 h 40 min; mean 490 s per version, INFERENCE) |
| Revisions | 3 (v2.11.3 A and B, v2.12.0 Integration) |
| Credits | NOT_MEASURED |

HIGH priority is a keyword heuristic of `coverage.py`, not ground truth; recall of important changes is NOT_MEASURED.

Per version (newest first). Columns: claims FACT/INFERENCE/UNKNOWN; units cited/total; MINOR units; HIGH units not analyzed or MINOR; FACT claims over 200; parity flags negation/condition/hedge/certainty; contradictions / unsupported; review queue P1/P2/P3; agent seconds A/B/Integration/revisions; number of agent revisions; instruction sha prefixes.

| version | class | claims F/I/U | units cited/total | MINOR | HIGH not analyzed or MINOR | FACT over 200 | parity flags (neg/cond/hedge/cert) | contradictions / unsupported | review queue P1/P2/P3 | Gate reason codes | agent s (A/B/Int/rev) | revisions | instructions sha |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v2.12.0 | Formal | 94/4/4 | 84/87 | 3 | 0 | 0 | 13/5/3/1 | 2 / 0 | 22/62/15 | certainty_parity, conditions, unknowns | 289/244/387/49 | 1 | 43f0d1, 95de5d |
| v2.11.5 | Formal | 79/4/4 | 63/64 | 1 | 0 | 0 | 23/17/12/1 | 0 / 0 | 21/41/30 | certainty_parity, conditions, unknowns | 264/301/329/0 | 0 | 95de5d |
| v2.11.4 | Formal | 124/2/4 | 89/92 | 3 | 0 | 0 | 21/9/6/2 | 1 / 1 | 17/72/26 | certainty_parity, conditions, unknowns | 498/338/650/0 | 0 | 95de5d |
| v2.11.3 | Formal | 58/3/4 | 43/45 | 2 | 0 | 0 | 9/2/4/1 | 0 / 0 | 10/40/12 | certainty_parity, conditions, unknowns | 241/233/250/26 | 2 | 95de5d, e77c86 |
| v2.11.2 | Formal | 88/4/5 | 54/55 | 1 | 0 | 0 | 10/6/3/1 | 0 / 1 | 8/57/13 | certainty_parity, conditions, unknowns | 220/182/796/0 | 0 | e77c86 |
| v2.11.1 | Formal | 62/7/6 | 36/38 | 2 | 0 | 0 | 8/6/1/1 | 2 / 0 | 18/33/19 | certainty_parity, conditions, unknowns | 339/196/507/0 | 0 | e77c86 |
| v2.11.0 | Formal | 45/9/5 | 22/22 | 0 | 0 | 0 | 7/2/4/1 | 1 / 0 | 6/15/24 | certainty_parity, conditions, unknowns | 517/167/215/0 | 0 | e77c86 |
| v2.10.0 | Formal | 19/7/4 | 9/9 | 0 | 0 | 0 | 2/3/2/5 | 0 / 0 | 8/2/15 | certainty_parity, conditions, unknowns | 85/80/136/0 | 0 | e77c86 |
| v2.9.0 | Formal | 34/5/3 | 13/13 | 0 | 0 | 0 | 4/3/3/4 | 1 / 0 | 14/3/16 | certainty_parity, conditions, unknowns | 98/120/165/0 | 0 | e77c86 |
| v2.8.2 | Formal | 17/3/4 | 8/8 | 0 | 0 | 0 | 1/4/4/3 | 0 / 0 | 2/3/11 | certainty_parity, conditions, unknowns | 59/69/135/0 | 0 | e77c86 |
| v2.8.1 | Formal | 18/3/4 | 7/8 | 1 | 1 | 0 | 5/3/1/0 | 0 / 0 | 8/1/24 | certainty_parity, unknowns | 77/88/191/0 | 0 | e77c86 |
| v2.8.0 | Formal | 13/2/3 | 5/5 | 0 | 0 | 0 | 1/0/0/3 | 0 / 1 | 2/1/12 | certainty_parity, unknowns | 62/47/120/0 | 0 | e77c86 |
| v2.7.0 | Formal | 36/2/3 | 10/10 | 0 | 0 | 0 | 0/2/0/3 | 0 / 1 | 6/2/7 | certainty_parity, conditions, unknowns | 101/96/190/0 | 0 | e77c86 |
| v2.6.18 | Tag-only | 15/4/4 | 8/8 | 0 | 0 | 0 | 1/1/0/0 | 1 / 0 | 5/1/9 | certainty_parity, conditions, unknown_status, unknowns | 81/69/177/0 | 0 | e77c86 |
| v2.3.0 | Tag-only | 18/3/3 | 6/6 | 0 | 0 | 0 | 3/2/0/0 | 0 / 0 | 0/7/9 | certainty_parity, conditions, unknown_status, unknowns | 74/74/103/0 | 0 | e77c86 |
| v2.2.0 | Tag-only | 31/2/3 | 13/13 | 0 | 0 | 0 | 0/4/2/2 | 1 / 0 | 6/15/9 | certainty_parity, conditions, unknown_status, unknowns | 96/116/223/0 | 0 | e77c86 |
| v2.1.7 | Tag-only | 15/4/3 | 6/6 | 0 | 0 | 0 | 1/5/1/0 | 0 / 0 | 6/4/11 | certainty_parity, conditions, unknown_status, unknowns | 91/111/162/0 | 0 | e77c86 |
| v2.1.6 | Tag-only | 17/3/3 | 6/6 | 0 | 0 | 0 | 2/4/0/0 | 0 / 1 | 4/8/8 | certainty_parity, conditions, unknown_status, unknowns | 74/85/190/0 | 0 | e77c86 |
| v2.1.5 | Tag-only | 12/2/4 | 2/2 | 0 | 0 | 0 | 1/3/0/0 | 0 / 0 | 5/0/10 | certainty_parity, unknown_status, unknowns | 52/39/107/0 | 0 | e77c86 |
| v2.1.4 | Tag-only | 15/3/3 | 6/6 | 0 | 0 | 0 | 1/1/2/0 | 0 / 0 | 5/0/10 | certainty_parity, unknown_status, unknowns | 64/78/114/0 | 0 | e77c86 |
| v2.1.3 | Tag-only | 17/2/2 | 6/6 | 0 | 0 | 0 | 0/0/1/1 | 0 / 0 | 5/5/6 | certainty_parity, conditions, unknown_status, unknowns | 74/76/204/0 | 0 | e77c86 |
| v2.1.2 | Tag-only | 13/3/4 | 5/5 | 0 | 0 | 0 | 4/4/2/0 | 0 / 0 | 4/2/14 | certainty_parity, conditions, unknown_status, unknowns | 68/46/131/0 | 0 | e77c86 |
| v2.1.1 | Tag-only | 14/0/3 | 4/4 | 0 | 0 | 0 | 1/1/1/3 | 0 / 0 | 2/5/5 | certainty_parity, conditions, unknown_status, unknowns | 56/41/112/0 | 0 | e77c86 |
| v1.0.1 | Formal | 2/1/8 | 2/2 | 0 | 0 | 0 | 0/0/0/0 | 0 / 0 | 0/0/10 | unknowns | 29/29/65/0 | 0 | e77c86 |
| v1.0.0 | Formal | 18/5/5 | 14/24 | 10 | 0 | 0 | 0/0/0/0 | 0 / 0 | 3/0/10 | unknowns | 103/85/168/0 | 0 | e77c86 |
| v0.1.8 | Formal | 11/4/7 | 8/15 | 7 | 0 | 0 | 0/3/1/2 | 0 / 0 | 1/0/12 | certainty_parity, unknowns | 64/72/108/0 | 0 | e77c86 |
| v0.1.7 | Formal | 22/5/4 | 24/27 | 3 | 0 | 0 | 0/2/0/6 | 1 / 0 | 3/1/13 | certainty_parity, conditions, unknowns | 85/92/189/0 | 0 | e77c86 |

## 9. Open points

### (a) Tag-only release status wording

VERIFIED (`tag-only-release-status.json`, test `test_tag_only_records_and_site_data_show_tag_only_without_a_github_release`): for all 10 Tag-only versions (v2.1.1 to v2.1.7, v2.2.0, v2.3.0, v2.6.18) the record carries `release_classification.classification` `TAG_ONLY` and `github_release_exists` false; `published_date` is null; the site data index item, exported in memory from the record, carries `release_classification` `TAG_ONLY`. The Site (`site/src/lib/release.ts`, `Badges.astro`, `i18n.ts`) shows the badge "Tag-only (no GitHub Release)" / "タグのみ(GitHub Release なし)" from that field and does not render `release_status`. So the UI shows Tag-only and no GitHub Release deterministically, independent of what an Integration agent wrote.

Cause of the agent wording (REPORTED by the agents, consistent with the code): the bundle's release metadata line is built as `release_status=%s; published=%s` (`src/adp/agentic.py` line 222) and shows `unknown` for a tag without a Release, while the bundle's `release_classification` says `github_release_exists: false`. The record field `release_status` is `unknown` for these versions (VERIFIED). The two signals do not contradict each other but read as if they do.

Final claims that mention release status, as human review items (keyword match, label INFERENCE; the analyses were not edited):

| version | claim | kind | wording |
|---|---|---|---|
| v2.1.2 | unknowns-2 | UNKNOWN | states "no GitHub Release" |
| v2.1.3 | unknowns-2 | UNKNOWN | states tag-only, and also quotes `release_status=unknown` |
| v2.1.4 | unknowns-1 | UNKNOWN | says release status unknown only (no "no GitHub Release"; a human should compare) |
| v2.1.6 | unknowns-1 | UNKNOWN | says release status unknown only |
| v2.1.7 | unknowns-2 | UNKNOWN | says release status unknown only |
| v2.2.0 | unknowns-2 | UNKNOWN | states "no GitHub Release" |
| v2.3.0 | unknowns-3 | UNKNOWN | says the date "cannot be determined from the tag metadata" only |
| v2.6.18 | unknowns-1 | UNKNOWN | states tag only with no GitHub Release |
| v2.1.1, v2.1.5 | none | | no claim mentions release status |

The full text of each claim is in `tag-only-release-status.json`. Suggested human action: for v2.1.4, v2.1.6, v2.1.7 and v2.3.0 decide whether the sentence should say "no GitHub Release" (the Site badge already does). A later improvement, not done here: make the bundle line say "no GitHub Release" for TAG_ONLY candidates. That changes `analyze-prepare` output and was out of scope.

### (b) v2.1.6 Integration: "different B hash in WORKSPACE.json"

VERIFIED: nothing is inconsistent. `b05771f7...` is the sha256 of the starter worksheet file `worksheet/aidlc-tag-v2.1.6.json`. The same value is listed in the `WORKSPACE.json` of Agent A, Agent B and Integration (checked with `sha256sum` in the work tree). It is not B's output hash. B's output hash is `1040fd76...`, identical in the registration (`dual-run-manifest.json`), in the Integration output (`b_output_sha256`) and in the recomputed `output_sha256` of `agent-b-output.json`. The test `test_index_hashes_match_the_files_and_registrations_match_the_outputs` checks the A, B and Integration hashes of all 27 versions (registration, recomputation, Integration record). The Integration agent used the input values, which is correct. The confusion comes from `WORKSPACE.json` listing the worksheet file hash under `files` without saying so, next to the other file hashes.

## 10. Agent self-reported deviations (REPORTED by the agents; not platform-verified)

Full list in `AGENT-NOTES.md`. Main points:

- **v2.11.1 Integration** ran `ls /tmp` (a file named `access_token` was listed and NOT opened), `ls /projects/.kiro` and `ls -d /projects/sandbox/*`, and wrote helper scripts to `/tmp`. This violates the instruction "do not list /tmp or other directories". No credential was opened (REPORTED).
- **v1.0.1 Integration** ran `grep_search` across the whole work tree. Results showed lines of `agentic-analysis.schema.json` from other workspaces (WP4 and other WP6 versions). Only schema lines were seen, identical to its own copy; no other role's output was reported as seen. This violates the directory constraint.
- v2.3.0 Integration ran `ls ..` (names `agent-A`, `agent-B`, `integration`, `workspaces.json`; nothing opened) and a write outside its directory failed (read-only).
- v2.7.0 Integration tried to write at the file system root (failed). Stray empty files or directories in `/tmp` (`/tmp/x`, `/tmp/_x`, `/tmp/x.py`, `/tmp/gen_b.py`) were reported for v2.12.0, v2.11.5, v2.11.4, v2.11.2, v2.8.2, v2.7.0, v1.0.0, v2.6.18, v2.1.4 and v2.1.1. Several agents read their own platform spill files.
- v2.11.3: the A and B revisions used file-wide replacement of scheme strings; B's revision did not re-read the instructions or the bundle.
- v2.1.3 B and v2.1.2 B each used one reference over 5 to 6 units.
- **SC10 checklist ambiguity**: the item is phrased so that the honest answer is "no", but NO is rejected. v2.11.4, v2.7.0 and v2.1.2 Integration answered NOT_APPLICABLE; v2.1.1 Integration answered YES meaning "checked" (inverse semantics). The answers cannot be compared across versions. The wording should be fixed before the next run.
- Tag-only wording: see section 9 (a).

## 11. Limits

- **Independence** between A, B and Integration is NOT_GUARANTEED (`dual-run-manifest.json`: agent, context and model NOT_GUARANTEED; process ATTESTED_BY_OPERATOR_NOT_TECHNICALLY_VERIFIED). Separate directories and separate invocations reduce but do not prove independence. The two directory-listing deviations above show that an instruction-level constraint was broken twice.
- Model name: UNKNOWN for all runs. Credits: NOT_MEASURED. Agent seconds are REPORTED by the agents.
- Semantic support of the claims, recall of important changes and the truth of the FACT claims: NOT_MEASURED. Human fact checking: NOT_EXECUTED. The 931 review queue entries and the Tag-only items in section 9 are the starting points.
- Source-dependent measures cannot be recomputed from git alone (section 7).
- Gate REVIEW for every version is expected: every analysis has UNKNOWN items (`review.unknowns`).

## 12. Verification

`python3 -m pytest -q` and `git diff --check` pass (see the commit). New tests: `tests/adp/test_adp_backfill_wp6_evidence.py` (metrics recomputed, hashes, state, Metadata-only, Tag-only) and one test in `tests/adp/test_adp_backfill_batch.py` (history section).
