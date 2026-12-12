"""Tests for src/adp/evidence_guard.py: negative cases N1 to N24 (docs/design/phase-2/wp1-1/evidence-design-phase2.md section 4),
bypass attempts, positive cases and meta-protection of the existing phase-1 audit test.

Offline. Every case builds a throwaway git repository under tmp_path, so the real tree is never touched. Git must be installed; the
tests fail loudly instead of skipping when it is not.

Meta-protection (residual risk, stated honestly): a person who edits the guard, the existing audit test and the constants pinned
below in the same change can get past these checks, but only with a visible diff in those pinned files and in the ledger history.
Human review of that diff (CODEOWNERS-style) is the final control.
"""
import ast
import json
import os
import subprocess
import unicodedata
import warnings
from pathlib import Path

import pytest

from adp import evidence_guard as G
from adp.pinning import git_blob_sha
from test_adp_technical_evidence_audit import PHASE1_PREFIXES

ROOT = Path(__file__).resolve().parents[2]
AUDIT_TEST = ROOT / "tests" / "adp" / "test_adp_technical_evidence_audit.py"
MANIFEST_FILE = ROOT / "docs" / "evidence" / "phase-1" / "technical-evidence-audit-r2" / "past-evidence-manifest.json"
LEDGER = "docs/evidence/phase-2/ledger.json"
P1 = "docs/evidence/phase-1/technical-evidence-audit/a.json"
P1B = "docs/evidence/phase-1/final-refinement/c.json"
P0 = "docs/evidence/phase-0/z.txt"
E = "docs/evidence/phase-2/wp2b/e.json"

PINNED_MANIFEST_BLOB = "2986fee8b8a764d6155ccaf62b6fb4cbc03aac1b"
PINNED_MANIFEST_COMMIT = "6ea297476d3b7aad5c40212da124b3d25450ed58"
PINNED_BASELINE_COMMIT = "1b6337484964e30044b762930d2f59ea1ee5e51b"
EXT_MANIFEST = "docs/evidence/phase-2/wp2b/phase1-extended-manifest.json"
PINNED_EXT_MANIFEST_BLOB = "1d493694979110b76db29b32a5e61c0aba242ba1"
PINNED_EXT_BASELINE_COMMIT = "c86e76ae1020a2653cb3dc8dc1171b13e9fa7c25"
# Frozen phase-2 ledger entries (path to blob sha). These are pinned in code so the check needs no git history (shallow CI clones).
# Append-only: new evidence adds new entries elsewhere, it never changes these.
PINNED_FROZEN_LEDGER = {
    "docs/evidence/phase-2/wp2b/phase1-extended-manifest.json": "1d493694979110b76db29b32a5e61c0aba242ba1",
    "docs/evidence/phase-2/wp2b/verification-summary-r2.json": "02d2fe01f02c2d421cc80c0c966877984d772859",
    "docs/evidence/phase-2/wp2b/verification-summary-r2.md": "72dcb97bea6955afdacaae96a3bdd36014fa4dfd",
    "docs/evidence/phase-2/wp2b/verification-summary.json": "3a40820b7139694a5181ba25c4d2d0dfabedc6af",
    "docs/evidence/phase-2/wp2b/verification-summary.md": "f19f123147592dd8c1776dca20b887746d31f632",
    # WP2b.1 (appended)
    "docs/evidence/phase-2/wp2b-1/verification-summary.json": "a063c89715563590dfa1f0b21b9d17a3305d47bf",
    "docs/evidence/phase-2/wp2b-1/verification-summary.md": "8c32130c4cfe42072fb0cc43e38eaa7bd07d777b",
    "docs/evidence/phase-2/wp2b-1/verification-summary-r2.json": "cf9586fefda5e491582ea3748adad8936738bac4",
    "docs/evidence/phase-2/wp2b-1/verification-summary-r2.md": "6c7adb676639e84dc451e2ccef72d22d6e2b9e55",
}
PINNED_PREFIXES = (
    "docs/evidence/phase-1/technical-evidence-audit",
    "docs/evidence/phase-1/dual-agent/",
    "docs/evidence/phase-1/dual-agent-optimization/",
    "docs/evidence/phase-1/backfill-readiness/",
    "docs/evidence/phase-1/backfill-closure/",
    "docs/evidence/phase-1/source-eligibility-final/",
    "docs/evidence/phase-1/source-registry-activation/",
    "docs/evidence/phase-1/reproducible-recovery/",
    "docs/evidence/phase-1/independent-content-review/",
    "docs/evidence/phase-1/integrated-content-improvement/",
    "docs/evidence/phase-1/final-publication-readiness/",
    "docs/evidence/phase-1/approved-content-registration/",
)


# ------------------------------------------------------------------ helpers

def git(repo, *args, check=True):
    p = subprocess.run(["git", "-c", "user.email=t@example.invalid", "-c", "user.name=t", "-c", "commit.gpgsign=false",
                        "-c", "core.autocrlf=false", "-C", str(repo)] + list(args), capture_output=True, text=True, timeout=60)
    if check:
        assert p.returncode == 0, "git %s failed: %s" % (args, p.stderr)
    return p


def put(repo, rel, data):
    f = Path(repo) / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))
    return f


def blob(repo, rel):
    return git_blob_sha((Path(repo) / rel).read_bytes())


def write_ledger(repo, entries=None, raw=None):
    if raw is None:
        raw = json.dumps({"schema": G.LEDGER_SCHEMA, "entries": entries}, indent=1, sort_keys=True) + "\n"
    put(repo, LEDGER, raw)


def ledger_for(repo, rels):
    return {r: blob(repo, r) for r in rels}


def commit_all(repo, msg="c"):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", msg)


MANIFESTS = {}


