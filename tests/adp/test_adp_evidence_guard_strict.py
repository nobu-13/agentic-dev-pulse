"""WP2b.1 tests for src/adp/evidence_guard.py: strict (fail-closed) mode, the Phase 0/1 freeze, ledger history over the whole commit
graph and the base tip, and the CI checkout. Design: docs/design/phase-2/wp2b-1/design.md.

S01 to S17: fail closed. S18 to S23: Phase 0/1 freeze. S24 to S31: ledger history and base. S32: workflow. S33: stated limit (a
rewritten history needs the frozen pin). P01 to P07: positive cases.
Offline. Every case builds a throwaway git repository under tmp_path, the real tree is only read.
"""
import ast
import builtins
import json
import os
import re
import warnings
from pathlib import Path

import pytest

from adp import evidence_guard as G
from test_adp_evidence_guard import (E, LEDGER, P0, P1, P1B, PHASE1_PREFIXES, PINNED_FROZEN_LEDGER, _shallow_clone, add_phase2, blob,
                                     commit_all, git, put, write_ledger)

ROOT = Path(__file__).resolve().parents[2]
EXT = G.EXTENDED_MANIFEST_PATH
P1_OTHER = "docs/evidence/phase-1/technical-evidence-audit/b.txt"
MANIFEST_FILE = ROOT / "docs" / "evidence" / "phase-1" / "technical-evidence-audit-r2" / "past-evidence-manifest.json"
BUILD_YML = ROOT / ".github" / "workflows" / "build.yml"


# ------------------------------------------------------------------ helpers

def scheck(repo, manifest, **kw):
    kw.setdefault("strict", True)
    return G.check_evidence(repo, manifest, PHASE1_PREFIXES, **kw)


def head(repo):
    return git(repo, "rev-parse", "HEAD").stdout.strip()


def ledger_entries(repo):
    return json.loads((Path(repo) / LEDGER).read_text())["entries"]


def write_ext(repo, listed, baseline):
    data = {"schema": G.EXTENDED_SCHEMA, "baseline_commit": baseline, "file_count": len(listed), "files": listed}
    put(repo, EXT, json.dumps(data, indent=1, sort_keys=True) + "\n")


def make_strict(tmp_path, baseline=None):
    """Full-history synthetic repo that passes strict mode: phase-0/1 baseline, extended manifest, phase-2 evidence, origin/main at HEAD."""
    repo = tmp_path / "repo"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    put(repo, ".gitignore", "__pycache__/\n*.pyc\n")
    put(repo, P1, '{"a": 1}\n')
    put(repo, P1_OTHER, "bee\n")
    put(repo, P1B, '{"c": 3}\n')
    put(repo, P0, "zero\n")
    commit_all(repo, "phase-1 baseline")
    baseline = head(repo) if baseline is None else baseline
    manifest = {r: blob(repo, r) for r in (P1, P1_OTHER, P0)}
    write_ext(repo, {P1B: blob(repo, P1B)}, baseline)
    put(repo, E, '{"e": 1}\n')
    write_ledger(repo, {E: blob(repo, E), EXT: blob(repo, EXT)})
    commit_all(repo, "phase-2 store")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    res = scheck(repo, manifest)
    assert res.violations == [] and res.warnings == [] and res.mode == "FULL" and res.ci_acceptable, (res.violations, res.warnings)
    return repo, manifest


def codes(res):
    return {c for c, _ in res.violations}


# ------------------------------------------------------------------ S01 to S17: fail closed

def test_S01_no_git_repository_is_a_violation_in_strict_mode(tmp_path):
    repo, manifest = make_strict(tmp_path)
    import shutil
    shutil.rmtree(repo / ".git")
    res = scheck(repo, manifest)
    assert "STRICT_GIT_UNAVAILABLE" in codes(res) and not res.ci_acceptable
    loose = scheck(repo, manifest, strict=False)
    assert loose.violations == [] and loose.mode == "LIMITED" and not loose.ci_acceptable


def test_S02_git_binary_missing_is_a_violation(tmp_path, monkeypatch):
    repo, manifest = make_strict(tmp_path)
    monkeypatch.setattr(G, "_git", lambda root, *a: None)
    monkeypatch.setattr(G, "_git_input", lambda root, data, *a: None)
    res = scheck(repo, manifest)
    assert "STRICT_GIT_UNAVAILABLE" in codes(res) and not res.ci_acceptable


def test_S03_head_not_available_is_a_violation(tmp_path):
    repo = tmp_path / "empty"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    put(repo, P1, '{"a": 1}\n')
    manifest = {P1: blob(repo, P1)}
    res = scheck(repo, manifest)
    assert "STRICT_HEAD_UNAVAILABLE" in codes(res)
    assert "STRICT_HEAD_UNAVAILABLE" in scheck(repo, manifest, strict=False).limited


