# Historical backfill readiness: Metadata-only contract, quality checks, full AI-DLC backfill, review package (v1)

The change adds a separate Metadata-only record contract and release classification (with minimal Tag-only and Metadata-only UI markers), non-blocking quality checks for verbatim runs, reference-range coverage, MINOR reasons and ja/en token parity, and a batch helper for the backfill. It then uses them to run the full AI-DLC backfill: 27 analyzed candidates (17 formal Releases, 10 Tag-only) and 7 Metadata-only candidates, all REVIEW_REQUIRED. Evidence and a per-version human review package are committed under `docs/evidence/phase-1/backfill-readiness/`. The Quality Gate and Publication Gate code paths for analyzed records are unchanged, nothing is registered in `data/`, and past evidence is untouched (the 529 evidence entries in the range are all additions). `pytest` gives 1371 passed, `git diff --check 8fe8137 HEAD` is clean, and `scripts/backfill_wp6_metrics.py` reproduces the committed `metrics.json` byte for byte.

Watch for: (1) four of the ten Tag-only records say the release status is "unknown" and never say that no GitHub Release exists, because the bundle's `release_status=unknown` line conflicts with `github_release_exists=false` (confirmed, `tag-only-release-status.json`); (2) two agents broke the instruction-level directory rules (one listed `/tmp` and saw a file named `access_token`, one grepped other workspaces); both self-reported, no credential was opened (confirmed in `AGENT-NOTES.md`, REPORTED by the agents); (3) 303 ja/en parity flags and 931 review-queue items are left for the human reviewer, so the Gate verdict REVIEW on all 27 records says little about semantic accuracy (confirmed, `metrics.json`); (4) the browser and viewport check was NOT_EXECUTED for the new badges (confirmed).

**Verdict**: APPROVED

## High-level view

The Metadata-only contract lives in its own module, schema and gate/publication functions. It is not wired into `publish-check` or `gate.run_gate`, so analyzed-record rules are not relaxed, and the contract refuses analysis keys at any depth and any guessed date. Tag-only is a classification carried through bundle, record and site data. It uses the `aidlc-tag-<v>` ids, has a null `published_date`, and the CHANGELOG heading date is stored separately and labelled as not a release date. The UI change is small: two badges, a "date unknown" placeholder and validation of the two new fields.

The new quality checks are all warnings (agent-check, review queue, flags) and none of them can BLOCK, which matches the instruction. They would not have caught the v2.12.0 verbatim problem on their own; the Gate flag existed and the new agent-check warning moves the same measurement before collection, which is what made the Integration revision fix it.

The backfill ran through `scripts/backfill_batch.py` with state saved per batch. Fixes found during the run (agent-check URL parity, stale-instruction rebuild, per-role instruction hash, tag-only ids) were committed with tests. Results: Gate REVIEW 27 of 27, no BLOCK, 0 FACT claims over 200 characters, 0 high-priority units not analyzed. The largest quote anywhere in the committed outputs is 157 characters. Committing the A, B and Integration outputs (about 600 KB per version, 7.5 MB in total) is acceptable here. The prompts hold instructions only, and no input bundles are committed.

<details>
<summary>Issues (7)</summary>

1. **Tag-only wording without "no GitHub Release" (likely)**: v2.1.4, v2.1.6, v2.1.7 and v2.3.0 state "release status unknown" and never that no Release exists. The bundle release-metadata line (`release_status=unknown; published=unknown`) contradicts `release_classification`. Fix the bundle line for tag candidates and have the human reviewer check these four articles; the UI badge already says "no GitHub Release".
2. **Agent boundary violations (confirmed, REPORTED)**: v2.11.1 Integration ran `ls /tmp`, `ls /projects/.kiro` and `ls -d /projects/sandbox/*`; v1.0.1 Integration grepped across other workspaces. Record them in the final report as process deviations, and make the instruction wording or a sandbox restriction stricter before the recurring runs.
3. **Checklist item SC10 ambiguity (confirmed)**: the honest answer is "no", but NO is rejected, so agents answered NOT_APPLICABLE or inverted it. Reword the item.
4. **Unresolved ja/en parity and review load (confirmed)**: 303 parity flags, 931 queue items (P1 191, P2 380, P3 360) and `quality.certainty_parity` on 25 versions. The human reviewer must work these. The final report should keep them from being read as "passed".
5. **One high-priority unit marked MINOR (confirmed)**: v2.8.1 (`IMPORTANT_UNIT_MARKED_MINOR`). It needs an explicit reviewer decision.
6. **Browser check NOT_EXECUTED (confirmed)**: no Chromium in the sandbox, so overflow, keyboard and viewport checks of the new badges are missing. Run `site/tests/browser/viewports.playwright.mjs` where a browser exists.
7. **Stale count and placeholder in the docs (confirmed)**: `regression-results.md` says 1370 passed, but HEAD gives 1371. Item 17 of the final report is a placeholder. Update both after this review.

