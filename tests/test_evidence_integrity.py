"""Negative and positive tests of the Evidence Integrity validator. All destructive cases run on synthetic repositories in tmp_path."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "src"))
from adp import evidence_integrity as E  # noqa: E402

LEDGER = E.P11_LEDGER
ANCHOR = E.ANCHOR_PATH
SLUG = "docs/evidence/phase-1.1/content-quality-hardening/"


def run(cwd, *args, check=True, env=None):
    e = dict(os.environ)
    for k in ("CI", "GITHUB_ACTIONS", "ADP_EVIDENCE_STRICT"):
        e.pop(k, None)
    e.update(env or {})
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True, env=e)
    if check and p.returncode:
        raise AssertionError("%s\n%s%s" % (args, p.stdout, p.stderr))
    return p


def git(cwd, *args, **kw):
    return run(cwd, "git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args, **kw)


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def ledger_doc(root):
    return json.loads((Path(root) / LEDGER).read_text(encoding="utf-8"))


def put_ledger(root, doc):
    (Path(root) / LEDGER).write_text(E.canonical_json(doc), encoding="utf-8")


def anchor_doc(root):
    return json.loads((Path(root) / ANCHOR).read_text(encoding="utf-8"))


def put_anchor(root, doc):
    (Path(root) / ANCHOR).write_text(E.canonical_json(doc), encoding="utf-8")


def approve(root, **over):
    """A bound approval (D-004): synthetic policy, approval file and review copy for the candidate anchor at HEAD. over: fields to forge."""
    from adp import anchor_approval as AA
    if git(root, "show", "HEAD:" + ANCHOR, check=False).returncode or git(root, "status", "--porcelain", "--", ANCHOR, LEDGER).stdout.strip():
        git(root, "add", "-A", "-f", "docs")
        git(root, "commit", "-q", "-m", "candidate anchor reviewed for approval")
    head = git(root, "rev-parse", "HEAD").stdout.strip()
    old = git(root, "show", "HEAD:" + ANCHOR).stdout
    led = git(root, "show", "HEAD:" + LEDGER).stdout
    tree = git(root, "rev-parse", "HEAD:docs/evidence").stdout.strip()
    ah = AA.anchor_sha256(json.loads(old), E.canonical_json)
    lh = AA.sha256_text(led)
    body = "I approve the evidence trust anchor.\n\n" + AA.binding_block(head, ah, lh, tree, "o/r") + "\n"
    url = "https://github.com/o/r/pull/7#pullrequestreview-99"
    review = {"id": 99, "html_url": url, "state": "APPROVED", "user": {"login": "human-reviewer", "type": "User"}, "author_association": "COLLABORATOR",
              "body": body, "submitted_at": "2026-01-01T00:00:00Z", "commit_id": head,
              "pull": {"number": 7, "merged": True, "merge_commit_sha": head}}
    review.update(over.pop("review", {}))
    doc = {"schema": AA.APPROVAL_SCHEMA, "method": AA.METHOD, "purpose": AA.PURPOSE, "contract": AA.CONTRACT, "repository": "o/r", "pull_number": 7,
           "review_id": 99, "approval_ref": url, "approver_login": "human-reviewer", "approved_at": "2026-01-01T00:00:00Z",
           "review_body_sha256": AA.sha256_text(review["body"] if "body" not in over.get("doc_body", {}) else over["doc_body"]["body"]),
           "reviewed_commit": head, "anchor_sha256": ah, "ledger_sha256": lh, "evidence_tree": tree, "review_evidence": "docs/governance/trust-anchor-review.json"}
    over.pop("doc_body", None)
    doc.update(over.pop("doc", {}))
    policy = {"schema": AA.POLICY_SCHEMA, "method": AA.METHOD, "repository": "o/r", "approvers": ["human-reviewer"], "agent_accounts": ["agent-bot"]}
    policy.update(over.pop("policy", {}))
    write(root, AA.POLICY_PATH, json.dumps(policy))
    write(root, AA.APPROVAL_PATH, json.dumps(doc))
    write(root, "docs/governance/trust-anchor-review.json", json.dumps(review))
    a = anchor_doc(root)
    a["status"] = "APPROVED"
    a["approval"] = {"approved_by": doc["approver_login"], "approved_at": doc["approved_at"], "record": doc["approval_ref"], "main_commit": head}
    a["approval"].update(over.pop("anchor_approval", {}))
    assert not over, over
    put_anchor(root, a)


@pytest.fixture
def reg(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    write(r, "docs/evidence/phase-0/a.txt", "phase0\n")
    write(r, "docs/evidence/phase-1/sub/b.json", '{"b": 1}\n')
    write(r, SLUG + "x.json", '{"x": 1}\n')
    write(r, SLUG + "sub/y.md", "# y\n")
    write(r, SLUG + "old.log", "legacy log\n")
    write(r, SLUG + "sub/.gitattributes", "* -text\n")
    git(r, "add", "-f", "docs")
    git(r, "commit", "-q", "-m", "evidence")
    run(r, sys.executable, str(REPO / "scripts" / "evidence_ledger.py"), "--root", str(r), "register", "--commit", "HEAD")
    git(r, "add", "-f", "docs")
    git(r, "commit", "-q", "-m", "ledger candidate")
    return r


def verify(r, base="main", **kw):
    kw.setdefault("strict", False)
    return E.verify(str(r), base_ref=base, **kw)


def branch(r, name="pr"):
    git(r, "checkout", "-q", "-b", name)


def commit(r, msg="change"):
    git(r, "add", "-A", "-f", "docs")
    git(r, "commit", "-q", "-m", msg)


# ---------------------------------------------------------------- positive

def test_candidate_registration_passes_and_is_marked_unapproved(reg):
    res = verify(reg, base=None)
    assert res.ok, res.lines()
    assert anchor_doc(reg)["status"] == "CANDIDATE_UNAPPROVED"
    assert all(v is None for v in anchor_doc(reg)["approval"].values())
    assert any(c == "ANCHOR_UNAPPROVED" for c, _, _ in res.notices)
    assert ledger_doc(reg)["schema"] == "adp-evidence-ledger/v2"


def test_registration_tree_equals_git_tree(reg):
    d = ledger_doc(reg)["registration"]
    assert d["tree"] == git(reg, "rev-parse", "HEAD:docs/evidence/phase-1.1").stdout.strip()
    a = anchor_doc(reg)["frozen"]
    assert a["phase-0"]["tree"] == git(reg, "rev-parse", "HEAD:docs/evidence/phase-0").stdout.strip()
    assert a["phase-1"]["tree"] == git(reg, "rev-parse", "HEAD:docs/evidence/phase-1").stdout.strip()


def test_append_new_evidence_is_allowed_and_ledger_only_grows(reg):
    approve(reg)
    commit(reg, "approve")
    branch(reg)
    write(reg, "docs/evidence/phase-1.1/content-quality-hardening-r2/new.json", '{"n": 1}\n')
    assert "UNLISTED_PHASE11_FILE" in verify(reg).codes()
    run(reg, sys.executable, str(REPO / "scripts" / "evidence_ledger.py"), "--root", str(reg), "append")
    commit(reg)
    res = verify(reg)
    assert res.ok, res.lines()
    assert len(ledger_doc(reg)["entries"]) == 1


def test_ignored_untracked_pycache_is_tolerated(reg):
    write(reg, ".gitignore", "__pycache__/\n")
    write(reg, "docs/evidence/phase-1.1/content-quality-hardening/__pycache__/m.cpython-311.pyc", "x")
    assert verify(reg, base=None).ok


def test_tracked_pycache_cannot_bypass_the_ledger(reg):
    """A force-added __pycache__ file used to be skipped by the working tree scan and passed without a ledger entry."""
    write(reg, ".gitignore", "__pycache__/\n")
    write(reg, "docs/evidence/phase-1.1/content-quality-hardening/__pycache__/x.pyc", "x")
    commit(reg)  # git add -f: tracked although ignored
    assert "UNLISTED_PHASE11_FILE" in verify(reg, base=None).codes()


def test_unignored_pycache_is_checked_like_any_file(reg):
    write(reg, "docs/evidence/phase-1.1/content-quality-hardening/__pycache__/x.pyc", "x")
    assert "UNLISTED_PHASE11_FILE" in verify(reg, base=None).codes()
    write(reg, "docs/evidence/phase-1/__pycache__/m.pyc", "x")
    assert "FROZEN_TREE_MISMATCH" in verify(reg, base=None).codes()


def test_real_repository_passes():
    assert (REPO / ".git").exists(), "git metadata is required for this check"
    res = E.verify(str(REPO), base_ref=None, strict=False)
    assert res.ok, res.lines()


def test_pure_python_tree_id_matches_git(tmp_path):
    r = tmp_path / "t"
    r.mkdir()
    git(r, "init", "-q")
    names = ["a.txt", "a/b.txt", "a-b.txt", "a.b/c.txt", "z/y/x.md"]
    for n in names:
        write(r, n, "content of %s\n" % n)
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "x")
    entries = {n: E.blob_sha((r / n).read_bytes()) for n in names}
    assert E.tree_id(entries) == git(r, "rev-parse", "HEAD^{tree}").stdout.strip()


# ---------------------------------------------------------------- negative: Phase 1.1 evidence

def test_evidence_body_change(reg):
    write(reg, SLUG + "x.json", '{"x": 2}\n')
    assert "PHASE11_MODIFIED" in verify(reg, base=None).codes()


def test_evidence_deletion(reg):
    (reg / (SLUG + "x.json")).unlink()
    assert "PHASE11_MISSING" in verify(reg, base=None).codes()


def test_evidence_rename(reg):
    os.rename(reg / (SLUG + "x.json"), reg / (SLUG + "x2.json"))
    codes = verify(reg, base=None).codes()
    assert "PHASE11_MISSING" in codes and "UNLISTED_PHASE11_FILE" in codes


def test_unregistered_evidence_everywhere(reg):
    write(reg, SLUG + "new.json", "{}")
    write(reg, "docs/evidence/phase-1.1/other-slug/new.md", "x")
    write(reg, SLUG + "ignored.log", "a git-ignored local file")  # untracked or ignored files are still violations
    write(reg, "docs/evidence/elsewhere/x.json", "{}")
    write(reg, "docs/evidence/ledgers/other.json", "{}")
    res = verify(reg, base=None)
    assert {"UNLISTED_PHASE11_FILE", "UNEXPECTED_FILE"} <= set(res.codes())
    assert len([v for v in res.violations if v[0] == "UNLISTED_PHASE11_FILE"]) == 3
    assert len([v for v in res.violations if v[0] == "UNEXPECTED_FILE"]) == 2


def test_hash_mismatch_in_ledger(reg):
    d = ledger_doc(reg)
    k = SLUG + "x.json"
    d["registration"]["entries"][k] = "0" * 40
    put_ledger(reg, d)
    codes = verify(reg, base=None).codes()
    assert "LEDGER_INVALID" in codes  # registration.tree no longer matches its entries
    # the attacker also recomputes the tree: the anchor pin catches it
    d["registration"]["tree"] = E.subtree_id(d["registration"]["entries"], E.P11_ROOT)
    put_ledger(reg, d)
    codes = verify(reg, base=None).codes()
    assert "PHASE11_MODIFIED" in codes and "ANCHOR_REGISTRATION_MISMATCH" in codes


def test_hash_mismatch_of_appended_entry(reg):
    approve(reg)
    commit(reg, "approve")
    write(reg, "docs/evidence/phase-1.1/content-quality-hardening-r2/n.json", "{}")
    run(reg, sys.executable, str(REPO / "scripts" / "evidence_ledger.py"), "--root", str(reg), "append")
    write(reg, "docs/evidence/phase-1.1/content-quality-hardening-r2/n.json", '{"changed": true}')
    assert "PHASE11_MODIFIED" in verify(reg, base=None).codes()


def test_evidence_and_ledger_changed_together_is_caught_against_base(reg):
    approve(reg)
    commit(reg, "approve")
    branch(reg)
    k = SLUG + "x.json"
    write(reg, k, '{"x": "tampered"}\n')
    d = ledger_doc(reg)
    d["registration"]["entries"][k] = E.blob_sha((reg / k).read_bytes())
    d["registration"]["tree"] = E.subtree_id(d["registration"]["entries"], E.P11_ROOT)
    put_ledger(reg, d)
    a = anchor_doc(reg)
    a["phase11"]["registration_tree"] = d["registration"]["tree"]
    put_anchor(reg, a)
    commit(reg)
    codes = verify(reg).codes()
    assert {"LEDGER_ENTRY_CHANGED", "LEDGER_REGISTRATION_CHANGED", "P11_BASE_MISMATCH", "ANCHOR_CHANGED_VS_BASE"} <= set(codes)
    # D-004: the bound anchor approval no longer matches the rewritten anchor (ANCHOR_SWAPPED), in addition to the base branch checks
    assert "ANCHOR_SWAPPED" in verify(reg).codes()


@pytest.fixture
def overwritten_before_ledger(tmp_path):
    """The f6ce96a push failure: evidence pushed at A, rewritten in place at B, then the ledger registered the rewritten blob at C."""
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    write(r, "docs/evidence/phase-0/a.txt", "phase0\n")
    write(r, "docs/evidence/phase-1/sub/b.json", '{"b": 1}\n')
    write(r, SLUG + "x.json", '{"x": 1}\n')
    write(r, SLUG + "hashes.json", '{"count": 1}\n')
    commit(r, "A: pushed evidence")
    a = git(r, "rev-parse", "HEAD").stdout.strip()
    write(r, SLUG + "hashes.json", '{"count": 2}\n')
    commit(r, "B: rewrite in place")
    run(r, sys.executable, str(REPO / "scripts" / "evidence_ledger.py"), "--root", str(r), "register", "--commit", "HEAD")
    commit(r, "C: ledger candidate")
    return r, a, git(r, "rev-parse", "HEAD").stdout.strip()


def test_overwrite_before_registration_is_caught_against_the_push_base(overwritten_before_ledger):
    r, a, c = overwritten_before_ledger
    res = verify(r, base=a)
    assert ("P11_BASE_MISMATCH", SLUG + "hashes.json") in [(code, p) for code, p, _ in res.violations]
    assert verify(r, base=c).ok  # a later push base already contains the ledger: no overwrite since then


def test_restoring_the_base_blob_after_registration_is_a_ledger_rewrite(overwritten_before_ledger):
    r, a, c = overwritten_before_ledger
    k = SLUG + "hashes.json"
    write(r, k, '{"count": 1}\n')
    d = ledger_doc(r)
    d["registration"]["entries"][k] = E.blob_sha((r / k).read_bytes())
    d["registration"]["tree"] = E.subtree_id(d["registration"]["entries"], E.P11_ROOT)
    put_ledger(r, d)
    an = anchor_doc(r)
    an["phase11"]["registration_tree"] = d["registration"]["tree"]
    put_anchor(r, an)
    commit(r, "D: restore")
    for base in (a, c):
        codes = set(verify(r, base=base).codes())
        assert {"LEDGER_ENTRY_CHANGED", "LEDGER_REGISTRATION_CHANGED"} <= codes, (base, codes)


def test_simultaneous_change_without_base_is_incomplete_in_strict_mode(reg):
    res = E.verify(str(reg), base_ref=None, strict=True)
    assert "STRICT_BASE_REF_MISSING" in res.codes() and not res.ok


def test_ledger_entry_deletion(reg):
    approve(reg)
    commit(reg, "approve")
    write(reg, "docs/evidence/phase-1.1/content-quality-hardening-r2/n.json", "{}")
    run(reg, sys.executable, str(REPO / "scripts" / "evidence_ledger.py"), "--root", str(reg), "append")
    commit(reg, "append")
    branch(reg)
    d = ledger_doc(reg)
    d["entries"].clear()
    put_ledger(reg, d)
    commit(reg)
    codes = verify(reg).codes()
    assert "LEDGER_ENTRY_REMOVED" in codes and "UNLISTED_PHASE11_FILE" in codes
    # registered entry removed
    git(reg, "checkout", "-q", "main")
    branch(reg, "pr2")
    d = ledger_doc(reg)
    del d["registration"]["entries"][SLUG + "x.json"]
    put_ledger(reg, d)
    assert "LEDGER_INVALID" in verify(reg, base=None).codes()


def test_ledger_deleted_or_replaced_by_empty_one(reg):
    approve(reg)
    commit(reg, "approve")
    branch(reg)
    (reg / LEDGER).unlink()
    assert "LEDGER_MISSING" in verify(reg, base=None).codes()
    commit(reg)
    assert "LEDGER_REMOVED_IN_HISTORY" in verify(reg).codes()


def test_registration_history_walk_catches_removal_in_middle_commit(reg):
    approve(reg)
    commit(reg, "approve")
    branch(reg)
    write(reg, "docs/evidence/phase-1.1/content-quality-hardening-r2/n.json", "{}")
    run(reg, sys.executable, str(REPO / "scripts" / "evidence_ledger.py"), "--root", str(reg), "append")
    commit(reg, "append")
    good = (reg / LEDGER).read_text()
    d = ledger_doc(reg)
    d["entries"].clear()
    put_ledger(reg, d)
    commit(reg, "drop entry")
    (reg / LEDGER).write_text(good)  # final state looks fine again
    commit(reg, "restore")
    assert "LEDGER_ENTRY_REMOVED" in verify(reg).codes()


def test_symlinks_are_rejected(reg):
    os.symlink("x.json", reg / (SLUG + "link.json"))
    assert "SYMLINK_OR_SPECIAL" in verify(reg, base=None).codes()
    os.unlink(reg / (SLUG + "link.json"))
    shutil.rmtree(reg / (SLUG + "sub"))
    os.symlink(str(reg / "docs"), reg / (SLUG + "sub"))
    assert "SYMLINK_OR_SPECIAL" in verify(reg, base=None).codes()


def test_symlinked_frozen_file_ledger_and_anchor(reg):
    os.symlink("a.txt", reg / "docs/evidence/phase-0/l.txt")
    assert "SYMLINK_OR_SPECIAL" in verify(reg, base=None).codes()
    os.unlink(reg / "docs/evidence/phase-0/l.txt")
    real = reg / "elsewhere.json"
    shutil.move(str(reg / LEDGER), str(real))
    os.symlink(str(real), reg / LEDGER)
    assert "LEDGER_MISSING" in verify(reg, base=None).codes()


def test_symlinked_evidence_root(reg, tmp_path):
    moved = tmp_path / "moved"
    shutil.move(str(reg / "docs/evidence"), str(moved))
    os.symlink(str(moved), reg / "docs/evidence")
    assert "EVIDENCE_ROOT_INVALID" in verify(reg, base=None).codes()


@pytest.mark.parametrize("bad", [
    "docs/evidence/phase-1.1/../phase-0/a.txt", "/etc/passwd", "docs/evidence/phase-1.1/content-quality-hardening/../../../../x",
    "docs\\evidence\\phase-1.1\\x", "docs/evidence/phase-1.1/content-quality-hardening/a\0b", "docs/evidence/phase-1.1//x/y.json",
    "docs/evidence/phase-2/x.json", "C:/x", "docs/evidence/phase-1.1/content-quality-hardening/./x.json"])
def test_path_traversal_in_ledger_is_invalid(reg, bad):
    d = ledger_doc(reg)
    d["entries"][bad] = "1" * 40
    put_ledger(reg, d)
    assert "LEDGER_INVALID" in verify(reg, base=None).codes()


def test_path_rules_for_new_evidence():
    ok = SLUG + "x.json"
    assert E.path_problems(ok, E.P11_ROOT) == []
    for bad in (SLUG + ".hidden.json", SLUG + "a.exe", SLUG + "a.mjs", SLUG + "a.log", "docs/evidence/phase-1.1/direct.json",
                "docs/evidence/phase-1.1/Bad_Slug/x.json", SLUG + "é.json", "docs/evidence/phase-1.1/" + "a" * 201 + "/x.json"):
        assert E.path_problems(bad, E.P11_ROOT), bad
    assert E.path_problems(SLUG + "sub/.gitattributes", E.P11_ROOT, legacy=True) == []


def test_new_evidence_content_rules(reg):
    approve(reg)
    commit(reg, "approve")
    d = "docs/evidence/phase-1.1/content-quality-hardening-r2/"
    write(reg, d + "secret.json", '{"k": "ghp_%s"}' % ("a" * 36))
    (reg / (d + "bad.png")).write_bytes(b"not a png")
    (reg / (d + "nul.md")).write_bytes(b"a\0b")
    p = run(reg, sys.executable, str(REPO / "scripts" / "evidence_ledger.py"), "--root", str(reg), "append", check=False)
    assert p.returncode != 0 and "refused" in (p.stderr + p.stdout)  # the append tool refuses
    # forging the entries by hand is caught by the validator
    doc = ledger_doc(reg)
    for n in ("secret.json", "bad.png", "nul.md"):
        doc["entries"][d + n] = E.blob_sha((reg / (d + n)).read_bytes())
    put_ledger(reg, doc)
    res = verify(reg, base=None)
    assert [v[1] for v in res.violations if v[0] == "PHASE11_CONTENT_INVALID"].__len__() == 3


def test_executable_bit_is_rejected(reg):
    os.chmod(reg / (SLUG + "x.json"), 0o755)
    assert "MODE_CHANGED" in verify(reg, base=None).codes()


# ---------------------------------------------------------------- negative: Phase 0/1 freeze

def test_frozen_modify_add_delete_rename(reg):
    for action in ("modify", "add", "delete", "rename"):
        git(reg, "reset", "-q", "--hard", "HEAD")  # synthetic repository only
        git(reg, "clean", "-qfd")
        f = reg / "docs/evidence/phase-1/sub/b.json"
        if action == "modify":
            f.write_text('{"b": 2}\n')
        elif action == "add":
            write(reg, "docs/evidence/phase-1/sub/new.json", "{}")
        elif action == "delete":
            f.unlink()
        else:
            os.rename(f, f.with_name("c.json"))
        res = verify(reg)
        assert "FROZEN_TREE_MISMATCH" in res.codes(), action
        git(reg, "add", "-A")
        assert "FROZEN_CHANGED_VS_BASE" in verify(reg).codes(), action


def test_frozen_pathspec_does_not_touch_phase11(reg):
    branch(reg)
    write(reg, "docs/evidence/phase-1.1/content-quality-hardening-r2/n.json", "{}")
    run(reg, sys.executable, str(REPO / "scripts" / "evidence_ledger.py"), "--root", str(reg), "append")
    commit(reg)
    res = verify(reg)
    assert res.ok and "FROZEN_CHANGED_VS_BASE" not in res.codes(), res.lines()


def test_frozen_executable_bit(reg):
    os.chmod(reg / "docs/evidence/phase-0/a.txt", 0o755)
    assert "FROZEN_TREE_MISMATCH" in verify(reg, base=None).codes()


# ---------------------------------------------------------------- negative: trust anchor

def test_anchor_replacement_after_approval(reg):
    approve(reg)
    commit(reg, "approve")
    branch(reg)
    a = anchor_doc(reg)
    a["frozen"]["phase-1"] = {"tree": "2" * 40, "file_count": 1}
    put_anchor(reg, a)
    commit(reg)
    assert "ANCHOR_CHANGED_VS_BASE" in verify(reg).codes()
    # replacing the approver is also a change
    git(reg, "checkout", "-q", "main")
    branch(reg, "pr2")
    a = anchor_doc(reg)
    a["approval"]["approved_by"] = "someone-else"
    put_anchor(reg, a)
    assert "ANCHOR_CHANGED_VS_BASE" in verify(reg).codes()


def test_anchor_deleted_or_forged(reg):
    (reg / ANCHOR).unlink()
    assert "ANCHOR_MISSING" in verify(reg, base=None).codes()
    a = {"schema": E.ANCHOR_SCHEMA, "status": "APPROVED", "frozen": {}, "phase11": {}, "approval": {}}
    put_anchor(reg, a)
    assert "ANCHOR_INVALID" in verify(reg, base=None).codes()


def test_candidate_cannot_carry_approval_fields_and_approved_needs_them(reg):
    a = anchor_doc(reg)
    a["approval"]["approved_by"] = "me"
    put_anchor(reg, a)
    assert "ANCHOR_INVALID" in verify(reg, base=None).codes()
    a = anchor_doc(reg)
    a["approval"]["approved_by"] = None
    a["status"] = "APPROVED"
    put_anchor(reg, a)
    assert "ANCHOR_INVALID" in verify(reg, base=None).codes()


def test_require_approved_anchor_flag_fails_candidates(reg):
    assert "ANCHOR_UNAPPROVED" in verify(reg, base=None, require_approved_anchor=True).codes()
    approve(reg)
    commit(reg, "approve")
    assert verify(reg, require_approved_anchor=True).ok


def test_registration_cannot_be_generated_twice(reg):
    p = run(reg, sys.executable, str(REPO / "scripts" / "evidence_ledger.py"), "--root", str(reg), "register", "--commit", "HEAD", check=False)
    assert p.returncode != 0


# ---------------------------------------------------------------- negative: validator bypass

def test_no_switch_turns_the_validator_off(reg):
    write(reg, SLUG + "x.json", "tampered")
    script = str(REPO / "scripts" / "evidence_integrity_check.py")
    for env in ({"ADP_EVIDENCE_STRICT": "0"}, {"ADP_EVIDENCE_SKIP": "1", "SKIP_EVIDENCE_CHECK": "1"}, {"CI": "false"}):
        p = run(reg, sys.executable, script, "--root", str(reg), env=env, check=False)
        assert p.returncode == 1 and "PHASE11_MODIFIED" in p.stdout, env
    for flag in ("--skip-ledger", "--no-strict", "--exclude=docs/evidence/phase-1.1", "--ignore-path"):
        assert run(reg, sys.executable, script, "--root", str(reg), flag, check=False).returncode == 2, flag
    # CI env forces strict mode, and a missing base ref is then a violation
    p = run(reg, sys.executable, script, "--root", str(reg), env={"GITHUB_ACTIONS": "true"}, check=False)
    assert "STRICT_BASE_REF_MISSING" in p.stdout and p.returncode == 1


def test_missing_ledger_with_evidence_present_fails_not_passes(reg):
    (reg / LEDGER).unlink()
    (reg / ANCHOR).unlink()
    codes = verify(reg, base=None).codes()
    assert "LEDGER_MISSING" in codes and "UNLISTED_PHASE11_FILE" in codes


def test_validator_edit_is_reported_and_base_copy_still_rejects(tmp_path):
    """A PR that neuters the validator and rewrites ledger plus candidate anchor passes its own validator but not the base copy."""
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    for f in E.VALIDATOR_FILES + ("scripts/_evidence_write.py", "src/adp/__init__.py"):
        write(r, f, (REPO / f).read_text(encoding="utf-8"))
    write(r, "docs/evidence/phase-0/a.txt", "p0\n")
    write(r, "docs/evidence/phase-1/b.txt", "p1\n")
    write(r, SLUG + "x.json", "{}\n")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "base")
    run(r, sys.executable, "scripts/evidence_ledger.py", "register", "--commit", "HEAD")
    approve(r)
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "approved ledger")
    branch(r)
    # attacker: tamper evidence, rewrite ledger and anchor consistently, neuter the validator
    write(r, SLUG + "x.json", '{"tampered": true}\n')
    d = ledger_doc(r)
    d["registration"]["entries"][SLUG + "x.json"] = E.blob_sha((r / (SLUG + "x.json")).read_bytes())
    d["registration"]["tree"] = E.subtree_id(d["registration"]["entries"], E.P11_ROOT)
    put_ledger(r, d)
    a = anchor_doc(r)
    a["phase11"]["registration_tree"] = d["registration"]["tree"]
    put_anchor(r, a)
    write(r, "scripts/evidence_integrity_check.py", "import sys\nprint('evidence-integrity PASSED (neutered)')\nsys.exit(0)\n")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "attack")
    own = run(r, sys.executable, "scripts/evidence_integrity_check.py", check=False)
    assert own.returncode == 0  # the residual risk: the PR's own validator is not trustworthy
    assert E.validator_changes(str(r), "main") == ["scripts/evidence_integrity_check.py"]
    base_copy = tmp_path / "base-validator"
    # the same files the CI step copies from the base branch (.github/workflows/build.yml), the anchor approval check included
    for f in ("scripts/evidence_integrity_check.py", "src/adp/evidence_integrity.py", "src/adp/anchor_approval.py", "src/adp/__init__.py"):
        out = git(r, "show", "main:" + f).stdout
        write(base_copy, f, out)
    p = run(r, sys.executable, str(base_copy / "scripts/evidence_integrity_check.py"), "--root", str(r), "--base-ref", "main", check=False)
    assert p.returncode == 1
    assert "LEDGER_ENTRY_CHANGED" in p.stdout and "ANCHOR_CHANGED_VS_BASE" in p.stdout


def test_strict_gaps_without_git(tmp_path, reg):
    res = E.verify(str(reg), base_ref="main", strict=True, use_git=False)
    assert "STRICT_GIT_DISABLED" in res.codes()
    res = E.verify(str(reg), base_ref="no-such-ref", strict=True)
    assert "STRICT_BASE_REF_MISSING" in res.codes()
    assert E.verify(str(reg), base_ref="no-such-ref", strict=False).ok  # LIMITED outside strict mode


# ---------------------------------------------------------------- ledger format and Phase 2 compatibility

def test_ledger_schema_rules(reg):
    base = ledger_doc(reg)
    cases = []
    d = json.loads(json.dumps(base)); d["schema"] = E.LEDGER_V1; cases.append(d)
    d = json.loads(json.dumps(base)); d["extra"] = 1; cases.append(d)
    d = json.loads(json.dumps(base)); d["registration"]["file_count"] += 1; cases.append(d)
    d = json.loads(json.dumps(base)); k = next(iter(d["registration"]["entries"])); d["entries"][k] = d["registration"]["entries"][k]; cases.append(d)
    d = json.loads(json.dumps(base)); d["registration"]["entries"][SLUG + "x.json"] = "XYZ"; cases.append(d)
    d = json.loads(json.dumps(base)); d["phase"] = "phase-2"; cases.append(d)
    for c in cases:
        probs, _, _ = E.parse_ledger(json.dumps(c), LEDGER)
        assert probs, c.keys()
    dup = json.dumps(base).replace('"entries": {}', '"entries": {}, "entries": {}')
    assert E.parse_ledger(dup, LEDGER)[0]


def test_v1_and_v2_are_bound_to_their_paths():
    v1 = json.dumps({"schema": E.LEDGER_V1, "entries": {}})
    assert E.parse_ledger(v1, LEDGER)[0]
    assert E.parse_ledger(v1, E.P2_LEDGER)[0] == []
    v2 = json.dumps({"schema": E.LEDGER_V2, "phase": "phase-1.1", "root": E.P11_ROOT, "registration": {}, "entries": {}})
    assert E.parse_ledger(v2, E.P2_LEDGER)[0]


def test_phase2_ledger_is_enforced_when_present(reg):
    write(reg, "docs/evidence/phase-2/wp1/a.json", "{}")
    write(reg, E.P2_LEDGER, json.dumps({"schema": E.LEDGER_V1, "entries": {"docs/evidence/phase-2/wp1/a.json": E.blob_sha(b"{}")}}))
    assert verify(reg, base=None).ok
    write(reg, "docs/evidence/phase-2/wp1/a.json", '{"x": 1}')
    assert "PHASE2_MODIFIED" in verify(reg, base=None).codes()
    write(reg, "docs/evidence/phase-2/wp1/b.json", "{}")
    assert "UNLISTED_PHASE2_FILE" in verify(reg, base=None).codes()


FIXTURE_DIR = REPO / "tests" / "fixtures" / "phase2-ledger-v1"


def _fixture_problems(data, prov):
    """Problems of fixture bytes against their recorded provenance (size, SHA-256, Git blob SHA). Empty: byte-exact."""
    import hashlib
    out = []
    if len(data) != prov["size"]:
        out.append("size")
    if hashlib.sha256(data).hexdigest() != prov["sha256"]:
        out.append("sha256")
    if E.blob_sha(data) != prov["blob_sha"]:
        out.append("blob_sha")
    return out


def test_real_phase2_ledger_v1_parses_when_object_is_available():
    """The real PR #18 Ledger v1 is pinned as a byte-exact fixture, so the parse check never depends on the external commit object.
    When the commit object is present locally, the fixture is also compared with it byte for byte. A missing object is not a skip."""
    prov = json.loads((FIXTURE_DIR / "provenance.json").read_text(encoding="utf-8"))
    data = (FIXTURE_DIR / "ledger.json").read_bytes()
    assert prov["repo"] == "nobu-13/agentic-dev-pulse" and prov["path"] == E.P2_LEDGER and len(prov["commit"]) == 40 and prov["commit"].startswith("2b78fb6")
    assert _fixture_problems(data, prov) == []
    probs, flat, _ = E.parse_ledger(data, E.P2_LEDGER)
    assert probs == [] and len(flat) >= 30
    p = subprocess.run(["git", "-C", str(REPO), "show", "%s:%s" % (prov["commit"], prov["path"])], capture_output=True)
    if p.returncode == 0:  # the commit object is available: it must equal the fixture
        assert p.stdout == data
        assert E.parse_ledger(p.stdout, E.P2_LEDGER)[0] == []


def test_phase2_ledger_fixture_tamper_is_detected():
    prov = json.loads((FIXTURE_DIR / "provenance.json").read_text(encoding="utf-8"))
    data = (FIXTURE_DIR / "ledger.json").read_bytes()
    assert _fixture_problems(data, prov) == []
    assert _fixture_problems(data + b"\n", prov) == ["size", "sha256", "blob_sha"]
    same_size = data.replace(b"a", b"b", 1)
    assert len(same_size) == len(data) and _fixture_problems(same_size, prov) == ["sha256", "blob_sha"]
    assert _fixture_problems(data.replace(b"\n", b"\r\n"), prov)  # line ending conversion


def test_phase2_ledger_fixture_provenance_is_complete():
    prov = json.loads((FIXTURE_DIR / "provenance.json").read_text(encoding="utf-8"))
    for k in ("repo", "commit", "path", "blob_sha", "sha256", "size", "retrieval_method"):
        assert prov.get(k), k


# ---------------------------------------------------------------- D-004: protected human approval of the trust anchor (TDC WP5.2)

def _codes_after(reg, **over):
    approve(reg, **over)
    commit(reg, "approve")
    return set(verify(reg).codes())  # base main = this commit: the policy committed with it is the base policy


def test_d004_a_bound_review_approval_passes(reg):
    assert _codes_after(reg) == set()


def test_d004_string_presence_alone_no_longer_approves(reg):
    a = anchor_doc(reg)
    a["status"] = "APPROVED"
    a["approval"] = {"approved_by": "human-reviewer", "approved_at": "2026-01-01T00:00:00Z", "record": "test-record", "main_commit": None}
    put_anchor(reg, a)
    commit(reg)
    codes = verify(reg).codes()
    assert "ANCHOR_APPROVAL_POLICY" in codes or "ANCHOR_APPROVAL_MISSING" in codes


@pytest.mark.parametrize("over,code", [
    ({"review": {"html_url": "https://github.com/o/r/pull/7#pullrequestreview-1"}}, "ANCHOR_REVIEW_REF_MISMATCH"),            # fictitious ref
    ({"doc": {"review_evidence": "docs/governance/missing.json"}}, "ANCHOR_REVIEW_UNAVAILABLE"),                               # ref that does not exist
    ({"review": {"user": {"login": "agent-bot", "type": "User"}}, "doc": {"approver_login": "agent-bot"},
      "policy": {"approvers": ["human-reviewer", "agent-bot"]}}, "ANCHOR_SELF_APPROVAL"),                                      # an agent account approves
    ({"review": {"user": {"login": "human-reviewer", "type": "Bot"}}}, "ANCHOR_REVIEW_AUTHOR"),                                 # a bot
    ({"review": {"user": {"login": "someone", "type": "User"}}, "doc": {"approver_login": "someone"}}, "ANCHOR_APPROVER_NOT_ALLOWED"),
    ({"review": {"state": "COMMENTED"}}, "ANCHOR_REVIEW_NOT_APPROVED"),
    ({"review": {"commit_id": "1" * 40}}, "ANCHOR_REVIEW_COMMIT"),                                                            # review on another commit
    ({"doc": {"reviewed_commit": "1" * 40}}, "ANCHOR_REVIEWED_STATE"),                                                         # approval target swapped
    ({"doc": {"ledger_sha256": "2" * 64}}, "ANCHOR_REVIEW_BINDING"),                                                           # ledger hash swapped
    ({"doc_body": {"body": "edited"}}, "ANCHOR_REVIEW_BODY_CHANGED"),                                                          # review body edited
    ({"doc": {"purpose": "content-publication"}}, "ANCHOR_APPROVAL_PURPOSE"),                                                  # another approval reused
    ({"anchor_approval": {"approved_by": "someone-else"}}, "ANCHOR_APPROVAL_MISMATCH"),
    ({"anchor_approval": {"main_commit": "3" * 40}}, "ANCHOR_MAIN_COMMIT"),
])
def test_d004_forged_or_unbound_approvals_are_refused(reg, over, code):
    assert code in _codes_after(reg, **over)


def test_d004_ledger_hash_rebound_without_a_new_review_is_refused(reg):
    approve(reg)
    commit(reg, "approve")
    from adp import anchor_approval as AA
    d = json.loads((reg / AA.APPROVAL_PATH).read_text(encoding="utf-8"))
    d["ledger_sha256"] = "4" * 64   # attacker edits the bound hash; the review body still names the reviewed hash
    write(reg, AA.APPROVAL_PATH, json.dumps(d))
    commit(reg)
    codes = verify(reg).codes()
    assert "ANCHOR_REVIEW_BINDING" in codes and "ANCHOR_LEDGER_MISMATCH" in codes


def test_d004_anchor_and_ledger_rewritten_together_after_approval_are_refused(reg):
    approve(reg)
    commit(reg, "approve")
    a = anchor_doc(reg)
    a["frozen"]["phase-1"] = {"tree": "5" * 40, "file_count": 1}
    put_anchor(reg, a)
    commit(reg)
    assert "ANCHOR_SWAPPED" in verify(reg).codes()


def test_d004_an_unapproved_ledger_stays_candidate_and_strict_flag_fails_it(reg):
    assert "ANCHOR_UNAPPROVED" in verify(reg, base=None, require_approved_anchor=True).codes()
    assert verify(reg, base=None).ok  # candidate: notice only, no approval is assumed


def test_d004_approval_cannot_be_verified_without_git(reg):
    approve(reg)
    commit(reg, "approve")
    assert "ANCHOR_APPROVAL_UNVERIFIED" in E.verify(str(reg), base_ref=None, strict=False, use_git=False).codes()


def test_d004_real_repository_policy_admits_no_approver_and_names_the_shared_account():
    from adp import anchor_approval as AA
    pol = json.loads((REPO / AA.POLICY_PATH).read_text(encoding="utf-8"))
    assert pol["approvers"] == [] and "nobu-13" in pol["agent_accounts"] and pol["method"] == AA.METHOD
    assert json.loads((REPO / ANCHOR).read_text(encoding="utf-8"))["status"] == "CANDIDATE_UNAPPROVED"
    assert not (REPO / AA.APPROVAL_PATH).exists()


def test_d004_cr1_a_change_cannot_add_its_own_approver(reg):
    """A fully self-consistent forged approval in one change (policy with a new approver, approval file, review copy, anchor) is refused:
    the policy is read from the base branch, which has no such approver."""
    branch(reg)  # main (the base) has no policy
    approve(reg)
    commit(reg, "forged approval in one change")
    codes = set(verify(reg).codes())
    assert "ANCHOR_APPROVAL_POLICY" in codes  # the base has no policy at all
    # the base has a policy, but the change adds itself as approver
    git(reg, "checkout", "-q", "main")
    from adp import anchor_approval as AA
    write(reg, AA.POLICY_PATH, json.dumps({"schema": AA.POLICY_SCHEMA, "method": AA.METHOD, "repository": "o/r", "approvers": [], "agent_accounts": ["agent-bot"]}))
    commit(reg, "base policy, no approver")
    branch(reg, "pr-forge")
    approve(reg)
    commit(reg, "forged")
    assert "ANCHOR_APPROVER_NOT_ALLOWED" in verify(reg).codes()


def test_d004_cr1_an_approved_anchor_needs_a_base(reg):
    approve(reg)
    commit(reg, "approve")
    assert "ANCHOR_APPROVAL_NEEDS_BASE" in verify(reg, base=None).codes()


@pytest.mark.parametrize("over,code", [
    ({"doc": {"repository": "fork/r"}}, "ANCHOR_APPROVAL_REPOSITORY"),                                        # a review in another repository
    ({"review": {"pull": {"number": 7, "merged": False, "merge_commit_sha": None}}}, "ANCHOR_PULL_NOT_MERGED"),
    ({"review": {"pull": {"number": 8, "merged": True}}}, "ANCHOR_PULL_NOT_MERGED"),
])
def test_d004_cr2_repository_and_merged_pull_request_are_bound(reg, over, code):
    assert code in _codes_after(reg, **over)