def test_S04_shallow_repository_is_a_violation(tmp_path):
    repo, manifest = make_strict(tmp_path / "src")
    clone = _shallow_clone(repo, tmp_path / "clone")
    git(clone, "update-ref", "refs/remotes/origin/main", "HEAD")
    res = scheck(clone, manifest)
    assert "STRICT_SHALLOW_REPOSITORY" in codes(res) and not res.ci_acceptable
    loose = scheck(clone, manifest, strict=False)
    assert "STRICT_SHALLOW_REPOSITORY" not in codes(loose) and loose.mode == "LIMITED"
    assert any(w.startswith("shallow repository") for w in loose.warnings)


def test_S05_required_base_ref_missing_is_a_violation(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    res = scheck(repo, manifest)
    assert "STRICT_BASE_REF_MISSING" in codes(res)


def test_S06_strict_mode_does_not_fall_back_to_the_local_main_branch(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    assert git(repo, "rev-parse", "--verify", "-q", "main").returncode == 0  # a local main exists, but it is not trusted
    assert "STRICT_BASE_REF_MISSING" in codes(scheck(repo, manifest))
    assert scheck(repo, manifest, strict=False).violations == []  # non-strict falls back to it


def test_S07_no_merge_base_is_a_violation(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "checkout", "-q", "--orphan", "unrelated")
    git(repo, "commit", "-q", "--allow-empty", "-m", "unrelated root")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo, "checkout", "-q", "-f", "main")
    res = scheck(repo, manifest)
    assert ("STRICT_HISTORY_INCOMPLETE", "no merge base between HEAD and origin/main") in res.violations


@pytest.mark.parametrize("strict", [True, False])
def test_S08_manifests_must_cover_the_phase01_tree_of_the_merge_base(tmp_path, strict):
    """Review v1 finding 5: coverage is checked against the merge base, so it needs no branch-only baseline commit."""
    repo, manifest = make_strict(tmp_path)
    # (a) a frozen file of the base that neither manifest lists, deleted from the working tree: no walk or manifest check sees it
    hidden = "docs/evidence/phase-1/technical-evidence-audit/hidden.json"
    put(repo, hidden, "{}\n")
    commit_all(repo, "base has an unlisted frozen file")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo, "checkout", "-q", "-b", "drop")
    git(repo, "rm", "-q", hidden)
    commit_all(repo, "drop it")
    res = scheck(repo, manifest, strict=strict)
    assert ("PHASE1_COVERAGE_MISMATCH", "not in the manifests: " + hidden) in res.violations
    # (b) a manifest path that the merge base does not have
    res = scheck(repo, {**manifest, "docs/evidence/phase-0/ghost.txt": "a" * 40}, strict=strict)
    assert ("PHASE1_COVERAGE_MISMATCH", "not at the merge base: docs/evidence/phase-0/ghost.txt") in res.violations
    # (c) a manifest blob that differs from the merge base
    res = scheck(repo, {**manifest, P0: "b" * 40}, strict=strict)
    assert ("PHASE1_COVERAGE_MISMATCH", "blob differs from the merge base: " + P0) in res.violations


def test_S08_baseline_commit_is_not_required(tmp_path):
    """A squash merge drops the branch-only baseline commit; the check must not depend on it (make_strict asserts ci_acceptable)."""
    repo, manifest = make_strict(tmp_path, baseline="0" * 40)
    assert git(repo, "cat-file", "-e", "0" * 40, check=False).returncode != 0


@pytest.mark.parametrize("bad", ["not json", '{"schema": "adp-evidence-ledger/v1", "entries": {}, "x": 1}',
                                 '{"schema": "adp-evidence-ledger/v1", "entries": {"docs/evidence/phase-2/wp2b/e.json": "zz"}}'])
@pytest.mark.parametrize("strict", [True, False])
def test_S09_invalid_past_ledger_in_history_is_a_violation_in_both_modes(tmp_path, bad, strict):
    repo, manifest = make_strict(tmp_path)
    good = (repo / LEDGER).read_bytes()
    write_ledger(repo, raw=bad)
    commit_all(repo, "broken ledger")
    (repo / LEDGER).write_bytes(good)
    commit_all(repo, "ledger restored")
    res = scheck(repo, manifest, strict=strict)
    assert "LEDGER_HISTORY_INVALID" in codes(res), res.violations


def test_S10_invalid_ledger_at_the_base_tip_is_a_violation(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "checkout", "-q", "-b", "base-side")
    write_ledger(repo, raw="[]")
    commit_all(repo, "base breaks the ledger")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo, "checkout", "-q", "main")
    assert "LEDGER_HISTORY_INVALID" in codes(scheck(repo, manifest))


@pytest.mark.parametrize("cmd", ["merge-base", "diff", "cat-file", "rev-parse"])
def test_S11_failing_git_commands_are_violations(tmp_path, monkeypatch, cmd):
    repo, manifest = make_strict(tmp_path)
    real, real_in = G._git, G._git_input

    def failing(root, *args):
        if args and args[0] == cmd and not (cmd == "rev-parse" and args[1] in ("--show-toplevel", "--verify")):
            return None
        return real(root, *args)
    monkeypatch.setattr(G, "_git", failing)
    if cmd == "cat-file":
        monkeypatch.setattr(G, "_git_input", lambda root, data, *a: None)
    res = scheck(repo, manifest)
    assert "GIT_COMMAND_FAILED" in codes(res), res.violations
    assert not res.ci_acceptable