def manifest_of(repo):
    """The manifest is frozen when the tree is built, so later tampering is measured against it."""
    key = str(repo)
    if key not in MANIFESTS:
        MANIFESTS[key] = {r: blob(repo, r) for r in (P1, "docs/evidence/phase-1/technical-evidence-audit/b.txt", P1B, P0)}
    return MANIFESTS[key]


def check(repo, manifest=None, **kw):
    # WP2b.1: these unit tests describe the non-strict behaviour, so they pin strict=False; CI turns strict mode on through the environment.
    # Strict mode has its own tests in test_adp_evidence_guard_strict.py.
    kw.setdefault("strict", False)
    return G.check_evidence(repo, manifest if manifest is not None else manifest_of(repo), PHASE1_PREFIXES, **kw)


def make(tmp_path, phase2=True):
    """Committed synthetic tree, a base ref at HEAD, and a positive control (zero violations, zero warnings)."""
    repo = tmp_path / "repo"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    put(repo, P1, '{"a": 1}\n')
    put(repo, "docs/evidence/phase-1/technical-evidence-audit/b.txt", "bee\n")
    put(repo, P1B, '{"c": 3}\n')
    put(repo, P0, "zero\n")
    if phase2:
        put(repo, E, '{"e": 1}\n')
        write_ledger(repo, ledger_for(repo, [E]))
    commit_all(repo, "base")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    manifest_of(repo)
    res = check(repo)
    assert res.violations == [] and res.warnings == [], (res.violations, res.warnings)
    return repo


def codes(res):
    return {c for c, _ in res.violations}


def add_phase2(repo, rel, text="new\n", ledger=True):
    put(repo, rel, text)
    if ledger:
        cur = json.loads((Path(repo) / LEDGER).read_text())["entries"]
        cur[rel] = blob(repo, rel)
        write_ledger(repo, cur)


# ------------------------------------------------------------------ N1 to N24

def test_N01_byte_flip_in_phase1_file(tmp_path):
    repo = make(tmp_path)
    f = repo / P1
    f.write_bytes(bytes([f.read_bytes()[0] ^ 1]) + f.read_bytes()[1:])
    assert "PHASE1_MODIFIED" in codes(check(repo))


def test_N02_delete_phase1_file(tmp_path):
    repo = make(tmp_path)
    (repo / P1).unlink()
    assert "PHASE1_MISSING" in codes(check(repo))


def test_N03_rename_phase1_file(tmp_path):
    repo = make(tmp_path)
    (repo / P1B).rename(repo / "docs/evidence/phase-1/final-refinement/c2.json")
    res = check(repo)
    assert {"PHASE1_MISSING", "UNEXPECTED_FILE"} <= codes(res)


def test_N04_new_file_in_undeclared_phase1_dir(tmp_path):
    repo = make(tmp_path)
    put(repo, "docs/evidence/phase-1/final-refinement/new.json", "{}")
    assert "UNEXPECTED_FILE" in codes(check(repo))


def test_N05_new_file_under_phase0(tmp_path):
    repo = make(tmp_path)
    put(repo, "docs/evidence/phase-0/new.txt", "x")
    assert "UNEXPECTED_FILE" in codes(check(repo))


def test_N06_new_file_directly_under_evidence(tmp_path):
    repo = make(tmp_path)
    put(repo, "docs/evidence/new.txt", "x")
    assert "UNEXPECTED_FILE" in codes(check(repo))


@pytest.mark.parametrize("rel", ["docs/evidence/phase-2x/wp2b/a.json", "docs/evidence/Phase-2/wp2b/a.json", "docs/evidence/phase-20/a.json"])
def test_N07_lookalike_phase2_directories(tmp_path, rel):
    repo = make(tmp_path)
    put(repo, rel, "{}")
    assert "UNEXPECTED_FILE" in codes(check(repo))


@pytest.mark.parametrize("stage", ["uncommitted", "staged", "committed"])
def test_N08_valid_addition_passes(tmp_path, stage):
    repo = make(tmp_path)
    add_phase2(repo, "docs/evidence/phase-2/wp2b/new.json")
    if stage == "staged":
        git(repo, "add", "-A")
    elif stage == "committed":
        commit_all(repo)
    res = check(repo)
    assert res.violations == [] and res.warnings == []


def test_N09_unlisted_phase2_file(tmp_path):
    repo = make(tmp_path)
    put(repo, "docs/evidence/phase-2/wp2b/extra.json", "{}")
    assert "UNLISTED_PHASE2_FILE" in codes(check(repo))


def test_N10_modify_committed_phase2_file(tmp_path):
    repo = make(tmp_path)
    put(repo, E, '{"e": 2}\n')
    res = check(repo)
    assert "PHASE2_MODIFIED" in codes(res) and "PORCELAIN_PHASE2" in codes(res)


def test_N11_modify_file_and_update_ledger_entry(tmp_path):
    repo = make(tmp_path)
    put(repo, E, '{"e": 2}\n')
    write_ledger(repo, ledger_for(repo, [E]))
    assert "LEDGER_ENTRY_CHANGED" in codes(check(repo))


def test_N11_variant_committed_later_only_history_detects(tmp_path):
    repo = make(tmp_path)
    put(repo, E, '{"e": 2}\n')
    write_ledger(repo, ledger_for(repo, [E]))
    commit_all(repo, "tamper")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")  # base ref and HEAD now agree with the tampered state
    res = check(repo, base_refs=("origin/main",))
    assert res.codes == {"LEDGER_ENTRY_CHANGED"} and "history" in res.violations[0][1]


def test_N12_delete_committed_phase2_file(tmp_path):
    repo = make(tmp_path)
    (repo / E).unlink()
    assert "PHASE2_MISSING" in codes(check(repo))


