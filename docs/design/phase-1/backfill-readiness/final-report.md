# Backfill readiness: final report

Scope: Historical Backfill readiness and preparation of initial publication candidates for `awslabs/aidlc-workflows` (WP1 to WP8). Branch `feat/phase1-autonomous-mvp`.

Labels: VERIFIED (a command, test or file was read and agrees), REPORTED (stated by an agent or the orchestrator, not platform-verified), INFERENCE (a reasoned estimate), UNKNOWN, NOT_EXECUTED, NOT_MEASURED.

Nothing was published, delivered, merged or approved. `HUMAN_APPROVED` is set nowhere, `data/site-data/` was never written, no external LLM API was used, nothing was pushed. All 34 candidates are `REVIEW_REQUIRED`. Human fact checking is NOT_EXECUTED, so whether any claim is true is UNKNOWN. A Quality Gate verdict REVIEW means "a human must look", not "correct".

Related documents: `baseline.md` (FEAT-001), `design.md` (WP1 to WP3 and Inventory), `wp4-report.md`, `wp6-report.md`, evidence in `docs/evidence/phase-1/backfill-readiness/` (`inventory/`, `wp4/`, `wp4-rev1/`, `backfill/`, `review-package/`, `regression-results.md`).

## 1. Results per work package

| WP | Result | Status |
|---|---|---|
| Baseline (FEAT-001) | `baseline.md`. pytest 1241 passed and 1 skipped at the start (the skipped test needed `site/node_modules`) | VERIFIED |
| WP1 evaluation criteria | `design.md` section 1: two operating modes with separate priorities (item 2) | VERIFIED (document and tests) |
| WP2 Metadata-only and Tag-only | Release classification, `schemas/metadata-only-record.schema.json`, `src/adp/metadata_only.py`, UI badges, tests (items 3 and 4) | VERIFIED |
| WP3 analysis quality | Non-blocking checks in `coverage.py` and `quality.py` (reference correspondence, MINOR reason weakness, SEMANTIC_PARITY), instructions items 10 to 13, 14 tests. Shown as agent-check warnings only, not added to `quality_flags` | VERIFIED |
| Inventory refresh | Full snapshot, status COMPLETE (items 7 to 11) | VERIFIED |
| WP4 limited verification | v2.12.0 re-analysed with the final instructions, then one Integration revision (item 5). Transition decision GO (item 6) | VERIFIED measurements, INFERENCE decision |
| WP6 Historical Backfill | 34 of 34 targets DONE: 27 analyzed, 7 Metadata-only, 0 failed, 0 pending (`wp6-report.md`) | VERIFIED |
| WP7 Human Review Package | `scripts/backfill_review_package.py`, `review-package/` (34 entries plus index), 8 tests | VERIFIED |
| WP8 Regression | `regression-results.md`, item 16 | VERIFIED except the browser check |

## 2. Evaluation criteria: initial build and ongoing operation

Defined in `design.md` section 1 (VERIFIED as a document). The two are kept apart and their costs are not added.

- Initial Historical Backfill, priorities in order: coverage and completeness of the target versions, factual accuracy, usefulness of the technical analysis, evidence quality, ja/en semantic consistency. Run time, credits and human review count are recorded but are not a NO-GO reason by themselves.
- Incremental Update (after official publication), priorities in order: accuracy, update detection rate, freshness, human operating effort, credits, run time. Design rules: `NO_UPDATES` runs no AI analysis, an unchanged version is not analyzed again, a version with an open delivery PR is not opened twice, only new or changed versions are processed, a failed run can be resumed. These are design requirements, NOT_EXECUTED. The criteria are to be evaluated from 14 days of measured operation after official publication. Every Incremental Update figure is NOT_MEASURED until then.

## 3. Metadata-only implementation

VERIFIED (code, schema, tests: `tests/adp/test_adp_metadata_only.py`, 44 tests; `site/tests/metadata-only.test.ts`).