@pytest.mark.parametrize("bad", [{}, None, [], {"docs/evidence/phase-2/wp2b/e.json": "a" * 40}, {"docs/evidence/phase-1/../x": "a" * 40},
                                 {P1: "not-a-sha"}, {"/etc/passwd": "a" * 40}])
@pytest.mark.parametrize("strict", [True, False])
def test_S12_missing_or_invalid_manifest_is_a_violation(tmp_path, bad, strict):
    repo, _ = make_strict(tmp_path)
    assert "MANIFEST_INVALID" in codes(scheck(repo, bad, strict=strict))


def test_S13_extended_manifest_missing_in_strict_mode(tmp_path):
    repo, manifest = make_strict(tmp_path)
    os.remove(repo / EXT)
    res = scheck(repo, manifest)
    assert {"PHASE1_EXT_MISSING", "PHASE2_MISSING", "UNEXPECTED_FILE"} <= codes(res)  # P1B is then outside every manifest


def test_S14_file_system_read_errors_are_violations(tmp_path, monkeypatch):
    repo, manifest = make_strict(tmp_path)
    target = str(repo / E)
    real_open = builtins.open

    def guarded_open(f, *a, **k):
        if str(f) == target:
            raise PermissionError(13, "denied", target)
        return real_open(f, *a, **k)
    monkeypatch.setattr(builtins, "open", guarded_open)
    res = scheck(repo, manifest, strict=False)
    assert ("FS_READ_ERROR", E + ": PermissionError") in res.violations
    monkeypatch.setattr(builtins, "open", real_open)

    real_walk = os.walk

    def walk_with_error(top, *a, onerror=None, **k):
        if onerror:
            onerror(PermissionError(13, "denied", str(repo / "docs/evidence/phase-1/secret")))
        return real_walk(top, *a, onerror=onerror, **k)
    monkeypatch.setattr(os, "walk", walk_with_error)
    res = scheck(repo, manifest, strict=False)
    assert ("FS_READ_ERROR", "docs/evidence/phase-1/secret: PermissionError") in res.violations
    monkeypatch.setattr(os, "walk", real_walk)

    real_lstat = os.lstat
    ledger = str(repo / LEDGER)

    def lstat_err(p, *a, **k):
        if str(p) == ledger:
            raise PermissionError(13, "denied", ledger)
        return real_lstat(p, *a, **k)
    monkeypatch.setattr(os, "lstat", lstat_err)
    res = scheck(repo, manifest, strict=False)
    assert any(c == "FS_READ_ERROR" and d.startswith(LEDGER) for c, d in res.violations)


def test_S15_git_disabled_by_the_caller_is_a_violation_in_strict_mode(tmp_path):
    repo, manifest = make_strict(tmp_path)
    assert "STRICT_GIT_DISABLED" in codes(scheck(repo, manifest, use_git=False))
    loose = scheck(repo, manifest, use_git=False, strict=False)
    assert loose.violations == [] and loose.mode == "LIMITED" and not loose.ci_acceptable


@pytest.mark.parametrize("env,expected", [
    ({}, False), ({"GITHUB_ACTIONS": "true"}, True), ({"CI": "true"}, True), ({"CI": "1"}, True), ({"ADP_EVIDENCE_STRICT": "1"}, True),
    ({"GITHUB_ACTIONS": "true", "ADP_EVIDENCE_STRICT": "0"}, True), ({"CI": "true", "ADP_EVIDENCE_STRICT": "false"}, True),
    ({"ADP_EVIDENCE_STRICT": "0"}, False), ({"CI": "false"}, False),
])
def test_S16_strict_mode_is_on_in_ci_and_cannot_be_switched_off(env, expected):
    assert G.strict_required(env) is expected


def test_S16_strict_default_follows_the_environment(tmp_path, monkeypatch):
    repo, manifest = make_strict(tmp_path)
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    for k in ("GITHUB_ACTIONS", "CI", G.STRICT_ENV):
        monkeypatch.delenv(k, raising=False)
    assert G.check_evidence(repo, manifest, PHASE1_PREFIXES).violations == []
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv(G.STRICT_ENV, "0")
    res = G.check_evidence(repo, manifest, PHASE1_PREFIXES)
    assert res.strict and "STRICT_BASE_REF_MISSING" in codes(res)


