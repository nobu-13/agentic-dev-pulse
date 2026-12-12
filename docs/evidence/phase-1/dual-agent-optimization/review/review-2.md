# Round 2 review: dual-agent quality optimization and backfill pilot (final state)

Round 2 on `feat/phase1-autonomous-mvp`, `6e8f94c..dc57760`. All 10 round 1 findings are fixed in the code, tests and documents, and the fixes introduced no blocking defect. The final report and pilot report label their evidence correctly, state the comparison limits, say that the Integration Agent improvement is not shown, and keep full backfill at NO-GO. Remaining items are wording overclaims about A/B independence, one weakened delivery check, and heuristic edges in the new blocking regex. No forbidden action and no credential access was found.

Watch for:
- (confirmed) `final-report.md:39` says A and B "never saw each other's output or any r2 result by construction". Item 3 of the same report says sibling directories and earlier evidence stay readable, and `pilot-report.md:45` says "neither output existed while the other worked" although Agent A finished 28 s before Agent B (200 s and 228 s). Only process independence, REPORTED by the agents, holds.
- (confirmed) The round 1 fix for old dual records lets any record without `integration_checks` skip the derived-block comparison (`dual.py:796-800`). A new record whose block is deleted now passes delivery verification.
- (confirmed) The budget-excuse check is a blocking validator error driven by a loose regex (`coverage.py:33-36`). It refuses unrelated reasons such as "Changed default limit for the cap parameter; quotes unaffected." and passes paraphrases such as "Quote allowance exhausted." The pilot never exercised it.

**Verdict**: APPROVED

## High-level view

Coverage now rests on reference ranges instead of the 1,500-character quote budget. The mechanism reproduces the WP5 numbers. The pilot shows that agents write reference links and cite every unit, with a caveat the reports state: the cited count is an upper bound, and the pilot used earlier instruction versions than the final ones. The reports do not claim that coverage is meaningful, that review load fell, or that the Integration instructions helped.

The Integration checks and review queue add flags and an ordering. They remove nothing and change no Gate. The queue is one entry per reference, and some flags are aggregated into a single entry, so queue length is a lower bound on judgments. The reports say the queue is not smaller than before.

Workspaces enforce what is handed over and audit it afterwards. The output directory is now audited for links and extra files. Everything else, including reading siblings, the repository source and `/tmp`, is instruction-only, and the documents say so. The two sentences above about A/B independence are the only places where the wording goes further than that.

The final report's numbers match `metrics.json` and the commit history. The NO-GO is consistent with the evidence.

<details>
<summary>Issues (9)</summary>