- Record kind `METADATA_ONLY` with its own schema. It holds facts only: version, commit, official source URL, published date with its state and source, release classification, the reason it is not analyzable. No claims, no analysis, no ja/en article. Fixed non-AI wording on the site.
- Own functions `gate_check`, `publication_check`, `site_item`, `site_detail`. `gate.py` and `publish_check.py` are unchanged and fail closed for this kind. `publication_check` is not wired into `publish-check`; that needs a human decision.
- Seven versions: v0.1.0 to v0.1.6 (reasons `NO_CHANGELOG_FILE` for v0.1.0 and v0.1.1, `NO_CHANGELOG_SECTION` for v0.1.2 to v0.1.6). All have `gate_check` PASS, `publishable` false, human approval NOT_GRANTED.
- UI: badge "No analysis" and the Metadata-only page without Quick Summary or claims, in en and ja (checked in the generated HTML, `regression-results.md`).

## 4. Tag-only implementation

VERIFIED (record fields, site data export in memory, tests: `tests/adp/test_adp_tag_only.py`, `backfill/tag-only-release-status.json`).

- Ten versions have a tag but no GitHub Release: v2.1.1 to v2.1.7, v2.2.0, v2.3.0, v2.6.18. They are analyzed (dual-agent) from the CHANGELOG section at the tag commit. The record carries `release_classification` `TAG_ONLY`, `github_release_exists` false, `published_date` null. The CHANGELOG heading date is kept as a separate field with a note that it is not a publication date.
- Update ids use `aidlc-tag-<version>`. The site shows the badge "Tag-only (no GitHub Release)" (en) and "GitHub Release なし" (ja) from the classification field, not from the analysis text.
- Open point for humans: in four versions (v2.1.4, v2.1.6, v2.1.7, v2.3.0) the only claim about release status says the status is unknown and does not say that no GitHub Release exists. Cause (REPORTED by the agents, consistent with the code): the input bundle line reads `release_status=unknown; published=unknown`. These claims are listed as review items in `review-package/`. The analyses were not edited. Whether tag-only versions may be published at all is a human decision.

## 5. v2.12.0 re-analysis result (WP4)

VERIFIED measurements (`wp4-report.md`, `wp4/`, `wp4-rev1/`); the analysis content is not human-verified.

- First pass (final instructions, three separate agents, model UNKNOWN): Gate REVIEW, 0 BLOCK, but 21 of 94 FACT claims repeated more than 200 consecutive source characters (pilot: 9 of 68) and one ja/en mismatch (`aws-developer-impact-2`). Verdict NO-GO for the full backfill.
- Integration revision 1 (a separate invocation): exactly 22 fields changed (en of 21 claims, ja of `aws-developer-impact-2`); A, B, comparison and new facts unchanged. After it: 0 FACT claims over 200 characters (longest 194, a small margin; 20 claims still have runs of 25 or more words), the ja/en mismatch fixed, Gate REVIEW, 0 BLOCK, delivery dry run `DRY_RUN_OK`. Final claims 102 (94 FACT, 4 INFERENCE, 4 UNKNOWN). Agent seconds 920 first pass plus 49 revision, REPORTED. Credits NOT_MEASURED.
- The revision agent did not reread the raw lines. The check that no number, version, code span, exit code, negation or condition was lost is a deterministic token check plus the evaluating agent's own reading (INFERENCE). Minor wording drifts are listed in `wp4-report.md` section 8.4 for human comparison.

## 6. Transition decision to the full backfill

GO (INFERENCE), reached after revision 1 with all nine transition conditions MET (`wp4-report.md` sections 4 and 8.5). The first pass was NO-GO with conditions 4 and 5 NOT_MET (VERIFIED). The full backfill was then executed (item 1, WP6). GO meant only "continue to generate candidates"; it is not publication approval and no publication decision was made.

## 7. Total count of the latest Inventory

110 versions (VERIFIED, `inventory/inventory-summary.json`, snapshot sha256 `4bb07d976a7f1cc4528866f8fbf90075d6294684a93aba0b76eac6341a4b283b`, fetched 2026-12-11T00:18:42Z, status COMPLETE). Composition: 100 GitHub Releases (76 of them prereleases, 24 formal) and 10 tags without a Release. Drafts: 0 visible, which is a lower bound because the run was unauthenticated (anything beyond that is NOT_MEASURED). Unretrievable: 0. Release note bodies were not used.

In scope for this backfill: 34 (24 formal plus 10 tag-only). The 76 prereleases are out of scope.

## 8. Analyzed count

27 (VERIFIED): 17 formal Releases (including v2.12.0) and 10 Tag-only. Tier DETAILED 16, STANDARD 11. Quality Gate REVIEW for all 27, 0 BLOCK. Totals (`backfill/metrics.json`, recomputed byte-identically in WP8): 1112 final claims (907 FACT, 96 INFERENCE, 109 UNKNOWN), 553 of 586 CHANGELOG units cited, 33 units judged MINOR.