def test_S17_limited_local_result_never_meets_the_ci_acceptance(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    git(repo, "branch", "-D", "main", check=False)
    loose = scheck(repo, manifest, strict=False, base_refs=("origin/main",))
    assert loose.violations == [] and loose.mode == "LIMITED" and loose.limited == ["STRICT_BASE_REF_MISSING"]
    assert loose.ci_acceptable is False
    assert "base ref not available" in loose.warnings


# ------------------------------------------------------------------ S18 to S23: Phase 0/1 freeze

@pytest.mark.parametrize("prefix", PHASE1_PREFIXES)
def test_S18_committed_addition_under_a_legacy_prefix(tmp_path, prefix):
    repo, manifest = make_strict(tmp_path)
    rel = prefix + "added.json" if prefix.endswith("/") else prefix + "-extra/added.json"
    put(repo, rel, "{}")
    commit_all(repo, "add under a legacy prefix")
    res = scheck(repo, manifest)
    assert ("UNEXPECTED_FILE", rel) in res.violations
    assert any(c == "FROZEN_CHANGED_VS_BASE" and d.endswith(rel) for c, d in res.violations)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")  # even when the base already carries it
    assert ("UNEXPECTED_FILE", rel) in scheck(repo, manifest).violations


def test_S19_later_edit_of_a_post_baseline_file_under_a_legacy_prefix(tmp_path):
    """The WP2b residual risk: a file added after the baseline under a legacy prefix could later be edited without a violation."""
    repo, manifest = make_strict(tmp_path)
    rel = "docs/evidence/phase-1/dual-agent/late.json"
    put(repo, rel, "v1\n")
    commit_all(repo, "late add")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    put(repo, rel, "v2\n")
    commit_all(repo, "late edit")
    res = scheck(repo, manifest, strict=False)
    assert ("UNEXPECTED_FILE", rel) in res.violations and "FROZEN_CHANGED_VS_BASE" in codes(res)


def test_S20_committed_move_inside_phase1(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "mv", P1, "docs/evidence/phase-1/technical-evidence-audit/moved.json")
    commit_all(repo, "move")
    res = scheck(repo, manifest)
    assert {"PHASE1_MISSING", "UNEXPECTED_FILE", "FROZEN_CHANGED_VS_BASE"} <= codes(res)


@pytest.mark.parametrize("rel", ["docs/evidence/phase-1/technical-evidence-audit/untracked.json", "docs/evidence/phase-0/untracked.txt"])
def test_S21_untracked_file_in_a_frozen_root(tmp_path, rel):
    repo, manifest = make_strict(tmp_path)
    put(repo, rel, "{}")
    res = scheck(repo, manifest)
    assert ("UNEXPECTED_FILE", rel) in res.violations and ("PORCELAIN_PHASE1", "?? " + rel) in res.violations


def test_S22_tracked_bytecode_in_a_frozen_root(tmp_path):
    repo, manifest = make_strict(tmp_path)
    rel = "docs/evidence/phase-1/technical-evidence-audit/__pycache__/x.cpython-311.pyc"
    put(repo, rel, b"\x00bytecode")
    assert scheck(repo, manifest).violations == []  # untracked and git-ignored: a local cache, see P06
    git(repo, "add", "-f", rel)
    res = scheck(repo, manifest)
    assert ("UNEXPECTED_FILE", rel + " (tracked bytecode)") in res.violations and "PORCELAIN_PHASE1" in codes(res)
    for lookalike in ("docs/evidence/phase-1/__pycache__/x.pyc.json", "docs/evidence/phase-1/notcache/x.cpython-311.pyc",
                      "docs/evidence/phase-1/__pycache__/x.cpython-311.pyc.txt"):
        assert not G.BYTECODE_RE.fullmatch(lookalike), lookalike


def test_S23_committed_content_change_is_seen_by_git_as_well(tmp_path):
    repo, manifest = make_strict(tmp_path)
    put(repo, P0, "changed\n")
    commit_all(repo, "edit phase-0")
    res = scheck(repo, manifest)
    assert {"PHASE1_MODIFIED", "FROZEN_CHANGED_VS_BASE"} <= codes(res)
    assert ("FROZEN_CHANGED_VS_BASE", "M\t" + P0) in res.violations


# ------------------------------------------------------------------ S24 to S31: ledger history and base

def test_S24_entry_changed_in_an_intermediate_commit_and_restored(tmp_path):
    repo, manifest = make_strict(tmp_path)
    orig = (repo / E).read_bytes()
    put(repo, E, '{"e": "tampered"}\n')
    cur = ledger_entries(repo)
    cur[E] = blob(repo, E)
    write_ledger(repo, cur)
    commit_all(repo, "tamper")
    (repo / E).write_bytes(orig)
    cur[E] = blob(repo, E)
    write_ledger(repo, cur)
    commit_all(repo, "restore")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    res = scheck(repo, manifest)
    assert [c for c, d in res.violations] == ["LEDGER_ENTRY_CHANGED", "LEDGER_ENTRY_CHANGED"]
    assert all("history" in d for _, d in res.violations)


def test_S25_ledger_deleted_and_recreated_across_commits(tmp_path):
    repo, manifest = make_strict(tmp_path)
    saved = (repo / LEDGER).read_bytes()
    os.remove(repo / LEDGER)
    commit_all(repo, "delete ledger")
    (repo / LEDGER).write_bytes(saved)
    commit_all(repo, "recreate ledger")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    res = scheck(repo, manifest)
    assert codes(res) == {"LEDGER_REMOVED_IN_HISTORY"}


def test_S26_ledger_recreated_with_fewer_entries_in_one_commit(tmp_path):
    repo, manifest = make_strict(tmp_path)
    os.remove(repo / E)
    write_ledger(repo, {EXT: blob(repo, EXT)})
    commit_all(repo, "recreate smaller")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    res = scheck(repo, manifest)
    assert any(c == "LEDGER_ENTRY_REMOVED" and d.startswith(E + " (history ") for c, d in res.violations)


def test_S27_side_branch_change_hidden_by_a_merge_is_seen(tmp_path):
    """First-parent history alone misses this: the side branch changes an entry, its second commit restores it, the merge is clean."""
    repo, manifest = make_strict(tmp_path)
    git(repo, "checkout", "-q", "-b", "side")
    orig = (repo / E).read_bytes()
    put(repo, E, '{"e": "side"}\n')
    cur = ledger_entries(repo)
    cur[E] = blob(repo, E)
    write_ledger(repo, cur)
    commit_all(repo, "side tamper")
    (repo / E).write_bytes(orig)
    cur[E] = blob(repo, E)
    write_ledger(repo, cur)
    commit_all(repo, "side restore")
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge side", "side")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    first_parent = git(repo, "rev-list", "--first-parent", "HEAD", "--", LEDGER).stdout.split()
    side_commits = git(repo, "rev-list", "main^1..main^2").stdout.split()
    assert not set(first_parent) & set(side_commits)  # the WP2b walk never visited them
    res = scheck(repo, manifest)
    assert "LEDGER_ENTRY_CHANGED" in codes(res)


def test_S28_merge_that_drops_an_entry_of_the_base(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "checkout", "-q", "-b", "feature")
    add_phase2(repo, "docs/evidence/phase-2/wp3/feature.json", "f\n")
    commit_all(repo, "feature evidence")
    git(repo, "checkout", "-q", "main")
    add_phase2(repo, "docs/evidence/phase-2/wp3/base.json", "b\n")
    commit_all(repo, "base evidence")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    # merge as a pull request merge ref would: first parent is the base tip, resolved by taking only the feature ledger
    git(repo, "merge", "--no-commit", "--no-ff", "feature", check=False)
    git(repo, "checkout", "feature", "--", LEDGER)
    os.remove(repo / "docs/evidence/phase-2/wp3/base.json")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "bad merge")
    res = scheck(repo, manifest)
    base_rel = "docs/evidence/phase-2/wp3/base.json"
    assert ("LEDGER_BASE_ENTRY_MISSING", base_rel + " (base tip origin/main)") in res.violations
    assert any(c == "LEDGER_ENTRY_REMOVED" and d.startswith(base_rel + " (history") for c, d in res.violations)