def test_N13_rename_committed_phase2_file(tmp_path):
    repo = make(tmp_path)
    (repo / E).rename(repo / "docs/evidence/phase-2/wp2b/e2.json")
    assert {"PHASE2_MISSING", "UNLISTED_PHASE2_FILE"} <= codes(check(repo))


def test_N14_remove_ledger_entry(tmp_path):
    repo = make(tmp_path)
    add_phase2(repo, "docs/evidence/phase-2/wp2b/second.json")
    commit_all(repo)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    write_ledger(repo, {E: blob(repo, E)})
    assert "LEDGER_ENTRY_REMOVED" in codes(check(repo))


def test_N14_variant_ledger_deleted(tmp_path):
    repo = make(tmp_path)
    (repo / LEDGER).unlink()
    assert "LEDGER_MISSING" in codes(check(repo))


def test_N14_variant_ledger_replaced_with_empty_object(tmp_path):
    repo = make(tmp_path)
    write_ledger(repo, raw="{}")
    c = codes(check(repo))
    assert {"LEDGER_INVALID", "LEDGER_ENTRY_REMOVED"} <= c


def test_N14_variant_ledger_with_empty_entries(tmp_path):
    repo = make(tmp_path)
    write_ledger(repo, {})
    assert {"LEDGER_ENTRY_REMOVED", "UNLISTED_PHASE2_FILE"} <= codes(check(repo))


def test_N15_symlink_inside_repo(tmp_path):
    repo = make(tmp_path)
    os.symlink(repo / E, repo / "docs/evidence/phase-2/wp2b/link.json")
    assert "SYMLINK_OR_SPECIAL" in codes(check(repo))


def test_N16_symlink_outside_repo(tmp_path):
    repo = make(tmp_path)
    (tmp_path / "outside.txt").write_text("secret")
    os.symlink(tmp_path / "outside.txt", repo / "docs/evidence/phase-2/wp2b/out.json")
    assert "SYMLINK_OR_SPECIAL" in codes(check(repo))


def test_N17_symlinked_directory(tmp_path):
    repo = make(tmp_path)
    os.symlink(repo / "docs/evidence/phase-2/wp2b", repo / "docs/evidence/phase-2/wp3")
    os.symlink(tmp_path, repo / "docs/evidence/phase-1/technical-evidence-audit/linkdir")
    res = check(repo)
    assert "SYMLINK_OR_SPECIAL" in codes(res)
    assert sum(1 for c, _ in res.violations if c == "SYMLINK_OR_SPECIAL") == 2


def test_N18_dotdot_and_absolute_paths_in_ledger(tmp_path):
    repo = make(tmp_path)
    write_ledger(repo, {E: blob(repo, E), "docs/evidence/phase-2/wp2b/../../x.json": "a" * 40, "/etc/passwd": "b" * 40})
    res = check(repo)
    details = [d for c, d in res.violations if c == "PATH_INVALID"]
    assert len(details) == 2
    for bad in ("docs/evidence/phase-2/wp2b/../x.json", "/etc/passwd", "docs//evidence/phase-2/wp2b/x.json", "docs/evidence/phase-2/wp2b/./x.json",
                "docs\\evidence\\phase-2\\wp2b\\x.json", "docs/evidence/phase-2/wp2b/x\0.json", "docs/evidence/phase-2/wp2b/x.json/"):
        assert G.validate_phase2_path(bad) == ["PATH_INVALID"], bad


def test_N19_case_and_unicode_pairs(tmp_path):
    repo = make(tmp_path)
    write_ledger(repo, {E: blob(repo, E), "docs/evidence/phase-2/wp2b/E.json": "a" * 40})
    assert "CASE_COLLISION" in codes(check(repo))
    nfc = "docs/evidence/phase-2/wp2b/\u00e9.json"
    nfd = unicodedata.normalize("NFD", nfc)
    write_ledger(repo, {E: blob(repo, E), nfc: "a" * 40, nfd: "b" * 40})
    res = check(repo)
    assert {"CASE_COLLISION", "PATH_INVALID"} <= codes(res)
    assert G.validate_phase2_path(nfd) == ["PATH_INVALID"]


def test_N19_variant_case_pair_on_disk(tmp_path):
    repo = make(tmp_path)
    put(repo, "docs/evidence/phase-2/wp2b/A.json", "1")
    put(repo, "docs/evidence/phase-2/wp2b/a.json", "2")
    assert "CASE_COLLISION" in codes(check(repo))


@pytest.mark.parametrize("rel", ["docs/evidence/phase-2/wp2b/.hidden.json", "docs/evidence/phase-2/wp2b/.git/config.json",
                                 "docs/evidence/phase-2/.gitkeep", "docs/evidence/phase-2/wp2b/.gitignore"])
def test_N20_hidden_and_git_components(tmp_path, rel):
    repo = make(tmp_path)
    put(repo, rel, "{}")
    assert "PATH_INVALID" in codes(check(repo))
    assert G.validate_phase2_path(rel) == ["PATH_INVALID"]


def test_N21_directory_not_matching_wp_pattern(tmp_path):
    repo = make(tmp_path)
    put(repo, "docs/evidence/phase-2/notes/a.json", "{}")
    put(repo, "docs/evidence/phase-2/stray.json", "{}")
    res = check(repo)
    assert [c for c, _ in res.violations].count("WP_DIR_INVALID") == 2


def test_N22_porcelain_modified_phase1_file(tmp_path):
    repo = make(tmp_path)
    original = (repo / P1).read_bytes()
    (repo / P1).write_bytes(original + b"x")
    git(repo, "add", P1)
    (repo / P1).write_bytes(original)  # worktree matches the manifest again, the index does not: status is MM
    res = check(repo)
    assert res.codes == {"PORCELAIN_PHASE1"}
    (repo / P1).write_bytes(original + b"y")
    assert {"PHASE1_MODIFIED", "PORCELAIN_PHASE1"} <= check(repo).codes
    assert G.porcelain_violations([(" M", P1, None)], {P1}) == [("PORCELAIN_PHASE1", " M " + P1)]
    assert G.porcelain_violations([("R ", "docs/evidence/phase-1/final-refinement/x.json", P1)], {P1})[0][0] == "PORCELAIN_PHASE1"