## 9. Metadata-only candidate count

7 (VERIFIED): v0.1.0, v0.1.1, v0.1.2, v0.1.3, v0.1.4, v0.1.5, v0.1.6.

## 10. Tag-only candidate count

10 (VERIFIED), all among the 27 analyzed. None has a GitHub Release.

## 11. Unprocessed and failed counts

Unprocessed (PENDING): 0. Failed: 0 (VERIFIED, `backfill/backfill-state-final.json`, `PROGRESS.md`). One version, v2.11.3, failed once and was recovered by validator-driven revisions of A and B (REPORTED history in `index.json`). v2.12.0 had one Integration revision.

## 12. Analysis quality and residual issues

Mechanical results (VERIFIED, `metrics.json`):

- Gate REVIEW 27 of 27, 0 BLOCK. Reason codes: `review.unknowns` 27, `quality.certainty_parity` 25, `quality.conditions` 20, `review.unknown_status` 10 (the Tag-only versions).
- FACT claims over the 200-character verbatim limit: 0. High-priority units not analyzed: 0. High-priority units: 317, of which 1 is marked MINOR (v2.8.1, flag `IMPORTANT_UNIT_MARKED_MINOR`).
- ja/en heuristic flags in records: negation 118, condition 92, hedge 53, certainty 40. They are heuristics with false positives.
- Contradictions between A and B reported by Integration: 10 (v0.1.7, v2.2.0, v2.6.18, v2.9.0, v2.11.0, v2.11.1 x2, v2.11.4, v2.12.0 x2). Unsupported claims dropped: 5 (v2.1.6, v2.7.0, v2.8.0, v2.11.2, v2.11.4). Counts are REPORTED by Integration; the package lists each one.
- 931 mechanical review queue entries (P1 191, P2 380, P3 360).

Residual issues (VERIFIED as present, effect UNKNOWN):

1. Semantic support of claims, recall of important changes, and the truth of the FACT claims are NOT_MEASURED. Cited-unit coverage is a mechanical upper bound.
2. Independence of A, B and Integration is NOT_GUARANTEED (agent, context, model). Process independence is attested by the operator, not technically verified. Model identity is UNKNOWN. Agreement between A and B is not independent verification.
3. SC10 in the semantic checklist is ambiguous (the honest answer is "no" but NO is rejected). Answers are YES (meaning "checked") or NOT_APPLICABLE and are not comparable across versions.
4. SEMANTIC_PARITY and the other parity warnings are token heuristics.
5. v2.8.1: one HIGH-priority unit is marked MINOR; the reason is the agent's judgment.
6. Agent self-reported deviations (REPORTED): stray scratch files in `/tmp`; v2.11.1 Integration listed `/tmp` (a file named `access_token` appeared and was not opened) and other directories; v1.0.1 Integration grepped across the whole work tree and saw schema lines from other workspaces. Two instruction-level constraints were broken. Details per version are in the review entries.
7. FACT claims still copy long runs from the source (20 claims in v2.12.0 have runs of 25 or more words). The rule is only enforced at 200 characters.
8. Input bundles hold raw source text and are not committed; only hashes are. Source-dependent metrics are stored in `source-measures.json` and are recomputable only with the work tree.

## 13. Number of human review targets

34 review entries (VERIFIED, `review-package/`): 27 analyzed (10 of them Tag-only) and 7 Metadata-only, plus the index `review-package/index.md`. The generated checklist holds 2024 items (VERIFIED count: per-version Gate failures, quality flags, MINOR reasons, contradictions and unsupported drops, new facts, release-status claims, agent notes, standing checks, and the mechanical review queue entries). The priority order for reading is in the index. Nothing was reduced to a sample.

## 14. Agent execution time

Initial build only; these figures are not a forecast of operation.

- Agent seconds for the 27 analyzed versions, REPORTED by the agents: 13234 s in total (about 3 h 41 min of summed agent time; A and B ran in parallel, so this is not wall time): Agent A 3861, Agent B 3174, Integration 6124, revision runs 75. v2.12.0 accounts for 969 s of that (920 first pass, 49 revision).
- Wall time of the WP6 batches from the first batch to the Metadata-only step: about 1 h 38 min (INFERENCE from manifests and state, `wp6-report.md` section 2).
- Time spent by the orchestrating agents on WP1 to WP3, WP7 and WP8 and on reading and fixing tooling: UNKNOWN (not recorded).
- Python test runs: full suite 28.5 s, Vitest 126 s (VERIFIED, `regression-results.md`).