def test_S29_branch_behind_the_base_must_take_the_base_first(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "checkout", "-q", "-b", "stale")
    git(repo, "checkout", "-q", "main")
    add_phase2(repo, "docs/evidence/phase-2/wp3/base.json", "b\n")
    commit_all(repo, "base evidence")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo, "checkout", "-q", "stale")
    res = scheck(repo, manifest)
    assert codes(res) == {"LEDGER_BASE_ENTRY_MISSING"}
    git(repo, "merge", "-q", "--no-edit", "main")
    assert scheck(repo, manifest).violations == []


def test_S30_base_tip_sha_differs_from_the_working_ledger(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "checkout", "-q", "-b", "fork")
    put(repo, E, '{"e": "fork"}\n')
    cur = ledger_entries(repo)
    cur[E] = blob(repo, E)
    write_ledger(repo, cur)
    commit_all(repo, "fork rewrites e")
    git(repo, "update-ref", "refs/remotes/origin/main", "main")
    res = scheck(repo, manifest)
    assert ("LEDGER_ENTRY_CHANGED", E + " (base tip origin/main)") in res.violations


def test_S31_ledger_missing_while_the_base_has_one(tmp_path):
    repo, manifest = make_strict(tmp_path)
    os.remove(repo / LEDGER)
    os.remove(repo / E)
    res = scheck(repo, manifest)
    assert {"LEDGER_BASE_ENTRY_MISSING", "LEDGER_MISSING", "LEDGER_ENTRY_REMOVED"} <= codes(res)


def _stale_branch(tmp_path):
    """Branch behind origin/main, which added an entry after the branch point (see S29)."""
    repo, manifest = make_strict(tmp_path)
    git(repo, "checkout", "-q", "-b", "stale")
    git(repo, "checkout", "-q", "main")
    add_phase2(repo, "docs/evidence/phase-2/wp3/base.json", "b\n")
    commit_all(repo, "base evidence")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo, "checkout", "-q", "stale")
    return repo, manifest


