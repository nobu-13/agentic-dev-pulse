"""WP8-B Pilot 1 driver (scripts/wp8b_pilot1.py) in SYNTHETIC mode: a fake gh runner (over a fake opener), a fake git runner and a fake clone; no network, no real repository state.

The production CLI, Registry (pilot overlay hook), Permission Gate, NetTransport and Kiro Run State run unchanged. Sockets are blocked for the whole module.
"""
import base64
import hashlib
import importlib.util
import json
import re
import os
import shutil
import socket
import ssl
import stat
import subprocess

import pytest
from adp import net_transport as NT
from adp.pinning import git_blob_sha
from adp import registry as REG
from adp.registry import Registry
from adp.util import REPO_ROOT, read_json

_spec = importlib.util.spec_from_file_location("wp8b_pilot1", os.path.join(REPO_ROOT, "scripts", "wp8b_pilot1.py"))
P = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(P)

HEAD = "a" * 40
REPO = str(REPO_ROOT)
TOKEN = "ghp_SYNTHETICTOKENVALUE0123456789"
SECRET = "SECRET RELEASE BODY TEXT"
BASE = "/repos/kirodotdev/KiroCrew"
VERSIONS = ("1.2.0", "1.1.0", "1.0.0")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("real network access attempted in a synthetic test")

    class Guard(socket.socket):
        def __init__(self, *a, **k):
            boom()
    monkeypatch.setattr(socket, "socket", Guard)
    for n in ("create_connection", "getaddrinfo", "gethostbyname", "gethostbyname_ex"):
        monkeypatch.setattr(socket, n, boom)
    monkeypatch.setitem(REG.PILOT_OVERLAY, "path", None)
    monkeypatch.delenv("ADP_ENABLE_REMOTE_WRITES", raising=False)


def use_pre_enablement_baseline(monkeypatch):
    """Pilot 1 was written for a production registry with every Kiro source disabled. The owner enabled the two Crew sources afterwards
    (Pilot 2 configuration), so the script now refuses on the real file (PRODUCTION_KIRO_ENABLED, covered by
    test_production_kiro_source_enabled_is_refused). These tests keep exercising the Pilot 1 script against the pre-enablement baseline:
    only the script's reads of the repository sources.json are served with the Kiro enablement record cleared. The file itself is untouched."""
    real = P.read_json
    shipped = os.path.join(REPO, "sources.json")

    def baseline(path, *a, **k):
        doc = real(path, *a, **k)
        if os.path.abspath(str(path)) == shipped:
            for s in doc["sources"]:
                if s["package_id"] == "kiro":
                    s.update(enabled=False, enabled_at=None, enabled_by=None, verified_at=None, verified_by=None)
        return doc
    monkeypatch.setattr(P, "read_json", baseline)


@pytest.fixture(autouse=True)
def pre_enablement_sources_json(monkeypatch):
    use_pre_enablement_baseline(monkeypatch)


def fake_git(head=HEAD, dirty=False):
    calls = []

    def git(args, cwd):
        calls.append((tuple(args), cwd))
        if args[0] == "rev-parse":
            return head + "\n"
        if args[0] == "status":
            return " M x\n" if dirty and cwd == REPO else ""
        return ""
    git.calls = calls
    return git


def fake_clone(repo, dest, head, git):
    os.makedirs(os.path.join(dest, "data"))
    shutil.copy(os.path.join(repo, "sources.json"), dest)
    os.makedirs(os.path.join(dest, "docs", "ops", "scheduled-tasks"))
    shutil.copy(os.path.join(repo, "docs", "ops", "scheduled-tasks", "kiro.json"), os.path.join(dest, "docs", "ops", "scheduled-tasks"))


def changelog(vs):
    return "# Changelog\n\n" + "".join("## [%s] - 2026-12-0%d\n\nUses the Amazon Bedrock runtime now\n\n" % (v, i + 1) for i, v in enumerate(vs))


def file_body(path, text):
    return json.dumps({"path": path, "name": path, "sha": git_blob_sha(text.encode()), "size": len(text), "type": "file", "encoding": "base64",
                       "content": base64.b64encode(text.encode()).decode(), "html_url": "https://github.com/kirodotdev/KiroCrew/blob/main/" + path,
                       "author": "someone", "download_url": "https://x"}).encode()


class Net:
    """A fake opener: routes by URL path; `script` {call number: (status, headers, body) or exception} overrides a call."""

    def __init__(self, versions=VERSIONS, tag_versions=None, script=None, link_next=False, link_on="/releases"):
        tv = versions if tag_versions is None else tag_versions
        self.routes = {
            BASE + "/tags": json.dumps([{"name": "v" + v, "commit": {"sha": hashlib.sha1(v.encode()).hexdigest()}, "zipball_url": "x"} for v in tv]).encode(),
            BASE + "/releases": json.dumps([{"tag_name": "v" + v, "name": "v" + v, "published_at": "2026-12-01T00:00:00Z", "prerelease": False, "draft": False,
                                             "html_url": "https://github.com/kirodotdev/KiroCrew/releases/tag/v" + v, "body": SECRET, "assets": [{"x": 1}],
                                             "author": {"login": "someone"}} for v in versions]).encode(),
            BASE + "/contents/CHANGELOG.md": file_body("CHANGELOG.md", changelog(versions)),
            BASE + "/contents/README.md": file_body("README.md", "# KiroCrew\n"),
        }
        self.script, self.calls, self.headers, self.link_next, self.link_on = script or {}, [], [], link_next, link_on

    def __call__(self, method, url, headers, timeout, max_bytes):
        from urllib.parse import urlsplit
        self.calls.append(url)
        self.headers.append(dict(headers))
        s = self.script.get(len(self.calls))
        if isinstance(s, Exception):
            raise s
        if s is not None:
            return s
        h = {"content-type": "application/json"}
        if self.link_next and urlsplit(url).path.endswith(self.link_on):
            h["link"] = '<https://api.github.com%s%s?per_page=100&page=9>; rel="next"' % (BASE, self.link_on)
        return 200, h, self.routes[urlsplit(url).path]


class GhNet:
    """A fake `gh` runner over a Net opener: runner(args) -> (code, `gh api -i` stdout, stderr). It has no hop counter, like any plain injected runner."""

    def __init__(self, net):
        self.net, self.args = net, []

    def __call__(self, args):
        self.args.append(list(args))
        status, h, body = self.net("GET", "https://api.github.com/" + args[-1].split("?")[0], {}, 1, 1 << 30)
        head = "HTTP/2.0 %d X\r\n" % status + "".join("%s: %s\r\n" % kv for kv in h.items()) + "\r\n"
        if status >= 400:
            return 1, head.encode() + body, ("gh: synthetic (HTTP %d)" % status).encode()
        return 0, head.encode() + body, b""


_PREV = []


