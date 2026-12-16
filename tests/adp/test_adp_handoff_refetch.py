"""Stage 2 on the human Mac: handoff-refetch and delivery-check (WP-OPS-05.5). tmp_path only, synthetic fixtures, no network, no remote write."""
import ast
import copy
import glob
import hashlib
import shutil
import json
import os
import subprocess

import pytest

from adp import adapters as A
from adp import cli
from adp import delivery as D
from adp import handoff as H
from adp import handoff_delivery as HD
from adp import handoff_refetch as HR
from adp import trust as TR
from adp.util import branch_name, read_json, write_json
from adp_helpers import NOW, FakeClient, jresp, releases_resp, tags_resp
from test_adp_agentic import CFG, FILE, QUALITY, REL, TAGS
from test_adp_handoff import C, RID, check, pack, sha  # noqa: F401
from test_adp_run_state import PKG, cand, plan_of, run  # noqa: F401 (run is a fixture)

SLUG = "nobu-13/agentic-dev-pulse"
GH = "https://github.com/%s.git" % SLUG
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFINITION = os.path.join(ROOT, "docs", "ops", "scheduled-tasks", "aidlc.json")


class Net:
    """GET-only fake: contents come from per-commit files, tags and releases from FakeClient routes."""

    def __init__(self, run, text=None, tags=None, rels=None, fail=None):
        self.run, self.text, self.fail, self.calls = run, text if text is not None else run.text, fail, []
        self.fc = FakeClient({TAGS: tags or tags_resp("v1.1.0"), REL: rels or releases_resp(("v1.1.0", False, False))})

    def get(self, endpoint):
        self.calls.append(endpoint)
        if self.fail:
            if isinstance(self.fail, int):
                return A.Response(self.fail, b"{}")
            raise self.fail
        if "/contents/" in endpoint:
            return self.run.client(**{}).get(endpoint) if self.text == self.run.text else \
                type(self.run.client())({self.run.bundle["changelog_section"]["commit_sha"]: self.text}).get(endpoint)
        return self.fc.get(endpoint)


@pytest.fixture
def pkg(run, tmp_path):
    """(run, files, verified_dir, handoff_report, manifest)."""
    files, man, _prov = pack(run, tmp_path)
    v = tmp_path / "verified"
    rep = check(tmp_path, files, out_dir=str(v), expect_package=PKG)
    assert rep["verdict"] == "HANDOFF_CONSISTENT", rep
    return run, files, str(v), rep, man


def refetch(run, v, net=None, **kw):
    return HR.independent_refetch(v, net or Net(run), run.reg, CFG, QUALITY, NOW, **kw)


def status(rep, name, i=0):
    return rep["updates"][i]["checks"][name]["status"]


def codes_of(rep, name, i=0):
    return rep["updates"][i]["checks"][name]["code"]


def tree_bytes(path):
    out = {}
    for d, _dirs, fs in os.walk(path):
        for f in fs:
            p = os.path.join(d, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, path)] = fh.read()
    return out


# ------------------------------------------------------------------------------------------------ independent refetch
def test_primary_source_match_is_independently_matched(pkg):
    run, files, v, hrep, man = pkg
    before = tree_bytes(v)
    rep = refetch(run, v, environment_label="mac-test")
    assert rep["schema"] == "adp-independent-verification/v1" and rep["overall"] == "INDEPENDENTLY_MATCHED", rep["updates"]
    assert {c["status"] for c in rep["updates"][0]["checks"].values()} == {"MATCH"}
    assert set(rep["updates"][0]["checks"]) == set(HR.CHECKS)
    assert rep["handoff_manifest_sha256"] == man["manifest_sha256"] == hrep["handoff_manifest_sha256"]
    assert rep["provenance_manifest_sha256"] == man["provenance_manifest_sha256"]
    assert rep["original_trust_state"] == man["trust_state"] == "UNATTESTED_GATEWAY_APPROVED"  # copied, never promoted
    assert rep["api_endpoint"].startswith("NOT_VERIFIABLE") and rep["environment_claim"] == {"label": "mac-test", "status": "REPORTED"}
    assert rep["write_gate"] == "BLOCKED" and rep["publication_approval"] == "NONE" and "authentic" in rep["note"]
    assert tree_bytes(v) == before  # the original provenance and every archived file stay byte-identical


def test_only_fetch_time_and_transport_differ_stays_matched_with_info(pkg):
    run, files, v, hrep, man = pkg
    rels = releases_resp(("v1.1.0", False, False), ("v1.0.0", False, False))  # another list page: transport bytes differ
    rep = refetch(run, v, Net(run, rels=rels))
    assert rep["overall"] == "INDEPENDENTLY_MATCHED"
    infos = [i for c in rep["updates"][0]["checks"].values() for i in c["info"]]
    assert {i["field"] for i in infos} >= {"fetched_at"} and all(i["class"] == "NON_ESSENTIAL" for i in infos)


def test_changed_changelog_bytes_need_a_human_decision(pkg):
    run, files, v, hrep, man = pkg
    rep = refetch(run, v, Net(run, text=run.text.replace("Compatibility: breaking", "Compatibility: not breaking")))
    assert rep["overall"] == "HUMAN_DECISION_REQUIRED"
    assert status(rep, "CHANGELOG_REBUILD") == "CONTENT_MISMATCH" and codes_of(rep, "CHANGELOG_REBUILD") == "BLOB_SHA_MISMATCH"
    assert status(rep, "EVIDENCE_REFS") == "CONTENT_MISMATCH"  # the quoted line is no longer in the source


@pytest.mark.parametrize("fail", [A.AdapterError("NETWORK", "GH_API_FAILED"), 403, 500])
def test_fetch_failure_is_never_matched(pkg, fail):
    run, files, v, hrep, man = pkg
    rep = refetch(run, v, Net(run, fail=fail))
    assert rep["overall"] == "NOT_VERIFIED"
    assert status(rep, "CHANGELOG_REBUILD") == "FETCH_FAILED" and status(rep, "TAG_COMMIT") == "FETCH_FAILED"
    assert "MATCH" not in {status(rep, n) for n in ("CHANGELOG_REBUILD", "TAG_COMMIT", "RELEASE_METADATA", "EVIDENCE_REFS")}
    assert rep["original_trust_state"] == "UNATTESTED_GATEWAY_APPROVED"  # a failed refetch never promotes gateway data


def test_tag_pointing_to_another_commit(pkg):
    run, files, v, hrep, man = pkg
    other = jresp([{"name": "v1.1.0", "commit": {"sha": "d" * 40}}])
    rep = refetch(run, v, Net(run, tags=other))
    assert status(rep, "TAG_COMMIT") == "CONTENT_MISMATCH" and codes_of(rep, "TAG_COMMIT") == "TAG_COMMIT_MISMATCH"
    assert rep["overall"] == "HUMAN_DECISION_REQUIRED"


def test_release_metadata_change_is_a_content_mismatch(pkg):
    run, files, v, hrep, man = pkg
    changed = jresp([{"tag_name": "v1.1.0", "name": "v1.1.0", "published_at": "2026-12-02T00:00:00Z", "prerelease": False, "draft": False,
                      "html_url": "https://github.com/example-org/example-repo/releases/tag/v1.1.0"}])
    rep = refetch(run, v, Net(run, rels=changed))
    assert status(rep, "RELEASE_METADATA") == "CONTENT_MISMATCH" and codes_of(rep, "RELEASE_METADATA") == "RELEASE_METADATA_HASH_MISMATCH"


def test_quote_edited_in_the_record_is_a_mismatch(pkg):
    run, files, v, hrep, man = pkg
    inp = json.loads(files["run/input-manifests/%s.input-manifest.json" % run.uid])
    rec = json.loads(files["run/records/%s.json" % run.uid])
    rec["evidence_references"][0]["excerpt"] = "Compatibility: fully compatible"
    r = HR._check_evidence(rec, inp, Net(run), run.reg, CFG)
    assert r["status"] == "CONTENT_MISMATCH" and r["code"] == "QUOTE_NOT_IN_LINE"


@pytest.mark.parametrize("field,value,code", [("blob_sha", "0" * 40, "BLOB_MISMATCH"), ("source_line_sha256", "0" * 64, "HASH_MISMATCH")])
def test_changed_blob_sha_or_line_hash_in_the_record_is_a_mismatch(pkg, field, value, code):
    run, files, v, hrep, man = pkg
    inp = json.loads(files["run/input-manifests/%s.input-manifest.json" % run.uid])
    rec = json.loads(files["run/records/%s.json" % run.uid])
    rec["evidence_references"][0][field] = value
    r = HR._check_evidence(rec, inp, Net(run), run.reg, CFG)
    assert r["status"] == "CONTENT_MISMATCH" and r["code"] == code


