# WP8 regression results (backfill readiness)

Run on branch `feat/phase1-autonomous-mvp` after the WP7 commit `69fed37` (review package generator, tests, generated package). Node 24 and Python 3.11 in the sandbox. Every row below is VERIFIED (a command was run and its result read) unless marked NOT_EXECUTED. No push, no PR, no deployment, no `data/site-data/` write, no external LLM API.

## Python

| Check | Command | Result |
|---|---|---|
| Full suite | `python3 -m pytest -q` | 1375 passed, 789 subtests passed (about 29 s), run after the review-round commit (1371 before it, plus 4 gate re-run tests) |
| Dual-Agent tests | `pytest -q tests/adp/test_adp_dual.py test_adp_dual_wp5.py test_adp_dual_optimization.py test_adp_dual_optimization_evidence.py test_adp_integration_evidence.py` | 130 passed |
| Historical Inventory tests | `pytest -q tests/adp/test_adp_inventory.py` | 16 passed |
| Backfill tests | `pytest -q tests/adp/test_adp_backfill.py test_adp_backfill_batch.py test_adp_backfill_wp4_evidence.py test_adp_backfill_wp6_evidence.py test_adp_backfill_review_package.py` | 79 passed |
| Metadata-only tests | `pytest -q tests/adp/test_adp_metadata_only.py` | 44 passed |
| Tag-only tests | `pytest -q tests/adp/test_adp_tag_only.py` | 4 passed |
| Quality Gate tests (incl. WP3 analysis-quality checks) | `pytest -q tests/adp/test_adp_gate.py tests/adp/test_adp_analysis_quality_wp3.py` | 72 passed |
| Publication Gate tests | `pytest -q tests/adp/test_adp_publish_check.py` | 37 passed |
| Past evidence immutability tests | `pytest -q tests/adp/test_adp_technical_evidence_audit.py tests/adp/test_adp_pre_acceptance.py` | 63 passed |
| Whitespace | `git diff --check` and `git diff --check 8fe8137 HEAD` (whole branch range against the start commit) | clean (no output, exit 0), re-run after the review round |
| Gate re-run | `python3 scripts/backfill_gate_rerun.py` and `pytest -q tests/adp/test_adp_backfill_gate_rerun.py` | 27 of 27 match, 4 passed |

## Evidence verification

- `verify-refs` (read-only, GitHub contents API, network open): `PYTHONPATH=src python3 -m adp.cli verify-refs --package aidlc --detail <record>...` on the 26 candidate records under `backfill/versions/*/record.json` plus the v2.12.0 record in `wp4-rev1/record/`. Summary `{"MATCH": 638}`: 638 evidence references checked at their pinned commits (line number, line hash, quote, blob), 0 mismatches, 0 unpinned, 0 unreadable. This checks that a reference points at the cited bytes. It does not check that the claim is supported by them (NOT_MEASURED until human fact checking). The JSON report was written outside git (work tree).
- Metrics recomputation: `python3 scripts/backfill_wp6_metrics.py metrics --out <tmp>` is byte-identical to the committed `backfill/metrics.json`. `python3 scripts/backfill_wp6_tagonly_check.py --out <tmp>` is byte-identical to the committed `backfill/tag-only-release-status.json`.
- Review package: `tests/adp/test_adp_backfill_review_package.py` (8 tests) regenerates the package and compares it byte for byte with the committed files.

## Quality Gate re-execution

`gate.run_gate` was run again for the 27 analyzed records (committed record plus the `plan.json` of the work tree, current registry). Verdict and reason codes equal the committed `gate-result.json` for 27 of 27 (REVIEW, 0 BLOCK from quality or evidence checks) with one environmental difference: the current registry has the collection sources disabled, so every run additionally reports `permission.collect` (`SOURCE_DISABLED`) as BLOCK. The committed results were produced when the sources were enabled for the run. This is INFERENCE from the failure detail; it was not changed or worked around in the repository. The comparison is now reproducible: `python3 scripts/backfill_gate_rerun.py` (committed, offline) rebuilds a minimal plan per record because the original `plan.json` is not committed, re-runs the Gate and compares verdict and reason codes with the committed `gate-result.json`. It reports the `SOURCE_DISABLED` registry difference separately (27 of 27 records show `permission.collect`) and counts it as no mismatch. Result: `records=27 match=27 mismatch=0`.