def _prev_fixture():
    """A synthetic, long released earlier 403 stop (a directory outside every test tmp_path). Every run_pilot execution must name one and an approval ref."""
    if not _PREV:
        import atexit
        import tempfile
        d = tempfile.mkdtemp(prefix="adp-prev-")
        atexit.register(shutil.rmtree, d, True)
        os.makedirs(os.path.join(d, "kiro-pilot1-state"))
        with open(os.path.join(d, "kiro-pilot1-state", "kiro-run-state.json"), "w") as fh:
            json.dump({"block": {"code": "HTTP_403", "blocked_at": "2020-01-01T00:00:00Z", "resume_at_epoch": None}}, fh)
        _PREV.append(d)
    return _PREV[0]


def _rp(*a, **kw):
    kw.setdefault("previous_pilot_dir", _prev_fixture())
    kw.setdefault("approval_ref", "TEST-APPROVAL-REF")
    return P.run_pilot(*a, **kw)


def go(tmp_path, net, **kw):
    kw.setdefault("clone", fake_clone)
    kw.setdefault("git", fake_git())
    kw.setdefault("env", {})
    return _rp(REPO, str(tmp_path / "pilot"), HEAD, gh_runner=GhNet(net), **kw)


def all_text(root):
    out = ""
    for d, _, fs in os.walk(root):
        for f in fs:
            with open(os.path.join(d, f), "rb") as fh:
                out += fh.read().decode("utf-8", "replace")
    return out


def test_complete_success_path(tmp_path):
    net = Net()
    rep = go(tmp_path, net, env={"GITHUB_TOKEN": TOKEN})
    assert rep["status"] == "COMPLETE" and rep["stop_reason"] is None
    assert len(net.calls) == 4 and rep["requests"]["source_acquisition_requests"] == 4 and rep["requests"]["source_acquisition_limit"] == 10
    assert rep["requests"]["per_source"] == {"kiro-crew-git-tags": 1, "kiro-crew-release-meta": 1, "kiro-crew-git-files": 2}
    assert rep["requests"]["state_recorded_total"] == 4 and rep["requests"]["budget_expanded"] is False
    assert [s["status"] for s in rep["sources"]] == ["OK", "OK", "OK"]
    assert rep["tags_vs_release_metadata"] == {"tags": 3, "releases": 3, "matched": 3, "correspondence": "MATCH", "tags_without_release": [], "releases_without_tag": []}
    assert rep["files"]["CHANGELOG.md"]["retrieved"] and rep["files"]["README.md"]["retrieved"]
    assert rep["release_metadata"] == {"stable": 3, "prerelease": 0, "draft": 0, "non_version_only_names": 0, "release_body_collected": False}
    assert rep["identity"]["new_candidates"] == 3 and rep["identity"]["by_decision"] == {"EXCLUDED": 5, "NEW": 3}
    assert rep["origin_hash"]["all_sha256_hex"] and rep["origin_hash"]["count"] == 8
    assert rep["crew_division"]["collection_state"] == "COMPLETE" and rep["crew_division"]["publishable_updates"] == 3  # EVIDENCE_BASED: candidates, not approvals
    assert rep["usage_report"]["agent_launches"] == 0 and rep["usage_report"]["credits"] == "NOT_MEASURED"
    assert rep["articles_analysed"] == 0 and rep["agent_launches"] == 0 and rep["candidate_prs"] == 0 and rep["delivery"] == "NONE" and rep["automatic_retries"] == 0
    assert rep["e4_articleability"]["technical_change_identifiable"] == "MET_BY_METADATA"
    assert rep["e4_articleability"]["enough_for_ja_en"] == "NOT_DETERMINED_NO_TEXT_REVIEW"
    assert rep["invariants"]["production_sources_json_unchanged"] and rep["invariants"]["unexpected_writes"] == []
    assert any("budget_exactly_10" in c for c in rep["pre_run_checks_passed"]) and len(rep["live_checks_still_needed"]) == 3
    assert all("authorization" not in {k.lower() for k in h} for h in net.headers)


def test_redaction_no_body_no_token_no_author_anywhere_public(tmp_path):
    go(tmp_path, Net(), env={"GITHUB_TOKEN": TOKEN})
    out = tmp_path / "pilot" / "out"
    report = (out / "pilot1-report.json").read_text() + (out / "pilot1-report.md").read_text()
    for forbidden in (SECRET, TOKEN, "someone", "assets", "# Changelog", "Amazon Bedrock", base64.b64encode(b"# KiroCrew\n").decode()):
        assert forbidden not in report
    assert SECRET not in all_text(tmp_path / "pilot") and TOKEN not in all_text(tmp_path / "pilot") and "someone" not in all_text(tmp_path / "pilot" / "private")
    P.walk_redaction(json.loads((out / "pilot1-report.json").read_text()), [TOKEN, SECRET, "someone"])


def test_redactor_rejects_forbidden_shapes():
    for bad in ({"body": "x"}, {"a": {"assets": []}}, {"a": [{"author": "x"}]}, {"content": "x"}, {"s": "x" * 301}, {"s": "has " + TOKEN}):
        with pytest.raises(ValueError):
            P.walk_redaction(bad, [TOKEN])
    P.walk_redaction({"ok": ["fine", 1, None], "release_body_collected": False}, [TOKEN])


def test_private_dir_is_outside_repo_and_worktree_with_mode_0700(tmp_path):
    go(tmp_path, Net())
    priv = tmp_path / "pilot" / "private"
    assert stat.S_IMODE(os.stat(priv).st_mode) == 0o700
    assert not P.inside(priv, REPO) and not P.in_git_worktree(priv)
    assert all(stat.S_IMODE(os.stat(priv / f).st_mode) == 0o600 for f in os.listdir(priv))
    assert sorted(os.listdir(tmp_path / "pilot")) == sorted(P.SUBDIRS)


@pytest.mark.parametrize("status", [403, 429])
def test_403_and_429_stop_at_once_and_nothing_else_is_requested(tmp_path, status):
    net = Net(script={2: (status, {"content-type": "application/json", "retry-after": "60"}, b"{}")})  # CHANGELOG.md first, README.md second
    rep = go(tmp_path, net)
    assert rep["status"] == "STOPPED" and rep["stop_reason"] == "HTTP_%d" % status
    assert len(net.calls) == 2 and rep["requests"]["source_acquisition_requests"] == 2  # no retry, no other route, releases and tags never requested
    assert rep["files"]["CHANGELOG.md"]["requested"] is True and not any(u.endswith(("/releases", "/tags")) for u in net.calls)
    st = read_json(str(tmp_path / "pilot" / "kiro-pilot1-state" / "kiro-run-state.json"))
    assert st["status"] == "BLOCKED_ACCESS" and st["block"]["status"] == status
    assert rep["no_alternate_route_after_403_429"] is True