def test_claim_ref_missing_from_evidence_is_a_mismatch(pkg):
    run, files, v, hrep, man = pkg
    rec = json.loads(files["run/records/%s.json" % run.uid])
    rec["evidence_references"] = []
    r = HR._check_association(run.uid, rec, files)
    assert r["status"] == "CONTENT_MISMATCH" and r["code"] == "EVIDENCE_LINK_MISMATCH"
    assert HR._check_association(run.uid, json.loads(files["run/records/%s.json" % run.uid]), files)["status"] == "MATCH"


def test_permalink_and_content_hash_mismatches(pkg):
    run, files, v, hrep, man = pkg
    inp = json.loads(files["run/input-manifests/%s.input-manifest.json" % run.uid])
    rec = json.loads(files["run/records/%s.json" % run.uid])
    assert HR._check_urls(rec, inp)["status"] == "MATCH"
    bad = copy.deepcopy(rec)
    bad["evidence_references"][0]["url"] = bad["evidence_references"][0]["url"].replace("CHANGELOG.md", "README.md")
    assert HR._check_urls(bad, inp)["code"] == "PERMALINK_MISMATCH"
    bad["evidence_references"][0]["url"] = "https://github.com/example-org/example-repo/blob/main/CHANGELOG.md#L5"  # a branch URL is not pinned
    assert HR._check_urls(bad, inp)["code"] == "PERMALINK_MISMATCH"
    rec2 = dict(rec, content_sha256="0" * 64)
    assert HR._check_content_hash(run.uid, rec2, man, inp, files)["code"] == "CONTENT_SHA256_MISMATCH"
    assert HR._check_content_hash(run.uid, rec, man, inp, files)["status"] == "MATCH"


def test_missing_input_manifest_is_not_checked_not_matched(run, tmp_path):
    files, man, _p = pack(run, tmp_path, manifest_dir=None)
    v = tmp_path / "v2"
    assert check(tmp_path, files, out_dir=str(v))["problems"] == []
    rep = refetch(run, str(v))
    assert status(rep, "CHANGELOG_REBUILD") == "NOT_CHECKED" and codes_of(rep, "CHANGELOG_REBUILD") == "INPUT_MANIFEST_MISSING"
    assert rep["overall"] == "NOT_VERIFIED"


def test_edited_verified_dir_is_refused_before_any_fetch(pkg):
    run, files, v, hrep, man = pkg
    p = os.path.join(v, "run", "records", run.uid + ".json")
    with open(p, "ab") as f:
        f.write(b" ")
    net = Net(run)
    with pytest.raises(HR.RefetchError) as ei:
        refetch(run, v, net)
    assert ei.value.code == "VERIFIED_DIR_INCONSISTENT" and net.calls == []


def test_overall_rule():
    mk = lambda *s: [{"checks": {str(i): {"status": x} for i, x in enumerate(s)}}]  # noqa: E731
    assert HR.overall_of(mk("MATCH", "MATCH")) == "INDEPENDENTLY_MATCHED"
    assert HR.overall_of(mk("MATCH", "FETCH_FAILED")) == "NOT_VERIFIED"
    assert HR.overall_of(mk("NOT_CHECKED")) == "NOT_VERIFIED"
    assert HR.overall_of(mk("FETCH_FAILED", "CONTENT_MISMATCH")) == "HUMAN_DECISION_REQUIRED"
    assert HR.overall_of([]) == "NOT_VERIFIED"


@pytest.mark.parametrize("name,value", [("GH_HOST", "gateway.invalid"), ("GH_ENTERPRISE_TOKEN", "x"), ("GITHUB_API_URL", "https://gateway.invalid/api"),
                                        ("GH_API_URL", "https://gateway.invalid/api"), (D.WRITE_ENV, "1")])
def test_environment_fail_closed(pkg, tmp_path, monkeypatch, capsys, name, value):
    run, files, v, hrep, man = pkg
    for n in ("GH_HOST", "GH_ENTERPRISE_TOKEN", "GITHUB_API_URL", "GH_API_URL", D.WRITE_ENV):
        monkeypatch.delenv(n, raising=False)
    monkeypatch.setenv(name, value)
    hp = str(tmp_path / "hrep.json")
    write_json(hp, hrep)
    code = cli.main(["handoff-refetch", "--verified-dir", v, "--handoff-report", hp, "--package", PKG, "--report", str(tmp_path / "rout" / "r.json")])
    out = capsys.readouterr().out
    assert code == 2 and "ENVIRONMENT_NOT_CANONICAL" in out and value not in out
    assert not os.path.exists(str(tmp_path / "rout"))


def test_environment_github_com_is_accepted():
    assert HR.environment_problems({"GH_HOST": "github.com", "GITHUB_API_URL": "https://api.github.com"}) == []
    assert HR.environment_problems({}) == []


def test_cli_refetch_end_to_end_with_files_dir(pkg, tmp_path, monkeypatch, capsys):
    run, files, v, hrep, man = pkg
    for n in ("GH_HOST", "GH_ENTERPRISE_TOKEN", "GITHUB_API_URL", "GH_API_URL", D.WRITE_ENV):
        monkeypatch.delenv(n, raising=False)
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: run.reg))
    monkeypatch.setattr(cli, "load_package", lambda *a: (CFG, QUALITY))
    fd = tmp_path / "files"
    commit = run.bundle["changelog_section"]["commit_sha"]
    (fd / commit).mkdir(parents=True)
    (fd / commit / "CHANGELOG.md").write_text(run.text)
    (fd / "api").mkdir()
    (fd / "api" / (TAGS.replace("/", "__") + ".json")).write_bytes(tags_resp("v1.1.0").body)
    (fd / "api" / (REL.replace("/", "__") + ".json")).write_bytes(releases_resp(("v1.1.0", False, False)).body)
    hp, rp = str(tmp_path / "hrep.json"), str(tmp_path / "rout" / "r.json")
    write_json(hp, hrep)
    args = ["handoff-refetch", "--verified-dir", v, "--handoff-report", hp, "--package", PKG, "--report", rp, "--files-dir", str(fd),
            "--environment-label", "mac"]
    assert cli.main(args) == 0
    out = capsys.readouterr().out
    assert "INDEPENDENTLY_MATCHED" in out and "write_gate=BLOCKED (unchanged)" in out and "NOT_VERIFIABLE" in out
    assert read_json(rp)["overall"] == "INDEPENDENTLY_MATCHED"
    assert cli.main(args) == 2  # the report is never overwritten
    # a handoff report for another archive is refused
    other = dict(hrep, handoff_manifest_sha256="0" * 64)
    write_json(str(tmp_path / "h2.json"), other)
    assert cli.main(args[:4] + [str(tmp_path / "h2.json")] + args[5:8] + [str(tmp_path / "rout" / "r2.json")] + args[9:]) == 2
    assert "HANDOFF_NOT_VERIFIED" in capsys.readouterr().out
    # a missing file in the files dir is a fetch failure: exit 1, never matched
    os.remove(str(fd / commit / "CHANGELOG.md"))
    assert cli.main(args[:8] + [str(tmp_path / "rout" / "r3.json")] + args[9:]) == 1
    assert read_json(str(tmp_path / "rout" / "r3.json"))["overall"] == "NOT_VERIFIED"


# ------------------------------------------------------------------------------------------------ delivery-check
def git(cwd, *args):
    r = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


