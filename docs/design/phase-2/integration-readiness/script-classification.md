# Integration readiness: classification of the Phase 1.1 scripts against the WP6 script audit

Status: documents only. No script was run, imported or changed, no test or audit file was changed. Phase 1.1 files were read with `git show` / `git diff` against `origin/feat/phase1.1-content-quality-hardening` (`8c82fd2`, Draft PR #19, not accepted). The only execution was the repository's static AST scanner `tests/adp/wp6_script_scan.py` (it parses, never imports or runs) on copies extracted to `/projects/sandbox/.ir-scripts/` outside the repository; that directory was deleted afterwards. Phase 2 branch at `c22d28e`, `origin/main` at `e2aea21`.

Labels: **VERIFIED** (read or computed in this audit), **INFERENCE** (from code reading, not executed), **UNKNOWN**, **NOT_EXECUTED**.

## 1. How many scripts Phase 1.1 adds

`git diff --name-only origin/main...origin/feat/phase1.1-content-quality-hardening -- scripts/` lists **15** files, not 18 (VERIFIED):

- 7 top-level: `scripts/phase1_1_artifact_hashes.py`, `phase1_1_findings.py`, `phase1_1_lang_residue.py`, `phase1_1_remediation_matrix.py`, `phase1_1_review_build.py`, `phase1_1_safety_review.py`, `phase1_1_wp9_candidates.py`;
- 8 in the sub-directory `scripts/_wp9/`: `ja_part1.py`, `ja_part2.py`, `round1.py` to `round6.py`.

No existing script is modified (VERIFIED: all entries are `A`). The figure "18" in `docs/design/phase-2/wp7-1/phase1-1-conflict-matrix.md` and `FINAL_REPORT_JA.md` has no counting rule recorded and cannot be reproduced from the diff (UNKNOWN origin). Other executable files Phase 1.1 adds are outside `scripts/` and outside the WP6 scope: 6 Playwright probes `docs/evidence/phase-1.1/content-quality-hardening/ui/browser-probes/*.mjs` (they write screenshots and `probe.json` to the absolute path `/projects/sandbox/_adp/out`, outside the repository; VERIFIED by reading) and new browser tests under `site/tests/browser/`.

**Does the WP6 audit see `scripts/_wp9/`?** No (VERIFIED). `wp6_script_scan.scan_dir` uses `Path(scripts_dir).glob("*.py")` and `test_adp_wp6_audit.py::test_every_script_is_classified_exactly_once` uses `(REPO / "scripts").glob("*.py")`; both are non-recursive. `script-audit-r2.md` section 3 says sub-directories (`poc-04d`, `poc-07c`) are not counted. A recursive glob is not a fix by itself: it would also pull in the 9 Python files under `scripts/poc-04d/` and `scripts/poc-07c/` (VERIFIED by `git ls-tree`).

## 2. The existing rule (summary of `docs/design/phase-2/wp6/script-audit-r2.md`)

43 scripts in `scripts/*.py`; 42 with a write construct; 0 Phase 0 writers; 33 with a frozen Phase 1 destination (31 direct, 2 indirect); classes A 18, B 14, B2 1, C 8, D 1, N 1. A sink is frozen if its traced path can contain a constant matching `FROZEN = re.compile(r"phase-[01]\b|^docs/evidence/?$")` (`wp6_script_scan.py` line 18). Fixed frozen path = A, frozen default plus option = B, option only = C, other sinks = D, no sinks = N. Tests: `tests/adp/test_adp_wp6_audit.py` and `tests/adp/test_adp_wp6_review_r1.py` lines 185 to 303.

**Rule defect found (VERIFIED):** `phase-[01]\b` matches `phase-1.1` because `.` is a word boundary. The scanner therefore treats every `docs/evidence/phase-1.1/...` destination as frozen Phase 0/1 evidence. The guard itself does not: `evidence_guard.FROZEN_ROOTS = ("docs/evidence/phase-0/", "docs/evidence/phase-1/")` (line 51) with trailing slashes. So the scan and the guard disagree on Phase 1.1.

## 3. The 15 Phase 1.1 scripts

Write targets are relative to `ROOT = Path(__file__).resolve().parent.parent` (the repository), not to the working directory. "Scan" is the computed class of the existing scanner on the merged set (43 existing plus 7 top-level); `_wp9` files were scanned as their own directory. No Python script imports a network module (`urllib`, `socket`, `requests`, `http`) (VERIFIED by grep).

| # | Script | Category | Write targets (how chosen) | Can write outside its area? | Network | Scan (existing rule) | Label |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `phase1_1_artifact_hashes.py` | writes Phase 1.1 evidence | `docs/evidence/phase-1.1/content-quality-hardening/artifact-hashes.json` (line 32), fixed. `sys.argv[1:]` selects `write` or `check` (default `check`, read only). Reads both Phase 1.1 doc trees | no | none | A (1 sink, constant `phase-1.1`) | VERIFIED |
| 2 | `phase1_1_findings.py` | writes Phase 1.1 evidence | `EVID.mkdir` and `unified-findings.json`, `audit-input-manifest.json` under the same directory (lines 110 to 112), fixed. `sys.argv[1]` `generate` writes; default `validate` reads | no | none | A (3 sinks) | VERIFIED |
| 3 | `phase1_1_lang_residue.py` | read-only | none. Reads `data/site-data/updates/*.json`, `data/site-data/index.json` and `site/dist/ja` or `--dist` (read from `sys.argv`) | n/a | none | N (0 sinks; passes the N write-pattern regex) | VERIFIED |
| 4 | `phase1_1_remediation_matrix.py` | writes Phase 1.1 evidence | `unified-findings.json` and `remediation-matrix.json` (lines 123 to 124), fixed. `sys.argv[0]` `write` writes; default `check`. Loads `phase1_1_findings.py` with the `importlib` idiom. Rewrites the same `unified-findings.json` that `phase1_1_findings.py generate` writes, so the two are order dependent (INFERENCE) | no | none | A (2 sinks) | VERIFIED |
| 5 | `phase1_1_review_build.py` | other: temporary review build (caller-chosen output) | `--out DIR` or a new `tempfile.mkdtemp` (line 73). Writes `<out>/site-data/` (via `adp.sitedata.export_site_data` and `shutil.copy` from `data/site-data/updates`), `<out>/dist`, `<out>/xdg` through `npm run build` (line 83, `ADP_OUT_DIR`), then `shutil.rmtree(out)` unless `--keep` (line 86). Guard (lines 39 to 41) refuses only if `<out>/site-data` is under `ROOT/data` or `ROOT/docs` | **yes**, see blocker B-1: `data.mkdir` (line 75) runs before the guard, `dist`/`xdg` and the `rmtree` are not guarded, and any other repository path is accepted | Python: none. `npm run build`: UNKNOWN (NOT_EXECUTED; telemetry is disabled by env) | C (`out` option only); also a `data/` scan hit at line 52, a false positive: the `data` constant is the copy source, the destination is `<out>/updates/` | VERIFIED (reading), INFERENCE (npm side) |
| 6 | `phase1_1_safety_review.py` | read-only | none (prints only). Reads `data/site-data/updates/aidlc-*.json` and a caller directory `CL_DIR` from `sys.argv[1]` | n/a | none (the caller fetches the CHANGELOG files) | N | VERIFIED |
| 7 | `phase1_1_wp9_candidates.py` | writes Phase 1.1 evidence | Fixed `OUT = docs/evidence/phase-1.1/content-quality-hardening` (line 34): `candidates/<update_id>/record.candidate.json` and `diff.json`, `human-review-package/<update_id>.md`, `README.md`, `approval-needed.json`, `article-revision-manifest.json`, `candidates/basis-ja-drafts.json`. `update_id` is the directory name under `data/updates/` (read only). **No CLI and no check mode: every invocation rewrites the set** | no (paths are built under `OUT`; `update_id` comes from repository directory names) | none | A (10 sinks) | VERIFIED |
| 8 | `_wp9/ja_part1.py` | other: data module | none. Defines the list `JA1` (machine-drafted Japanese basis text). No I/O, no `__main__` | n/a | none | not scanned (sub-directory); N if scanned | VERIFIED |
| 9 | `_wp9/ja_part2.py` | other: data module | none (`JA2`) | n/a | none | not scanned; N | VERIFIED |
| 10 | `_wp9/round1.py` | other: in-memory transform library | none. Functions mutate a candidate dict passed in (`apply_text_fixes`, `apply_claim_refs`, `apply_added_claims`, `apply_action_fixes`, `apply_qs_ids`, `apply_claim_edits`, `apply_added_qs`) and hold `TITLES`, `AWS_OVERRIDES`. Imports `round2` to `round6` from `sys.path` set by the caller | n/a | none | not scanned; N | VERIFIED |
| 11 to 15 | `_wp9/round2.py` to `round6.py` | other: data and transform tables | none (replacement tables, `re` only) | n/a | none | not scanned; N | VERIFIED |

The `_wp9` modules decide the content that script 7 writes into Phase 1.1 evidence and are imported by `tests/adp/test_wp9_candidates.py` (VERIFIED, line 17). They are evidence generators by delegation, with no write of their own.

Summary by category (15 files): read-only 2 (`lang_residue`, `safety_review`); writes Phase 0/1 evidence **0**; writes Phase 1.1 evidence 4 (`artifact_hashes`, `findings`, `remediation_matrix`, `wp9_candidates`); writes Phase 2 evidence 0; writes production data (`data/`, site data, `packages/`) **0**; other 9 (`review_build` temporary build; 8 `_wp9` libraries without I/O). VERIFIED by static reading; that no branch writes elsewhere at run time is INFERENCE (nothing was run).

## 4. Merged audit table (existing rule, `scripts/*.py` only)

Under the existing counting rule the merged set is **50** scripts (43 + 7), not 61; the 8 `_wp9` files are not counted. "Filed" is the class in `script-audit-r2.md` or, for new rows, the class this audit proposes; "Scan" is the computed class. Existing rows where filed and scan differ are the documented exceptions (indirect libraries, flag and argv overrides, B2). All 43 existing scan results are identical with and without the Phase 1.1 files present (VERIFIED).

| # | Script | Origin | Filed | Scan | Sinks | `data/` scan hit |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `approved_content_approval` | existing | A | A | 1 |  |
| 2 | `approved_content_bind` | existing | A | A | 2 |  |
| 3 | `approved_content_build_verify` | existing | A | A | 2 | yes |
| 4 | `approved_content_delta` | existing | B | A | 1 |  |
| 5 | `approved_content_gate_verify` | existing | A | A | 9 | yes |
| 6 | `approved_content_register` | existing | A | A | 7 | yes |
| 7 | `audit_docs` | existing | A | A | 6 |  |
| 8 | `backfill_batch` | existing | B | A | 25 |  |
| 9 | `backfill_gate_rerun` | existing | D | D | 3 |  |
| 10 | `backfill_review_package` | existing | B | B | 3 |  |
| 11 | `backfill_wp4_metrics` | existing | C | C | 1 |  |
| 12 | `backfill_wp6_collect` | existing | B | B | 15 |  |
| 13 | `backfill_wp6_metrics` | existing | B | B | 3 |  |
| 14 | `backfill_wp6_tagonly_check` | existing | B | B | 1 |  |
| 15 | `candidate_r2_data` | existing | N | N | 0 |  |
| 16 | `candidate_r2_gate` | existing | A (indirect) | D | 2 |  |
| 17 | `candidate_r2_review` | existing | A (indirect) | D | 2 |  |
| 18 | `closure_review_package` | existing | B | B | 1 |  |
| 19 | `closure_tagonly_revision` | existing | B | B | 12 |  |
| 20 | `dual_pilot_make_config` | existing | A | A | 1 |  |
| 21 | `dual_pilot_metrics` | existing | C | C | 1 |  |
| 22 | `dual_publication_targets` | existing | C | C | 2 |  |
| 23 | `dual_wp5_metrics` | existing | C | C | 2 |  |
| 24 | `final_publication_verify` | existing | A | A | 10 |  |
| 25 | `integrated_review_package` | existing | A | A | 2 |  |
| 26 | `integrated_wp7_verify` | existing | A | A | 9 |  |
| 27 | `phase1_1_artifact_hashes` | Phase 1.1 | A now; P11 under the proposed rule | A | 1 |  |
| 28 | `phase1_1_findings` | Phase 1.1 | A now; P11 | A | 3 |  |
| 29 | `phase1_1_lang_residue` | Phase 1.1 | N | N | 0 |  |
| 30 | `phase1_1_remediation_matrix` | Phase 1.1 | A now; P11 | A | 2 |  |
| 31 | `phase1_1_review_build` | Phase 1.1 | C | C | 4 | yes (false positive) |
| 32 | `phase1_1_safety_review` | Phase 1.1 | N | N | 0 |  |
| 33 | `phase1_1_wp9_candidates` | Phase 1.1 | A now; P11 | A | 10 |  |
| 34 | `phase1_candidate_r2` | existing | A | A | 13 |  |
| 35 | `phase1_technical_audit` | existing | A | A | 6 |  |
| 36 | `preview_artifact` | existing | C | C | 7 |  |
| 37 | `recovery_batch` | existing | B2 | B | 21 |  |
| 38 | `recovery_reuse_provenance` | existing | A | A | 1 |  |
| 39 | `recovery_review_package` | existing | B | B | 2 |  |
| 40 | `recovery_wp1_integration_check` | existing | B | B | 7 |  |
| 41 | `recovery_wp1_restore` | existing | B | B | 4 |  |
| 42 | `recovery_wp1_root_cause` | existing | A | A | 2 |  |
| 43 | `recovery_wp3_verify` | existing | A | A | 31 |  |
| 44 | `recovery_wp7_finalize` | existing | B | B | 3 |  |
| 45 | `source_final_ingest_readiness` | existing | C | C | 3 |  |
| 46 | `source_final_license_audit` | existing | C | C | 3 |  |
| 47 | `source_final_registry_proposal` | existing | A | A | 3 |  |
| 48 | `source_final_used_files_audit` | existing | C | C | 2 |  |
| 49 | `source_registry_reingest` | existing | B | B | 15 |  |
| 50 | `source_registry_review_package` | existing | B | B | 1 |  |

Outside the count: `scripts/_wp9/` 8 files (N, libraries), `scripts/poc-04d/` and `scripts/poc-07c/` (unchanged).

### 4.1 Counts

| Count | Now (43) | Merged, existing regex (50) | Merged, proposed rule (50) | Label |
| --- | --- | --- | --- | --- |
| scripts | 43 | 50 | 50 | VERIFIED |
| with a write construct | 42 | 47 | 47 | VERIFIED (scan) |
| frozen destination, direct | 31 | 35 (the 4 Phase 1.1 writers counted as frozen through the regex defect) | 31 | VERIFIED (scan with both regexes) |
| frozen destination, indirect | 2 | 2 | 2 | VERIFIED |
| frozen destination, total | 33 | 37 | 33 | VERIFIED |
| Phase 1.1 evidence destination | n/a | n/a | 4 | VERIFIED |
| not frozen | 10 | 13 | 13 (C 9, D 1, N 3) | VERIFIED |
| Phase 0 writers | 0 | 0 | 0 | VERIFIED |
| `data/` scan hits | 3 | 4 | 4 | VERIFIED |
| verified `data/` writers | 1 (`approved_content_register`) | 1 | 1 | VERIFIED (reading) |
| classes | A 18, B 14, B2 1, C 8, D 1, N 1 | A 22, B 14, B2 1, C 9, D 1, N 3 | A 18, B 14, B2 1, **P11 4**, C 9, D 1, N 3 | VERIFIED |

Proposed rule (not implemented): narrow the frozen pattern to `phase-[01](?![.\w])` and add a separate pattern `phase-1\.1\b` for a new class P11 "fixed Phase 1.1 evidence destination". With the narrowed pattern the 43 existing classifications are unchanged and only the 4 Phase 1.1 writers move (from A to computed D, to be filed as P11) (VERIFIED by scanning the extracted copies with both patterns). Whether P11 means "frozen" or "append-only" depends on the open evidence-governance decision for `docs/evidence/phase-1.1/` (WP7.1 FINAL_REPORT_JA item 4). If humans decide Phase 1.1 evidence is frozen like Phase 1, the 4 writers become frozen-evidence writers and the "frozen total" becomes 37 by decision, not by regex accident.

## 5. Changes the WP6 audit tests will need after Phase 1.1 acceptance (not made now)

| File and test | Current pin | Needed change | Label |
| --- | --- | --- | --- |
| `docs/design/phase-2/wp6/script-audit-r2.md` (or a new `script-audit-r3.md`, then repoint `DOC_R2` in `test_adp_wp6_audit.py` line 11 and `AUDIT` in `test_adp_wp6_review_r1.py` line 21) | classes JSON (43 names), meta JSON (`counts`, `data_scan_hits`) | add the 7 names (4 to P11 or A, `phase1_1_review_build` to C, 2 to N); `data_scan_hits` += `phase1_1_review_build`; `data_writers_verified` stays `["approved_content_register"]`; counts per section 4.1; keep the line "Changed: nothing under `scripts/`." | INFERENCE |
| `tests/adp/test_adp_wp6_audit.py::test_every_script_is_classified_exactly_once` (line 19) | `len(actual) == 43` | 50 | VERIFIED (glob result) |
| `tests/adp/test_adp_wp6_audit.py::test_unwritten_class_has_no_write_constructs` (line 27) | N names | `phase1_1_lang_residue`, `phase1_1_safety_review` pass the regex (VERIFIED) | none |
| `tests/adp/test_adp_wp6_audit.py::test_scripts_dir_unchanged_by_wp6` (line 39) | `git diff HEAD -- scripts` empty | none on a committed integration branch; it failed in the WP7.1 trial only because the merge was uncommitted | INFERENCE |
| `tests/adp/test_adp_wp6_audit.py::test_script_audit_names_frozen_roots_and_defers_changes` (line 33) | `script-audit.md` names every `FROZEN_ROOTS` entry | only if the guard adds `docs/evidence/phase-1.1/` to `FROZEN_ROOTS`; then `script-audit.md` must name it | INFERENCE |
| `tests/adp/test_adp_wp6_review_r1.py::test_every_script_is_classified_once_and_matches_the_static_scan` (line 212) | `== 43`; class to scan mapping | 50; add a branch for the P11 class (computed D under the narrowed pattern, or A if the pattern is kept) | VERIFIED (count), INFERENCE (code) |
| same file, `test_audit_counts_follow_the_stated_rule` (line 269) | `(43, 42, 31, 2)`, counts dict, `A+B == 33` | `(50, 47, 31, 2)` with the proposed rule (or `(50, 47, 35, 2)` and total 37 with the current regex); new counts dict; A+B check stays 33 with the proposed rule | VERIFIED (scan numbers) |
| same file, `test_no_script_writes_to_phase_0_and_data_writers_are_known` (line 259) | `data_scan_hits` list | add `phase1_1_review_build` | VERIFIED (scan) |
| same file, `test_argv_option_lookups_are_filed_as_overridable` (line 292) | class A scripts may not use `sys.argv` except `approved_content_approval`, `integrated_wp7_verify` | if the 3 command-word scripts (`artifact_hashes` line 42, `findings` line 122, `remediation_matrix` line 138) are filed as A, extend the exception tuple (they read a command word, not a path). Not needed if they are filed as P11 and the test keeps checking A only | VERIFIED (AST), INFERENCE (fix) |
| same file, `test_scanner_detects_writes_to_frozen_evidence_and_ignores_reads` (line 185) | fixture cases | add a case: a `docs/evidence/phase-1.1/...` write is not frozen (proposed rule) | INFERENCE |
| `tests/adp/wp6_script_scan.py` line 18 | `FROZEN` regex | narrowed pattern plus a Phase 1.1 pattern (proposed rule) | INFERENCE |
| `_wp9` coverage | not scanned | either glob `scripts/_wp9/*.py` explicitly (not recursively, because of the poc directories) or add a test that `_wp9` files have no write construct and no `__main__` | INFERENCE |

Do not migrate old scripts as part of this (out of scope, unchanged from `script-audit.md` sections 3 to 5).

## 6. Blockers and decisions for the human

| # | Item | Severity | Label |
| --- | --- | --- | --- |
| Freeze check | **No Phase 1.1 script writes into `docs/evidence/phase-0/` or `docs/evidence/phase-1/`, and none writes `data/`, `data/site-data/` or `packages/`.** No conflict with the Phase 0/1 full freeze was found | none | VERIFIED (static), runtime NOT_EXECUTED |
| B-1 | `phase1_1_review_build.py` deletes the `--out` directory with `shutil.rmtree` (line 86) unless `--keep` is given, and accepts any path outside `ROOT/data` and `ROOT/docs`. `--out .` (repository root) or `--out site` would delete that directory after the build. `data.mkdir(parents=True)` (line 75) runs before the guard, so `--out data/x` or `--out docs/evidence/phase-1/x` creates empty directories there before the `ValueError`. The default (fresh temp dir) is safe | **blocker** for running it; a Phase 1.1 fix decision (refuse any `--out` inside the repository and any existing non-empty directory, or never `rmtree` a caller-supplied path) | VERIFIED (reading) |
| B-2 | The WP6 scan regex treats `phase-1.1` as frozen Phase 0/1 evidence, unlike `evidence_guard.FROZEN_ROOTS`. Updating the audit pin with the current regex would file 4 Phase 1.1 writers as Phase 1 class A and raise the frozen total to 37 by accident | blocker for the audit update; decide the rule first | VERIFIED |
| B-3 | Governance of `docs/evidence/phase-1.1/` (frozen vs append-only) is open. It decides whether the 4 Phase 1.1 writers become frozen-evidence writers after acceptance. `phase1_1_wp9_candidates.py` has no check mode, so any run rewrites the candidate set for the 34 records | decision | VERIFIED (code), decision pending |
| B-4 | Count mismatch: Phase 2 documents say 18 new scripts; the diff has 15 (7 counted by the audit rule, 8 in `_wp9/`) | correct the documents at integration | VERIFIED |
| B-5 | `phase1_1_findings.py generate` and `phase1_1_remediation_matrix.py write` both rewrite `unified-findings.json`; running `generate` after `write` resets the applied statuses | note for Phase 1.1 operators | INFERENCE |
| B-6 | `npm run build` side effects (network, caches inside `site/`) in `phase1_1_review_build.py` | unknown | UNKNOWN, NOT_EXECUTED |