def test_N23_base_ref_missing_warns_and_other_checks_run(tmp_path):
    repo = make(tmp_path)
    res = check(repo, base_refs=("origin/gone", "gone"))
    assert res.violations == [] and "base ref not available" in res.warnings
    put(repo, "docs/evidence/phase-0/new.txt", "x")
    res = check(repo, base_refs=("origin/gone",))
    assert "base ref not available" in res.warnings and "UNEXPECTED_FILE" in codes(res)


def test_N23_variant_no_git_repository_at_all(tmp_path):
    repo = make(tmp_path)
    manifest = manifest_of(repo)
    import shutil
    shutil.rmtree(repo / ".git")
    put(repo, "docs/evidence/phase-0/new.txt", "x")
    res = check(repo, manifest)
    assert res.warnings and "UNEXPECTED_FILE" in codes(res)


def test_N24_executable_bit_on_phase1_file(tmp_path):
    repo = make(tmp_path)
    os.chmod(repo / P1, 0o755)
    assert "MODE_CHANGED" in codes(check(repo))
    os.chmod(repo / P1, 0o644)
    assert check(repo).violations == []
    git(repo, "update-index", "--chmod=+x", P1)  # staged mode change only
    assert "MODE_CHANGED" in codes(check(repo))


# ------------------------------------------------------------------ bypass attempts

def test_bypass_duplicate_json_keys_in_ledger(tmp_path):
    repo = make(tmp_path)
    raw = '{"schema": "%s", "entries": {"%s": "%s", "%s": "%s"}}' % (G.LEDGER_SCHEMA, E, "a" * 40, E, blob(repo, E))
    write_ledger(repo, raw=raw)
    assert "LEDGER_INVALID" in codes(check(repo))


@pytest.mark.parametrize("sha", ["A" * 40, "abc123", "g" * 40, 123, ("a" * 40) + "\n"])
def test_bypass_bad_sha_in_ledger(tmp_path, sha):
    repo = make(tmp_path)
    write_ledger(repo, {E: sha})
    assert "LEDGER_INVALID" in codes(check(repo))


@pytest.mark.parametrize("raw", ['{"schema": "adp-evidence-ledger/v1", "entries": {}, "extra": 1}', "[]", "not json", '{"schema": "x", "entries": {}}'])
def test_bypass_malformed_ledger(tmp_path, raw):
    repo = make(tmp_path)
    write_ledger(repo, raw=raw)
    assert "LEDGER_INVALID" in codes(check(repo))


def test_bypass_ledger_lists_itself(tmp_path):
    repo = make(tmp_path)
    write_ledger(repo, {E: blob(repo, E), LEDGER: "a" * 40})
    assert "LEDGER_SELF_ENTRY" in codes(check(repo))


def test_bypass_disallowed_extension(tmp_path):
    repo = make(tmp_path)
    add_phase2(repo, "docs/evidence/phase-2/wp2b/x.py")
    add_phase2(repo, "docs/evidence/phase-2/wp2b/x.JSON")
    res = check(repo)
    assert sorted(d for c, d in res.violations if c == "EXT_NOT_ALLOWED" and d.startswith("docs/")) == [
        "docs/evidence/phase-2/wp2b/x.JSON", "docs/evidence/phase-2/wp2b/x.py"]


def test_bypass_gitignored_file_is_still_found(tmp_path):
    repo = make(tmp_path)
    put(repo, ".gitignore", "docs/evidence/phase-2/wp2b/x.json\n")
    put(repo, "docs/evidence/phase-2/wp2b/x.json", "{}")
    assert git(repo, "status", "--porcelain", "--", "docs/evidence").stdout.strip() == ""  # git itself does not see it
    assert "UNLISTED_PHASE2_FILE" in codes(check(repo))


def test_bypass_skip_worktree_and_assume_unchanged(tmp_path):
    repo = make(tmp_path)
    git(repo, "update-index", "--skip-worktree", E)
    git(repo, "update-index", "--assume-unchanged", P1)
    put(repo, E, '{"e": 99}\n')
    (repo / P1).write_bytes(b"tampered")
    c = codes(check(repo))
    assert {"PHASE2_MODIFIED", "PHASE1_MODIFIED"} <= c


def test_bypass_phase1_allowed_prefixes_no_longer_allow_additions(tmp_path):
    """WP2b.1 section 4 reverses the WP2b expectation (no violation): the twelve legacy prefixes no longer allow new files."""
    repo = make(tmp_path)
    added = []
    for i, prefix in enumerate(PHASE1_PREFIXES):
        rel = prefix + "new%d.json" % i if prefix.endswith("/") else prefix + "-extra/new%d.json" % i
        put(repo, rel, "{}")
        added.append(rel)
    res = check(repo)
    assert sorted(d for c, d in res.violations if c == "UNEXPECTED_FILE") == sorted(added)


def test_bypass_empty_ledger_and_no_phase2_files(tmp_path):
    repo = make(tmp_path, phase2=False)
    write_ledger(repo, {})
    assert check(repo).violations == []
    commit_all(repo)
    assert check(repo).violations == []


def test_bypass_phase2_files_without_ledger(tmp_path):
    repo = make(tmp_path, phase2=False)
    put(repo, E, "{}")
    assert "LEDGER_MISSING" in codes(check(repo))
    os.symlink(repo / E, repo / LEDGER)
    c = codes(check(repo))
    assert {"LEDGER_MISSING", "SYMLINK_OR_SPECIAL"} <= c