@pytest.fixture
def gitenv(tmp_path, monkeypatch):
    cfg = tmp_path / "gitconfig"
    cfg.write_text("[user]\n\tname = t\n\temail = t@example.invalid\n[init]\n\tdefaultBranch = main\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(cfg))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.delenv(D.WRITE_ENV, raising=False)


@pytest.fixture
def repo(tmp_path, gitenv):
    d = tmp_path / "myclone"
    d.mkdir()
    git(d, "init", "-q")
    git(d, "remote", "add", "origin", GH)  # fixture repo in tmp_path only
    (d / "README.md").write_text("x\n")
    git(d, "add", "README.md")
    git(d, "commit", "-q", "-m", "base")
    git(d, "update-ref", "refs/remotes/origin/main", "HEAD")
    return d


@pytest.fixture
def ready(pkg, repo, tmp_path):
    run, files, v, hrep, man = pkg
    rrep = refetch(run, v)
    return run, files, v, hrep, rrep, repo, man


def dpaths(files, uid):
    return sorted(p[len("delivery/%s/" % uid):] for p in files if p.startswith("delivery/%s/" % uid))


def copy_in(repo, files, uid, skip=(), swap=None):
    for p in dpaths(files, uid):
        if p in skip:
            continue
        fp = repo / p
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_bytes(b"swapped" if p == swap else files["delivery/%s/%s" % (uid, p)])


def dcheck(ready_, mode="pre-commit", **kw):
    run, files, v, hrep, rrep, repo, man = ready_
    return HD.delivery_check(v, kw.get("hrep", hrep), kw.get("rrep", rrep), str(repo), DEFINITION, mode)


def codes(res):
    return {c for c, _ in res["problems"]}


def snapshot(repo):
    return tree_bytes(str(repo)), git(repo, "status", "--porcelain", "--untracked-files=all")


def test_ready_pre_commit_and_no_write_to_the_clone(ready):
    run, files, v, hrep, rrep, repo, man = ready
    copy_in(repo, files, run.uid)
    git(repo, "status")  # refresh the index once, then compare
    before = snapshot(repo)
    res = dcheck(ready)
    assert res["problems"] == [] and res["verdict"] == "DELIVERY_READY_FOR_HUMAN", res["problems"]
    assert res["write_gate"] == "BLOCKED (unchanged)" and res["human_gate"] == "REQUIRED"
    assert res["verdict"] not in ("PASS", "APPROVED", "WRITE_CONDITIONS_MET")
    assert snapshot(repo) == before  # bytes of every file (also under .git) and git status unchanged


def test_ready_post_commit_and_plan_text(ready, tmp_path):
    run, files, v, hrep, rrep, repo, man = ready
    branch = branch_name(run.uid, run.h)
    git(repo, "switch", "-q", "-c", branch, "origin/main")
    copy_in(repo, files, run.uid)
    git(repo, "add", *dpaths(files, run.uid))
    git(repo, "commit", "-q", "-m", "x")
    res = dcheck(ready, "post-commit")
    assert res["problems"] == [] and res["verdict"] == "DELIVERY_READY_FOR_HUMAN"
    plan = res["plan"]
    doc = HD.plan_document(plan, v, str(repo), str(tmp_path / "pr-body.md"))
    assert doc["branch"] == branch and doc["write_gate"] == "BLOCKED (unchanged)" and doc["human_gate"] == "REQUIRED"
    cmds = doc["commands"]
    assert cmds[0] == "git fetch origin main" and any(c.startswith("git switch -c %s " % branch) for c in cmds) and any(c.startswith("git push origin ") and c.endswith(":refs/heads/%s" % branch) for c in cmds)
    assert any(c.startswith("gh pr create --draft --base main --head %s --title" % branch) and "--body-file" in c for c in cmds)
    body = HD.pr_body_text(plan)
    assert body.startswith("Update: `%s`" % run.uid) and "trust_state as recorded: `UNATTESTED_GATEWAY_APPROVED`" in body
    assert "handoff_manifest_sha256" in body and "INDEPENDENTLY_MATCHED" in body


def test_cli_delivery_check_writes_only_the_out_dir(ready, tmp_path, capsys):
    run, files, v, hrep, rrep, repo, man = ready
    copy_in(repo, files, run.uid)
    hp, rp, out = str(tmp_path / "h.json"), str(tmp_path / "r.json"), str(tmp_path / "outdir")
    write_json(hp, hrep)
    write_json(rp, rrep)
    git(repo, "status")
    before = snapshot(repo)
    args = ["delivery-check", "--verified-dir", v, "--handoff-report", hp, "--refetch-report", rp, "--repo-dir", str(repo),
            "--definition", DEFINITION, "--mode", "pre-commit"]
    assert cli.main(args + ["--out-dir", out]) == 0
    text = capsys.readouterr().out
    assert "delivery-check DELIVERY_READY_FOR_HUMAN" in text and "write_gate=BLOCKED (unchanged) human_gate=REQUIRED" in text
    assert sorted(os.listdir(out)) == ["delivery-plan.json", "pr-body.md"]
    assert read_json(os.path.join(out, "delivery-plan.json"))["schema"] == "adp-delivery-plan/v1"
    assert snapshot(repo) == before
    assert cli.main(args + ["--out-dir", out]) == 2  # never overwrites
    assert cli.main(args + ["--out-dir", str(repo / "o")]) == 2  # not inside a work tree
    (repo / "extra.txt").write_text("e")
    assert cli.main(args) == 1
    assert "BLOCKED_DELIVERY_TARGET_MISMATCH" in capsys.readouterr().out


def test_extra_swapped_and_missing_file(ready):
    run, files, v, hrep, rrep, repo, man = ready
    paths = dpaths(files, run.uid)
    copy_in(repo, files, run.uid, skip=(paths[0],))
    assert dcheck(ready)["verdict"] == "BLOCKED_DELIVERY_TARGET_MISMATCH"  # missing file
    copy_in(repo, files, run.uid)
    (repo / "stray.json").write_text("{}")
    r = dcheck(ready)
    assert r["verdict"] == "BLOCKED_DELIVERY_TARGET_MISMATCH" and any("extra: 1" in d for _, d in r["problems"])
    os.remove(repo / "stray.json")
    swap = next(p for p in paths if p.startswith("data/updates/"))
    copy_in(repo, files, run.uid, swap=swap)
    r = dcheck(ready)
    assert r["verdict"] == "BLOCKED_DELIVERY_TARGET_MISMATCH" and any(swap in d for _, d in r["problems"])


def test_protected_path_change(ready):
    run, files, v, hrep, rrep, repo, man = ready
    copy_in(repo, files, run.uid)
    (repo / "docs" / "approvals").mkdir(parents=True)
    (repo / "docs" / "approvals" / "registry.json").write_text("{}")
    r = dcheck(ready)
    assert r["verdict"] == "BLOCKED_PROTECTED_PATH_CHANGED" and "DELIVERY_TARGET_MISMATCH" in codes(r)


def test_protected_path_change_is_found_whatever_the_case(ready):
    run, files, v, hrep, rrep, repo, man = ready
    copy_in(repo, files, run.uid)
    (repo / "Docs" / "Approvals").mkdir(parents=True)
    (repo / "Docs" / "Approvals" / "registry.json").write_text("{}")
    assert "PROTECTED_PATH_CHANGED" in codes(dcheck(ready))


def test_symlink_as_delivery_file_is_a_mismatch(ready, tmp_path):
    run, files, v, hrep, rrep, repo, man = ready
    copy_in(repo, files, run.uid)
    target = next(p for p in dpaths(files, run.uid) if p.startswith("data/updates/"))
    outside = tmp_path / "same-bytes.json"
    outside.write_bytes(files["delivery/%s/%s" % (run.uid, target)])
    os.remove(repo / target)
    os.symlink(str(outside), str(repo / target))
    r = dcheck(ready)
    assert r["verdict"] == "BLOCKED_DELIVERY_TARGET_MISMATCH" and any(target in d for _, d in r["problems"])


def test_head_not_at_origin_main(ready):
    run, files, v, hrep, rrep, repo, man = ready
    (repo / "other.txt").write_text("o")
    git(repo, "add", "other.txt")
    git(repo, "commit", "-q", "-m", "ahead")
    copy_in(repo, files, run.uid)
    assert dcheck(ready)["verdict"] == "BLOCKED_BASE_NOT_ORIGIN_MAIN"


def test_base_index_that_moved_is_blocked(ready):
    run, files, v, hrep, rrep, repo, man = ready
    (repo / "data" / "site-data").mkdir(parents=True)
    write_json(str(repo / "data" / "site-data" / "index.json"), {"items": [{"update_id": "someone-else", "x": 1}]})
    git(repo, "add", "data")
    git(repo, "commit", "-q", "-m", "main moved")
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    copy_in(repo, files, run.uid)
    assert dcheck(ready)["verdict"] == "BLOCKED_BASE_INDEX_DIFFERS"


def test_post_commit_wrong_branch_name_and_dirty_tree(ready):
    run, files, v, hrep, rrep, repo, man = ready
    git(repo, "switch", "-q", "-c", "adp/wrong/branch", "origin/main")
    copy_in(repo, files, run.uid)
    git(repo, "add", *dpaths(files, run.uid))
    git(repo, "commit", "-q", "-m", "x")
    assert dcheck(ready, "post-commit")["verdict"] == "BLOCKED_BRANCH_NAME_MISMATCH"
    (repo / "dirty.txt").write_text("d")
    assert "DELIVERY_TARGET_MISMATCH" in codes(dcheck(ready, "post-commit"))


def test_refetch_not_matched_blocks_delivery(ready):
    run, files, v, hrep, rrep, repo, man = ready
    copy_in(repo, files, run.uid)
    for overall in ("HUMAN_DECISION_REQUIRED", "NOT_VERIFIED"):
        r = dcheck(ready, rrep=dict(rrep, overall=overall))
        assert r["verdict"] == "BLOCKED_HUMAN_DECISION_REQUIRED"


def test_reports_bound_to_another_archive_block(ready):
    run, files, v, hrep, rrep, repo, man = ready
    copy_in(repo, files, run.uid)
    assert dcheck(ready, rrep=dict(rrep, handoff_manifest_sha256="1" * 64))["verdict"] == "BLOCKED_REPORT_BINDING"
    assert dcheck(ready, hrep=dict(hrep, handoff_manifest_sha256="1" * 64))["verdict"] == "BLOCKED_REPORT_BINDING"
    bad = dict(hrep, verdict="HANDOFF_REJECTED", problems=["X"])
    assert "HANDOFF_NOT_CONSISTENT" in codes(dcheck(ready, hrep=bad))


def test_refetch_report_bound_to_another_provenance_or_trust_state_blocks(ready):
    run, files, v, hrep, rrep, repo, man = ready
    copy_in(repo, files, run.uid)
    assert dcheck(ready, rrep=dict(rrep, provenance_manifest_sha256="2" * 64))["verdict"] == "BLOCKED_REPORT_BINDING"
    assert dcheck(ready, rrep=dict(rrep, original_trust_state="CANONICAL_GITHUB"))["verdict"] == "BLOCKED_REPORT_BINDING"


def test_quality_gate_block_blocks(run, tmp_path, repo):
    files, man, _p = pack(run, tmp_path)
    files = dict(files)
    files["run/gate-result.json"] = b'{"verdict": "BLOCK", "reason_codes": ["X"]}'
    v = tmp_path / "vq"
    H.extract_verified(files, str(v))  # a forger bypassing handoff-verify
    rrep = {"schema": HR.REPORT_SCHEMA, "handoff_manifest_sha256": man["manifest_sha256"], "provenance_manifest_sha256": man["provenance_manifest_sha256"],
            "original_trust_state": man["trust_state"], "overall": "INDEPENDENTLY_MATCHED"}
    r = HD.delivery_check(str(v), {"verdict": "HANDOFF_CONSISTENT", "problems": [], "handoff_manifest_sha256": man["manifest_sha256"]}, rrep,
                          str(repo), DEFINITION, "pre-commit")
    assert r["verdict"].startswith("BLOCKED_") and r["verdict"] != "DELIVERY_READY_FOR_HUMAN"


def test_record_with_human_review_marker_is_blocked(run, tmp_path, repo):
    """Unproven artifact publication attempt: a record that already carries human_review, in a re-forged and re-sealed archive."""
    from test_adp_handoff import reseal
    files, man, _p = pack(run, tmp_path)

    def edit(f):
        rec = json.loads(f["run/records/%s.json" % run.uid])
        rec["human_review"] = {"decision": "APPROVED", "reviewed_by": "someone"}
        b = (json.dumps(rec, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
        f["run/records/%s.json" % run.uid] = b
    forged = reseal(files, files_edit=edit)
    v = tmp_path / "vf"
    H.extract_verified(forged, str(v))
    m2 = json.loads(forged[H.MANIFEST_FILE])
    rrep = {"schema": HR.REPORT_SCHEMA, "handoff_manifest_sha256": m2["manifest_sha256"], "provenance_manifest_sha256": m2["provenance_manifest_sha256"],
            "original_trust_state": m2["trust_state"], "overall": "INDEPENDENTLY_MATCHED"}
    r = HD.delivery_check(str(v), {"verdict": "HANDOFF_CONSISTENT", "problems": [], "handoff_manifest_sha256": m2["manifest_sha256"]}, rrep,
                          str(repo), DEFINITION, "pre-commit")
    assert r["verdict"] != "DELIVERY_READY_FOR_HUMAN" and r["problems"]


def test_origin_not_the_tracker_is_blocked(ready, tmp_path):
    run, files, v, hrep, rrep, repo, man = ready
    copy_in(repo, files, run.uid)
    git(repo, "remote", "set-url", "origin", "https://gateway.invalid/git/other/x.git")  # fixture repo in tmp_path
    r = dcheck(ready)
    assert r["verdict"] == "BLOCKED_ORIGIN_NOT_TRACKER" and "gateway.invalid" not in json.dumps(r["problems"])


def test_update_id_is_required_and_checked(ready):
    run, files, v, hrep, rrep, repo, man = ready
    r = HD.delivery_check(v, hrep, rrep, str(repo), DEFINITION, "pre-commit", update_id="not-an-update")
    assert r["verdict"] == "BLOCKED_UPDATE_ID_REQUIRED"


def test_git_runner_allowlist_refuses_writes(repo):
    for argv in (["git", "push", "origin", "main"], ["git", "commit", "-m", "x"], ["git", "config", "user.name", "x"],
                 ["git", "remote", "set-url", "origin", "https://x.invalid/a/b.git"], ["git", "fetch", "origin", "+a:b"],
                 ["git", "-c", "core.x=y", "status", "--porcelain", "--untracked-files=all"], ["git", "status"],
                 ["git", "diff", "--output=/tmp/x", "a...b"], ["git", "update-ref", "refs/heads/x", "HEAD"], ["sh", "-c", "git push"],
                 ["git", "rev-parse", "HEAD; touch /tmp/x"]):
        with pytest.raises(HD.GitRefused):
            HD.git_readonly(argv, str(repo))
    code, out = HD.git_readonly(["git", "rev-parse", "HEAD"], str(repo))
    assert code == 0 and len(out.strip()) == 40


# ------------------------------------------------------------------------------------------------ Write Gate stays closed
def test_write_gate_still_blocked_after_a_ready_delivery_check(ready, monkeypatch, tmp_path, capsys):
    run, files, v, hrep, rrep, repo, man = ready
    copy_in(repo, files, run.uid)
    assert dcheck(ready)["verdict"] == "DELIVERY_READY_FOR_HUMAN"
    monkeypatch.setenv(D.WRITE_ENV, "1")
    monkeypatch.chdir(repo)
    monkeypatch.setattr(TR, "default_api", lambda path: None)
    monkeypatch.setattr(cli.RS, "load_remote_state", lambda *a, **k: pytest.fail("remote read before the write gate"))
    monkeypatch.setattr(cli, "load_package", lambda *a: ({}, {}))
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: object()))
    assert cli.main(["deliver", "--package", "aidlc", "--out", str(tmp_path), "--repo", SLUG, "--execute"]) == 2
    assert "DELIVERY_GATE_BLOCKED" in capsys.readouterr().err
    assert cli._write_authorization(type("A", (), {"package": "aidlc", "repo": SLUG})()) != "WRITE_CONDITIONS_MET"
    assert TR.real_api_endpoint_verification() == "NOT_VERIFIABLE"
    assert TR.evaluate_write_gate({"trust_state": "CANONICAL_GITHUB", "verdict": "PASS_CANONICAL"},
                                  {"api_endpoint_verification": "NOT_VERIFIABLE", "delivery_mode": "EXECUTE"}) != "WRITE_CONDITIONS_MET"


def test_handoff_modules_contain_no_write_path():
    """No HTTP write method, push, PR or branch write call in src/adp/handoff*.py outside comments, docstrings and the human command text."""
    import re
    tokens = re.compile(r"\b(POST|PUT|PATCH|DELETE)\b|push|create_pr|write_branch")
    for path in sorted(glob.glob(os.path.join(ROOT, "src", "adp", "handoff*.py"))):
        src = open(path, encoding="utf-8").read()
        tree = ast.parse(src)
        skip = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body and isinstance(node.body[0], ast.Expr) \
                    and isinstance(getattr(node.body[0], "value", None), ast.Constant) and isinstance(node.body[0].value.value, str):
                skip.update(range(node.body[0].lineno, node.body[0].end_lineno + 1))
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "HUMAN_COMMAND_TEMPLATES" for t in node.targets):
                skip.update(range(node.lineno, node.end_lineno + 1))
        for i, line in enumerate(src.splitlines(), 1):
            code = line.split("#", 1)[0]
            if i not in skip and tokens.search(code):
                pytest.fail("%s:%d contains a write token: %s" % (os.path.basename(path), i, line.strip()[:80]))
    # the refetch path only ever reads: the production client is GhApiClient (GET only), checked by its own tests
    assert "GhApiClient" in open(os.path.join(ROOT, "src", "adp", "cli.py"), encoding="utf-8").read()


