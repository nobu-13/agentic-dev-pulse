# Evidence Integrity and Governance (WP2, FEAT-003)

Status: IMPLEMENTED, **trust anchor is a CANDIDATE and NOT human-approved**. Labels: **VERIFIED** (run in this session), **INFERENCE**, **NOT_EXECUTED**.
Design source (read only): Phase 2 `docs/design/phase-2/integration-readiness/evidence-governance-design.md` at `2b78fb6`. Phase 2 branch and PR #18 were not touched.

## 1. Policy and mechanism

| Area | Protection | Pinned by |
| --- | --- | --- |
| `docs/evidence/phase-0` (80 files), `phase-1` (1460 files) | fully frozen (1540 files): no add, edit, delete, rename, mode change | two git tree ids and file counts in the trust anchor; diff against the base branch |
| `docs/evidence/phase-1.1` (241 files at registration) | append-only through `docs/evidence/ledgers/phase-1.1.json`, format `adp-evidence-ledger/v2` | ledger `registration.tree` (git tree id, recomputed in pure Python), anchor pin, base branch comparison |
| `docs/evidence/phase-2` | append-only through its own `ledger.json` (`adp-evidence-ledger/v1`), enforced only if present on this tree | ledger blobs, base branch comparison |
| anything else under `docs/evidence` | `UNEXPECTED_FILE` | no exclusion list exists |

Code: `src/adp/evidence_integrity.py` (validator), `scripts/evidence_integrity_check.py` (CLI, exit 0 only without violations), `scripts/evidence_ledger.py` (`register` once, `append` to grow `entries`), `scripts/_evidence_write.py` (exclusive-create writer), tests `tests/test_evidence_integrity.py`.
There is no path exclusion, no skip flag and no environment switch. The only tolerated content is an untracked `__pycache__` directory that git ignores (`git ls-files` empty and `git check-ignore` true; any doubt, such as git being unavailable, means it is checked). A `__pycache__` file that git tracks is checked like any other file (the earlier exemption of any directory holding only `.pyc` files let a force-added file pass without a ledger entry; negative tests `test_tracked_pycache_cannot_bypass_the_ledger` and `test_unignored_pycache_is_checked_like_any_file`).

Checks per run: regular files only (symlinks, specials, executable bits rejected; evidence root and ledger files must not be links), every file has a ledger blob (`PHASE11_MODIFIED`, `PHASE11_MISSING`, `UNLISTED_PHASE11_FILE`), appended entries pass path rules (no traversal, hidden names, backslash, NUL, non-NFC, bad slug, extension not in `.json .md .txt .csv .png`, size, UTF-8, secret patterns, PNG signature), ledger shape (exact keys, no duplicates, v2 only at the Phase 1.1 path, `file_count`, tree id), anchor shape and pin match. Against the base branch (merge base and base tip): Phase 0/1 diff empty, base ledger entries survive unchanged, every Phase 1.1 file at the base is in the ledger with the same blob, the registration is unchanged, an approved anchor is byte-identical, and every commit since the merge base keeps all ledger entries (history walk).
Strict mode (`GITHUB_ACTIONS=true`, `CI=true` or `ADP_EVIDENCE_STRICT=1`; nothing can disable it): a missing base ref, shallow clone, no merge base or disabled git is a `STRICT_*` violation. Outside strict mode these are notices (LIMITED).

## 2. Initial ledger candidate (VERIFIED)

`python3 scripts/evidence_ledger.py register --commit 4742e3f` wrote `docs/evidence/ledgers/phase-1.1.json` and `docs/evidence/ledgers/trust-anchor.json` (exclusive create).

- `registration.source_commit` = `4742e3f53bea378bf9b3367364fb776085f39a2e` (target tree commit), 241 files, `registration.tree` = `edcba5144a7f419427b8fbf1c6479e05c619e1fe`.
- Independent check with plain git: `git rev-parse 4742e3f:docs/evidence/phase-1.1` gives the same id; `git rev-parse 4742e3f:docs/evidence/phase-0` = `1aa4e13e...` and `...:phase-1` = `5bae4f46...` equal the anchor pins.
- Reviewer recomputation without the generator (design 5.3 step 5): `git ls-tree -r 4742e3f -- docs/evidence/phase-1.1 | awk '{print $4" "$3}' | sort` against the sorted `registration.entries`.
- Anchor `status` is `CANDIDATE_UNAPPROVED` and every `approval` field is `null`. **Only a human may set APPROVED** (`approved_by`, `approved_at`, `record`, and later `main_commit`). No code path here does it. The validator prints `NOTICE ANCHOR_UNAPPROVED` while it is a candidate, and `--require-approved-anchor` fails on it.
- After approval the anchor file must stay byte-identical (`ANCHOR_CHANGED_VS_BASE`), so approval is one human commit on the base branch.