def test_bypass_wp_dir_names():
    assert G.validate_phase2_path("docs/evidence/phase-2/wp2b/x.json") == []
    for ok in ("wp1", "wp2b", "wp3", "wp3-1", "wp10-2"):
        assert G.validate_phase2_path("docs/evidence/phase-2/%s/x.md" % ok) == [], ok
    for bad in ("wp2c-x", "WP2", "wp", "wp2bb", "wp2-", "wp2--1", "x", "wp2b.bak"):
        assert G.validate_phase2_path("docs/evidence/phase-2/%s/x.md" % bad) == ["WP_DIR_INVALID"], bad
    assert G.validate_phase2_path(LEDGER) == []
    assert G.validate_phase2_path("docs/evidence/phase-2/wp2b") == ["WP_DIR_INVALID", "EXT_NOT_ALLOWED"]
    assert G.validate_phase2_path("docs/evidence/phase-2/wp2b/" + "a" * 200 + ".json") == ["PATH_TOO_LONG"]
    assert G.validate_phase2_path("docs/evidence/phase-1/wp2b/x.json") == ["PATH_INVALID"]


def test_bypass_too_large_and_secret_content(tmp_path):
    repo = make(tmp_path)
    add_phase2(repo, "docs/evidence/phase-2/wp2b/big.txt", "x" * (G.MAX_FILE_BYTES + 1))
    assert "TOO_LARGE" in codes(check(repo))
    repo2 = make(tmp_path / "second")
    add_phase2(repo2, "docs/evidence/phase-2/wp2b/s.txt", "key AKIA" + "A" * 16 + "\n")
    assert "CONTENT_SCAN" in codes(check(repo2))
    assert G.content_problems("p", b"\xff\xfe") and G.content_problems("p", b"a\0b")
    for secret in ("ghp_" + "a" * 30, "github_pat_" + "a" * 30, "-----BEGIN RSA PRIVATE KEY-----", "aws_secret_access_key = x",
                   "Authorization: Bearer " + "a" * 25):
        assert G.content_problems("p", secret.encode()), secret
    assert G.content_problems("p", b"Bearer short") == [] and G.content_problems("p", "plain text \u3042".encode()) == []


def test_bypass_porcelain_pure_rules():
    pv = G.porcelain_violations
    ph2 = "docs/evidence/phase-2/wp2b/n.json"
    for xy in ("??", "A ", "AM", " A"):
        assert pv([(xy, ph2, None)], set()) == [], xy
    for xy in (" M", "M ", " D", "D ", "MM", "T ", "U "):
        assert [c for c, _ in pv([(xy, ph2, None)], set())] == ["PORCELAIN_PHASE2"], xy
    for xy in ("M ", " M", "MM", "A ", "??"):
        assert pv([(xy, LEDGER, None)], set()) == [], xy
    assert pv([(" D", LEDGER, None)], set())[0][0] == "PORCELAIN_PHASE2"
    assert pv([("R ", ph2, "docs/evidence/phase-2/wp2b/old.json")], set())[0][0] == "PORCELAIN_PHASE2"
    # WP2b.1 reverses the WP2b expectation (legacy tolerance, []): any status line outside phase-2 is a violation
    assert pv([(" M", "docs/evidence/phase-1/final-refinement/q.json", None)], set()) == [
        ("PORCELAIN_PHASE1", " M docs/evidence/phase-1/final-refinement/q.json")]
    assert G.parse_porcelain_z(b"R  new.json\0old.json\0?? x\0 M y\0") == [("R ", "new.json", "old.json"), ("??", "x", None), (" M", "y", None)]


# ------------------------------------------------------------------ positive cases

def test_positive_second_and_third_wp_directories(tmp_path):
    repo = make(tmp_path)
    add_phase2(repo, "docs/evidence/phase-2/wp3/a.md")
    add_phase2(repo, "docs/evidence/phase-2/wp3-1/sub/b.csv")
    res = check(repo)
    assert res.violations == [] and res.warnings == []
    commit_all(repo)
    assert check(repo).violations == []


def test_positive_ledger_grows_over_several_commits(tmp_path):
    repo = make(tmp_path)
    for i in range(3):
        add_phase2(repo, "docs/evidence/phase-2/wp2b/f%d.json" % i, "{\"i\": %d}\n" % i)
        commit_all(repo, "add %d" % i)
        assert check(repo).violations == []
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD~2")
    res = check(repo)
    assert res.violations == [] and res.warnings == []


def test_positive_merge_shaped_history(tmp_path):
    repo = make(tmp_path)
    git(repo, "checkout", "-q", "-b", "side")
    add_phase2(repo, "docs/evidence/phase-2/wp2b/side.json", "side\n")
    commit_all(repo, "side")
    git(repo, "checkout", "-q", "main")
    add_phase2(repo, "docs/evidence/phase-2/wp2b/main.json", "main\n")
    commit_all(repo, "main")
    assert git(repo, "merge", "--no-commit", "--no-ff", "side", check=False).returncode in (0, 1)
    both = ledger_for(repo, [E, "docs/evidence/phase-2/wp2b/main.json", "docs/evidence/phase-2/wp2b/side.json"])
    git(repo, "checkout", "side", "--", "docs/evidence/phase-2/wp2b/side.json")
    both = ledger_for(repo, sorted(both))
    write_ledger(repo, both)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "merge")
    assert git(repo, "rev-list", "--merges", "-n1", "HEAD").stdout.strip()
    res = check(repo)
    assert res.violations == [] and res.warnings == []
    # merging the other way round (side is first parent) must not false-fail either
    git(repo, "checkout", "-q", "side")
    git(repo, "merge", "-q", "--no-ff", "-m", "m2", "main", check=False)
    git(repo, "checkout", "-q", "main", "--", LEDGER)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--no-edit", "-m", "m2 resolved", check=False)
    assert check(repo).violations == []