def test_handoff_pack_to_stdout_streams_the_archive_and_logs_to_stderr(run, tmp_path, gitenv, capfdbinary):
    d = tmp_path / "clone2"
    d.mkdir()
    git(d, "init", "-q")
    (d / "f").write_text("x")
    git(d, "add", "f")
    git(d, "commit", "-q", "-m", "c")
    head = git(d, "rev-parse", "HEAD")
    pp, tp = str(tmp_path / "plan.json"), str(tmp_path / "trust.json")
    write_json(pp, plan_of(cand(run.uid, run.h)))
    from test_adp_handoff import trust_rec
    write_json(tp, trust_rec("CANONICAL_GITHUB", head))
    args = ["handoff-pack", "--run-dir", run.out, "--plan", pp, "--trust-record", tp, "--package", PKG, "--target-commit", head,
            "--repo-id-pin", str(RID), "--manifest-dir", run.mdir, "--repo-dir", str(d), "--out", "-"]
    assert cli.main(args) == 0
    cap = capfdbinary.readouterr()
    assert b"handoff-pack OK" not in cap.out and b"handoff-pack OK" in cap.err
    assert ("archive_sha256=%s" % sha(cap.out)).encode() in cap.err and cap.out[257:262] == b"ustar"  # the tar bytes went to stdout
    assert not os.path.exists("-")


