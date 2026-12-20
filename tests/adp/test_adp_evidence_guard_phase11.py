"""Phase 1.1 evidence under the guard: new files are accepted, past evidence stays protected (proposed by Phase 1.1 recovery WP5).
Offline. Every case builds a throwaway git repository under tmp_path.
Rule: a file under docs/evidence/phase-1.1/ that the merge base lacks is accepted after path and content checks; a file the merge base has
cannot be modified, deleted, replaced or renamed. Phase 0/1 stay frozen, PHASE1_PREFIXES stays pinned and grants nothing."""
import os

import pytest

from adp import evidence_guard as G
from test_adp_evidence_guard import P1, commit_all, git, put
from test_adp_evidence_guard_strict import codes, make_strict, scheck

R = "docs/evidence/phase-1.1/content-quality-hardening/"
A = R + "a.json"


def _base_with_p11(tmp_path):
    repo, manifest = make_strict(tmp_path)
    put(repo, A, '{"a": 1}\n')
    commit_all(repo, "phase 1.1 evidence")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")  # the base now carries it: it is past evidence from here on
    return repo, manifest


@pytest.mark.parametrize("stage", ["uncommitted", "staged", "committed"])
def test_P_new_phase11_evidence_is_accepted(tmp_path, stage):
    repo, manifest = make_strict(tmp_path)
    put(repo, A, '{"a": 1}\n')
    put(repo, R + "ui/shot.png", b"\x89PNG\r\n\x1a\n\x00\x00")
    put(repo, R + "regression/run.log", "ok\n")
    put(repo, R + "probe.mjs", "export {}\n")
    if stage != "uncommitted":
        git(repo, "add", "-A")
    if stage == "committed":
        commit_all(repo, "new phase 1.1 evidence")
    res = scheck(repo, manifest)
    assert res.violations == [] and res.ci_acceptable, res.violations


def test_P_appending_a_new_file_next_to_base_evidence_is_accepted(tmp_path):
    repo, manifest = _base_with_p11(tmp_path)
    put(repo, R + "b.json", '{"b": 2}\n')
    commit_all(repo, "append")
    res = scheck(repo, manifest)
    assert res.violations == [], res.violations


@pytest.mark.parametrize("how", ["modify", "delete", "replace_by_symlink", "rename", "replace_with_same_name_other_case"])
def test_N_change_of_past_phase11_evidence_is_rejected(tmp_path, how):
    repo, manifest = _base_with_p11(tmp_path)
    f = repo / A
    if how == "modify":
        f.write_text('{"a": 2}\n')
    elif how == "delete":
        f.unlink()
    elif how == "replace_by_symlink":
        f.unlink()
        os.symlink("/etc/hostname", f)
    elif how == "rename":
        git(repo, "mv", A, R + "renamed.json")
    else:
        put(repo, R + "A.json", '{"a": 1}\n')
    commit_all(repo, how)
    res = scheck(repo, manifest)
    assert res.violations and not res.ci_acceptable
    assert codes(res) & {"PHASE11_CHANGED_VS_BASE", "SYMLINK_OR_SPECIAL", "CASE_COLLISION"}, res.violations


@pytest.mark.parametrize("how", ["modify", "delete"])
def test_N_uncommitted_change_of_past_phase11_evidence_is_rejected(tmp_path, how):
    repo, manifest = _base_with_p11(tmp_path)
    if how == "modify":
        (repo / A).write_text('{"a": 2}\n')
    else:
        (repo / A).unlink()
    assert "PORCELAIN_PHASE11" in codes(scheck(repo, manifest))


@pytest.mark.parametrize("rel,want", [
    ("docs/evidence/phase-1.1/top.json", "P11_DIR_INVALID"),
    (R + "x.exe", "EXT_NOT_ALLOWED"),
    (R + "Bad Name.json", "UNEXPECTED_FILE"),
    ("docs/evidence/phase-1.1/Upper/x.json", "P11_DIR_INVALID"),
])
def test_N_invalid_new_phase11_paths_are_rejected(tmp_path, rel, want):
    repo, manifest = make_strict(tmp_path)
    put(repo, rel, "x\n")
    commit_all(repo, "bad path")
    res = scheck(repo, manifest)
    assert want in codes(res) or "PATH_INVALID" in codes(res), res.violations