# ------------------------------------------------------------------ review v1 fixes: shallow clones, extended manifest, git failures

def add_ext_manifest(repo, listed, **over):
    data = {"schema": G.EXTENDED_SCHEMA, "baseline_commit": "x" * 40, "file_count": len(listed), "files": listed}
    data.update(over)
    rel = G.EXTENDED_MANIFEST_PATH
    put(repo, rel, json.dumps(data, indent=1, sort_keys=True) + "\n")
    cur = json.loads((Path(repo) / LEDGER).read_text())["entries"]
    cur[rel] = blob(repo, rel)
    write_ledger(repo, cur)


def make_ext(tmp_path):
    """Synthetic tree with extra phase-0/1 files outside the manifest, covered by an extended manifest and committed."""
    repo = make(tmp_path)
    extra = ["docs/evidence/phase-1/backfill-readiness/x.json", "docs/evidence/phase-0/y.txt"]
    for r in extra:
        put(repo, r, "orig " + r + "\n")
    add_ext_manifest(repo, {r: blob(repo, r) for r in extra})
    commit_all(repo, "ext")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    res = check(repo)
    assert res.violations == [] and res.warnings == [], (res.violations, res.warnings)
    return repo, extra


def test_ext_manifest_modified_file_is_caught_without_history(tmp_path):
    repo, extra = make_ext(tmp_path)
    for r in extra:
        (repo / r).write_bytes(b"changed")
        res = check(repo, use_git=False)
        assert ("PHASE1_MODIFIED", r) in res.violations
        (repo / r).write_text("orig " + r + "\n")
    assert check(repo, use_git=False).violations == []


def test_ext_manifest_deleted_or_replaced_file_is_caught(tmp_path):
    repo, extra = make_ext(tmp_path)
    os.remove(repo / extra[0])
    assert ("PHASE1_MISSING", extra[0]) in check(repo, use_git=False).violations
    os.symlink(repo / extra[1], repo / extra[0])
    assert "SYMLINK_OR_SPECIAL" in codes(check(repo, use_git=False))
    assert any(c == "PHASE1_MISSING" and "not a regular file" in d for c, d in check(repo, use_git=False).violations)


def test_ext_manifest_committed_edit_with_clean_tree_is_caught(tmp_path):
    """The gap of review issue 2: a committed edit of a non-manifest phase-1 file, clean tree, no history needed."""
    repo, extra = make_ext(tmp_path)
    (repo / extra[0]).write_bytes(b"committed edit")
    commit_all(repo, "edit phase-1")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    assert ("PHASE1_MODIFIED", extra[0]) in check(repo).violations


@pytest.mark.parametrize("over", [{"schema": "other"}, {"file_count": 99}, {"files": {"docs/evidence/phase-2/wp2b/e.json": "a" * 40}},
                                  {"files": {"docs/evidence/phase-1/../../x": "a" * 40}}, {"files": {"docs/evidence/phase-1/a.json": "zz"}}])
def test_ext_manifest_invalid_forms(tmp_path, over):
    repo = make(tmp_path)
    add_ext_manifest(repo, {}, **over)
    assert "PHASE1_EXT_INVALID" in codes(check(repo, use_git=False))


def test_ext_manifest_edit_is_a_ledger_change_and_unlisted_new_file_is_unexpected(tmp_path):
    repo, extra = make_ext(tmp_path)
    put(repo, "docs/evidence/phase-0/not-listed.txt", "n")
    assert "UNEXPECTED_FILE" in codes(check(repo))
    os.remove(repo / "docs/evidence/phase-0/not-listed.txt")
    f = repo / EXT_MANIFEST
    f.write_bytes(f.read_bytes() + b" ")
    assert "PHASE2_MODIFIED" in codes(check(repo))


def test_frozen_entries_catch_a_rewritten_ledger_without_history(tmp_path):
    repo = make(tmp_path)
    frozen = {E: blob(repo, E)}
    assert check(repo, use_git=False, frozen_entries=frozen).violations == []
    put(repo, E, '{"e": 2}\n')
    write_ledger(repo, {E: blob(repo, E)})  # file and ledger entry changed together, as in review issue 1
    res = check(repo, use_git=False, frozen_entries=frozen)
    assert ("LEDGER_ENTRY_CHANGED", E + " (frozen pin)") in res.violations
    write_ledger(repo, {})
    os.remove(repo / E)
    assert ("LEDGER_ENTRY_REMOVED", E + " (frozen pin)") in check(repo, use_git=False, frozen_entries=frozen).violations
    os.remove(repo / LEDGER)
    assert "LEDGER_ENTRY_REMOVED" in {c for c, _ in check(repo, use_git=False, frozen_entries=frozen).violations}