## 15. Kiro credit consumption

NOT_MEASURED. The platform gave no credit report for any run. No credit number is estimated here. Ongoing operation cost: NOT_MEASURED (no operation has run).

## 16. Regression results

Detail in `docs/evidence/phase-1/backfill-readiness/regression-results.md` (VERIFIED unless noted):

- Python full suite 1375 passed, 789 subtests passed (after the review round; Backfill group now also includes the gate re-run tests). Dual-Agent 130, Inventory 16, Backfill 79 (plus 4 in `test_adp_backfill_gate_rerun.py`), Metadata-only 44, Tag-only 4, Gate 72, Publication Gate 37, past evidence immutability 63: all passed. `git diff --check` and `git diff --check 8fe8137 HEAD` clean.
- `verify-refs` on the 27 candidate records: 638 references MATCH at their pinned commits, 0 other results.
- Quality Gate re-executed on the 27 records with the committed script `scripts/backfill_gate_rerun.py` (tests: `tests/adp/test_adp_backfill_gate_rerun.py`): same verdict and reason codes as committed for 27 of 27, apart from a `permission.collect` `SOURCE_DISABLED` difference caused by the current registry, reported separately by the script (INFERENCE: the sources were enabled during the runs). The script rebuilds a minimal plan per record because the original `plan.json` is not committed.
- Publication Gate: `publish-check` rejects the repository (no published index) and rejects a data directory built from the unapproved candidates. `data/` does not exist and was not written.
- Past evidence: 529 added paths and 0 modified or deleted under `docs/evidence`, all under `backfill-readiness/`.
- UI: Vitest 312 passed, Astro Check 0 errors, Astro Build ok, and a limited regression with an analyzed, a Tag-only and a Metadata-only candidate in a temp directory outside git: badges and wording correct in en and ja.
- NOT_EXECUTED: browser check (no Chromium in the sandbox).

## 17. Independent review results

- Reviewer: a separate `semantic_reviewer` run, not one of the analysis (Agent A, Agent B, Integration) or implementation runs. Model: UNKNOWN. It is an AI review and is not human approval (VERIFIED from the review file).
- Round v1 verdict: **APPROVED**, no blocker. Full text: `docs/evidence/phase-1/backfill-readiness/review/review-1.md` (copy of the review file in the task directory). Seven non-blocking issues, handled as follows:

| # | Issue | Handling |
|---|---|---|
| 1 | Tag-only wording: v2.1.4, v2.1.6, v2.1.7, v2.3.0 say only "release status unknown". | Left for the human reviewer. Listed in `review-package/index.md` under "Explicit human check items" (item 1) and residual issue 8, and in the per-version files. Not fixed in the bundle line: analysis content is not edited in this round. |
| 2 | Agent boundary violations (v2.11.1 `ls /tmp` and `/projects` listings, v1.0.1 cross-workspace grep). | Recorded as process deviations in item 12 (residual issue 6) and `backfill/AGENT-NOTES.md`; review package index residual issue 9. A stricter instruction wording or sandbox restriction before recurring runs is left open (NOT_EXECUTED). |
| 3 | SC10 checklist wording is ambiguous. | Left for the human reviewer and a later instruction change. Review package index residual issue 1 and the SC10 items in each version file. |
| 4 | 303 ja/en parity flags and 931 review-queue items unresolved. | Left for the human reviewer. Gate REVIEW is not read as passed; see item 12 and `review-package/index.md` (residual issue 3, per-version review items). |
| 5 | v2.8.1 has one high-priority unit marked MINOR (`IMPORTANT_UNIT_MARKED_MINOR`). | Left for the human reviewer. Review package index residual issue 4 and `review-package/v2.8.1.md`. |
| 6 | Browser check NOT_EXECUTED (no Chromium). | Left for a sandbox with a browser (`site/tests/browser/viewports.playwright.mjs`). Listed under "Not executed" below. |
| 7 | Stale test count (1370) and the item 17 placeholder. | Addressed now: item 17 filled, counts updated to the real run (1375 passed), `git diff --check 8fe8137 HEAD` recorded clean. |

