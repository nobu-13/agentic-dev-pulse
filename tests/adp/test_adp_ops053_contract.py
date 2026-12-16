"""WP-OPS-05.3 contract tests: no failure Issue instruction, READ_ONLY_POLICY wording, write-path pinning.
Synthetic only. No network."""
import json
import re
import subprocess
from pathlib import Path

import pytest

from adp import adapters as A
from adp import delivery as D
from adp import oplog as O
from adp import trust as T

ROOT = Path(__file__).resolve().parents[2]
ST = ROOT / "docs" / "ops" / "scheduled-tasks"
DOCS = ["run-prompt.md", "aidlc.json", "kiro.json", "README.md"]
SRC = ROOT / "src" / "adp"


def _text(name):
    return (ST / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("name", DOCS)
def test_no_instruction_to_open_a_failure_issue(name):
    t = _text(name)
    assert "failure Issue" not in t and "failure Issues" not in t
    for m in re.finditer(r"(?i)\b(open|create|post|file)s?\b[^.\n]{0,30}\bissue\b", t):
        window = t[max(0, m.start() - 20):m.start()].lower()
        assert re.search(r"\b(never|no|not)\b", window) or "by hand" in t[m.start():m.start() + 120], m.group(0)


@pytest.mark.parametrize("name", ["run-prompt.md", "aidlc.json", "kiro.json"])
def test_read_only_policy_and_limits_are_stated(name):
    t = _text(name)
    assert "READ_ONLY_POLICY" in t and "not a platform permission" in t
    assert "READ_ONLY_PERMISSION cannot be guaranteed" in t
    assert "not proof that no remote write happened" in t
    assert "failure-report.md" in t and "render_failure_issue" in t


def test_readme_states_policy_not_permission():
    t = _text("README.md")
    assert "READ_ONLY_POLICY" in t and "not a platform permission" in t and "not proof that no remote write happened" in t


def test_contract_check_passes_on_the_real_documents():
    assert T.check_contract_documents(str(ROOT)) == []


@pytest.mark.parametrize("pkg", ["aidlc", "kiro"])
def test_definitions_stay_inert_and_caps_kept(pkg):
    d = json.loads(_text(pkg + ".json"))
    assert d["status"] == "NOT_REGISTERED" and d["enabled"] is False
    assert d["session"]["session_cap"] == 3 and d["delivery"]["mode_default"] == "DRY_RUN"
    assert d["read_only_policy"]["name"] == "READ_ONLY_POLICY"
    assert d["failure_logging"]["opens_issue"] is False
    assert d["failure_logging"]["renderer"] == "adp.oplog.render_failure_issue"
    assert len(d["steps"]) == 17


def test_failure_report_still_renders_and_makes_no_network_call(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("no process or network call allowed")
    monkeypatch.setattr(subprocess, "run", boom)
    title, body = O.render_failure_issue({"package": "syn", "outcome": "COLLECTION_FAILED", "synthetic": True,
                                          "failure_code": "COLLECTION_FAILED"})
    assert title and body


# ------------------------------------------------------------ enforcement in application code
class Rec:
    def __init__(self):
        self.calls = []

    def __call__(self, args):
        self.calls.append(list(args))
        return 0, b"{}", b""


@pytest.mark.parametrize("args", [
    ["gh", "api", "--method", "POST", "repos/o/r/issues"],
    ["gh", "api", "-X", "PUT", "repos/o/r/contents/x"],
    ["gh", "api", "--method=DELETE", "repos/o/r/git/refs/heads/x"],
    ["gh", "api", "--method", "GET", "-f", "a=b", "repos/o/r"],
    ["gh", "api", "--method"],
    ["git", "push", "origin", "main"],
    ["gh", "api", "-XPOST", "repos/o/r"],
    ["gh", "api", "-XPUT", "repos/o/r"],
    ["gh", "api", "-fa=b", "repos/o/r"],
    ["gh", "api", "-Fa=b", "repos/o/r"],
    ["gh", "api", "-ifa=b", "repos/o/r"],
    ["gh", "api", "--field=a=b", "repos/o/r"],
    ["gh", "api", "--raw-field=a=b", "repos/o/r"],
    ["gh", "api", "--input=f", "repos/o/r"],
    ["gh", "api", "--method", "post", "repos/o/r"],
    ["gh", "api", "-X"],
    ["gh", "api", "repos/o/r", "--method=PATCH"],
])
def test_guard_refuses_writes(args):
    rec = Rec()
    with pytest.raises(A.AdapterError):
        A.read_only_runner(rec)(args)
    assert rec.calls == []
    with pytest.raises(A.AdapterError):
        T.assert_read_only_args(args)


@pytest.mark.parametrize("args", [
    ["gh", "api", "repos/o/r"],
    ["gh", "api", "-XGET", "repos/o/r"],
    ["gh", "api", "-X", "get", "repos/o/r"],
    ["gh", "api", "--method=GET", "-H", "Accept: x", "repos/o/r"],
    ["gh", "api", "-i", "--paginate", "repos/o/r"],
])
def test_guard_allows_read_forms(args):
    assert A.assert_read_only_args(args) == args


def test_guard_allows_get_and_ghapiclient_only_issues_get():
    rec = Rec()
    A.read_only_runner(rec)(["gh", "api", "--method", "GET", "repos/o/r"])
    assert len(rec.calls) == 1
    c = A.GhApiClient(runner=rec)
    c.get("repos/o/r")
    assert rec.calls[-1][:4] == ["gh", "api", "--method", "GET"]
    # a runner that tries to smuggle a write is refused even when injected
    bad = A.GhApiClient(runner=lambda args: (0, b"{}", b""))
    bad.runner = A.read_only_runner(lambda args: (0, b"", b""))
    with pytest.raises(A.AdapterError):
        bad.runner(["gh", "api", "--method", "POST", "x"])


def test_ghapiremote_dry_run_never_writes():
    for env, enabled in (({}, False), ({}, True), ({D.WRITE_ENV: "1"}, True)):
        rec = Rec()
        g = D.GhApiRemote("example-org/example-repo", rec, enabled=enabled, env=env)
        for call in (lambda: g.write_branch("b", {"p": b"x"}),
                     lambda: g._call("PUT", "contents/x", {}, write=True),
                     lambda: g.create_pr("b", "t", "body")):
            with pytest.raises(D.DeliveryError):
                call()
        assert rec.calls == []


def test_only_known_write_method_literals_exist_in_src():
    pat = re.compile(r"""["'](POST|PUT|PATCH|DELETE)["']""")
    found = {}
    for p in sorted(SRC.glob("*.py")):
        for n, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if pat.search(line):
                found.setdefault(p.name, []).append(n)
    assert set(found) == {"delivery.py"}, found
    assert len(found["delivery.py"]) == 3, found  # git/refs POST, contents PUT, pulls POST (all write=True)
    text = (SRC / "delivery.py").read_text(encoding="utf-8")
    for line in text.splitlines():
        if pat.search(line):
            assert "write=True" in line, line


@pytest.mark.parametrize("name", ["run-prompt.md", "aidlc.json", "kiro.json", "README.md"])
def test_execute_is_documented_as_a_draft_pr_behind_the_delivery_gate(name):
    t = _text(name)
    assert "DELIVERY_GATE_BLOCKED" in t and "DRY_RUN" in t and "Draft" in t
    assert "WRITE_CONDITIONS_MET" not in t.replace("`WRITE_CONDITIONS_MET`", "")  # the old Write Gate verdict is not the contract any more
