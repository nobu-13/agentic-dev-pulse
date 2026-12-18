# WP6 script audit, revision 2 (replaces the classification in `script-audit.md`)

Status: static audit, now computed by a scan test (`tests/adp/test_adp_wp6_review_r1.py` with `tests/adp/wp6_script_scan.py`). No script was run and no script was changed. Phase 1 evidence is frozen; nothing was written to it. `script-audit.md` stays as the first version; its section 6 classification is superseded by this file, and its sections 3 to 5 (migration targets, deferral, old runbooks) still apply.

Changed: nothing under `scripts/`.

## 1. What was wrong in the first version

The first classification was a keyword search that nobody checked per script. The review found two errors and the scan found a third:

| Script | First version | Now | Reason |
|---|---|---|---|
| `approved_content_build_verify` | D (no frozen write) | A | line 181 writes `production-build-results.json` into `docs/evidence/phase-1/approved-content-registration`, no option |
| `backfill_batch` | C (caller chosen) | B | the `PROGRESS.md` step writes the committed copy `docs/evidence/phase-1/backfill-readiness/backfill/PROGRESS.md` unless `--no-commit-copy` is given |
| `approved_content_delta` | B (overridable) | B (overridable) | corrected after review v2: first revision 2 filed it as A ("no command line options"), but line 169 reads `--out` from `sys.argv`; the scan does not see `sys.argv` option lookups, so a test pins this by source check |
| `recovery_batch` | B (overridable) | B2 | `--evidence-dir` is refused unless it is below Phase 1 `reproducible-recovery`, so it cannot leave frozen evidence |
| `candidate_r2_gate` | C | A (indirect) | it writes only when `phase1_candidate_r2` calls `run(..., OUT_EV)` with a Phase 1 path |
| `candidate_r2_review` | A | A (indirect) | same: `phase1_candidate_r2` calls `write(os.path.join(OUT_DOC, ...))` |

## 2. How the classification is computed and tested

The scan (`wp6_script_scan.py`) parses every `scripts/*.py` with `ast` and never imports or runs it. A write sink is `write_text`, `write_bytes`, `mkdir`, `touch`, `unlink`, `open(..., "w"/"a"/"x")`, `shutil` and `os` copy, move, remove and rename calls, and plain helper calls named `write*`, `save*` or `emit*`. For each sink the path expression is traced back through assignments, function parameters (bound to call arguments), return values of local functions, `self.x = ...` attribute assignments, constants of sibling scripts (`import x`, or the `importlib` loading idiom) and `argparse` options with their defaults. A path that can contain a string constant matching `phase-0` or `phase-1` (or `docs/evidence` itself) is a frozen destination. If the path also depends on an option, the constant is a default or a base (class B); otherwise it is fixed (class A). A sink whose path depends only on an option is class C. A script with sinks and neither is class D; a script without sinks is class N. When a script has no such direct sink, calls to a writing function of a sibling script count as sinks.

The test fails when:

1. a script is missing from the classes or is listed twice;
2. a script filed as A is not computed as A (an indirect library needs a named caller that is itself class A and calls it);
3. a script filed as B, C, D or N does not have that computed class (the single exception is a script whose frozen write is switched off by a named flag; the test also checks that the flag and its `if not a.flag` guard exist in the source);
4. any script with a frozen write is filed under a class that denies it;
5. a Phase 0 destination is found (none is);
6. the counts in section 3 differ from the scan.

The scanner itself is tested on small sources (a write to a frozen path is found, a read of the same path is not, option defaults, `str.replace` is not a sink).

Limits: the trace follows names and attributes by name inside one script, so it can add a constant that belongs to a different value with the same name (over-approximation) and it can miss a path built through objects it does not follow (under-approximation, which is why the two library scripts above are declared with a named caller and checked by reading). It does not know whether a branch runs. The result is a static classification, not proof that a given invocation writes.

## 3. Counting rule and the "28 versus 30 versus 42" question

Counting rule, applied to the 78 files in `scripts/*.py` (the sub-directories `poc-04d` and `poc-07c` are not counted):