# ------------------------------------------------------------------------------------------------ several updates in one archive
class MRun:
    """A real dual run with several accepted updates (one per changelog section): real bundles, input manifests, records and delivery files."""

    def __init__(self, tmp_path, n):
        from adp import agentic as AG
        from adp import dual as DU
        from adp import input_manifest as IM
        from adp import pinning as PIN
        from adp_helpers import file_resp, make_registry  # noqa: F401
        from test_adp_agentic import FILE, _reg
        from test_adp_dual import _agent, _integration, _write
        from test_adp_input_manifest import CommitClient
        vers = ["1.%d.0" % i for i in range(n, 0, -1)]
        sec = "\n\n".join("## [%s] - 2026-12-%02d\n\nCompatibility: breaking for scripts\n\nUses the Amazon Bedrock runtime now" % (v, 30 - i)
                           for i, v in enumerate(vers))
        self.text = "# Changelog\n\n%s\n\n## [1.0.0] - 2026-11-01\n\nold\n" % sec
        self.reg, self.tags, self.rels = _reg(), tags_resp(*["v" + v for v in vers]), releases_resp(*[("v" + v, False, False) for v in vers])
        client = FakeClient({TAGS: self.tags, REL: self.rels, FILE: file_resp("CHANGELOG.md", self.text)})
        ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
        self.out, self.mdir = str(tmp_path / "mout"), str(tmp_path / "mmanifests")
        summ = AG.prepare(self.reg, CFG, QUALITY, ad, NOW, self.out, synthetic=False, latest_stable=n)
        self.uids = sorted(summ["selected"])
        assert len(self.uids) == n
        man = DU.dual_prepare(self.out, NOW)
        bundles = {u: read_json(os.path.join(self.out, "analysis-input", u + ".json")) for u in self.uids}
        self.commits = {u: b["changelog_section"]["commit_sha"] for u, b in bundles.items()}
        assert len(set(self.commits.values())) == n  # every update is pinned to its own commit
        ags = {u: (_agent(b, man, "A"), _agent(b, man, "B")) for u, b in bundles.items()}
        for u, (a, b) in ags.items():
            _write(self.out, "A", u, a)
            _write(self.out, "B", u, b)
        DU.register_run(self.out, "A", "COMPLETED", NOW, "session-a")
        DU.register_run(self.out, "B", "COMPLETED", NOW, "session-b")
        assert {r["result"] for r in DU.dual_integration_prepare(self.out, NOW)["results"]} == {"READY"}
        man2 = DU.load_manifest(self.out)
        for u, b in bundles.items():
            inp = read_json(os.path.join(self.out, "integration-input", u + ".json"))
            _write(self.out, "INTEGRATION", u, _integration(b, man2, ags[u][0], ags[u][1], inp))
        DU.register_run(self.out, "INTEGRATION", "COMPLETED", NOW, "session-i")
        os.makedirs(self.mdir)
        for u, b in bundles.items():
            c = b["changelog_section"]
            pf = PIN.fetch_pinned_file(CommitClient({c["commit_sha"]: self.text}), self.reg.get("syn-files"), c["repo"], c["path"], c["commit_sha"])
            write_json(IM.manifest_path(self.mdir, u), IM.bind_outputs(IM.build_manifest(b, pf, self.reg, CFG, QUALITY), self.out))
        assert sorted(DU.dual_ingest(self.reg, CFG, QUALITY, self.out, NOW)["accepted"]) == self.uids
        write_json(os.path.join(self.out, "gate-result.json"), {"verdict": "REVIEW", "reason_codes": []})
        self.uid = self.uids[0]
        self.hashes = {u: read_json(os.path.join(self.out, "run", "updates", u + ".json"))["content_sha256"] for u in self.uids}


class MNet:
    """GET-only fake for an MRun. texts: {commit: changelog text}, drop: commits that answer 404, rels: another release list page."""

    def __init__(self, m, texts=None, drop=(), rels=None, tags=None):
        from test_adp_input_manifest import CommitClient
        files = {c: (texts or {}).get(c, m.text) for c in m.commits.values() if c not in drop}
        self.cc, self.fc = CommitClient(files), FakeClient({TAGS: tags or m.tags, REL: rels or m.rels})

    def get(self, endpoint):
        return self.cc.get(endpoint) if "/contents/" in endpoint else self.fc.get(endpoint)


def mrefetch(m, v, net=None, **kw):
    return HR.independent_refetch(v, net or MNet(m), m.reg, CFG, QUALITY, NOW, **kw)


def mpack(m, tmp_path):
    from test_adp_handoff import trust_rec
    pp, tp = str(tmp_path / "mplan.json"), str(tmp_path / "mtrust.json")
    write_json(pp, plan_of(*[cand(u, m.hashes[u]) for u in m.uids]))
    write_json(tp, trust_rec())
    return H.build_handoff(m.out, pp, tp, PKG, C, RID, "2026-12-09T00:00:00Z", manifest_dir=m.mdir, head_after=C, profile_sha256="b" * 64, profile_id="p1")


def _multi(n, tmp_path, repo):
    m = MRun(tmp_path, n)
    files, man, _ = mpack(m, tmp_path)
    v = tmp_path / "mverified"
    rep = check(tmp_path, files, name="multi.tar", out_dir=str(v), expect_package=PKG)
    assert rep["verdict"] == "HANDOFF_CONSISTENT", rep["problems"]
    assert [u["update_id"] for u in man["updates"]] == m.uids
    return m, files, str(v), rep, man, repo


@pytest.fixture
def multi(tmp_path, repo):
    return _multi(2, tmp_path, repo)


@pytest.fixture
def multi3(tmp_path, repo):
    return _multi(3, tmp_path, repo)


def uid_files(files, uid):
    pre = "delivery/%s/" % uid
    return {p[len(pre):]: b for p, b in files.items() if p.startswith(pre)}


def clone_with(repo, files, uid):
    clone = repo.parent / ("clone-%d-%s" % (len(os.listdir(str(repo.parent))), uid))
    shutil.copytree(repo, clone)
    for p, b in uid_files(files, uid).items():
        (clone / p).parent.mkdir(parents=True, exist_ok=True)
        (clone / p).write_bytes(b)
    return clone


def mcheck(multi_, rrep, uid, clone=None, hrep=None):
    m, files, v, rep, man, repo = multi_
    return HD.delivery_check(v, hrep or rep, rrep, str(clone or clone_with(repo, files, uid)), DEFINITION, "pre-commit", update_id=uid)