def test_a_stopped_pilot_dir_cannot_be_reused_for_a_second_run(tmp_path):
    go(tmp_path, Net(script={1: (403, {"content-type": "application/json"}, b"{}")}))
    with pytest.raises(P.PilotRefused) as e:
        go(tmp_path, Net())
    assert e.value.code == "PILOT_DIR_NOT_EMPTY"


def test_budget_exhaustion_is_incomplete_and_never_expanded(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "PILOT_MAX_LAUNCH_CAP", 9)  # the Pilot maximum is 5; raised only here so that the budget threshold (8 launches of 3 reserved) is reached
    net = Net(link_next=True)  # releases never ends: the GitHub path reserves 3 per invocation, so at most 8 of 10 fit (Pilot maximum raised to 9 here)
    rep = go(tmp_path, net, launch_cap=9)
    assert len(net.calls) == 8 and rep["requests"]["source_acquisition_requests"] == 8 and rep["requests"]["source_acquisition_limit"] == 10
    assert rep["status"] == "INCOMPLETE" and rep["stop_reason"] == "BUDGET_EXHAUSTED"
    assert rep["requests"]["budget_expanded"] is False
    assert rep["sources"][0]["requests"] == 0 and rep["sources"][0]["status"] != "OK"  # tags were not requested after the budget was spent
    assert rep["pagination"]["next_link_seen"] is True


def test_redirect_to_another_host_is_refused_without_a_request(tmp_path):
    net = Net(script={1: (302, {"location": "https://evil.example.invalid/x", "content-type": "application/json"}, b"")})
    rep = go(tmp_path, net)
    assert len(net.calls) == 1 and "evil" not in "".join(net.calls[1:])
    assert rep["status"] == "STOPPED" and rep["sources"][0]["status"] != "OK"


def test_recorder_refuses_an_endpoint_outside_the_allowlist_and_everything_after(tmp_path):
    inner = Net()
    rec = P.Recorder(inner, str(tmp_path))
    with pytest.raises(OSError):
        rec("GET", "https://api.github.com/repos/other/repo/tags", {}, 1, 1)
    assert rec.stop == "ENDPOINT_MISMATCH" and inner.calls == []
    with pytest.raises(OSError):  # an allowed URL is refused after the stop: no alternate route
        rec("GET", "https://api.github.com" + BASE + "/tags", {}, 1, 1)
    assert inner.calls == []
    for url in ("http://api.github.com" + BASE + "/tags", "https://example.invalid" + BASE + "/tags"):
        r2 = P.Recorder(inner, str(tmp_path))
        with pytest.raises(OSError):
            r2("GET", url, {}, 1, 1)
        assert r2.stop == "ENDPOINT_MISMATCH"


def test_recorder_enforces_its_own_cap_of_ten(tmp_path):
    inner = Net()
    rec = P.Recorder(inner, str(tmp_path), limit=2)
    for _ in range(2):
        rec("GET", "https://api.github.com" + BASE + "/releases", {}, 1, 10 ** 6)
    with pytest.raises(OSError):
        rec("GET", "https://api.github.com" + BASE + "/releases", {}, 1, 10 ** 6)
    assert rec.stop == "BUDGET_EXHAUSTED" and len(inner.calls) == 2


def test_tls_failure_stops(tmp_path):
    net = Net(script={1: ssl.SSLCertVerificationError("certificate verify failed")})
    rep = go(tmp_path, net)
    assert rep["status"] == "STOPPED" and rep["stop_reason"] == "TLS_FAILURE" and len(net.calls) == 1


def test_invalid_response_stops(tmp_path):
    net = Net(script={1: (200, {"content-type": "application/json"}, b"<html>not json</html>")})
    rep = go(tmp_path, net)
    assert rep["status"] == "STOPPED" and rep["stop_reason"] == "INVALID_RESPONSE" and len(net.calls) == 1


def test_tags_without_matching_release_are_reported_as_a_mismatch(tmp_path):
    rep = go(tmp_path, Net(tag_versions=("1.3.0",) + VERSIONS))
    t = rep["tags_vs_release_metadata"]
    assert t["correspondence"] == "MISMATCH" and t["tags_without_release"] == ["v1.3.0"] and t["matched"] == 3 and t["tags"] == 4


def test_production_registry_is_untouched_and_the_overlay_stays_outside_the_repo(tmp_path):
    before = P.sha256_file(os.path.join(REPO, "sources.json"))
    rep = go(tmp_path, Net())
    assert P.sha256_file(os.path.join(REPO, "sources.json")) == before
    assert rep["invariants"]["production_sources_json_sha256_before"] == before == rep["invariants"]["production_sources_json_sha256_after"]
    overlay = tmp_path / "pilot" / "overlay" / "sources.pilot.json"
    doc = read_json(str(overlay))
    assert sorted(s["source_id"] for s in doc["sources"] if s["enabled"] and s["package_id"] == "kiro") == sorted(P.PILOT_SOURCES)
    assert not P.inside(overlay, REPO)
    shipped = read_json(os.path.join(REPO, "sources.json"))
    assert sum(1 for s in shipped["sources"] if s["enabled"] and s["package_id"] == "aidlc") == 4
    assert sorted(s["source_id"] for s in shipped["sources"] if s["enabled"] and s["package_id"] == "kiro") == sorted(["kiro-crew-git-files", "kiro-crew-git-tags"] + list(KIRO_DEV_ENABLED))  # owner enablement (Pilot 2 configuration)
    assert subprocess.run(["git", "diff", "--quiet", "--", "sources.json"], cwd=REPO).returncode == 0  # the tracked file is not modified
    assert REG.PILOT_OVERLAY["path"] is None


def test_no_agent_analysis_or_delivery_and_kiro_run_is_opt_in(tmp_path):
    net = Net()
    rep = go(tmp_path, net)
    assert [s["step"] for s in rep["steps"]] == ["plan"] and rep["kiro_run"] is None
    assert not os.path.exists(tmp_path / "pilot" / "out" / "kiro-run")


def test_with_kiro_run_builds_inputs_only_inside_the_same_budget(tmp_path):
    net = Net()
    rep = go(tmp_path, net, with_kiro_run=True)
    assert [s["step"] for s in rep["steps"]] == ["plan", "kiro-run"]
    assert rep["kiro_run"]["analysis_performed"] is False and rep["agent_launches"] == 0
    assert len(net.calls) <= 10 and rep["requests"]["source_acquisition_requests"] <= 10
    assert rep["usage_report"]["agent_launches"] == 0 and rep["usage_report"]["delivery_requests"] == "NOT_MEASURED"