| Count | Rule | Value |
|---|---|---|
| scripts | files in `scripts/*.py` | 78 |
| with a write construct | at least one write sink in the scan | 65 (12 scripts have none, see class N) |
| frozen destination, direct | a sink whose path can contain a Phase 0 or Phase 1 evidence constant (A and B) | 31 |
| frozen destination, indirect | library scripts that write only when a class A caller passes a frozen path | 2 |
| frozen destination, total | direct plus indirect (A 18, B 14, B2 1) | 33 |
| no frozen destination | C 19, D 13, N 12 | 44 |

"42" in the first version is the "with a write construct" row. "30" was the hand count of A and B in the first version, which contained the classification errors above. "28" came from the mission text; no rule behind it is recorded anywhere in the repository, so it cannot be reproduced and is not used. The numbers that count are the table above, and the test keeps them true.

## 4. Data directory

The scan flags three scripts whose write paths can contain a `data/` constant: `approved_content_register`, `approved_content_build_verify` and `approved_content_gate_verify`. Reading the code: `approved_content_register` writes `data/updates/*` and `data/site-data/*` (the AI-DLC production data; `--check` rebuilds in a temp directory); `approved_content_build_verify` only removes and rebuilds the git-ignored `site/dist-test/<name>` directory (the `../data/site-data` value is an environment string for the build, not a path it writes); `approved_content_gate_verify` copies `data/` into a temp directory and mutates the copy. So `approved_content_register` is the only script that writes the repository `data/`. This replaces the earlier unverified sentence about other scripts. The test pins the three scan hits and the one verified writer.

## 5. Classes

| Class | Meaning | Count |
|---|---|---|
| A | a write sink with a fixed Phase 1 destination, no option changes it (two libraries are indirect) | 18 |
| B | the destination is a Phase 1 default, an option or flag redirects or switches it off (`backfill_batch`: `--no-commit-copy`; `approved_content_delta`: `--out` read from `sys.argv`) | 14 |
| B2 | the default is a Phase 1 directory and the option is confined to a sub-directory of Phase 1 (`recovery_batch`) | 1 |
| C | the destination comes from a required or caller supplied option, or the work area is outside the repository | 19 |
| D | writes only fixed non-frozen paths, temp or git-ignored directories | 14 |
| N | no write | 12 |

No script writes to `docs/evidence/phase-0/`. `audit_docs.py` and `phase1_technical_audit.py` mention it as a read input only.

## 6. Classification (machine readable)

The test reads these two blocks.

```json
{
 "A_fixed_frozen_destination": [
  "approved_content_approval",
  "approved_content_bind",
  "approved_content_build_verify",
  "approved_content_gate_verify",
  "approved_content_register",
  "audit_docs",
  "candidate_r2_gate",
  "candidate_r2_review",
  "dual_pilot_make_config",
  "final_publication_verify",
  "integrated_review_package",
  "integrated_wp7_verify",
  "phase1_candidate_r2",
  "phase1_technical_audit",
  "recovery_reuse_provenance",
  "recovery_wp1_root_cause",
  "recovery_wp3_verify",
  "source_final_registry_proposal"
 ],
 "B_frozen_default_overridable": [
  "approved_content_delta",
  "backfill_batch",
  "backfill_review_package",
  "backfill_wp6_collect",
  "backfill_wp6_metrics",
  "backfill_wp6_tagonly_check",
  "closure_review_package",
  "closure_tagonly_revision",
  "recovery_review_package",
  "recovery_wp1_integration_check",
  "recovery_wp1_restore",
  "recovery_wp7_finalize",
  "source_registry_reingest",
  "source_registry_review_package"
 ],
 "B2_frozen_default_confined": [
  "recovery_batch"
 ],
 "C_caller_chosen_destination": [
  "backfill_wp4_metrics",
  "dual_pilot_metrics",
  "dual_publication_targets",
  "dual_wp5_metrics",
  "preview_artifact",
  "source_final_ingest_readiness",
  "source_final_license_audit",
  "source_final_used_files_audit",
  "apply_candidates_to_data",
  "audit_unit_reuse_summary",
  "closure_content_revisions",
  "ops_integration_mutations",
  "wp8b_pilot1",
  "phase1_1_audit_parse",
  "phase1_1_crew_handoff",
  "phase1_1_ja013_verify",
  "phase1_1_review_build",
  "phase1_1_revision_candidates",
  "phase1_1_semantic_status",
  "phase1_1_wp0_manifest"
 ],
 "D_no_frozen_write": [
  "backfill_gate_rerun",
  "_evidence_write",
  "canonical_candidate_lineage",
  "legacy_candidate_revalidation",
  "phase1_1_crew_reclassify",
  "phase1_1_findings",
  "phase1_1_legacy_revisions",
  "phase1_1_wp9_candidates",
  "recovery_r7_candidates",
  "recovery_r7_evidence",
  "recovery_r7_measure",
  "recovery_r7_review_build",
  "recovery_r7_verdicts",
  "wp8b_gh_behavior_probe"
 ],
 "N_no_write": [
  "candidate_r2_data",
  "phase1_1_adjudicate",
  "phase1_1_artifact_hashes",
  "phase1_1_basis_review",
  "phase1_1_feat004_pass2",
  "phase1_1_final_closure_adjudicate",
  "phase1_1_lang_residue",
  "phase1_1_log_inventory",
  "phase1_1_official_build_pages",
  "phase1_1_remediation_matrix",
  "phase1_1_render_diff",
  "phase1_1_safety_review"
 ]
}
```

