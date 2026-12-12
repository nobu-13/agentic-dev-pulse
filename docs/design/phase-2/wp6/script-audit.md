# WP6 script and runbook audit

Note: sections 1, 2 and 6 are superseded by `script-audit-r2.md` (counts, classes and the data/ claim were corrected there).

Status: static audit (reading and pattern search). No script was run and no script was changed. Phase 1 evidence is frozen; nothing was written to it.

## 1. Scope and count

`scripts/*.py` holds 43 files (the sub-directories `poc-04d` and `poc-07c` are Phase 0 proof of concept code and are not counted). 42 contain a file-writing construct (`open(..., "w")`, `write_text`, `json.dump`, `shutil.copy*`, `rmtree`). The mission text names 28 candidate writers; the broader search finds 42 because it also counts helpers that write to temp directories. The mission does not list which 28 it means. The A and B classes below (30 scripts) are the ones whose destination is, or defaults to, Phase 1 evidence, so they contain the candidates; the difference of 2 was not resolved.

| Class | Meaning | Count |
|---|---|---|
| A | The destination is fixed in the code under `docs/evidence/phase-1/` (or the script rewrites `data/`), no flag to change it | 16 |
| B | Default destination is under `docs/evidence/phase-1/`, a flag (`--out` or `--work`) can redirect it | 14 |
| C | The caller must choose the destination, or the work area is outside the repository | 10 |
| D | Writes only temp or build directories, or a git-ignored build output | 2 |
| N | Pure data module, no write | 1 |

No script was found that writes to `docs/evidence/phase-0/` by default. Two scripts (`audit_docs.py`, `phase1_technical_audit.py`) reference `docs/evidence/phase-0/poc-07e/operational-design.md` as an input to read.

## 2. Findings

1. Paths that really write to frozen Phase 1 evidence when run with default arguments: all of class A and class B (30 scripts).
2. `approved_content_register.py` is the script whose purpose is to write AI-DLC production data (`data/updates/`, `data/site-data/`); other scripts mention `data/` mostly as a read input or inside temp copies (not individually verified). It has a `--check` mode that rebuilds in a temp directory. It must never be run from a Phase 2 task.
3. `integrated_review_package.py` and `recovery_reuse_provenance.py` have a `--check` mode that only compares; their write mode regenerates frozen files.
4. No module in `src/adp` imports `scripts`. The only script run by a workflow is `preview_artifact.py` (class C, `deploy-preview-pages.yml`).
5. The frozen-evidence guard (`src/adp/evidence_guard.py`, `tests/adp/test_adp_evidence_guard*.py`) detects a modified frozen file after the fact; it does not stop a script from writing.

## 3. Migration targets

| Item | Target |
|---|---|
| New evidence of a Phase 2 work package | `docs/evidence/phase-2/<wpid>/`, registered in `docs/evidence/phase-2/ledger.json` |
| Kiro run state | a caller chosen root named `kiro-*` outside `data/` and outside frozen evidence (`kiro_run_state.check_root`) |
| Class A scripts | add an explicit `--out` (required, no default) and refuse a destination under `evidence_guard.FROZEN_ROOTS` |
| Class B scripts | keep the flag, change the default to "required", and refuse a destination under `FROZEN_ROOTS` (a Phase 1.1 task that must regenerate frozen files decides its own override) |
| `approved_content_register.py` | leave as is; document as AI-DLC data writer; Kiro tasks must not run it |
| Class C, D, N | no change |

## 4. What was changed and what was deferred

Changed: nothing under `scripts/`.

Deferred, with the reason: every item in the migration table. Phase 1.1 is a parallel line of work with unknown status and it may re-run or amend these scripts (the class A and B scripts are the Phase 1 verification tools). A signature or default change is a likely merge conflict with Phase 1.1 and would also change how a frozen result is reproduced. The safe Phase 2 side action is the guard test below, which changes no script: `tests/adp/test_adp_wp6_audit.py` fails when a new script appears that is not classified here, so a new writer cannot enter unreviewed. Re-evaluate the table after Phase 1.1 is merged or declared closed.

## 5. Old runbooks in `docs/ops/`

| File | Writes to frozen evidence? | Note |
|---|---|---|
| `scheduled-run-state.md`, `scheduled-tasks/*` | no (state under `evidence/runs`, a path outside Phase 0 and 1 evidence; delivery PR carries `data/`) | AI-DLC only; unchanged. `scheduled-tasks/kiro.json` still points its `run_state` block at this AI-DLC document. Updating it is a WP8 item (the definition stays unregistered) |
| `publication-runbook.md` | instructs `scripts/integrated_review_package.py` and `scripts/final_publication_verify.py`; both regenerate Phase 1 evidence in write mode | the runbook names `--check` for the first; keep, AI-DLC publication only |
| `generator-contracts.md` | names `scripts/final_publication_verify.py` and its results directory in Phase 1 evidence | read only reference |
| `ruleset-recheck.md` | tells the operator to write results into `docs/evidence/phase-1/` | conflicts with the freeze for any new run; new rechecks go to `docs/evidence/phase-2/<wpid>/`. Not edited (existing ops files are not changed in WP6) |
| `ui-browser-check.md` | reads Phase 1 `site-data` as build input | read only |
| Others (`analytics`, `publication-boundary`, `pages-preview-runbook`, `npm-audit-triage`, `discussions-giscus-setup`, `agentic-analysis-instructions`) | no | no action |

The new Kiro runbook (`docs/ops/kiro-operations-runbook.md`) sends every Kiro result to the Phase 2 locations above.

## 6. Classification

Superseded by `script-audit-r2.md` (review round 1). The classification in the first version contained errors (for example `approved_content_build_verify` and `backfill_batch`); the corrected, scan-tested classification and the counting rule are in the r2 file.