</details>

<details>
<summary>Details</summary>

## Metadata-only and Tag-only correctness

The seven Metadata-only candidates (v0.1.0 to v0.1.6) are all FORMAL_RELEASE with a confirmed Release-metadata date, `github_release_exists` true, reason `NO_CHANGELOG_FILE` or `NO_CHANGELOG_SECTION`, and no analysis keys. `gate_check` PASS, `publishable` false and `human_approval` NOT_GRANTED are recorded. Dates are only copied from Release metadata, and the contract rejects a Tag-only record that has a Release date or `github_release_exists` true.

The ten Tag-only analyzed records carry `published_date: null` and `release_classification.published_date_state: UNKNOWN`. The CHANGELOG heading date is carried separately with a note. Site data and the index get `release_classification`, and the list and detail pages show the Tag-only badge in both languages. The record's `release_status` is still the string `unknown` (not "stable"), which is why the wording gap in Issue 1 appears in article text: four of the ten articles say "unknown status" as the only statement, two have no claim about release status, and four correctly say no GitHub Release exists. Nothing presents a Tag-only version as a formal Release.

## Gates for analyzed records

The diffs to `quality.py`, `coverage.py`, `agentic.py` and `workspace.py` only add checks. The new checks (`REFERENCE_UNIT_WITHOUT_CLAIM`, `MINOR_REASON_WEAK`, `SEMANTIC_PARITY`, verbatim warnings) are explicitly kept out of `quality_flags` so recorded evidence hashes stay unchanged, and they are surfaced only in agent-check. `gate.py` and `publish_check.py` are not modified. The Gate re-run in `regression-results.md` matched the committed verdicts for 27 of 27, apart from `permission.collect` (`SOURCE_DISABLED`) caused by the current registry. That explanation is INFERENCE by the author and the comparison script is not committed, so the re-run cannot be reproduced from the repository.

The correspondence check is lexical (a shared anchor or two content words), so a unit can still pass when a claim shares words with it without covering the change (likely). Semantic support stays NOT_MEASURED in the report.

## Backfill run, revisions and evidence handling

`revise_item` lets a DONE item be re-completed only when the new Integration run has a later registered revision, the same input hashes and identical A and B outputs, and it leaves the DONE item unchanged on any problem. The previous candidate is kept in `revisions`. This keeps duplicate prevention intact. v2.12.0 is the NO-GO to GO case (21 verbatim FACTs, then fixed by an Integration revision); v2.11.3 also has a revision, and metrics list both.

All numbers checked match: the report's 27/7/0, 17 formal and 10 Tag-only, 907 FACT claims, 0 over 200, 13234 agent seconds (REPORTED) and Gate REVIEW 27. Credits are NOT_MEASURED. The committed A, B and Integration outputs contain claims with quotes of at most 157 characters; I did not measure verbatim runs of the A/B outputs before Integration, and the WP4 NO-GO evidence for v2.12.0 includes the 21 over-limit claims (possible; check that the retained long runs in `wp4/` are acceptable as quoted evidence of a defect).

## Agent-process deviations

`AGENT-NOTES.md` lists many stray `/tmp` writes and spill-file reads, all benign. The two substantive ones are the `ls /tmp` that exposed a file name `access_token` (not opened) and the cross-workspace grep that showed only schema lines. The instruction text is the only enforcement of these constraints; a sandbox-level restriction would be reliable.

</details>

<details>
<summary>File map</summary>

Full diff: `git diff 8fe8137..HEAD` (575 files, mostly evidence).

- `schemas/metadata-only-record.schema.json`, `src/adp/metadata_only.py`: Metadata-only contract, classification, separate gate and publication checks.
- `src/adp/agentic.py`, `sitedata.py`, `backfill.py`, `cli.py`: Tag-only classification and ids, site-data fields, `--version` and `--revision`.
- `src/adp/coverage.py`, `quality.py`, `workspace.py`: non-blocking quality checks and agent-check warnings.
- `scripts/backfill_batch.py`, `backfill_wp6_metrics.py`, `backfill_wp6_tagonly_check.py`, `backfill_review_package.py`: batch helper, metrics, Tag-only check, review package generator.
- `site/src/**`, `site/tests/metadata-only.test.ts`: badges, validation, i18n, styles.
- `docs/ops/agentic-analysis-instructions.md`: section M items 10-13.
- `docs/evidence/phase-1/backfill-readiness/`: inventory, wp4, wp4-rev1, backfill (27 analyzed records, 7 Metadata-only, batches, metrics), review-package, regression-results.md.
- `docs/design/phase-1/backfill-readiness/final-report.md`: final report (item 17 pending).
- `tests/adp/*`: tests for the above; one edited allowlist in two audit tests.

</details>