1. **A/B independence "by construction" (MINOR, confirmed)** — `final-report.md:39` and `pilot-report.md:45`. Replace with "process independence only; REPORTED by the agents; sibling directories and r2 evidence were readable". Drop "neither output existed while the other worked" (A's output sat in its directory for about 28 s while B ran) or restrict it to the shared `--out` directory.
2. **Delivery check skips the block when absent (MINOR, confirmed)** — `dual.py:796-800`. The omission cannot be told from an old record. Mark new records (a version field in `dual_analysis`) and require the block when it is present in the schema version, or document that deleting it is accepted.
3. **Budget-excuse regex (MINOR, confirmed)** — `coverage.py:33-36`, used as an error at `agentic.py:651`. It has false positives ("limit" plus "quotes" in unrelated sentences, "no space between...") and misses synonyms ("allowance", "capacity"). Keep it a refusal only for the narrow phrases, or make it a flag. Add these cases to `test_legitimate_reasons_are_not_refused_as_budget_excuses`. Say in `final-report.md` item 1 that it is a heuristic.
4. **Item 1 does not say the pilot ran earlier instructions (MINOR, confirmed)** — `final-report.md:10-11` presents the pilot result directly after the list of final changes. The limit is in `pilot-report.md` section 3 and in item 13 only. Add "pilot used earlier instruction versions (the verbatim rule was added after it)" to item 1.
5. **Dangling reference to round 2 (MINOR, confirmed)** — `final-report.md:66` points to `review/review-2.md`. The evidence `review/` directory holds only `review-1.md`. Copy this file there or reword before the final commit.
6. **Feedback gap in `agent-check` (NOTE, confirmed)** — `workspace.py:268-272` warns only about NOT_ANALYZED and MINOR. Broad references and long verbatim runs, the two issues the pilot found, appear only after ingest. Add `reference_breadth` and a verbatim count to the warnings.
7. **Aggregated queue entries (NOTE, confirmed)** — `BROAD_REFERENCE_COVERAGE`, `VERBATIM_RUN_OVER_QUOTE_LIMIT` and `IMPORTANT_UNIT_*` each give one entry for many units or claims. Item 11 of the final report ("about 770 queue entries") is therefore a lower bound. Say so. The 200-character text cut (`integration_checks.py:116`) also drops most of the claim ids from the verbatim entry; the full list stays in `quality_flags`.
8. **Priority test restates a constant (NOTE, confirmed)** — `test_coverage_inflation_flags_are_in_the_second_review_priority` compares the dict to itself. Assert on a built queue instead.
9. **Orchestrator `/tmp` listing (NOTE, confirmed)** — `design.md:71,77` records that the orchestrator listed `/tmp` and a process list. `final-report.md:31` says only that the orchestrator never opened `/tmp/access_token`. State the listing there too, since the same report lists "not listing /tmp" as a rule for agents.

</details>

<details>
<summary>Details</summary>

### Round 1 findings: verification

Finding 1 (old dual records). Fixed in `dual.py:796-802` with `test_record_ingested_before_integration_checks_still_passes_delivery_verification`. The test builds the old record by deleting the key from a new one, so it covers the logic but not a record produced by the old code. The side effect is issue 2. The weakened part is only the derived queue and flags, which the Quality Gate recomputes, so the effect is small, but the check is no longer tamper-evident for that block.

Finding 2 (pilot-report section 5). Fixed. Section 5 now says mechanical citation works (VERIFIED), meaningfulness is NOT_MEASURED, and the budget rule was not exercised.

Finding 3 (run and revision labels). Fixed. Runs and revisions are REPORTED in `pilot-report.md` 4.7, `final-report.md` items 5 and 6.

Finding 4 (headline row). Fixed. The 4.1 table row for v2.10.0 reads "9 / 9 (5 of the 9 only through one 9-unit range)". Final report item 1 repeats it.

Finding 5 (queue wording and grouping). Fixed. All documents say "one per reference", state that all codes are kept and only the highest-priority text is shown, and that the queue is not comparable with the old count.

Finding 6 (contradictory rules). Fixed in `workspace.py:40-45` and instruction section O: running the named commands and importing `adp.pinning.range_sha256` is allowed, reading source is not. The pilot prompts in `evidence/.../prompts/` still carry the older, stricter text, and the final report states this in item 3.

Finding 7 (`output/` audit). Fixed in `workspace.py:184-191` (links, directories and extra files refused) and `workspace.py:290-291` (collect re-checks). `test_collect_refuses_symlink_directory_and_extra_files_in_output` covers both. A symlinked directory elsewhere in the workspace (for example `input/x -> ..`) is not reported by the audit, because `os.walk` lists it under directory names and does not follow it. It is not copied by collection, so the effect is limited to the audit record.

Finding 8 (negative tests). Fixed with six legitimate wordings. See issue 3 for what is still not covered.

Finding 9 (priority). Fixed in `integration_checks.py:36-37` (both P2). See issue 8 for the weak test.

Finding 10 (dangling reference, `/tmp` label). `credits-procedure.md:30` now points to an existing item. `design.md:71` uses REPORTED for the `/tmp` statement.

### Labels and overclaims in the final report

Numbers recomputed against `metrics.json`: coverage 87/87 and 9/9 against 45/64 and 44/92; quote characters 1,280 to 1,490 for the baseline A and B outputs; queue entries 79, 20, 70, 61 with P1/P2/P3 splits; integration flag counts 13/1, 12/3, 2/0; ja/en proxy 73.0%, 90.3%, 86.6%, 83.1%; text growth 44,301 against 26,696 characters (+66%, +22% per unit); agent seconds 645 + 262 = 907; the two-point fit (218 s + 4.9 s per unit, 13 + 0.76 per unit) gives about 8,500 s and about 770 entries over 543 bullets. All match. `git diff --check` is clean and the full suite (1,242 passed, 789 subtests) was re-run at HEAD.

Credits are NOT_MEASURED, human fact checking is NOT_DONE (not in the label list at the top, a cosmetic gap), the resume is "simulated, code path VERIFIED", model names UNKNOWN, runs REPORTED. Improvement is not asserted: item 2 says "improvement not shown", item 1 lists the length and verbatim costs, and item 13 gives NO-GO with conditions. "Full isolation is not claimed" appears in item 3, the module docstring, the brief and instruction section O.

### Forbidden actions

The diff against the base touches `src`, `tests`, `scripts`, `docs/ops` (one file, additive), `docs/design` and new files under `docs/evidence/phase-1/dual-agent-optimization/`. It changes no `data/`, `site-data`, `.github`, schema, Gate, quality, publish-check, registry or Scheduled Task file. Existing evidence is not modified (no M entries under `docs/evidence`); two tests widen their allow-lists for the new directory, the same pattern as the earlier `dual-agent/` directory. The added source and scripts contain no network client, subprocess or LLM SDK, and a scan of the added lines found no token-like strings. Of the three edited existing test files, two only widen an allow-list and one follows the checklist growth and the section-hash link; none loosens a check. `git status` is clean. I did not open or list `/tmp`.

### Coverage and budget-excuse behavior

Spot runs of `budget_excuse`: "Ran out of budget." and "Documents limit: no space between sections is fixed" and "Changed default limit for the cap parameter; quotes unaffected." are refused. "Quotes would exceed the 1,500 character allowance.", "Quote allowance exhausted." and "Not enough quote capacity remained." pass. Because the rule is a hard validator error that applies regardless of prompt version, an old output whose reason contains such a phrase would fail re-verification. The WP5 evidence and test fixtures pass, so no known case is affected.

### Workspace audit limits

`_clean` hides only paths with two or more segments (`workspace.py:222`), so the report's "no absolute paths" holds for the validator messages the tests exercise but is not guaranteed for every message. This is the same trust level as the rest of the module and is not a new concern beyond the wording.

</details>

<details>
<summary>File map</summary>

Reviewed with `git diff 6e8f94c..HEAD -- src tests scripts docs/ops docs/design`, plus `docs/evidence/phase-1/dual-agent-optimization/` (metrics, prompts, README, regression results, review-1).

- `src/adp/coverage.py`: unit table, reference plan, coverage report, budget-excuse regex, flags.
- `src/adp/integration_checks.py`: integration flags, grouped review queue, priorities.
- `src/adp/workspace.py`: per-role directories, audit, `agent-check`, collection.
- `src/adp/dual.py`: SC11/SC12, requirements, stored-block verification.
- `src/adp/backfill.py`: section-hash link, init refusal, agent seconds.
- `src/adp/agentic.py`, `cli.py`: budget-excuse error, flags, new commands.
- `docs/ops/agentic-analysis-instructions.md`: sections M, N, O.
- `docs/design/phase-1/dual-agent-optimization/`: design, pilot report, final report, credits, targets.
- `tests/adp/`: 42 new tests, 8 evidence tests, 3 edited tests.

Full diff: `git diff 6e8f94c..HEAD`.

</details>