Additional review points handled in this round: the Gate re-run comparison was not reproducible because its script was not committed. Addressed now with `scripts/backfill_gate_rerun.py` and tests. The review asked for a check of the long runs retained in `wp4/` (possible): `wp4/README.md` now labels that evidence as defect evidence with over-limit runs, not a publication candidate. The review also found that the Gate flag alone would not have caught the v2.12.0 verbatim problem (the first-pass Gate was REVIEW); that stays as the stated limit of the Gate.

The earlier independent evaluation of the previous state (79/100, CONDITIONAL PASS, REPORTED by the orchestrator) does not cover this work.

## 18. Storage location of publication candidates

All under `docs/evidence/phase-1/backfill-readiness/` (VERIFIED, hashes in `backfill/index.json`):

- Analyzed candidate records: `backfill/versions/<version>/record.json` for 26 versions, with `integration-output.json`, `agent-a-output.json`, `agent-b-output.json`, `gate-result.json`, `dual-run-manifest.json`, `delivery-result.json` (dry run) beside it.
- v2.12.0: `wp4-rev1/record/aidlc-release-v2.12.0.json` (and its Gate, Integration and dry run files in `wp4-rev1/`).
- Metadata-only candidates: `backfill/metadata-only/candidates/<version>.json`, with `report.json`.
- Human review package: `review-package/index.md` and `review-package/<version>.md`, including each candidate's `content_sha256`.
- Not stored in git: input bundles (raw source text; sha256 only) and the work tree outside the repository.
- Not written: `data/site-data/`. The candidates are evidence, not published data.

## 19. Final HEAD SHA

Reported in the final message of the run. A commit cannot contain its own SHA, so it is not written here.

## 20. Human final approval procedure

Steps for a human. Agents may not do any of them.

1. Open `review-package/index.md`. Read the residual issues and the overall list. Start with entries that have contradictions, unsupported drops, the HIGH unit marked MINOR (v2.8.1), or Tag-only wording problems (v2.1.4, v2.1.6, v2.1.7, v2.3.0).
2. For each analyzed entry, fact-check: read the CHANGELOG section for the version, then walk the FACT to Evidence table and open each pinned URL. Compare the ja and en text with the pinned lines. Check the Breaking Changes and applicability items. Confirm that no important change is missing (recall is NOT_MEASURED). Tick the review items in the entry and record the result outside the generated files (they are regenerated and compared byte for byte by a test).
3. Fix or reject. A claim that is wrong needs a new analysis run or an edited record through the normal pipeline. Do not hand-edit evidence files.
4. Decide Tag-only publication: confirm on GitHub that no Release exists for each of the ten tags, decide whether tag-only entries are shown at all, and decide the wording for versions whose claims say only "unknown".
5. Decide Metadata-only publication for v0.1.0 to v0.1.6: confirm the facts on GitHub, decide whether facts-only entries are shown, and decide whether `publication_check` is wired into `publish-check` (not done).
6. Approve: only a human sets the human review marker (`HUMAN_APPROVED`) on a record, through the Human Gate process in `docs/ops/publication-boundary.md`. Then run the Publication Gate (`publish-check`) on the real `data/` directory.
7. Publish and deliver: a human enables delivery (`ADP_ENABLE_REMOTE_WRITES=1`, `deliver --execute`), reviews and merges the pull request, and deploys. Then the 14-day operation measurement for the Incremental Update criteria can start.

Forbidden for agents: setting `HUMAN_APPROVED`, writing `data/site-data/`, pushing or creating pull requests outside the orchestrator's instruction, deploying, registering scheduled tasks, changing GitHub settings, calling an external LLM API, editing past evidence, and treating a Gate REVIEW verdict as approval.

## Not executed

- Publication, delivery (`--execute`), merge, deployment: NOT_EXECUTED.
- Human fact checking and the Human Gate: NOT_EXECUTED.
- Publication Gate on real published data: NOT_EXECUTED (there is no `data/`).
- 14-day operation measurement and any Incremental Update figure: NOT_EXECUTED, NOT_MEASURED.
- Browser check of the new badges: NOT_EXECUTED (no browser in the sandbox).
- Credit measurement: NOT_MEASURED. Model identification: UNKNOWN.
- Human review of this round: NOT_EXECUTED (the AI review in item 17 is not human approval).