## Publication Gate

- `PYTHONPATH=src python3 -m adp.cli publish-check` on the repository: `REJECTED NO_PUBLISHED_INDEX` (no `data/site-data/index.json`; nothing is published), exit 1.
- `publish-check --dir <temp data dir holding site data exported from the REVIEW_REQUIRED candidates>`: `REJECTED NOT_CANONICAL_DIR`, exit 1. The unapproved candidates cannot be published through the check.
- `tests/adp/test_adp_publish_check.py`: 37 passed (unapproved records, preview data, Metadata-only and Tag-only are rejected by positive-evidence rules).
- `data/` does not exist in the working tree and no file under `data/` is tracked. `git diff` of the task range touches no `data/` path.

## Past evidence immutability

`git diff --name-status 6d4d5a1^ HEAD -- docs/evidence` (6d4d5a1 is the first commit of this task): 529 entries (including the WP7 review package), all `A` (added), none `M` or `D`; every added path is under `docs/evidence/phase-1/backfill-readiness/`. The byte-identity tests (`test_past_evidence_is_byte_identical`, allowlist for the new directory) pass. The only modified document outside evidence is `docs/ops/agentic-analysis-instructions.md` (FEAT-003, intended).

## UI (changed in FEAT-002)

| Check | Command | Result |
|---|---|---|
| Vitest | `cd site && ASTRO_TELEMETRY_DISABLED=1 npm test` | 23 files, 312 tests passed (126 s) |
| Astro Check | `ASTRO_TELEMETRY_DISABLED=1 npx astro check` | 0 errors, 0 warnings, 0 hints |
| Astro Build (default data) | `ASTRO_TELEMETRY_DISABLED=1 npm run build` (out dir outside git) | 19 pages built |
| Build with real candidates | `ADP_SITE_DATA=<temp dir outside git> ADP_BASE=/ npm run build` | 21 pages built |

Limited regression with candidate data (temp data dir outside git, built from committed records with the repository's own exporters: v2.8.1 analyzed Formal Release, v2.1.4 analyzed Tag-only, v0.1.0 Metadata-only; `review_status` REVIEW_REQUIRED, `published` false). Generated HTML read for en and ja (VERIFIED by string and `data-badge` checks):

- Analyzed Formal Release page (v2.8.1): `data-badge` review and state only, no Tag-only or Metadata-only badge, Quick Summary (クイックサマリー), FACT and UNKNOWN labels present.
- Tag-only page (v2.1.4): `data-badge="tag-only"`, text "Tag-only (no GitHub Release)" (en) and "GitHub Release なし" (ja), analysis sections present, review badge present.
- Metadata-only page (v0.1.0): `data-badge="metadata-only"`, "No analysis" (en) and "分析なし" (ja), no Quick Summary, no claims, no Tag-only badge.
- Updates list shows all three versions in both languages with the matching badges; `<html lang>` is `en` and `ja`.
- No page shows an approval marker.

Not executed:

- NOT_EXECUTED: browser check (`site/tests/browser/viewports.playwright.mjs`, `docs/ops/ui-browser-check.md`). No Chromium or `chrome-headless-shell` is installed in the sandbox, so overflow, viewport, keyboard and screenshot checks were not run for the new badges. The Vitest builds and the HTML check above are the substitute.
- NOT_EXECUTED: deployment, Pages preview deployment, Publication Gate on real data, Human Gate, delivery (`--execute`), the 14-day operation measurement.