@pytest.mark.parametrize("shadow", ["tag", "branch"])
def test_S34_a_tag_or_branch_named_origin_main_does_not_replace_the_base(tmp_path, shadow):
    """Review v1 finding 1: git resolves the short name origin/main to refs/tags/origin/main or refs/heads/origin/main first."""
    repo, manifest = _stale_branch(tmp_path)
    if shadow == "tag":
        git(repo, "tag", "origin/main", "HEAD")
    else:
        git(repo, "branch", "origin/main", "HEAD")
    # precondition: plain git now resolves the short name to the shadowing ref at HEAD, not to the base
    assert git(repo, "rev-parse", "origin/main", check=False).stdout.strip() == head(repo)
    assert G.full_ref("origin/main") == "refs/remotes/origin/main" and G.full_ref("main") == "refs/heads/main"
    res = scheck(repo, manifest)
    assert "LEDGER_BASE_ENTRY_MISSING" in codes(res) and not res.ci_acceptable, res.violations


@pytest.mark.parametrize("shadow", ["tag", "branch"])
def test_S34_full_name_lookalike_does_not_stand_in_for_a_missing_base(tmp_path, shadow):
    """Review v2 finding 1: with refs/remotes/origin/main missing, rev-parse of the full name would find refs/tags/refs/remotes/origin/main."""
    repo, manifest = _stale_branch(tmp_path)
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    if shadow == "tag":
        git(repo, "tag", "refs/remotes/origin/main", "HEAD")
    else:
        git(repo, "branch", "refs/remotes/origin/main", "HEAD")
    assert git(repo, "rev-parse", "--verify", "-q", "refs/remotes/origin/main", check=False).stdout.strip() == head(repo)
    res = scheck(repo, manifest)
    assert "STRICT_BASE_REF_MISSING" in codes(res) and not res.ci_acceptable, res.violations


@pytest.mark.parametrize("how", ["replace", "grafts"])
def test_S35_replace_refs_and_grafts_do_not_hide_history(tmp_path, how):
    """Review v1 finding 2: a graft can hide a tamper-and-restore commit from the graph walk."""
    repo, manifest = make_strict(tmp_path)
    base = head(repo)
    orig = (repo / E).read_bytes()
    put(repo, E, '{"e": "tampered"}\n')
    cur = ledger_entries(repo)
    cur[E] = blob(repo, E)
    write_ledger(repo, cur)
    commit_all(repo, "tamper")
    (repo / E).write_bytes(orig)
    cur[E] = blob(repo, E)
    write_ledger(repo, cur)
    commit_all(repo, "restore")
    restore = head(repo)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    if how == "replace":
        git(repo, "replace", "--graft", restore, base)
    else:
        (repo / ".git" / "info").mkdir(exist_ok=True)
        (repo / ".git" / "info" / "grafts").write_text("%s %s\n" % (restore, base))
    assert base in git(repo, "rev-list", "--parents", "-n1", "HEAD").stdout  # plain git now skips the tamper commit
    res = scheck(repo, manifest)
    assert "LEDGER_ENTRY_CHANGED" in codes(res), res.violations


def test_S36_missing_ledger_object_is_not_read_as_no_ledger(tmp_path):
    """Review v1 finding 3: cat-file --batch-check says "missing" for an absent path and for a missing object alike."""
    repo, manifest = make_strict(tmp_path)
    old_ledger = git(repo, "rev-parse", "HEAD:" + LEDGER).stdout.strip()
    add_phase2(repo, "docs/evidence/phase-2/wp3/n.json", "n\n")
    commit_all(repo, "grow ledger")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    assert scheck(repo, manifest).violations == []
    loose = repo / ".git" / "objects" / old_ledger[:2] / old_ledger[2:]
    assert loose.is_file()
    os.chmod(loose, 0o644)
    loose.unlink()
    res = scheck(repo, manifest)
    assert any(c == "GIT_COMMAND_FAILED" and "missing from the object store" in d for c, d in res.violations), res.violations