def _shallow_clone(src, dst):
    p = subprocess.run(["git", "clone", "-q", "--depth", "1", Path(src).resolve().as_uri(), str(dst)], capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr
    assert git(dst, "rev-parse", "--is-shallow-repository").stdout.strip() == "true"
    return dst


def test_shallow_clone_warns_and_frozen_pin_still_protects(tmp_path):
    repo = make(tmp_path / "src")
    manifest = manifest_of(repo)
    extra = "docs/evidence/phase-2/wp2b/other.json"
    add_phase2(repo, extra, "{}\n")
    commit_all(repo, "second phase-2 file")
    frozen = {E: blob(repo, E), extra: blob(repo, extra)}
    # commit 3 as in the review reproduction: change a file together with its ledger sha, delete another file and its entry
    put(repo, E, '{"e": 2}\n')
    (repo / extra).unlink()
    write_ledger(repo, {E: blob(repo, E)})
    commit_all(repo, "rewrite")
    clone = _shallow_clone(repo, tmp_path / "clone")
    plain = G.check_evidence(clone, manifest, PHASE1_PREFIXES, strict=False)
    assert plain.violations == []  # history-free rules alone cannot see this, hence the warning
    assert any(w.startswith("shallow repository") for w in plain.warnings), plain.warnings
    pinned = G.check_evidence(clone, manifest, PHASE1_PREFIXES, frozen_entries=frozen, strict=False)
    assert {"LEDGER_ENTRY_CHANGED", "LEDGER_ENTRY_REMOVED"} <= pinned.codes
    full = G.check_evidence(repo, manifest, PHASE1_PREFIXES, strict=False)
    assert not any(w.startswith("shallow repository") for w in full.warnings)
    assert {"LEDGER_ENTRY_CHANGED", "LEDGER_ENTRY_REMOVED"} <= full.codes  # a full clone sees it from the history chain too


@pytest.mark.parametrize("cmd", ["ls-files", "status", "rev-list"])
def test_git_command_failure_is_a_violation_not_a_warning(tmp_path, monkeypatch, cmd):
    repo = make(tmp_path)
    real = G._git

    def failing(root, *args):
        if args and args[0] == cmd:
            return None
        return real(root, *args)
    monkeypatch.setattr(G, "_git", failing)
    res = check(repo)
    assert ("GIT_COMMAND_FAILED", cmd) in res.violations


# ------------------------------------------------------------------ meta-protection of the existing audit test

def _audit_tree():
    return ast.parse(AUDIT_TEST.read_text(encoding="utf-8"))


def _audit_func():
    for n in _audit_tree().body:
        if isinstance(n, ast.FunctionDef) and n.name == "test_past_evidence_is_byte_identical_to_the_baseline_commit":
            return n
    raise AssertionError("test_past_evidence_is_byte_identical_to_the_baseline_commit was removed or renamed")


def _module_constant(name):
    for n in _audit_tree().body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in n.targets):
            return ast.literal_eval(n.value)
    raise AssertionError("constant %s missing" % name)


def test_meta_audit_test_still_exists_and_is_not_skipped():
    fn = _audit_func()
    for d in fn.decorator_list:
        text = ast.unparse(d).lower()
        assert "skip" not in text and "xfail" not in text, text
    calls = {ast.unparse(n.func) for n in ast.walk(fn) if isinstance(n, ast.Call)}
    assert not calls & {"pytest.skip", "pytest.xfail", "pytest.importorskip", "skip", "xfail"}, calls
    assert not any(isinstance(n, ast.Raise) and "Skip" in ast.unparse(n) for n in ast.walk(fn))
    # the function must not return before its checks
    assert not any(isinstance(n, ast.Return) for n in ast.walk(fn))
    asserts = [n for n in ast.walk(fn) if isinstance(n, ast.Assert)]
    assert len(asserts) >= 9


def _parents(fn):
    par = {}
    for n in ast.walk(fn):
        for c in ast.iter_child_nodes(n):
            par[c] = n
    return par


def _asserts_with_test(fn, expected):
    return [n for n in ast.walk(fn) if isinstance(n, ast.Assert) and ast.unparse(n.test) == expected]


def _enclosing(node, par, fn):
    chain = []
    while node is not fn:
        node = par[node]
        if node is not fn:
            chain.append(node)
    return chain


def test_meta_audit_test_keeps_its_checks():
    """Each protecting assertion must exist with exactly the expected test expression (so `assert True or ...` fails), and the
    unconditional ones must sit directly in the function body, not under an if or a loop."""
    fn = _audit_func()
    par = _parents(fn)
    assert _module_constant("MANIFEST_COMMIT") == PINNED_MANIFEST_COMMIT
    assert _module_constant("BASELINE_COMMIT") == PINNED_BASELINE_COMMIT
    names = {n.id for n in ast.walk(fn) if isinstance(n, ast.Name)}
    assert {"MANIFEST_COMMIT", "BASELINE_COMMIT", "PHASE1_PREFIXES", "ROOT"} <= names
    calls = {ast.unparse(n.func) for n in ast.walk(fn) if isinstance(n, ast.Call)}
    assert {"PIN.git_blob_sha", "evidence_guard.check_evidence", "_tree_blobs", "warnings.warn"} <= calls
    top = [ast.unparse(n) for n in fn.body]
    assert "guard = evidence_guard.check_evidence(ROOT, manifest['files'], PHASE1_PREFIXES)" in top
    for expected in ("guard.violations == []",
                     "manifest['baseline_commit'] == MANIFEST_COMMIT and manifest['file_count'] == len(manifest['files']) > 150"):
        found = [n for n in _asserts_with_test(fn, expected) if n in fn.body]
        assert len(found) == 1, expected
    assert top.index("guard = evidence_guard.check_evidence(ROOT, manifest['files'], PHASE1_PREFIXES)") < \
        top.index([ast.unparse(n) for n in fn.body if isinstance(n, ast.Assert) and ast.unparse(n.test) == "guard.violations == []"][0])
    # manifest loop: both asserts directly inside `for path, blob in manifest['files'].items()`
    for expected in ("f.is_file()", "PIN.git_blob_sha(f.read_bytes()) == blob"):
        hits = _asserts_with_test(fn, expected)
        assert len(hits) == 2, expected
        loops = [ast.unparse(next(c for c in _enclosing(h, par, fn) if isinstance(c, ast.For)).iter) for h in hits]
        assert any(l == "manifest['files'].items()" for l in loops) and any(l == "blobs.items()" for l in loops), loops
    cross = _asserts_with_test(fn, "blobs == manifest['files']")
    assert len(cross) == 1
    chain = _enclosing(cross[0], par, fn)
    assert isinstance(chain[0], ast.If) and ast.unparse(chain[0].test) == "commit == MANIFEST_COMMIT"
    assert isinstance(chain[-1], ast.For) and ast.unparse(chain[-1].iter) == "(MANIFEST_COMMIT, BASELINE_COMMIT)"
    assert any(isinstance(n, ast.Subscript) and ast.unparse(n) == "manifest['files']" for n in ast.walk(fn))
    text = ast.unparse(fn)
    assert "past evidence changed" in text and "past evidence file missing" in text and "unexpected new file under docs/evidence" in text