def uid_files(files, uid):
    pre = "delivery/%s/" % uid
    return {p[len(pre):]: b for p, b in files.items() if p.startswith(pre)}


def test_multi_update_archive_verifies_and_each_update_passes_delivery_check(multi):
    run, files, v, rep, man, repo = multi
    uid2 = run.uids[1]
    assert {d["update_id"] for d in man["delivery"]} == set(run.uids) and set(man["delivery"][0]) == {"update_id", "repo_path", "archive_path"}
    rrep = mrefetch(run, v)
    assert rrep["overall"] == "INDEPENDENTLY_MATCHED" and [u["update_id"] for u in rrep["updates"]] == run.uids
    for uid in run.uids:
        idx = json.loads(uid_files(files, uid)["data/site-data/index.json"])
        assert [i["update_id"] for i in idx["items"] if i["update_id"] in run.uids] == [uid]  # main index plus this item only
        res = mcheck(multi, rrep, uid)
        assert res["verdict"] == "DELIVERY_READY_FOR_HUMAN", res["problems"]
        assert res["plan"]["branch"] == branch_name(uid, res["plan"]["content_sha256"])
        # the other update's set is not this update's delivery set
        other = HD.delivery_check(v, rep, rrep, str(clone_with(repo, files, uid2 if uid == run.uid else run.uid)), DEFINITION, "pre-commit", update_id=uid)
        assert "DELIVERY_TARGET_MISMATCH" in codes(other)


def test_multi_update_requires_an_update_id(multi):
    run, files, v, rep, man, repo = multi
    res = HD.delivery_check(v, rep, mrefetch(run, v), str(repo), DEFINITION, "pre-commit")
    assert res["verdict"] == "BLOCKED_UPDATE_ID_REQUIRED"


def test_cli_delivery_check_without_update_id_exits_2_on_a_multi_update_archive(multi, tmp_path, capsys):
    run, files, v, rep, man, repo = multi
    hp, rp = tmp_path / "h.json", tmp_path / "r.json"
    write_json(str(hp), rep)
    write_json(str(rp), mrefetch(run, v))
    args = ["delivery-check", "--verified-dir", v, "--handoff-report", str(hp), "--refetch-report", str(rp), "--repo-dir", str(repo),
            "--definition", DEFINITION, "--mode", "pre-commit", "--out-dir", str(tmp_path / "plan-out")]
    assert cli.main(args) == 2
    assert not os.path.exists(str(tmp_path / "plan-out"))


def test_cross_update_delivery_files_are_rejected(multi, tmp_path):
    run, files, v, rep, man, repo = multi
    UID2 = run.uids[1]
    run.uid = run.uids[0]
    run.h = run.hashes[run.uid]
    from test_adp_handoff import reseal
    a_rec = "data/updates/%s/%s/data.json" % (run.uid, run.h[:8])

    def move_into_b(f):  # A's record file placed under B's set
        f["delivery/%s/%s" % (UID2, a_rec)] = f.pop("delivery/%s/%s" % (run.uid, a_rec))

    def man_move(m):
        for d in m["delivery"]:
            if d["repo_path"] == a_rec:
                d["update_id"], d["archive_path"] = UID2, "delivery/%s/%s" % (UID2, a_rec)
        for x in m["files"]:
            if x["path"] == "delivery/%s/%s" % (run.uid, a_rec):
                x["path"] = "delivery/%s/%s" % (UID2, a_rec)
        m["files"].sort(key=lambda x: x["path"])
    swapped = reseal(files, files_edit=move_into_b, man_edit=man_move)
    assert "DELIVERY_TARGET_MISMATCH" in check(tmp_path, swapped, name="x1.tar")["problems"]
    # B's record file swapped for A's bytes and A's update id relabelled
    relabel = reseal(files, man_edit=lambda m: [d.update(update_id=UID2) for d in m["delivery"] if d["update_id"] == run.uid][:1])
    assert "DELIVERY_TARGET_MISMATCH" in check(tmp_path, relabel, name="x2.tar")["problems"]
    # B's site detail file replaced with A's
    a_det, b_det = "data/site-data/updates/%s.json" % run.uid, "data/site-data/updates/%s.json" % UID2
    sw = reseal(files, files_edit=lambda f: f.update({"delivery/%s/%s" % (UID2, b_det): f["delivery/%s/%s" % (run.uid, a_det)]}))
    assert "DELIVERY_TARGET_MISMATCH" in check(tmp_path, sw, name="x3.tar")["problems"]


# ------------------------------------------------------------------------------------------------ report binding, real code path
@pytest.mark.parametrize("fixture_name,n", [("multi", 2), ("multi3", 3)])
def test_all_updates_match_and_every_update_is_delivery_ready(request, fixture_name, n):
    m, files, v, rep, man, repo = request.getfixturevalue(fixture_name)
    rrep = mrefetch(m, v)
    assert len(rrep["updates"]) == n and rrep["overall"] == "INDEPENDENTLY_MATCHED"
    assert rrep["counts"] == {"MATCH": 7 * n} and HR.report_problems(rrep, man) == []
    for uid in m.uids:
        assert mcheck((m, files, v, rep, man, repo), rrep, uid)["verdict"] == "DELIVERY_READY_FOR_HUMAN"


def other_than(m, bad):
    return [u for u in m.uids if u != bad]


def test_one_update_with_a_release_metadata_difference_blocks_every_delivery(multi3):
    m, files, v, rep, man, repo = multi3
    bad = m.uids[1]
    body = json.loads(m.rels.body)
    next(r for r in body if r["tag_name"] == "v" + bad.rsplit("-v", 1)[1])["published_at"] = "2026-12-31T00:00:00Z"
    rrep = mrefetch(m, v, MNet(m, rels=jresp(body)))
    by = {u["update_id"]: u["checks"] for u in rrep["updates"]}
    assert by[bad]["RELEASE_METADATA"]["status"] == "CONTENT_MISMATCH"
    assert all(c["status"] == "MATCH" for u in other_than(m, bad) for c in by[u].values())
    assert rrep["overall"] == "HUMAN_DECISION_REQUIRED"
    for uid in m.uids:  # partial success is never overall success, also not for the update that matched
        assert mcheck(multi3, rrep, uid)["verdict"] == "BLOCKED_HUMAN_DECISION_REQUIRED"


def test_one_update_with_a_changed_source_line_has_its_own_evidence_mismatch(multi):
    m, files, v, rep, man, repo = multi
    text = m.text.replace("Compatibility: breaking for scripts", "Compatibility: not breaking", 1)  # the first section only
    assert text != m.text
    first = max(m.uids)  # newest version has the first section of the file
    rrep = mrefetch(m, v, MNet(m, texts={m.commits[first]: text}))
    by = {u["update_id"]: u["checks"] for u in rrep["updates"]}
    assert by[first]["EVIDENCE_REFS"]["status"] == "CONTENT_MISMATCH" and by[first]["CHANGELOG_REBUILD"]["status"] == "CONTENT_MISMATCH"
    other = [u for u in m.uids if u != first][0]
    assert {c["status"] for c in by[other].values()} == {"MATCH"}
    assert rrep["overall"] == "HUMAN_DECISION_REQUIRED" and mcheck(multi, rrep, other)["verdict"] == "BLOCKED_HUMAN_DECISION_REQUIRED"


def test_one_update_with_a_failed_primary_source_fetch_is_not_matched(multi3):
    m, files, v, rep, man, repo = multi3
    bad = m.uids[2]
    rrep = mrefetch(m, v, MNet(m, drop=[m.commits[bad]]))  # the pinned commit of one update answers 404
    by = {u["update_id"]: u["checks"] for u in rrep["updates"]}
    assert by[bad]["CHANGELOG_REBUILD"]["status"] == "FETCH_FAILED" and by[bad]["EVIDENCE_REFS"]["status"] == "FETCH_FAILED"
    assert all(c["status"] == "MATCH" for u in other_than(m, bad) for c in by[u].values())
    assert rrep["overall"] == "NOT_VERIFIED"
    assert mcheck(multi3, rrep, m.uids[0])["verdict"] == "BLOCKED_HUMAN_DECISION_REQUIRED"