def test_S37_nothing_in_the_test_run_can_switch_strict_mode_off():
    """Review v1 finding 4: strict mode reads os.environ inside pytest. Nothing in the test run may switch it off: no conftest.py on the
    test paths except the two registered ones below, and no Python file may change GITHUB_ACTIONS, CI or ADP_EVIDENCE_STRICT except
    through monkeypatch in this file. Since the integration with main two conftest.py files exist (test-contract-mapping.md):
    - repository root: the skip gate (ADP_FAIL_ON_SKIP). Only the two skip gate hooks, no strict-mode variable, no os.environ access
      other than ADP_FAIL_ON_SKIP.
    - tests/adp/test_adp_merge_gated_publication.py may monkeypatch GITHUB_ACTIONS for the publish-check merge context, as long as it never
      reaches this guard.
    - tests/adp: one autouse fixture that delenv's GITHUB_* runner variables so the merge-context guard is tested deterministically.
      It may delete only the names it lists today. It may not touch CI or ADP_EVIDENCE_STRICT, so strict mode stays on wherever CI=true
      (GitHub Actions sets CI=true together with GITHUB_ACTIONS=true; strict_required() is true with CI alone, see S16)."""
    for d in [ROOT / p for p in ("tests", "scripts", "scripts/poc-04d", "scripts/poc-04d/tests", "src")]:
        assert not (d / "conftest.py").exists(), d
    assert sorted(p.relative_to(ROOT).as_posix() for p in ROOT.glob("tests/**/conftest.py")) == ["tests/adp/conftest.py"]
    assert not list(ROOT.glob("scripts/**/conftest.py"))
    root_conftest = ROOT / "conftest.py"
    if root_conftest.exists():
        src = root_conftest.read_text(encoding="utf-8")
        tree = ast.parse(src)
        defs = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
        assert defs == {"pytest_report_teststatus", "pytest_sessionfinish"}, defs
        assert not re.search(r"GITHUB_ACTIONS|ADP_EVIDENCE_STRICT|STRICT_ENV|[\"']CI[\"']", src), "root conftest.py touches a strict-mode variable"
        assert re.findall(r"environ(?:\.get)?\(?\[?[\"'](\w+)[\"']", src) == ["ADP_FAIL_ON_SKIP"] * 2, "root conftest.py may read only ADP_FAIL_ON_SKIP"
    adp_tree = ast.parse((ROOT / "tests" / "adp" / "conftest.py").read_text(encoding="utf-8"))
    # only tuples made entirely of GITHUB_* names are read, so an unrelated tuple added to the file cannot fail this check
    strict_vars = [n for n in ast.walk(adp_tree) if isinstance(n, ast.Tuple) and n.elts
                   and all(isinstance(c, ast.Constant) and isinstance(c.value, str) and c.value.startswith("GITHUB_") for c in n.elts)]
    assert len(strict_vars) == 1, "tests/adp/conftest.py must hold exactly one tuple of GITHUB_* variable names"
    names = {c.value for c in strict_vars[0].elts}
    assert names == {"GITHUB_ACTIONS", "GITHUB_REF", "GITHUB_EVENT_NAME", "GITHUB_BASE_REF", "GITHUB_HEAD_REF"}, names
    assert not {"CI", "ADP_EVIDENCE_STRICT"} & names
    assert G.strict_required({"GITHUB_ACTIONS": "true", "CI": "true", **{k: "" for k in names}}) is True
    assert "ADP_EVIDENCE_STRICT" not in BUILD_YML.read_text(encoding="utf-8") and "CI:" not in BUILD_YML.read_text(encoding="utf-8")
    mutate = re.compile(r"environ\.(clear|pop|update|setdefault)\(|del\s+os\.environ|os\.(putenv|unsetenv)\(|environ\[[^]]+\]\s*=|"
                        r"patch\.dict\([^)]*environ")
    keys = re.compile(r"GITHUB_ACTIONS|ADP_EVIDENCE_STRICT|STRICT_ENV|[\"']CI[\"']")
    me = Path(__file__).resolve()
    for f in sorted(list(ROOT.glob("src/**/*.py")) + list(ROOT.glob("tests/**/*.py")) + list(ROOT.glob("scripts/**/*.py")) + list(ROOT.glob("conftest.py"))):
        text = f.read_text(encoding="utf-8", errors="replace")
        assert not mutate.search(text), "%s mutates os.environ directly" % f
        if f.name == "test_adp_merge_gated_publication.py":
            # the merge-context tests of publish-check set GITHUB_* through monkeypatch (restored after each test); they never reach this guard
            assert "evidence_guard" not in text and "check_evidence" not in text
        elif f.resolve() != me:
            for line in text.splitlines():
                if keys.search(line) and re.search(r"(setenv|delenv)\(", line):
                    raise AssertionError("%s changes a strict-mode variable: %s" % (f, line.strip()))