def test_meta_structural_check_rejects_weakened_assertions():
    """The helpers used above must tell `assert guard.violations == []` from `assert True or guard.violations == []`."""
    good = ast.parse("def f():\n    assert guard.violations == []\n").body[0]
    weak = ast.parse("def f():\n    assert True or guard.violations == []\n").body[0]
    nested = ast.parse("def f():\n    if x:\n        assert guard.violations == []\n").body[0]
    assert [n for n in _asserts_with_test(good, "guard.violations == []") if n in good.body]
    assert not _asserts_with_test(weak, "guard.violations == []")
    hit = _asserts_with_test(nested, "guard.violations == []")
    assert hit and not [n for n in hit if n in nested.body]


def test_meta_phase1_prefixes_and_manifest_are_pinned():
    assert _module_constant("PHASE1_PREFIXES") == PINNED_PREFIXES
    assert PHASE1_PREFIXES == PINNED_PREFIXES and len(set(PINNED_PREFIXES)) == 12
    raw = MANIFEST_FILE.read_bytes()
    assert git_blob_sha(raw) == PINNED_MANIFEST_BLOB
    m = json.loads(raw)
    assert m["baseline_commit"] == PINNED_MANIFEST_COMMIT and m["file_count"] == 194 == len(m["files"])


def test_meta_real_tree_has_no_violations():
    m = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))
    res = G.check_evidence(ROOT, m["files"], PHASE1_PREFIXES, frozen_entries=PINNED_FROZEN_LEDGER)
    assert res.violations == [], res.violations


def test_meta_extended_manifest_and_frozen_ledger_entries_are_pinned():
    raw = (ROOT / EXT_MANIFEST).read_bytes()
    assert git_blob_sha(raw) == PINNED_EXT_MANIFEST_BLOB
    ext = json.loads(raw)
    orig = json.loads(MANIFEST_FILE.read_bytes())["files"]
    assert ext["baseline_commit"] == PINNED_EXT_BASELINE_COMMIT and ext["file_count"] == len(ext["files"]) == 1346
    assert not set(ext["files"]) & set(orig)
    assert all(p.startswith(G.FROZEN_ROOTS) for p in ext["files"])
    ledger = json.loads((ROOT / LEDGER).read_text(encoding="utf-8"))["entries"]
    assert ledger[EXT_MANIFEST] == PINNED_EXT_MANIFEST_BLOB
    for path, sha in PINNED_FROZEN_LEDGER.items():
        assert ledger.get(path) == sha, path
        assert git_blob_sha((ROOT / path).read_bytes()) == sha, path
    assert EXT_MANIFEST in PINNED_FROZEN_LEDGER


def test_meta_extended_manifest_matches_git_history_when_available():
    """Complete coverage: original manifest plus extended manifest equal every phase-0/1 file at the baseline commit."""
    if git(ROOT, "cat-file", "-e", PINNED_EXT_BASELINE_COMMIT + "^{commit}", check=False).returncode != 0:
        # WP2b.1: the guard checks the same coverage against the merge base in strict mode (PHASE1_COVERAGE_MISMATCH), so a squash
        # merge that drops this branch-only commit only skips this extra cross-check
        warnings.warn("git history for %s is not available: the extended manifest coverage cross-check did not run" % PINNED_EXT_BASELINE_COMMIT[:7])
        return
    out = git(ROOT, "ls-tree", "-r", "-z", PINNED_EXT_BASELINE_COMMIT, "--", "docs/evidence/phase-0", "docs/evidence/phase-1").stdout
    tree = {}
    for rec in out.split("\0"):
        if rec:
            meta, _, path = rec.partition("\t")
            tree[path] = meta.split(" ")[2]
    merged = dict(json.loads(MANIFEST_FILE.read_bytes())["files"])
    merged.update(json.loads((ROOT / EXT_MANIFEST).read_bytes())["files"])
    assert merged == tree


def test_meta_no_phase0_or_phase1_file_changed_against_origin_main():
    """When history is available, no phase-0/1 file may be modified, deleted or renamed against the merge-base. A missing base is a
    warning (visible in the pytest summary), never a silent pass. The extended manifest protects the same files without history."""
    if git(ROOT, "rev-parse", "--verify", "-q", "origin/main^{commit}", check=False).returncode != 0:
        assert not G.strict_required(), "strict mode (CI): origin/main must be available"
        warnings.warn("origin/main is not available: the phase-0/1 diff against the base was not checked")
        return
    mb = git(ROOT, "merge-base", "HEAD", "origin/main", check=False)
    if mb.returncode != 0:
        assert not G.strict_required(), "strict mode (CI): HEAD and origin/main must have a merge base"
        warnings.warn("no merge-base with origin/main: the phase-0/1 diff against the base was not checked")
        return
    base = mb.stdout.strip()
    if base == git(ROOT, "rev-parse", "HEAD").stdout.strip():
        warnings.warn("merge-base equals HEAD: the phase-0/1 diff against the base is empty and proves nothing")
    diff = git(ROOT, "diff", "--name-status", "--diff-filter=MDRTC", base, "--", "docs/evidence/phase-0", "docs/evidence/phase-1").stdout
    assert diff.strip() == "", diff
    rel = MANIFEST_FILE.relative_to(ROOT).as_posix()
    assert git(ROOT, "diff", "--name-only", base, "--", rel).stdout.strip() == ""