@pytest.mark.parametrize("kw,code", [
    (dict(head="b" * 40), "HEAD_MISMATCH"),
    (dict(dirty=True), "TREE_NOT_CLEAN"),
    (dict(budget=9), "BUDGET_NOT_10"),
    (dict(budget=11), "BUDGET_NOT_10"),
    (dict(expect="abc"), "HEAD_NOT_PINNED"),
    (dict(env={"ADP_ENABLE_REMOTE_WRITES": "1"}), "REMOTE_WRITES_ENABLED"),
    (dict(preset=True), "OVERLAY_PRESET"),
])
def test_preflight_fails_closed_before_any_request(tmp_path, kw, code):
    net = Net()
    if kw.get("preset"):
        REG.PILOT_OVERLAY["path"] = "/x"  # restored by the autouse monkeypatch.setitem
    git = fake_git(head=kw.get("head", HEAD), dirty=kw.get("dirty", False))
    with pytest.raises(P.PilotRefused) as e:
        _rp(REPO, str(tmp_path / "pilot"), kw.get("expect", HEAD), gh_runner=GhNet(net), git=git, clone=fake_clone, env=kw.get("env", {}),
                    request_budget=kw.get("budget", 10))
    assert e.value.code == code and net.calls == [] and not os.path.exists(tmp_path / "pilot")


def test_pilot_dir_inside_the_repo_or_a_worktree_is_refused(tmp_path):
    net = Net()
    with pytest.raises(P.PilotRefused) as e:
        _rp(REPO, os.path.join(REPO, "pilot-x"), HEAD, gh_runner=GhNet(net), git=fake_git(), clone=fake_clone, env={})
    assert e.value.code == "PILOT_DIR_IN_REPO"
    wt = tmp_path / "wt"
    (wt / ".git").mkdir(parents=True)
    with pytest.raises(P.PilotRefused) as e:
        _rp(REPO, str(wt / "pilot"), HEAD, gh_runner=GhNet(net), git=fake_git(), clone=fake_clone, env={})
    assert e.value.code == "PILOT_DIR_IN_WORKTREE" and net.calls == [] and not os.path.exists(os.path.join(REPO, "pilot-x"))


def test_production_kiro_source_enabled_is_refused(tmp_path, monkeypatch):
    doc = read_json(os.path.join(REPO, "sources.json"))
    repo = tmp_path / "fakerepo"
    repo.mkdir()
    for s in doc["sources"]:
        if s["source_id"] == "kiro-crew-git-tags":
            s["enabled"] = True
    (repo / "sources.json").write_text(json.dumps(doc))
    with pytest.raises(P.PilotRefused) as e:
        P.preflight(str(repo), str(tmp_path / "p"), HEAD, 10, {}, fake_git())
    assert e.value.code == "PRODUCTION_KIRO_ENABLED"


def test_main_refuses_without_confirmation(tmp_path, capsys):
    assert P.main([str(tmp_path / "p"), "--expect-head", HEAD, "--previous-pilot-dir", str(tmp_path / "old"), "--approval-ref", "REF-1"]) == 2
    assert not os.path.exists(tmp_path / "p") and "--confirm-pilot1" in capsys.readouterr().err