def test_partial_refetch_is_marked_partial_and_never_delivery_ready(multi):
    m, files, v, rep, man, repo = multi
    rrep = mrefetch(m, v, update_ids=[m.uids[0]])
    assert [u["update_id"] for u in rrep["updates"]] == [m.uids[0]] and rrep["counts"] == {"MATCH": 7}
    assert rrep["overall"] == "PARTIAL"
    for uid in m.uids:
        res = mcheck(multi, rrep, uid)
        assert res["verdict"] == "BLOCKED_HUMAN_DECISION_REQUIRED" and any("partial" in d for _c, d in res["problems"])
    # the same body claiming a full match is a forgery: the claim is not trusted
    forged = dict(rrep, overall="INDEPENDENTLY_MATCHED")
    assert mcheck(multi, forged, m.uids[0])["verdict"] != "DELIVERY_READY_FOR_HUMAN"
    assert "HUMAN_DECISION_REQUIRED" in codes(mcheck(multi, forged, m.uids[0]))


def test_report_with_a_missing_duplicated_unknown_or_relabelled_update_is_rejected(multi):
    m, files, v, rep, man, repo = multi
    full = mrefetch(m, v)
    a = m.uids[0]
    claim = lambda r: dict(r, overall="INDEPENDENTLY_MATCHED")  # noqa: E731
    cases = {
        "subset": dict(full, updates=full["updates"][:1], counts={"MATCH": 7}),
        "duplicate": dict(full, updates=[full["updates"][0], copy.deepcopy(full["updates"][0])]),
        "unknown id": dict(full, updates=[full["updates"][0], dict(copy.deepcopy(full["updates"][1]), update_id="syn-release-v9.9.9")]),
        "second relabelled as the first": dict(full, updates=[full["updates"][0], dict(copy.deepcopy(full["updates"][1]), update_id=a)]),
        "empty": dict(full, updates=[], counts={}),
    }
    for name, r in cases.items():
        res = mcheck(multi, claim(r), a)
        assert res["verdict"] != "DELIVERY_READY_FOR_HUMAN", name
        assert {"REPORT_BINDING", "HUMAN_DECISION_REQUIRED"} & codes(res), name
    assert "REPORT_BINDING" in codes(mcheck(multi, cases["duplicate"], a))
    assert "REPORT_BINDING" in codes(mcheck(multi, cases["unknown id"], a))
    assert "REPORT_BINDING" in codes(mcheck(multi, cases["second relabelled as the first"], a))
    assert mcheck(multi, full, a)["verdict"] == "DELIVERY_READY_FOR_HUMAN"


def test_swapped_update_ids_move_a_failure_to_the_wrong_update_but_stay_a_block(multi):
    m, files, v, rep, man, repo = multi
    a, b = m.uids
    body = json.loads(m.rels.body)
    next(r for r in body if r["tag_name"] == "v" + b.rsplit("-v", 1)[1])["published_at"] = "2026-12-31T00:00:00Z"
    rrep = mrefetch(m, v, MNet(m, rels=jresp(body)))
    assert rrep["overall"] == "HUMAN_DECISION_REQUIRED"
    swapped = copy.deepcopy(rrep)
    swapped["updates"][0]["update_id"], swapped["updates"][1]["update_id"] = b, a
    assert mcheck(multi, swapped, a)["verdict"] == "BLOCKED_HUMAN_DECISION_REQUIRED"  # still not a match: overall is recomputed from all checks
    assert mcheck(multi, dict(swapped, overall="INDEPENDENTLY_MATCHED"), a)["verdict"] == "BLOCKED_REPORT_BINDING"


def test_overall_matched_with_a_check_that_is_not_match_is_a_binding_failure(multi):
    m, files, v, rep, man, repo = multi
    rrep = mrefetch(m, v)
    for st in ("CONTENT_MISMATCH", "FETCH_FAILED", "NOT_CHECKED", "SOMETHING_ELSE"):
        forged = copy.deepcopy(rrep)
        forged["updates"][1]["checks"]["TAG_COMMIT"]["status"] = st
        assert mcheck(multi, forged, m.uids[0])["verdict"] == "BLOCKED_REPORT_BINDING", st
    forged = copy.deepcopy(rrep)
    forged["updates"][0]["checks"].pop("EVIDENCE_REFS")
    assert mcheck(multi, forged, m.uids[0])["verdict"] == "BLOCKED_REPORT_BINDING"
    forged = copy.deepcopy(rrep)
    forged["updates"][0]["checks"]["EXTRA"] = {"status": "MATCH"}
    assert mcheck(multi, forged, m.uids[0])["verdict"] == "BLOCKED_REPORT_BINDING"
    assert mcheck(multi, dict(rrep, counts={"MATCH": 1}), m.uids[0])["verdict"] == "BLOCKED_REPORT_BINDING"


@pytest.mark.parametrize("field,value", [("package", "other"), ("run_id", "run-x"), ("target_commit", "b" * 40), ("schema", "adp-other/v1"),
                                          ("api_endpoint", "VERIFIED"), ("write_gate", "OPEN"), ("publication_approval", "GRANTED")])
def test_refetch_report_identity_and_fixed_fields_must_equal_the_manifest(multi, field, value):
    m, files, v, rep, man, repo = multi
    assert man["package"] == "syn" and man["run_id"] and man["target_commit"] == C
    res = mcheck(multi, dict(mrefetch(m, v), **{field: value}), m.uids[0])
    assert res["verdict"] == "BLOCKED_REPORT_BINDING"


def test_handoff_report_header_must_match_the_manifest(multi):
    m, files, v, rep, man, repo = multi
    rrep = mrefetch(m, v)
    for k, val in (("provenance_manifest_sha256", "3" * 64), ("schema", "adp-other/v1"), ("write_gate", "OPEN"), ("publication_approval", "GRANTED")):
        assert mcheck(multi, rrep, m.uids[0], hrep=dict(rep, **{k: val}))["verdict"] == "BLOCKED_REPORT_BINDING", k


def test_handoff_report_verdict_is_not_trusted_alone(multi):
    """Altered verdict with the same manifest hash: a REJECTED report is blocked, and a forged CONSISTENT one does not hide a tampered directory."""
    m, files, v, rep, man, repo = multi
    rrep = mrefetch(m, v)
    assert "HANDOFF_NOT_CONSISTENT" in codes(mcheck(multi, rrep, m.uids[0], hrep=dict(rep, verdict="HANDOFF_REJECTED")))
    assert "HANDOFF_NOT_CONSISTENT" in codes(mcheck(multi, rrep, m.uids[0], hrep=dict(rep, problems=["X"])))
    p = os.path.join(v, "run", "records", m.uids[0] + ".json")
    with open(p, "ab") as f:
        f.write(b" ")
    res = mcheck(multi, rrep, m.uids[0], hrep=rep)  # the report still says HANDOFF_CONSISTENT; the directory is re-verified from its bytes
    assert "HANDOFF_NOT_CONSISTENT" in codes(res) and res["verdict"] != "DELIVERY_READY_FOR_HUMAN"


def test_update_id_that_is_not_in_the_manifest_is_refused(multi):
    m, files, v, rep, man, repo = multi
    res = HD.delivery_check(v, rep, mrefetch(m, v), str(repo), DEFINITION, "pre-commit", update_id="syn-release-v9.9.9")
    assert res["verdict"] == "BLOCKED_UPDATE_ID_REQUIRED" and res["plan"] is None


def test_duplicated_update_in_the_manifest_is_rejected_by_handoff_verify(multi, tmp_path):
    from test_adp_handoff import reseal
    m, files, v, rep, man, repo = multi
    dup = reseal(files, man_edit=lambda mm: mm["updates"].append(copy.deepcopy(mm["updates"][0])))
    r = check(tmp_path, dup, name="dup.tar")
    assert r["verdict"] == "HANDOFF_REJECTED" and r["problems"]


def test_manifest_quality_gate_failure_is_rejected_by_handoff_verify(multi, tmp_path):
    from test_adp_handoff import reseal
    m, files, v, rep, man, repo = multi
    bad = reseal(files, man_edit=lambda mm: mm["quality_gate"].update(verdict="FAIL"))
    assert check(tmp_path, bad, name="qg.tar")["verdict"] == "HANDOFF_REJECTED"