Deviations from the Phase 2 design, for the Architect: (a) `registration.main_commit` is `null` (no main commit contains the tree yet; the anchor `approval.main_commit` records it later). Phase 2's v2 parser must accept `null` until then. (b) Registration allows legacy names that new evidence may not use: the 37 `.log` files, `.gitattributes`, `.patch.txt`, `.mjs` (design decision D-E1 is still open; new `.mjs` is refused). (c) The pins live in a trust anchor file instead of test constants, so the validator can compare them with the base branch. (d) The git object check of `registration.source_commit` is not required (a squash merge drops the commit); the pure-Python tree id and the anchor cover it.
Phase 2 integration still needs: its `evidence_guard.py` must allow `docs/evidence/ledgers/{phase-1.1,trust-anchor}.json` and ledger-listed new Phase 1.1 files (the guard otherwise reports them `UNEXPECTED_FILE`, design section 6, C1 to C14). This validator is separate and does not replace that guard.

## 3. The 37 `.log` files (VERIFIED)

`artifact-hashes.json` lists 37 `.log` files (the Phase 2 design counted 25 at the older base). `*.log` is git-ignored, but all 37 were force-added and are tracked, so a clean checkout contains them (VERIFIED by a clean `git clone` run, section 6). No integrity check reads a log by path outside the ledger. Decision: keep them as registered (frozen blobs), and add `docs/evidence/phase-1.1/content-quality-hardening-r2/log-inventory.json`, produced by `scripts/phase1_1_log_inventory.py`: per log sha256, git blob, size, line counts, recorded command, secret scan (0 hits in 37 logs), count of local absolute paths, count of deliberate synthetic canary strings, tracked flag. It copies no log text. New logs must not be `.log` (ignored and not allowed); use `.txt` or `.json`.

## 4. Scripts that overwrote Evidence (fixed)

`scripts/_evidence_write.py` creates files exclusively, is a no-op for identical bytes and exits 1 for different bytes. It is now used by `phase1_1_findings.py`, `phase1_1_remediation_matrix.py`, `phase1_1_wp9_candidates.py`, `phase1_1_adjudicate.py`, `phase1_1_basis_review.py`, `phase1_1_feat004_pass2.py` and `phase1_1_artifact_hashes.py`. `phase1_1_artifact_hashes.py` gained `write --out NEW_FILE` and `check --hashes FILE` (targets must lie under `docs/evidence/phase-1.1/`). `test_report_mode_runs_phase11_findings_over_all_candidates_without_blocking` now compares with the committed file instead of overwriting it (it was the design prerequisite P1). Existing corrections go to new files such as `content-quality-hardening-r2/`.
**Correction (review 2026-12-13-065500):** the registered `artifact-hashes.json` was rewritten in this closure, not only by FEAT-002. Blob `e53701c6d272ce2da132bcb13049af677c2ec75a` at `6b22219` (the FEAT-005/006 sign-off, 260 files) became `a213ec9b383ec62253792c9a7fad2e9c87f4dd96` in commit `4742e3f` (WP1, 263 files, three design docs added), and the ledger registration then froze the new blob. Earlier statements that it was regenerated "in place by FEAT-002 before any ledger existed" (`content-quality-hardening-r2/evidence-reconciliation.md`, which is registered and unchanged) are wrong about the commit. The validator cannot detect this change, only a diff against `6b22219` can. Whether to accept or revert the blob is a human decision, listed as D18 in `content-quality-hardening-r4/review-correction-addendum-r4.md`. The scripts now refuse to overwrite it. The current index is `content-quality-hardening-r4/artifact-hashes-r4.json`; r2 and r3 are history.
Still overwriting by design (outside the Phase 1.1 evidence regime, not changed): `approved_content_gate_verify.py` without `--check` writes Phase 1 evidence; it is guarded only by the Phase 0/1 freeze check (a run would be detected as `FROZEN_TREE_MISMATCH`).