def test_S38_non_strict_fallback_to_a_second_ref_is_limited(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    res = scheck(repo, manifest, strict=False)
    assert res.violations == [] and res.mode == "LIMITED" and not res.ci_acceptable
    assert "required base ref origin/main not available, compared with main instead" in res.warnings


def test_S33_limit_rewritten_history_needs_the_frozen_pin(tmp_path):
    """Stated limit: a history rewritten before the check (force push of an orphan line) leaves nothing to compare in git. The frozen
    pins and the base tip of a protected main are what remain. Blocking force pushes is a repository rule (governance.md)."""
    repo, manifest = make_strict(tmp_path)
    pin = {E: blob(repo, E)}
    git(repo, "checkout", "-q", "--orphan", "rewritten")
    os.remove(repo / E)
    write_ledger(repo, {EXT: blob(repo, EXT)})
    commit_all(repo, "rewritten root")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")  # the base itself was rewritten
    assert "LEDGER_ENTRY_REMOVED" not in codes(scheck(repo, manifest))
    assert ("LEDGER_ENTRY_REMOVED", E + " (frozen pin)") in scheck(repo, manifest, frozen_entries=pin).violations


# ------------------------------------------------------------------ S32: workflow

def _job(text, name):
    m = re.search(r"^  %s:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)" % name, text, re.S | re.M)
    assert m, name
    return m.group(1)


def test_S32_ci_fetches_full_history_for_the_python_job_only():
    """Contract: the python job (which runs the git based guard and the tests that read old commits) checks out the full history and runs
    pytest with the skip gate on; the site job never needs history. Property check since the integration with main: the workflow of main
    has more jobs than at WP2b.1 (publication-check, which also needs full history), so the old full-text blob pin of build.yml no longer
    describes the contract and is replaced (test-contract-mapping.md)."""
    text = BUILD_YML.read_text(encoding="utf-8")
    py, site = _job(text, "python"), _job(text, "site")
    assert re.search(r"- uses: actions/checkout@v6\n\s+with:\n\s+fetch-depth: 0\n", py), py
    assert "fetch-depth" not in site
    assert re.search(r"- run: python3 -m pytest -q\n\s+env:\n\s+ADP_FAIL_ON_SKIP: \"1\"", py), py
    # any other job that fetches history fetches all of it: a shallow fetch would make the base comparison silently pass
    assert all(v == "0" for v in re.findall(r"fetch-depth:\s*(\S+)", text)), "fetch-depth must be 0 wherever it is set"
    jobs = re.findall(r"^  ([A-Za-z0-9_-]+):\n    runs-on:", text, re.M)
    for name in jobs:
        if name != "site":
            assert "fetch-depth: 0" in _job(text, name), "job %s compares against the base and needs the full history" % name


# ------------------------------------------------------------------ P01 to P07: positive cases

def test_P01_strict_full_check_passes_on_a_clean_tree(tmp_path):
    repo, manifest = make_strict(tmp_path)
    res = scheck(repo, manifest, frozen_entries={E: blob(repo, E)})
    assert res.violations == [] and res.warnings == [] and res.ci_acceptable


@pytest.mark.parametrize("stage", ["uncommitted", "staged", "committed"])
def test_P02_strict_new_phase2_evidence_is_allowed(tmp_path, stage):
    repo, manifest = make_strict(tmp_path)
    add_phase2(repo, "docs/evidence/phase-2/wp3/new.json", '{"n": 1}\n')
    add_phase2(repo, "docs/evidence/phase-2/wp3-1/sub/n.md", "# n\n")
    if stage != "uncommitted":
        git(repo, "add", "-A")
    if stage == "committed":
        commit_all(repo, "new evidence")
    res = scheck(repo, manifest)
    assert res.violations == [] and res.ci_acceptable, res.violations


def test_P03_strict_pull_request_merge_ref_shape(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "checkout", "-q", "-b", "feature")
    add_phase2(repo, "docs/evidence/phase-2/wp3/feature.json", "f\n")
    commit_all(repo, "feature evidence")
    git(repo, "checkout", "-q", "main")
    add_phase2(repo, "docs/evidence/phase-2/wp3/base.json", "b\n")
    commit_all(repo, "base evidence")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    git(repo, "merge", "--no-commit", "--no-ff", "feature", check=False)
    both = {**json.loads(git(repo, "show", "main:" + LEDGER).stdout)["entries"],
            **json.loads(git(repo, "show", "feature:" + LEDGER).stdout)["entries"]}
    write_ledger(repo, both)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "merge ref")
    res = scheck(repo, manifest)
    assert res.violations == [] and res.ci_acceptable, res.violations


def test_P04_strict_push_of_a_branch_ahead_of_the_base(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "checkout", "-q", "-b", "feature")
    for i in range(3):
        add_phase2(repo, "docs/evidence/phase-2/wp3/f%d.json" % i, "%d\n" % i)
        commit_all(repo, "f%d" % i)
    res = scheck(repo, manifest)
    assert res.violations == [] and res.ci_acceptable, res.violations


def test_P05_strict_push_to_main_after_a_merge_commit(tmp_path):
    repo, manifest = make_strict(tmp_path)
    git(repo, "checkout", "-q", "-b", "feature")
    add_phase2(repo, "docs/evidence/phase-2/wp3/f.json", "f\n")
    commit_all(repo, "feature")
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge pull request", "feature")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    res = scheck(repo, manifest)
    assert res.violations == [] and res.ci_acceptable, res.violations


def test_P06_untracked_ignored_bytecode_cache_is_not_evidence(tmp_path):
    repo, manifest = make_strict(tmp_path)
    put(repo, "docs/evidence/phase-1/technical-evidence-audit/__pycache__/revise.py.cpython-311.pyc", b"\x00cache")
    assert git(repo, "status", "--porcelain", "--", "docs/evidence").stdout.strip() == ""
    res = scheck(repo, manifest)
    assert res.violations == [] and res.ci_acceptable


def test_P07_real_tree_strict_check():
    """CI (strict_required) must reach FULL with no violation. Locally the result is reported: only STRICT_* codes may be missing."""
    m = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))
    res = G.check_evidence(ROOT, m["files"], PHASE1_PREFIXES, frozen_entries=PINNED_FROZEN_LEDGER, strict=True)
    if G.strict_required():
        assert res.ci_acceptable, res.violations
        return
    other = [(c, d) for c, d in res.violations if not c.startswith("STRICT_")]
    assert other == [], other
    if res.violations:
        warnings.warn("local clone is not complete enough for strict mode (LIMITED, not a CI acceptance): %s" % res.violations)