```json
{
 "flag_guarded": {
  "backfill_batch": "--no-commit-copy"
 },
 "argv_override": {
  "approved_content_delta": "--out"
 },
 "indirect_via_caller": {
  "candidate_r2_gate": "phase1_candidate_r2",
  "candidate_r2_review": "phase1_candidate_r2"
 },
 "data_scan_hits": [
  "apply_candidates_to_data",
  "approved_content_build_verify",
  "approved_content_gate_verify",
  "approved_content_register",
  "phase1_1_crew_reclassify",
  "phase1_1_review_build"
 ],
 "data_writers_verified": [
  "apply_candidates_to_data",
  "approved_content_register"
 ],
 "counts": {
  "scripts": 79,
  "with_write_construct": 67,
  "frozen_destination_direct": 31,
  "frozen_destination_indirect": 2,
  "frozen_destination_total": 33,
  "not_frozen": 46
 }
}
```

## 7. Revision 3 (integration of Phase 2 with main)

The audit above counted 43 scripts (Phase 1). `main` now has 77 files in `scripts/*.py`; 34 were added by Phase 1.1 and later main work and were not classified. Each is filed under the class the scan computes (C 11, D 12, N 11); none has a frozen destination, so no frozen count changes (direct 31, indirect 2, total 33). Nothing under `scripts/` was changed and none of the scripts was run.

- The scan pattern for a frozen destination is `phase-[01]\b(?!\.\d)`: `phase-1.1` is a different evidence regime (append-only, see `evidence_guard.py`), not a frozen root. The earlier pattern `phase-[01]\b` also matched `phase-1.1`.
- `data/` writers: `apply_candidates_to_data` (new, writes the merge-gated content updates under `data/updates` and `data/site-data`; `--check` writes nothing) joins `approved_content_register`. The scan also reports `phase1_1_crew_reclassify` (glob read of `data/updates`) and `phase1_1_review_build` (reads and copies from `data/site-data` into its own output directory); both only read `data/`.
- The number of scripts and the counts that are not about frozen destinations follow the scan (`tests/adp/test_adp_wp6_review_r1.py`), no longer a fixed number.

Addendum (WP8-B Pilot 1): `scripts/wp8b_pilot1.py` is the 78th script. The scan computes class C (writes only below its `PILOT_DIR` argument, outside the repository; no frozen destination). The counts block above follows the scan: 78 scripts, 66 with a write construct, 45 not frozen. Frozen counts are unchanged (direct 31, indirect 2, total 33).

Addendum (WP8-B GitHub common, FEAT-001): `scripts/wp8b_gh_behavior_probe.py` is the 79th script. The scan computes class D (it writes only a temporary gh config below a `tempfile.mkdtemp` directory, removed at exit; no frozen destination). The counts block follows the scan: 79 scripts, 67 with a write construct, 46 not frozen. Frozen counts are unchanged (direct 31, indirect 2, total 33).