## 5. Negative tests (VERIFIED, `tests/test_evidence_integrity.py`, synthetic repositories)

Evidence body change; deletion; rename; evidence and ledger changed together (caught only against the base branch); ledger entry deletion (registered entry, appended entry, in a middle commit); unregistered evidence (new file, ignored `.log`, other directory, other ledger name); hash mismatch (also with a recomputed tree); symlink (file, directory, ledger, evidence root, frozen); path traversal (9 spellings); trust anchor replacement and forgery; validator bypass (no env var, flag or missing ledger passes; unknown flags exit 2; a neutered validator plus rewritten ledger passes its own copy but fails the base copy); Phase 0/1 modify, add, delete, rename, mode change; strict gaps; v1/v2 path binding; Phase 2 ledger; real Phase 2 ledger at `2b78fb6` parses as v1.

## 6. CI enforcement (workflow diff for review)

`.github/workflows/build.yml`: one new job `evidence-integrity`. Nothing else changed: `permissions: contents: read` untouched, no deploy workflow, ruleset, variable or permission change. Steps: checkout with `fetch-depth: 0`; run the **base branch copy** of the validator against this tree; run the validator of this tree (this step is the only check while the base has no validator); run the Quality Gate (`python3 -m adp.cli publish-check --dir data` and `approval-check`, `PYTHONPATH=src`). The existing `python` job (pytest, which includes the negative tests) and `site` job are unchanged. NOT_EXECUTED on GitHub Actions (no push); the commands were run locally and on a fresh clone.

## 7. Trust boundary and residual risks

Trusted: the base branch content, and the human who approves the anchor and reviews changes to the validator and `.github/workflows`. Not trusted: the contents of a pull request, including its validator, ledger, anchor and tests.

Risk: a PR changes validator and ledger (and anchor) together to bypass verification. Assessment: **real and not fully closed by code**. Mitigations in place: (1) CI runs the base branch validator against the PR tree, so a PR cannot weaken the rules that judge it; (2) the base ledger and the approved anchor are compared with the PR (entries cannot be removed or changed, the anchor cannot be replaced, the registration cannot change); (3) the history walk catches an edit that is undone in a later commit; (4) `VALIDATOR_CHANGED_VS_BASE` is printed so a reviewer sees it. Tested in `test_validator_edit_is_reported_and_base_copy_still_rejects`.

Residual risks (stated, not hidden):
1. **Bootstrap**: until the base branch has the validator and an approved anchor, nothing but this PR's own validator protects Phase 1.1 evidence, and a coordinated rewrite of evidence, ledger, anchor and validator passes. Closing it needs the human anchor approval merged to the base branch.
2. The base-copy mechanism depends on `.github/workflows/build.yml` itself; a PR may edit the workflow to drop the step. Needs a repository setting that is out of scope here and forbidden to change in this task: CODEOWNERS or Ruleset requiring code-owner review for `.github/workflows/`, `scripts/evidence_*`, `src/adp/evidence_integrity.py`, `docs/evidence/ledgers/`, and the `evidence-integrity` check as required status. **Not applied; Owner decision.**
3. Anyone who can push to the base branch (or a force push) can rewrite the ledger and the anchor. Branch protection is out of scope.
4. A PR that deletes and recreates evidence but also edits the base-compared files is only seen if the base branch contains the files; a first merge of Phase 1.1 into `main` is protected from then on, not before. I1 and I2 of design section 11 (record the tree id `edcba51...` in the PR description and acceptance record) remain advisable.
5. Appended new evidence is not reviewed for meaning, only for shape, size, secrets and signature. Secret patterns are heuristic.
6. Pure-Python SHA-1 tree ids match git's object model (collision resistance of SHA-1 is not relied on alone: blobs are also compared by content hash in the log inventory, but the ledger uses git blob ids for Phase 2 compatibility). Git SHA-256 repositories are not supported.
7. `__pycache__` pyc files are tolerated untracked.
8. The check reads the working tree, not the index: a locally uncommitted deletion fails, which is intended for CI and noisy for developers.