def test_a_pilot_requested_a_real_git_dirty_tree_is_detected(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    for args in (["init", "-q"], ["config", "user.email", "t@example.invalid"], ["config", "user.name", "t"]):
        subprocess.run(["git"] + args, cwd=repo, check=True)
    (repo / "sources.json").write_text(json.dumps(P.read_json(os.path.join(REPO, "sources.json"))))  # P.read_json: the pre-enablement baseline (autouse fixture)
    subprocess.run(["git", "add", "sources.json"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "x"], cwd=repo, check=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()
    done, h = P.preflight(str(repo), str(tmp_path / "pilot"), head, 10, {})
    assert "tree_clean" in done and len(h) == 64
    (repo / "junk").write_text("x")
    with pytest.raises(P.PilotRefused) as e:
        P.preflight(str(repo), str(tmp_path / "pilot"), head, 10, {})
    assert e.value.code == "TREE_NOT_CLEAN"


# ---- the production overlay hook (adp.registry.Registry.load_with_overlay)
def overlay_doc(mutate=None):
    doc = read_json(os.path.join(REPO, "sources.json"))
    for s in doc["sources"]:
        if s["source_id"] in P.PILOT_SOURCES:
            s.update(enabled=True, enabled_by="x", enabled_at="2026-12-17", verified_by="x", verified_at="2026-12-17")
    if mutate:
        mutate(doc)
    return doc


def put(tmp_path, doc, name="ov.json"):
    p = tmp_path / name
    p.write_text(json.dumps(doc))
    return str(p)


def test_hook_is_inert_without_an_overlay_and_the_cli_uses_it_for_package_kiro_only(tmp_path):
    assert Registry.load_with_overlay("kiro", str(tmp_path / "kiro-s")).doc == Registry.load().doc
    ov = put(tmp_path, overlay_doc())
    with pytest.raises(ValueError, match="PILOT_REGISTRY_REFUSED"):  # an overlay that enables Kiro sources is not accepted as an overlay of another package
        Registry.load_with_overlay("aidlc", str(tmp_path / "kiro-s"), overlay=ov)


def test_hook_accepts_a_kiro_enablement_overlay_outside_the_repo(tmp_path):
    r = Registry.load_with_overlay("kiro", str(tmp_path / "kiro-s"), overlay=put(tmp_path, overlay_doc()))
    assert sorted(s["source_id"] for s in r.sources("kiro") if s["enabled"]) == sorted(set(P.PILOT_SOURCES) | KIRO_DEV_ENABLED)  # + the shipped WP9 kiro.dev collection targets


def _aidlc_flip(doc):
    for s in doc["sources"]:
        if s["package_id"] != "kiro" and s["enabled"]:
            s["enabled"] = False
            return


def _permission_change(doc):
    for s in doc["sources"]:
        if s["source_id"] == "kiro-crew-git-tags":
            s["endpoints"] = ["repos/other/other/tags"]


def _classification_change(doc):
    doc["classifications"]["kiro-crew-git-tags"]["known_prohibitions"] = ["x"]


def _drop_source(doc):
    doc["sources"].pop()


@pytest.mark.parametrize("mutate", [_aidlc_flip, _permission_change, _classification_change, _drop_source])
def test_hook_refuses_an_overlay_that_changes_more_than_kiro_enablement(tmp_path, mutate):
    with pytest.raises(ValueError, match="PILOT_REGISTRY_REFUSED"):
        Registry.load_with_overlay("kiro", str(tmp_path / "kiro-s"), overlay=put(tmp_path, overlay_doc(mutate)))


def test_hook_refuses_state_root_or_overlay_inside_the_repo_or_a_relative_path(tmp_path):
    ov = put(tmp_path, overlay_doc())
    for root in (None, os.path.join(REPO, "kiro-s"), REPO):
        with pytest.raises(ValueError, match="PILOT_REGISTRY_REFUSED"):
            Registry.load_with_overlay("kiro", root, overlay=ov)
    inside_repo = os.path.join(REPO, "pilot-overlay-test.json")
    for path in (inside_repo, "ov.json", str(tmp_path / "missing.json")):
        with pytest.raises(ValueError, match="PILOT_REGISTRY_REFUSED"):
            Registry.load_with_overlay("kiro", str(tmp_path / "kiro-s"), overlay=path)
    assert not os.path.exists(inside_repo)


def test_cli_plan_refuses_a_bad_overlay_before_any_request(tmp_path, monkeypatch, capsys):
    from adp import cli
    bad = put(tmp_path, overlay_doc(_permission_change))
    monkeypatch.setitem(REG.PILOT_OVERLAY, "path", bad)
    net = Net()
    monkeypatch.setattr(NT, "https_opener", net)
    rc = cli.main(["plan", "--package", "kiro", "--out", str(tmp_path / "o"), "--state-root", str(tmp_path / "kiro-s"), "--request-budget", "10"])
    assert rc == 2 and net.calls == [] and "PILOT_REGISTRY_REFUSED" in capsys.readouterr().err


# ---- tokens_not_printed is a real pre-run check (it used to be added to the passed list without checking anything) ---------------------------

def test_tokens_not_printed_is_listed_only_after_the_probe_ran(tmp_path, monkeypatch):
    ran = []
    real = P.check_tokens_not_printed
    monkeypatch.setattr(P, "check_tokens_not_printed", lambda env: (ran.append(sorted(env)), real(env))[1])
    rep = go(tmp_path, Net(), env={"GITHUB_TOKEN": TOKEN})
    assert ran == [["GITHUB_TOKEN"]] and "tokens_not_printed" in rep["pre_run_checks_passed"]


def test_a_failing_token_probe_refuses_the_run_before_any_request(tmp_path, monkeypatch):
    def refuse(env):
        raise P.PilotRefused("TOKEN_LEAK_CHECK_FAILED", "probe")
    monkeypatch.setattr(P, "check_tokens_not_printed", refuse)
    net = Net()
    with pytest.raises(P.PilotRefused) as e:
        go(tmp_path, net, env={"GITHUB_TOKEN": TOKEN})
    assert e.value.code == "TOKEN_LEAK_CHECK_FAILED" and net.calls == [] and not os.path.exists(tmp_path / "pilot")


def test_the_probe_passes_for_the_real_redactor_recorder_and_opener():
    P.check_tokens_not_printed({"GITHUB_TOKEN": TOKEN, "GH_TOKEN": "ghp_ANOTHERSYNTHETICTOKEN0123456789"})
    P.check_tokens_not_printed({})


def test_the_probe_fails_when_the_redactor_stops_catching_tokens(monkeypatch):
    monkeypatch.setattr(P, "walk_redaction", lambda *a, **k: None)
    with pytest.raises(P.PilotRefused) as e:
        P.check_tokens_not_printed({"GITHUB_TOKEN": TOKEN})
    assert e.value.code == "TOKEN_LEAK_CHECK_FAILED"


def test_the_probe_fails_when_the_recorder_writes_a_credential(monkeypatch):
    real = P.write_private
    monkeypatch.setattr(P, "write_private", lambda path, data: real(path, data) if "raw-" not in path else real(path, {"headers": "Bearer " + TOKEN, "t": P.PROBE_TOKEN}))
    with pytest.raises(P.PilotRefused) as e:
        P.check_tokens_not_printed({})
    assert e.value.code == "TOKEN_LEAK_CHECK_FAILED"


def test_the_probe_fails_when_the_production_opener_sets_authorization(monkeypatch):
    def opener(m, u, h, t, mb):
        h["Authorization"] = "Bearer x"
    monkeypatch.setattr(NT, "https_opener", opener)
    with pytest.raises(P.PilotRefused) as e:
        P.check_tokens_not_printed({})
    assert e.value.code == "TOKEN_LEAK_CHECK_FAILED"


def test_redactor_rejects_token_shaped_values_without_knowing_them():
    for bad in ("ghp_" + "A" * 30, "github_pat_" + "B" * 30, "Authorization: Bearer abcdefgh12345"):
        with pytest.raises(ValueError):
            P.walk_redaction({"note": bad}, [])
    P.walk_redaction({"note": "no credential here"}, [])


def test_a_token_in_the_environment_reaches_no_output_file_anywhere(tmp_path):
    go(tmp_path, Net(), env={"GITHUB_TOKEN": TOKEN, "GH_TOKEN": "ghp_SECONDSYNTHETICTOKEN0123456789", "GITHUB_PAT": "pat-value-0123456789"})
    text = all_text(tmp_path / "pilot")
    assert text and TOKEN not in text and "SECONDSYNTHETICTOKEN" not in text and "pat-value-0123456789" not in text and "PREFLIGHTPROBE" not in text


def test_judge_reports_the_first_failure_and_budget_exhaustion_only_as_secondary():
    class Rec:
        stop = None
        events = [{"status": 200}] * 10
    plan = {"source_completeness": {"required": [{"source_id": s, "status": "FAILED", "scope": "INCOMPLETE"} for s in P.PILOT_SOURCES], "auxiliary": []}}
    assert P._judge(Rec, None, plan, 10, 0, "", []) == ("INCOMPLETE", "BUDGET_EXHAUSTED")  # nothing but the budget went wrong
    status, reason = P._judge(Rec, None, plan, 10, 0, "plan: source refused: something else", [])
    assert status == "STOPPED" and reason.startswith("SOURCE_FAILED_OR_INVALID_RESPONSE") and "secondary: BUDGET_EXHAUSTED" in reason


# ---------------------------------------------------------------- 403 diagnostics and the re-run guard (Track B1)
from datetime import datetime, timedelta, timezone  # noqa: E402

from adp import kiro_net_state as KNS  # noqa: E402
from adp_helpers import KIRO_DEV_ENABLED

GH_403 = json.dumps({"message": "Request forbidden by administrative rules. Please make sure your request has a User-Agent header.",
                     "documentation_url": "https://docs.github.com/rest/overview/resources-in-the-rest-api#user-agent-required"}).encode()
HOSTILE = {"content-type": "application/json; charset=utf-8", "x-ratelimit-remaining": "0", "x-ratelimit-limit": "60", "x-ratelimit-resource": "core",
           "x-github-request-id": "ABCD:1234", "server": "github.com", "set-cookie": "session=COOKIEVALUE", "authorization": "Bearer " + TOKEN,
           "x-other": "ignored"}


def _old_pilot(tmp_path, headers=None, body=GH_403, name="old"):
    net = Net(script={1: (403, headers if headers is not None else dict(HOSTILE), body)})
    _rp(REPO, str(tmp_path / name), HEAD, gh_runner=GhNet(net), git=fake_git(), clone=fake_clone, env={})
    return str(tmp_path / name)


def _tree_digest(root):
    out = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f)
            with open(p, "rb") as fh:
                out[p] = (hashlib.sha256(fh.read()).hexdigest(), os.stat(p).st_mtime_ns)
    return out


def _next_day():
    return datetime.now(timezone.utc) + timedelta(days=2)


def test_the_403_diagnostic_is_in_the_run_state_and_the_report_without_secrets(tmp_path):
    net = Net(script={1: (403, dict(HOSTILE), GH_403)})
    rep = go(tmp_path, net)
    st = read_json(str(tmp_path / "pilot" / "kiro-pilot1-state" / "kiro-run-state.json"))
    assert st["status"] == "BLOCKED_ACCESS"
    for d in (st["block"]["diagnostic"], rep["stop_diagnostic"]):
        assert d["status"] == 403 and d["x-ratelimit-remaining"] == "0" and d["x-ratelimit-resource"] == "core" and d["x-github-request-id"] == "ABCD:1234"
        assert "User-Agent" in d["message"] and d["documentation_url"].startswith("https://docs.github.com/")
        assert not ({"set-cookie", "authorization", "x-other"} & set(d))
    for root in (tmp_path / "pilot" / "kiro-pilot1-state", tmp_path / "pilot" / "out"):
        txt = all_text(str(root))
        assert "COOKIEVALUE" not in txt and TOKEN not in txt and "Bearer" not in txt
    assert "stop diagnostic" in (tmp_path / "pilot" / "out" / "pilot1-report.md").read_text()


def test_the_gh_requests_are_get_only_rest_and_carry_no_credential_header(tmp_path):
    net = Net()
    runner = GhNet(net)
    _rp(REPO, str(tmp_path / "pilot"), HEAD, gh_runner=runner, clone=fake_clone, git=fake_git(), env={})
    assert runner.args and len(runner.args) == len(net.calls)
    for args in runner.args:
        assert args[:5] == ["gh", "api", "--method", "GET", "-i"] and args[-1].startswith("repos/kirodotdev/KiroCrew/")
        assert "-H" not in args and "--header" not in args and "--hostname" not in args  # first run: no ETag, so no header at all; never a credential
        assert not any(re.search(r"authorization|cookie|token", x, re.I) for x in args)


def test_the_pilot_hands_use_gh_to_plan_and_restores_the_hooks(tmp_path):
    from adp import kiro_cli as KC
    before = (KC.plan_client, KC.run)
    go(tmp_path, Net())
    assert (KC.plan_client, KC.run) == before


def test_access_scope_is_confirmed_by_the_first_200_and_denied_by_403_404_429(tmp_path):
    assert go(tmp_path, Net())["transport"]["access_scope_confirmation"] == "CONFIRMED"
    for i, st in enumerate((403, 404, 429)):
        rep = go(tmp_path / ("d%d" % i), Net(script={1: (st, {"content-type": "application/json"}, b"{}")}))
        assert rep["transport"]["access_scope_confirmation"] == "DENIED_OR_LIMITED" and rep["status"] == "STOPPED" and rep["stop_reason"] == "HTTP_%d" % st
        assert rep["requests"]["source_acquisition_requests"] == 1


def test_a_304_on_the_first_request_confirms_access_and_is_no_stop(tmp_path):
    net = Net(script={1: (304, {"etag": '"x"'}, b"")})
    rep = go(tmp_path, net)
    assert rep["transport"]["access_scope_confirmation"] == "CONFIRMED" and rep["stop_reason"] != "HTTP_304"


def test_an_observed_redirect_stops_with_redirect_observed_and_is_persisted(tmp_path):
    class Hopping(GhNet):
        hops, killed = 2, True

        def __call__(self, args):
            self.args.append(list(args))
            return -9, b"", b""
    rep = _rp(REPO, str(tmp_path / "pilot"), HEAD, gh_runner=Hopping(Net()), clone=fake_clone, git=fake_git(), env={})
    assert rep["status"] == "STOPPED" and rep["stop_reason"] == "REDIRECT_OBSERVED" and rep["requests"]["source_acquisition_requests"] == 1
    st = read_json(str(tmp_path / "pilot" / "kiro-pilot1-state" / "kiro-run-state.json"))
    assert st["status"] == "BLOCKED_ACCESS" and st["block"]["code"] == "REDIRECT_OBSERVED"


def test_the_state_check_is_refused_in_pilot1_before_anything_happens(tmp_path):
    seen = []

    def runner(args):
        seen.append(list(args))
        return 0, b"", b""
    with pytest.raises(P.PilotRefused) as e:
        _rp(REPO, str(tmp_path / "p"), HEAD, gh_runner=runner, state_check=True, clone=fake_clone, git=fake_git(), env={})
    assert e.value.code == "STATE_CHECK_NOT_ALLOWED" and seen == [] and not os.path.exists(tmp_path / "p")
    rep = go(tmp_path, Net())
    assert rep["transport"]["state_check"] == {"performed": False}


def test_main_refuses_the_state_check_flag_in_pilot1(capsys):
    rc = P.main(["x", "--expect-head", HEAD, "--previous-pilot-dir", "y", "--approval-ref", "R", "--state-check", "--confirm-pilot1"])
    assert rc == 2 and "STATE_CHECK_NOT_ALLOWED" in capsys.readouterr().err


def test_launch_cap_defaults_to_five_and_stops_the_sixth_launch_as_incomplete(tmp_path):
    assert P.LAUNCH_CAP == 5
    net = Net(link_next=True)
    rep = go(tmp_path, net)
    assert len(net.calls) == 5 and rep["requests"]["gh_launches"] == 5 and rep["requests"]["launch_cap"] == 5
    assert rep["status"] == "INCOMPLETE" and rep["stop_reason"] == "LAUNCH_CAP_REACHED" and rep["requests"]["budget_expanded"] is False


@pytest.mark.parametrize("bad", [0, 6, 9, 10, -1, None, True, "5"])
def test_launch_cap_is_validated_before_any_request(tmp_path, bad):
    net = Net()
    with pytest.raises(P.PilotRefused) as e:
        go(tmp_path, net, launch_cap=bad)
    assert e.value.code == "LAUNCH_CAP_INVALID" and net.calls == [] and not os.path.exists(tmp_path / "pilot")


def test_report_labels_launches_states_the_guarantee_and_the_transport(tmp_path):
    import adp.github_source as GS_
    rep = go(tmp_path, Net())
    assert rep["budget_guarantee"] == list(GS_.BUDGET_CONTRACT) and "UNVERIFIED" in " ".join(rep["budget_guarantee"])
    assert "launches" in rep["requests"]["counting_basis"] and "not observed hops" in rep["requests"]["counting_basis"]
    assert "gateway" in rep["transport"]["note"] and "actual host is the gateway" in rep["transport"]["note"]
    text = all_text(tmp_path / "pilot")
    assert '"logical_endpoint"' in text and "gh via Kiro gateway (actual host is the gateway)" in text
    assert "budget contract: gh api launches: capped by the caller per command" in open(tmp_path / "pilot" / "out" / "pilot1-report.md").read()


def _failed_plan():
    return {"source_completeness": {"required": [{"source_id": s, "status": "FAILED", "scope": "INCOMPLETE"} for s in P.PILOT_SOURCES], "auxiliary": []}}


def test_judge_names_the_launch_cap_only_when_the_cap_was_the_reason():
    class Rec:
        stop = None
        events = [{"status": 200, "next_link": False}] * 4 + [{"status": 200, "next_link": True}]  # the cap is used up and a next page is pending
    plan = _failed_plan()
    assert P._judge(Rec, None, plan, 10, 0, "", [], 5) == ("INCOMPLETE", "LAUNCH_CAP_REACHED")
    assert P._judge(Rec, None, plan, 10, 0, "", [], 9) == ("STOPPED", "SOURCE_FAILED_OR_INVALID_RESPONSE")
    assert P._judge(Rec, None, plan, 10, 0, "", [], 5)[1] != "BUDGET_EXHAUSTED"


def test_judge_does_not_blame_the_launch_cap_for_another_incomplete_collection():
    class Rec:
        stop = None
        events = [{"status": 200, "next_link": False}] * 5  # the cap is used up but nothing is pending: the failure has another cause
    assert P._judge(Rec, None, _failed_plan(), 10, 0, "", [], 5) == ("STOPPED", "SOURCE_FAILED_OR_INVALID_RESPONSE")
    Rec.events = [{"status": 200, "next_link": False}] * 2  # cap not reached
    assert P._judge(Rec, None, _failed_plan(), 10, 0, "", [], 5) == ("STOPPED", "SOURCE_FAILED_OR_INVALID_RESPONSE")


def test_judge_names_a_recorded_launch_cap_refusal():
    class Rec:
        stop = None
        events = [{"status": 200, "next_link": False}] * 5
    plan = _failed_plan()
    plan["source_completeness"]["required"][0]["reason"] = "ENDPOINT_NOT_ALLOWED/LAUNCH_CAP_REACHED"
    assert P._judge(Rec, None, plan, 10, 0, "", [], 5) == ("INCOMPLETE", "LAUNCH_CAP_REACHED")
    assert P._judge(Rec, None, _failed_plan(), 10, 0, "ENDPOINT_NOT_ALLOWED/LAUNCH_CAP_REACHED", [], 5) == ("STOPPED", "SOURCE_FAILED_OR_INVALID_RESPONSE (secondary: LAUNCH_CAP_REACHED)")


def test_the_budget_contract_is_stated_without_a_hard_bound_claim():
    import adp.github_source as GS_
    g = GS_.BUDGET_GUARANTEE
    for needle in ("gh api launches: capped by the caller per command", "intended source requests: one per launch", "observed client\u2192gateway hops", "GH_DEBUG request lines",
                   "HTTP request stop threshold: the request budget of the run (Pilot 1: 10; Pilot 2 proposal: 20)", "REDIRECT_OBSERVED", "automatic retry: none by the wrapper/client", "gh 2.95.0 showed no retry in local probes", "gateway-internal traffic: UNVERIFIED and not counted", "local telemetry ping (curl POST to 127.0.0.1:8083 per gh launch) is not a source request and is not counted",
                   "strict hard upper bound on HTTP requests is NOT guaranteed"):
        assert needle in g, needle
    assert "holds unless" not in g and "round trips" not in g and "is guaranteed" not in g


def test_a_second_open_run_on_a_blocked_state_is_still_refused(tmp_path):
    go(tmp_path, Net(script={1: (403, dict(HOSTILE), GH_403)}))
    root = str(tmp_path / "pilot" / "kiro-pilot1-state")
    st = read_json(os.path.join(root, "kiro-run-state.json"))
    with pytest.raises(KNS.RunStopped) as e:
        KNS.open_run(root, st["source_id"], st["budget_id"], 10, NOW_FIXED)
    assert "HTTP 403" in str(e.value)


NOW_FIXED = datetime(2026, 12, 18, tzinfo=timezone.utc)


def test_a_rerun_requires_previous_dir_and_approval_ref_on_the_command_line(tmp_path):
    with pytest.raises(SystemExit):
        P.main([str(tmp_path / "p"), "--expect-head", HEAD, "--confirm-pilot1"])
    with pytest.raises(SystemExit):
        P.main([str(tmp_path / "p"), "--expect-head", HEAD, "--confirm-pilot1", "--previous-pilot-dir", str(tmp_path / "o")])
    assert not os.path.exists(tmp_path / "p")


@pytest.mark.parametrize("ref", ["", "   ", "x" * 201, "see " + TOKEN, "a\nb"])
def test_a_rerun_without_a_valid_approval_ref_is_refused_before_any_request(tmp_path, ref):
    old = _old_pilot(tmp_path, {"content-type": "application/json", "retry-after": "1"})
    net = Net()
    with pytest.raises(P.PilotRefused) as e:
        P.run_pilot(REPO, str(tmp_path / "new"), HEAD, gh_runner=GhNet(net), git=fake_git(), clone=fake_clone, env={}, previous_pilot_dir=old, approval_ref=ref)
    assert e.value.code in ("APPROVAL_REF_REQUIRED", "APPROVAL_REF_INVALID") and net.calls == [] and not os.path.exists(tmp_path / "new")


def test_a_rerun_naming_no_previous_dir_is_refused(tmp_path):
    with pytest.raises(P.PilotRefused) as e:
        P.run_pilot(REPO, str(tmp_path / "new"), HEAD, gh_runner=GhNet(Net()), git=fake_git(), clone=fake_clone, env={}, approval_ref="REF-1")
    assert e.value.code == "PREVIOUS_PILOT_REQUIRED"


def test_a_rerun_before_the_retry_after_or_reset_is_refused(tmp_path):
    old = _old_pilot(tmp_path, {"content-type": "application/json", "retry-after": "86400"})  # one day from now
    net = Net()
    with pytest.raises(P.PilotRefused) as e:
        P.run_pilot(REPO, str(tmp_path / "new"), HEAD, gh_runner=GhNet(net), git=fake_git(), clone=fake_clone, env={}, previous_pilot_dir=old, approval_ref="REF-1")
    assert e.value.code == "PREVIOUS_STOP_NOT_RELEASED" and net.calls == []
    reset = _old_pilot(tmp_path, {"content-type": "application/json", "x-ratelimit-reset": str(int(_next_day().timestamp()) + 86400)}, name="old2")
    with pytest.raises(P.PilotRefused) as e:
        P.check_rerun(reset, "REF-1", str(tmp_path / "new"), _next_day())
    assert e.value.code == "PREVIOUS_STOP_NOT_RELEASED"


def test_a_rerun_on_the_utc_day_of_an_unknown_resume_stop_is_refused_and_allowed_the_next_day(tmp_path):
    old = _old_pilot(tmp_path)  # no Retry-After and no reset: resume unknown
    assert read_json(os.path.join(old, "kiro-pilot1-state", "kiro-run-state.json"))["block"]["resume_at_epoch"] is None
    with pytest.raises(P.PilotRefused) as e:
        P.check_rerun(old, "REF-1", str(tmp_path / "new"), datetime.now(timezone.utc))
    assert e.value.code == "PREVIOUS_STOP_NOT_RELEASED"
    rec = P.check_rerun(old, "REF-1", str(tmp_path / "new"), _next_day())
    assert rec["approval_ref"] == "REF-1" and rec["previous_state_modified"] is False and rec["previous_stop_code"] == "HTTP_403"


def test_a_released_rerun_records_the_approval_ref_and_leaves_the_old_state_byte_identical(tmp_path):
    old = _old_pilot(tmp_path, {"content-type": "application/json", "retry-after": "60"})
    before = _tree_digest(old)
    future = _next_day()
    rep = P.run_pilot(REPO, str(tmp_path / "new"), HEAD, gh_runner=GhNet(Net()), git=fake_git(), clone=fake_clone, env={}, previous_pilot_dir=old, approval_ref="APPROVAL-42",
                      clock=lambda: future)
    assert rep["rerun"]["approval_ref"] == "APPROVAL-42" and rep["status"] == "COMPLETE"
    assert "APPROVAL-42" in (tmp_path / "new" / "out" / "pilot1-report.md").read_text()
    assert _tree_digest(old) == before


def test_a_rerun_cannot_reuse_or_nest_with_the_previous_dir(tmp_path):
    old = _old_pilot(tmp_path, {"content-type": "application/json", "retry-after": "1"})
    for new in (old, os.path.join(old, "sub"), str(tmp_path)):
        with pytest.raises(P.PilotRefused) as e:
            P.check_rerun(old, "REF-1", new, _next_day())
        assert e.value.code == "PREVIOUS_PILOT_SAME_DIR"


def test_an_unreadable_or_unstopped_previous_state_is_refused(tmp_path):
    (tmp_path / "empty").mkdir()
    with pytest.raises(P.PilotRefused) as e:
        P.check_rerun(str(tmp_path / "empty"), "REF-1", str(tmp_path / "new"), _next_day())
    assert e.value.code == "PREVIOUS_STATE_UNREADABLE"
    done = go(tmp_path, Net())
    assert done["status"] == "COMPLETE"
    with pytest.raises(P.PilotRefused) as e:
        P.check_rerun(str(tmp_path / "pilot"), "REF-1", str(tmp_path / "new"), _next_day())
    assert e.value.code == "PREVIOUS_NOT_STOPPED"


def test_run_pilot_itself_requires_the_previous_dir_and_the_approval_ref(tmp_path):
    for kw, code in (({}, "PREVIOUS_PILOT_REQUIRED"), ({"previous_pilot_dir": _prev_fixture()}, "APPROVAL_REF_REQUIRED"),
                     ({"previous_pilot_dir": _prev_fixture(), "approval_ref": None}, "APPROVAL_REF_REQUIRED")):
        net = Net()
        with pytest.raises(P.PilotRefused) as e:
            P.run_pilot(REPO, str(tmp_path / "new"), HEAD, gh_runner=GhNet(net), git=fake_git(), clone=fake_clone, env={}, **kw)
        assert e.value.code == code and net.calls == [] and not os.path.exists(tmp_path / "new")


def test_the_previous_dir_given_as_symlink_trailing_slash_or_relative_path_is_refused(tmp_path, monkeypatch):
    old = _old_pilot(tmp_path, {"content-type": "application/json", "retry-after": "1"})
    new = os.path.join(old, "sub")
    link = tmp_path / "link"
    os.symlink(old, link)
    for prev, nw in ((str(link), old), (old, str(link)), (str(link), os.path.join(str(link), "sub")), (old + os.sep, old), (old, old + os.sep + "."),
                     (str(link) + os.sep, new)):
        with pytest.raises(P.PilotRefused) as e:
            P.check_rerun(prev, "REF-1", nw, _next_day())
        assert e.value.code == "PREVIOUS_PILOT_SAME_DIR"
    monkeypatch.chdir(tmp_path)
    for prev, nw in (("old", old), (old, "old"), ("./old/", "old/sub"), ("link", "old")):
        with pytest.raises(P.PilotRefused) as e:
            P.check_rerun(prev, "REF-1", nw, _next_day())
        assert e.value.code == "PREVIOUS_PILOT_SAME_DIR"
    net = Net()
    with pytest.raises(P.PilotRefused) as e:
        P.run_pilot(REPO, old, HEAD, gh_runner=GhNet(net), git=fake_git(), clone=fake_clone, env={}, previous_pilot_dir=str(link), approval_ref="REF-1",
                    clock=_next_day)
    assert e.value.code == "PREVIOUS_PILOT_SAME_DIR" and net.calls == []



def _old_redirect_pilot(tmp_path, name="oldr"):
    d = tmp_path / name / "kiro-pilot1-state"
    d.mkdir(parents=True)
    st = {"block": {"code": "REDIRECT_OBSERVED", "blocked_at": "2026-12-01T00:00:00Z", "resume_at_epoch": None,
                    "redirect": {"http_status": 302, "target": "https://x/y", "classification": "CROSS_HOST"}}}
    (d / "kiro-run-state.json").write_text(json.dumps(st))
    return str(tmp_path / name)


def test_a_rerun_after_a_redirect_stop_needs_approval_ref_and_a_change_note(tmp_path):
    old = _old_redirect_pilot(tmp_path)
    before = _tree_digest(old)
    for note in (None, "", "  ", "x" * 501, "see " + TOKEN, "a\nb"):
        with pytest.raises(P.PilotRefused) as e:
            P.check_rerun(old, "REF-1", str(tmp_path / "new"), NOW_FIXED, note)
        assert e.value.code in ("CHANGE_NOTE_REQUIRED", "CHANGE_NOTE_INVALID")
    with pytest.raises(P.PilotRefused) as e:
        P.check_rerun(old, "", str(tmp_path / "new"), NOW_FIXED, "fixed the cause")
    assert e.value.code == "APPROVAL_REF_REQUIRED"
    with pytest.raises(P.PilotRefused) as e:
        P.check_rerun(old, "REF-1", old, NOW_FIXED, "fixed the cause")  # a mere same directory is no way around it
    assert e.value.code == "PREVIOUS_PILOT_SAME_DIR"
    rec = P.check_rerun(old, "REF-1", str(tmp_path / "new"), NOW_FIXED, "fixed the cause")
    assert rec["previous_stop_code"] == "REDIRECT_OBSERVED" and rec["change_note"] == "fixed the cause" and rec["previous_state_modified"] is False
    assert _tree_digest(old) == before


def test_a_http_stop_rerun_does_not_need_a_change_note(tmp_path):
    old = _old_pilot(tmp_path)
    assert P.check_rerun(old, "REF-1", str(tmp_path / "new"), _next_day())["change_note"] is None