def test_N_secret_in_new_phase11_evidence_is_rejected(tmp_path):
    repo, manifest = make_strict(tmp_path)
    put(repo, R + "s.md", "token ghp_" + "a" * 36 + "\n")
    commit_all(repo, "secret")
    assert "CONTENT_SCAN" in codes(scheck(repo, manifest))


def test_N_phase0_and_phase1_stay_frozen_with_phase11_rule_present(tmp_path):
    repo, manifest = _base_with_p11(tmp_path)
    (repo / P1).write_text('{"a": 99}\n')
    commit_all(repo, "edit phase 1")
    c = codes(scheck(repo, manifest))
    assert {"PHASE1_MODIFIED", "FROZEN_CHANGED_VS_BASE"} <= c


def test_N_phase11_is_not_a_legacy_prefix_and_grants_nothing():
    assert "docs/evidence/phase-1.1/" not in G.FROZEN_ROOTS
    assert G.PHASE11_ROOT == "docs/evidence/phase-1.1/"
    assert G.validate_phase11_path("docs/evidence/phase-1/x/y.json") == ["PATH_INVALID"]
    assert G.validate_phase11_path(R + "a.json") == []
    assert G.validate_phase11_path("docs/evidence/phase-1.1/../phase-1/x.json") == ["PATH_INVALID"]


# ------------------------------------------------------------------ final closure r3: ledger files, registered dotfile, size limit

L = "docs/evidence/ledgers/phase-1.1.json"


@pytest.mark.parametrize("stage", ["uncommitted", "committed"])
def test_P_phase11_ledger_files_are_not_unexpected(tmp_path, stage):
    repo, manifest = make_strict(tmp_path)
    put(repo, L, '{"entries": {}}\n')
    put(repo, "docs/evidence/ledgers/trust-anchor.json", '{"status": "CANDIDATE_UNAPPROVED"}\n')
    if stage == "committed":
        commit_all(repo, "ledgers")
    res = scheck(repo, manifest)
    assert res.violations == [], res.violations


def test_P_appending_to_the_committed_ledger_is_not_a_porcelain_violation():
    assert G.porcelain_violations([(" M", L, None), ("M ", L, None)], set()) == []


@pytest.mark.parametrize("entry", [(" D", L, None), ("D ", L, None), ("R ", "docs/evidence/ledgers/x.json", L)])
def test_N_deleting_or_renaming_the_ledger_is_rejected(entry):
    got = {c for c, _ in G.porcelain_violations([entry], set())}
    assert "PORCELAIN_PHASE11" in got and got <= {"PORCELAIN_PHASE11", "PORCELAIN_PHASE1"}, got


def test_N_other_ledger_names_stay_unexpected(tmp_path):
    repo, manifest = make_strict(tmp_path)
    put(repo, "docs/evidence/ledgers/other.json", "{}\n")
    commit_all(repo, "other ledger")
    assert "UNEXPECTED_FILE" in codes(scheck(repo, manifest))


def test_N_only_the_registered_dotfile_is_exempt():
    assert G.validate_phase11_path(G.P11_DOTFILES[0]) == []
    assert G.validate_phase11_path(R + ".gitattributes") == ["PATH_INVALID"]
    assert G.validate_phase11_path(R + "phase2-trial/.hidden.json") == ["PATH_INVALID"]


def test_N_phase11_size_limit_is_bounded(tmp_path):
    repo, manifest = make_strict(tmp_path)
    put(repo, R + "big.json", "x" * (G.P11_MAX_FILE_BYTES + 1))
    commit_all(repo, "too big")
    assert "TOO_LARGE" in codes(scheck(repo, manifest))
    assert G.P11_MAX_FILE_BYTES == 4 * 1024 * 1024 and G.MAX_FILE_BYTES == 1024 * 1024