def test_manifest_swapped_in_the_verified_dir_is_rederived_and_rejected(multi, tmp_path):
    """load_verified re-derives manifest_sha256 and cross-checks the manifest with provenance, dual run manifest and files. A manifest edit,
    with or without a recomputed hash, is found. OUT OF SCOPE (documented in trust-boundary.md): a forger who rewrites the whole directory
    consistently (every file, provenance and manifest). Only handoff-verify of the original archive with the --expect-* pins on the trusted Mac helps."""
    from test_adp_handoff import reseal
    m, files, v, rep, man, repo = multi
    rrep = mrefetch(m, v)
    mp = os.path.join(v, H.MANIFEST_FILE)
    good = open(mp, "rb").read()
    edited = json.loads(good)
    edited["run_id"] = "run-forged"
    with open(mp, "wb") as f:  # hash not recomputed
        f.write(H._dumps(edited))
    assert "HANDOFF_NOT_CONSISTENT" in codes(mcheck(multi, rrep, m.uids[0]))
    forged = reseal(files, man_edit=lambda mm: mm.update(run_id="run-forged"))  # hash recomputed, other files untouched
    with open(mp, "wb") as f:
        f.write(forged[H.MANIFEST_FILE])
    res = mcheck(multi, rrep, m.uids[0])
    assert res["verdict"] != "DELIVERY_READY_FOR_HUMAN" and {"HANDOFF_NOT_CONSISTENT", "REPORT_BINDING"} & codes(res)


# ---- report_problems unit checks (WP-OPS-05.5.1 mutation follow-up): each rule must fail on its own, with counts kept consistent

def _rp(multi_, edit):
    m, files, v, rep, man, repo = multi_
    rrep = copy.deepcopy(mrefetch(m, v))
    edit(rrep, m)
    rrep["counts"] = HR._counts_of(rrep["updates"])
    return HR.report_problems(rrep, man)


def test_report_problems_is_empty_for_an_unchanged_report(multi):
    assert _rp(multi, lambda r, m: None) == []


def test_report_update_not_in_the_manifest_is_a_binding_failure_on_its_own(multi):
    def edit(r, m):
        extra = copy.deepcopy(r["updates"][0])
        extra["update_id"] = "syn-release-v9.9.9"
        r["updates"].append(extra)
    probs = _rp(multi, edit)
    assert [c for c, d in probs] == ["REPORT_BINDING"] and "not in the manifest" in probs[0][1]


def test_duplicated_report_update_id_is_a_binding_failure_on_its_own(multi):
    probs = _rp(multi, lambda r, m: r["updates"].append(copy.deepcopy(r["updates"][0])))
    assert [c for c, d in probs] == ["REPORT_BINDING"] and "duplicated" in probs[0][1]


@pytest.mark.parametrize("how", ["missing_check", "extra_check", "unknown_status"])
def test_report_checks_must_be_the_exact_known_set(multi, how):
    def edit(r, m):
        checks = r["updates"][0]["checks"]
        if how == "missing_check":
            checks.pop("EVIDENCE_REFS")
        elif how == "extra_check":
            checks["EXTRA"] = {"status": "MATCH"}
        else:
            checks["TAG_COMMIT"]["status"] = "SOMETHING_ELSE"
    probs = _rp(multi, edit)
    assert [c for c, d in probs] == ["REPORT_BINDING"] and "exactly the expected set" in probs[0][1]


def test_report_claiming_match_over_a_mismatch_reports_both_binding_and_human_decision(multi):
    def edit(r, m):
        r["updates"][1]["checks"]["TAG_COMMIT"]["status"] = "CONTENT_MISMATCH"
    codes_ = [c for c, d in _rp(multi, edit)]
    assert "REPORT_BINDING" in codes_ and "HUMAN_DECISION_REQUIRED" in codes_


# ------------------------------------------------------------------------------------------------ FEAT-003: order, base, multi id
def _dc_args(v, hp, rp, repo, mode, *more):
    return ["delivery-check", "--verified-dir", v, "--handoff-report", str(hp), "--refetch-report", str(rp), "--repo-dir", str(repo),
            "--definition", DEFINITION, "--mode", mode, *more]


def test_plan_mode_gives_branch_files_and_ordered_commands_before_any_copy(ready, tmp_path, capsys):
    run, files, v, hrep, rrep, repo, man = ready
    hp, rp, out = tmp_path / "h.json", tmp_path / "r.json", tmp_path / "planout"
    write_json(str(hp), hrep)
    write_json(str(rp), rrep)
    git(repo, "status")
    before = snapshot(repo)
    assert cli.main(_dc_args(v, hp, rp, repo, "plan", "--out-dir", str(out))) == 0  # nothing copied into the clone yet
    text = capsys.readouterr().out
    assert "delivery-check DELIVERY_READY_FOR_HUMAN" in text and "branch=%s" % branch_name(run.uid, run.h) in text and "base_sha" not in text
    assert snapshot(repo) == before
    cmds = read_json(str(out / "delivery-plan.json"))["commands"]
    head = [c.split()[0:3] for c in cmds]
    order = [next(i for i, c in enumerate(cmds) if c.startswith(pre) or pre in c) for pre in (
        "git fetch origin main", "BASE=$(", "git switch -c", "tar -C", "--mode pre-commit", "git add", "git commit", "--mode post-commit",
        "git push origin", "gh pr create --draft")]
    assert order == sorted(order) and len(set(order)) == 10, head
    pre = cmds[order[4]]
    assert '--base "$BASE"' in pre and "--update-id" in pre and "--refetch-report" in pre and "<same" not in pre  # real options, not a placeholder
    assert "--out-dir" not in pre
    assert "-u" not in cmds[order[8]].split() and ":refs/heads/%s" % branch_name(run.uid, run.h) in cmds[order[8]]
    for f in read_json(str(out / "delivery-plan.json"))["files"]:
        assert f["path"] in cmds[order[3]]
    assert cli.main(_dc_args(v, hp, rp, repo, "plan")) == 2  # needs --out-dir


def test_plan_mode_is_blocked_when_the_reports_are_not_bound(ready, tmp_path):
    run, files, v, hrep, rrep, repo, man = ready
    res = HD.delivery_check(v, dict(hrep, handoff_manifest_sha256="0" * 64), rrep, str(repo), DEFINITION, "plan")
    assert "REPORT_BINDING" in codes(res) and res["plan"] is None


def test_delivery_check_prints_the_base_and_the_commit_to_push(ready, tmp_path, capsys):
    run, files, v, hrep, rrep, repo, man = ready
    hp, rp = tmp_path / "h.json", tmp_path / "r.json"
    write_json(str(hp), hrep)
    write_json(str(rp), rrep)
    base = git(repo, "rev-parse", "origin/main")
    git(repo, "switch", "-q", "-c", branch_name(run.uid, run.h), base)
    copy_in(repo, files, run.uid)
    assert cli.main(_dc_args(v, hp, rp, repo, "pre-commit", "--base", base)) == 0
    text = capsys.readouterr().out
    assert "base=%s base_sha=%s" % (base, base) in text and "commit=" not in text
    git(repo, "add", *dpaths(files, run.uid))
    git(repo, "commit", "-q", "-m", "x")
    sha = git(repo, "rev-parse", "HEAD")
    assert cli.main(_dc_args(v, hp, rp, repo, "post-commit", "--base", base)) == 0
    assert "base=%s base_sha=%s commit=%s" % (base, base, sha) in capsys.readouterr().out
    (repo / "dirty.txt").write_text("x")
    assert cli.main(_dc_args(v, hp, rp, repo, "post-commit", "--base", base)) == 1
    assert "commit=" not in capsys.readouterr().out


def _verify_args(tmp_path, archive, uids, name):
    return ["handoff-verify", "--archive", str(archive), "--expect-repo-id", str(RID), "--expect-commit", C, "--expect-package", PKG,
            "--out-dir", str(tmp_path / name), "--report", str(tmp_path / (name + ".json"))] + uids


def test_cli_handoff_verify_accepts_every_id_as_repeated_flags_or_a_comma_list(multi, tmp_path, capsys):
    run, files, v, rep, man, repo = multi
    arc = tmp_path / "multi.tar"
    assert arc.exists()
    u1, u2 = run.uids
    assert cli.main(_verify_args(tmp_path, arc, ["--expect-update-id", u1, "--expect-update-id", u2], "o1")) == 0
    assert cli.main(_verify_args(tmp_path, arc, ["--expect-update-id", "%s,%s" % (u1, u2)], "o2")) == 0
    assert cli.main(_verify_args(tmp_path, arc, ["--expect-update-id", u1], "o3")) == 1  # the set must equal the archive set
    assert "UPDATE_ID_MISMATCH" in capsys.readouterr().out
    assert cli.main(_verify_args(tmp_path, arc, ["--expect-update-id", "%s," % u1], "o4")) == 2
