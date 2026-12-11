"""scripts/backfill_batch.py (WP6 batch helper). SYNTHETIC snapshot and a fake CLI: no network, no model, no real analysis."""
import json
import os
import shutil
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "src"))
import backfill_batch as BB  # noqa: E402
from adp import backfill as BF  # noqa: E402
from adp import inventory as INV  # noqa: E402
from adp.util import parse_iso, read_json, sha256_bytes, sha256_text, write_json  # noqa: E402

NOW = parse_iso("2026-12-01T00:00:00Z")
LINES = ["## v", "line a", "line b"]
SEC = sha256_text("\n".join(LINES[1:]))


def ver(name, n, cls="FORMAL_RELEASE", published="2026-01-01T00:00:00Z", state="SECTION_FOUND"):
    sec = {"first_line": 1, "last_line": 3, "nonblank_lines": 2, "bullets": 2, "feature_bullets": 0, "breaking_marker": False,
           "section_sha256": SEC} if state == "SECTION_FOUND" else None
    return {"version": name, "normalized_version": name.lstrip("v"), "classification": cls, "classification_reason": "x", "access": "OBTAINABLE",
            "has_release": cls == "FORMAL_RELEASE", "has_tag": True, "commit_sha": "%040x" % n, "published_at": published,
            "published_at_source": "RELEASE_METADATA", "release_url": "https://github.com/o/r/releases/tag/" + name, "duplicate_of": [],
            "changelog": {"state": state, "reason": None, "file_sha256": "%064x" % (n + 99)}, "section": sec}


def make_snapshot():
    vs = [ver("v0.1.0", 1, state="NO_SECTION"), ver("v1.0.0", 2, published="2026-02-01T00:00:00Z"),
          ver("v1.1.0", 3, published="2026-03-01T00:00:00Z"), ver("v1.2.0", 4, published="2026-04-01T00:00:00Z"),
          ver("v1.3.0", 5, published="2026-05-01T00:00:00Z"), ver("v1.4.0", 6, published="2026-06-01T00:00:00Z"),
          ver("v1.4.1-preview.1", 7, cls="PRERELEASE"),
          ver("v0.9.0", 8, cls="TAG_ONLY_FORMAL_CANDIDATE", published=None), ver("v0.9.1", 9, cls="TAG_ONLY_FORMAL_CANDIDATE", published=None)]
    return {"schema_version": INV.SCHEMA, "repo": "awslabs/aidlc-workflows", "fetched_at": "2026-11-30T00:00:00Z", "status": "COMPLETE", "versions": vs}


class FakeCli:
    """Records every call and fakes only what needs a network, a model or the heavy engine. The backfill state code is the real one."""

    def __init__(self, ctx, snapshot):
        self.ctx, self.snapshot, self.calls = ctx, snapshot, []
        self.check = {}      # ws basename -> agent-check payload override
        self.fail = {}       # command name -> Result
        self.ingest_summary = {"gate_verdict": "REVIEW", "gate_reason_codes": ["X"], "accepted": ["u"]}
        self.by = {v["version"]: v for v in snapshot["versions"]}

    def __call__(self, args):
        self.calls.append(list(args))
        cmd = args[0]
        if cmd in self.fail:
            return self.fail[cmd]
        arg = lambda f: args[args.index(f) + 1]  # noqa: E731
        if cmd == "backfill-run":
            r = BF.process_batch(arg("--work-dir"), self.snapshot, NOW, int(arg("--batch-size")),
                                 versions=[args[i + 1] for i, x in enumerate(args) if x == "--version"], snapshot_sha256=None)
            return BB.Result(0, "backfill-run processed=%d" % len(r["processed"]))
        if cmd == "analyze-prepare":
            uid, out = arg("--select"), arg("--out")
            v = uid.split("-", 2)[2]
            commit = self.by[v]["commit_sha"]
            b = {"provenance": {"pin_status": "PINNED", "tag_commit_sha": commit},
                 "changelog_section": {"commit_sha": commit, "truncated": False, "unanalyzed_ranges": [],
                                       "chunks": [{"lines": [{"text": t} for t in LINES]}]}}
            os.makedirs(os.path.join(out, "analysis-input"), exist_ok=True)
            write_json(os.path.join(out, "analysis-input", uid + ".json"), b)
            return BB.Result(0, "package=aidlc state=COMPLETE selected=%s" % uid)
        if cmd == "dual-prepare":
            out = arg("--out")
            uid = os.listdir(os.path.join(out, "analysis-input"))[0][:-5]
            runs = {r: {"run_id": "run-%s" % r.lower(), "status": "PLANNED"} for r in ("A", "B")}
            runs["INTEGRATION"] = {"run_id": "run-int", "status": "PLANNED"}
            write_json(os.path.join(out, "dual-run-manifest.json"), {"runs": runs, "updates": {uid: {}}})
            return BB.Result(0, "dual-prepare")
        if cmd == "dual-workspace":
            out, root = arg("--out"), arg("--root")
            uid = os.listdir(os.path.join(out, "analysis-input"))[0][:-5]
            for role in (("A", "B") if arg("--stage") == "agents" else ("INTEGRATION",)):
                d = os.path.join(root, BB.ROLE_DIR[role])
                os.makedirs(os.path.join(d, "output"))
                write_json(os.path.join(d, "WORKSPACE.json"), {"role": role, "updates": [uid], "files": {"INSTRUCTIONS.md": "x"}})
                shutil.copyfile(self.ctx.instructions_path, os.path.join(d, "INSTRUCTIONS.md"))
            return BB.Result(0, "ws")
        if cmd == "agent-check":
            key = os.path.basename(arg("--workspace"))
            uid = read_json(os.path.join(arg("--workspace"), "WORKSPACE.json"))["updates"][0]
            payload = self.check.get(key) or {"ok": True, "updates": {uid: {"errors": [], "warnings": ["SEMANTIC_PARITY: 1 x"],
                                                                         "coverage": {"minor": 0}}}}
            return BB.Result(0, json.dumps(payload))
        if cmd == "dual-collect":
            out, role = arg("--out"), arg("--role")
            m = read_json(os.path.join(out, "dual-run-manifest.json"))
            m["collected_" + role] = True
            write_json(os.path.join(out, "dual-run-manifest.json"), m)
            return BB.Result(0, "collected")
        if cmd == "dual-register-run":
            out, role = arg("--out"), arg("--role")
            m = read_json(os.path.join(out, "dual-run-manifest.json"))
            uid = list(m["updates"])[0]
            m["runs"][role].update(status="COMPLETED", session_ref=arg("--session-ref"), outputs={uid: {"output_sha256": "h"}})
            write_json(os.path.join(out, "dual-run-manifest.json"), m)
            return BB.Result(0, "registered")
        if cmd == "dual-integration-prepare":
            out = arg("--out")
            uid = list(read_json(os.path.join(out, "dual-run-manifest.json"))["updates"])[0]
            os.makedirs(os.path.join(out, "integration-input"), exist_ok=True)
            write_json(os.path.join(out, "integration-input", uid + ".json"), {})
            return BB.Result(0, "READY")
        if cmd == "dual-ingest":
            write_json(os.path.join(arg("--out"), "ingest-summary.json"), self.ingest_summary)
            os.makedirs(os.path.join(arg("--out"), "run"), exist_ok=True)
            return BB.Result(0 if self.ingest_summary["gate_verdict"] != "BLOCK" else 1, "package=aidlc")
        if cmd == "deliver":
            return BB.Result(0, "delivery=DRY_RUN_OK")
        if cmd == "backfill-complete":
            st = BF.load_state(arg("--work-dir"))
            for _, it in st["items"].items():
                if it["version"] == arg("--version"):
                    it.update(status="DONE", candidate={"kind": "ANALYZED", "out_dir": arg("--out")})
                    it["agent_seconds"] = args[args.index("--agent-seconds") + 1] if "--agent-seconds" in args else None
            BF.save_state(arg("--work-dir"), st)
            return BB.Result(0, "backfill-complete")
        if cmd == "backfill-status":
            return BB.Result(0, "{}")
        raise AssertionError("unexpected command %s" % cmd)

    def names(self):
        return [c[0] for c in self.calls]


@pytest.fixture
def env(tmp_path):
    wr = tmp_path / "wr"
    snap = make_snapshot()
    os.makedirs(wr / "inventory")
    write_json(str(wr / "inventory" / "aidlc-inventory-snapshot.json"), snap)
    h = sha256_bytes(open(str(wr / "inventory" / "aidlc-inventory-snapshot.json"), "rb").read())
    BF.init_state(str(wr / "backfill"), snap, NOW, h)
    ctx = BB.Ctx(str(wr), now=lambda: NOW, log=lambda m: None)
    ctx.progress_committed = str(tmp_path / "docs" / "PROGRESS.md")
    ctx.instructions_path = str(tmp_path / "instructions.md")
    with open(ctx.instructions_path, "w") as f:
        f.write("instructions v1\n")
    cli = FakeCli(ctx, snap)
    ctx.cli = cli
    return ctx, cli, snap


def run(ctx, *argv):
    return BB.main(list(argv), ctx=ctx)


def put_output(ws, uid):
    write_json(os.path.join(ws, "output", uid + ".json"), {"x": 1})


def item(ctx, version):
    return [i for i in BF.load_state(ctx.bf)["items"].values() if i["version"] == version][0]


def test_order_is_formal_newest_first_then_tag_only_and_skips_metadata_only(env):
    ctx, _, snap = env
    st = BF.load_state(ctx.bf)
    assert BB.order_targets(snap, st) == ["v1.4.0", "v1.3.0", "v1.2.0", "v1.1.0", "v1.0.0", "v0.9.1", "v0.9.0"]
    st["items"] = {k: dict(i, status="DONE") if i["version"] == "v1.4.0" else i for k, i in st["items"].items()}
    assert BB.order_targets(snap, st)[0] == "v1.3.0"


def test_batch_is_at_most_three_versions(env):
    ctx, _, _ = env
    assert run(ctx, "prepare", "--batch-size", "4") == 2
    assert run(ctx, "prepare", "--version", "v1.4.0", "--version", "v1.3.0", "--version", "v1.2.0", "--version", "v1.1.0") == 2
    assert batch_nums(ctx) == []


def batch_nums(ctx):
    return BB.batch_numbers(ctx)


def test_prepare_writes_manifest_prompts_and_preparation(env):
    ctx, cli, _ = env
    assert run(ctx, "prepare") == 0
    man = read_json(ctx.manifest_path(1))
    assert man["order"] == ["v1.4.0", "v1.3.0", "v1.2.0"]
    e = man["versions"]["v1.4.0"]
    assert e["status"] == "AGENTS_READY" and e["uid"] == "aidlc-release-v1.4.0"
    roles = {r["role"]: r for r in e["runs"]}
    assert set(roles) == {"A", "B"} and roles["A"]["run_id"] == "run-a" and roles["A"]["ws"].endswith("v1.4.0/workspace/agent-A")
    prompt = open(roles["B"]["prompt"], encoding="utf-8").read()
    assert roles["B"]["ws"] in prompt and "Agent B" in prompt and '{"run_id": "run-b", "role": "B"}' in prompt and "{" in prompt and "{role}" not in prompt
    assert item(ctx, "v1.4.0")["status"] == "PREPARED" and item(ctx, "v1.1.0")["status"] == "PENDING"
    assert cli.calls[0][0] == "backfill-run" and "--batch-size" in cli.calls[0]
    # a second call reuses the batch and calls no analysis step again
    n = len(cli.calls)
    assert run(ctx, "prepare", "--batch", "1") == 0
    assert [c[0] for c in cli.calls[n:]] == []
    # a new call opens batch 2 with the next three
    assert run(ctx, "prepare") == 0
    assert read_json(ctx.manifest_path(2))["order"] == ["v1.1.0", "v1.0.0", "v0.9.1"]


def test_prepare_fails_one_version_on_pinned_commit_mismatch_and_continues(env):
    ctx, cli, _ = env
    orig = cli.__call__

    def bad(args):
        r = orig(args)
        if args[0] == "analyze-prepare" and args[args.index("--select") + 1].endswith("v1.3.0"):
            p = os.path.join(args[args.index("--out") + 1], "analysis-input", "aidlc-release-v1.3.0.json")
            b = read_json(p)
            b["provenance"]["tag_commit_sha"] = "f" * 40
            write_json(p, b)
        return r
    ctx.cli = bad
    assert run(ctx, "prepare") == 1
    assert item(ctx, "v1.3.0")["status"] == "FAILED" and "PINNED_COMMIT_MISMATCH" in item(ctx, "v1.3.0")["error"]
    man = read_json(ctx.manifest_path(1))
    assert man["versions"]["v1.3.0"]["status"] == "FAILED" and man["versions"]["v1.2.0"]["status"] == "AGENTS_READY"


def test_collection_failure_and_bundle_inconsistency_fail_the_version(env):
    ctx, cli, _ = env
    cli.fail["analyze-prepare"] = BB.Result(2, "", "package=aidlc state=COLLECTION_FAILED reason_code=HTTP_403")
    assert run(ctx, "prepare", "--version", "v1.4.0") == 1
    assert "COLLECTION_FAILED" in item(ctx, "v1.4.0")["error"]
    cli.fail.clear()
    # truncated bundle
    orig = cli.__call__

    def trunc(args):
        r = orig(args)
        if args[0] == "analyze-prepare":
            p = os.path.join(args[args.index("--out") + 1], "analysis-input", args[args.index("--select") + 1] + ".json")
            b = read_json(p)
            b["changelog_section"]["truncated"] = True
            write_json(p, b)
        return r
    ctx.cli = trunc
    assert run(ctx, "prepare", "--version", "v1.3.0") == 1
    assert "BUNDLE_INCONSISTENT" in item(ctx, "v1.3.0")["error"]


def test_snapshot_change_stops_everything(env):
    ctx, cli, snap = env
    snap["versions"][0]["published_at"] = "2030-01-01T00:00:00Z"
    write_json(ctx.snapshot, snap)
    assert run(ctx, "prepare") == 3
    assert cli.calls == [] and all(i["status"] == "PENDING" for i in BF.load_state(ctx.bf)["items"].values())


def test_done_version_is_not_prepared_again(env):
    ctx, cli, _ = env
    st = BF.load_state(ctx.bf)
    for i in st["items"].values():
        if i["version"] == "v1.4.0":
            i["status"] = "DONE"
    BF.save_state(ctx.bf, st)
    assert run(ctx, "prepare") == 0
    assert "v1.4.0" not in read_json(ctx.manifest_path(1))["versions"]
    assert run(ctx, "prepare", "--version", "v1.4.0") == 2


def ready(ctx, versions=("v1.4.0",)):
    assert run(ctx, "prepare", *sum([["--version", v] for v in versions], [])) == 0


def test_integrate_waits_then_collects_registers_and_renders_the_prompt(env):
    ctx, cli, _ = env
    ready(ctx)
    uid = "aidlc-release-v1.4.0"
    root = os.path.join(ctx.vdir("v1.4.0"), "workspace")
    assert run(ctx, "integrate") == 1
    assert "dual-collect" not in cli.names()
    put_output(os.path.join(root, "agent-A"), uid)
    assert run(ctx, "integrate") == 1 and "dual-collect" in cli.names() and "dual-integration-prepare" not in cli.names()
    put_output(os.path.join(root, "agent-B"), uid)
    assert run(ctx, "integrate") == 0
    e = read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]
    assert e["status"] == "INTEGRATION_READY"
    r = [x for x in e["runs"] if x["role"] == "INTEGRATION"][0]
    assert r["run_id"] == "run-int" and r["ws"].endswith("workspace/integration")
    text = open(r["prompt"], encoding="utf-8").read()
    assert r["ws"] in text and "v1.4.0" in text and "{{" not in text and '"run_id": "run-int"' in text
    # registered with the session label, and A is not collected twice
    regs = [c for c in cli.calls if c[0] == "dual-register-run"]
    assert [c[c.index("--session-ref") + 1] for c in regs] == ["subagent_coder-A-v1.4.0", "subagent_coder-B-v1.4.0"]
    assert [c[c.index("--role") + 1] for c in cli.calls if c[0] == "dual-collect"] == ["A", "B"]


def test_integrate_agent_output_that_fails_check_needs_a_fix_and_changes_nothing(env):
    ctx, cli, _ = env
    ready(ctx)
    uid = "aidlc-release-v1.4.0"
    put_output(os.path.join(ctx.vdir("v1.4.0"), "workspace", "agent-A"), uid)
    cli.check["agent-A"] = {"ok": False, "updates": {uid: {"errors": ["bad"], "warnings": []}}}
    assert run(ctx, "integrate") == 1
    assert item(ctx, "v1.4.0")["status"] == "PREPARED" and "dual-collect" not in cli.names()


def test_collect_refusal_marks_failed_and_the_fail_flag_records_an_orchestrator_reason(env):
    ctx, cli, _ = env
    ready(ctx, ("v1.4.0", "v1.3.0"))
    uid = "aidlc-release-v1.4.0"
    put_output(os.path.join(ctx.vdir("v1.4.0"), "workspace", "agent-A"), uid)
    cli.fail["dual-collect"] = BB.Result(2, "", "audit: unknown file")
    run(ctx, "integrate", "--fail", "v1.3.0=Agent B reported a platform limit")
    assert "COLLECT_REFUSED" in item(ctx, "v1.4.0")["error"]
    assert item(ctx, "v1.3.0")["error"].startswith("ORCHESTRATOR_REPORTED: Agent B reported")
    assert item(ctx, "v1.3.0")["status"] == "FAILED"


def test_fail_flag_never_changes_a_done_item(env):
    ctx, _, _ = env
    ready(ctx)
    st = BF.load_state(ctx.bf)
    for i in st["items"].values():
        if i["version"] == "v1.4.0":
            i["status"] = "DONE"
    BF.save_state(ctx.bf, st)
    run(ctx, "integrate", "--fail", "v1.4.0=late report")
    assert item(ctx, "v1.4.0")["status"] == "DONE"


def to_integration_ready(ctx, version="v1.4.0"):
    ready(ctx, (version,))
    uid = "aidlc-release-" + version
    root = os.path.join(ctx.vdir(version), "workspace")
    put_output(os.path.join(root, "agent-A"), uid)
    put_output(os.path.join(root, "agent-B"), uid)
    assert run(ctx, "integrate") == 0
    return uid, root


def write_timings(ctx, version, **kw):
    write_json(os.path.join(ctx.vdir(version), "timings.json"), kw or {"A": 300, "B": 250, "INTEGRATION": 400})


def test_finish_waits_for_output_and_timings(env):
    ctx, cli, _ = env
    uid, root = to_integration_ready(ctx)
    assert run(ctx, "finish") == 1
    put_output(os.path.join(root, "integration"), uid)
    assert run(ctx, "finish") == 1 and "dual-ingest" not in cli.names()
    assert run(ctx, "finish", "--allow-no-timings") == 0
    assert item(ctx, "v1.4.0")["agent_seconds"] is None


def test_finish_completes_with_agent_seconds_and_writes_result(env):
    ctx, cli, _ = env
    uid, root = to_integration_ready(ctx)
    put_output(os.path.join(root, "integration"), uid)
    write_timings(ctx, "v1.4.0", A=300, B=250, INTEGRATION=400)
    assert run(ctx, "finish") == 0
    assert item(ctx, "v1.4.0")["status"] == "DONE" and item(ctx, "v1.4.0")["agent_seconds"] == "950"
    names = cli.names()
    assert names.index("dual-ingest") < names.index("deliver") < names.index("backfill-complete")
    res = read_json(os.path.join(ctx.vdir("v1.4.0"), "result.json"))
    assert res["outcome"] == "DONE" and res["gate_verdict"] == "REVIEW" and res["agent_seconds"] == 950
    assert read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]["status"] == "FINISHED"
    # a repeated call does nothing
    n = len(cli.calls)
    assert run(ctx, "finish") == 0 and len(cli.calls) == n


def test_agent_seconds_parsing(env):
    ctx, _, _ = env
    os.makedirs(ctx.vdir("v1.4.0"))
    assert BB.agent_seconds(ctx, "v1.4.0") == (None, None)
    write_timings(ctx, "v1.4.0", A=1, B=2, INTEGRATION=3, REVISION_1=4, credits={"value": 2.5, "source": "platform"})
    assert BB.agent_seconds(ctx, "v1.4.0") == (10, {"value": 2.5, "source": "platform"})
    write_timings(ctx, "v1.4.0", agent_seconds=77)
    assert BB.agent_seconds(ctx, "v1.4.0")[0] == 77
    write_timings(ctx, "v1.4.0", A=1, B="x", INTEGRATION=3)
    assert BB.agent_seconds(ctx, "v1.4.0")[0] is None


def test_gate_block_fails_the_version(env):
    ctx, cli, _ = env
    uid, root = to_integration_ready(ctx)
    put_output(os.path.join(root, "integration"), uid)
    write_timings(ctx, "v1.4.0")
    cli.ingest_summary = {"gate_verdict": "BLOCK", "gate_reason_codes": ["SERIOUS"], "accepted": []}
    assert run(ctx, "finish") == 1
    assert item(ctx, "v1.4.0")["status"] == "FAILED" and "GATE_BLOCK" in item(ctx, "v1.4.0")["error"]
    assert "backfill-complete" not in cli.names()


def test_delivery_refusal_fails_before_completing(env):
    ctx, cli, _ = env
    uid, root = to_integration_ready(ctx)
    put_output(os.path.join(root, "integration"), uid)
    write_timings(ctx, "v1.4.0")
    cli.fail["deliver"] = BB.Result(1, "", "refused")
    assert run(ctx, "finish") == 1
    assert "DELIVERY_DRY_RUN_REFUSED" in item(ctx, "v1.4.0")["error"] and "backfill-complete" not in cli.names()


VERB = ["VERBATIM_RUN_OVER_QUOTE_LIMIT: specific-changes-25 en repeats 222 consecutive source characters (limit 200): rewrite it in your own words",
        "VERBATIM_RUN_OVER_QUOTE_LIMIT: compatibility-4 en repeats 242 consecutive source characters (limit 200): rewrite it in your own words"]


def test_verbatim_warnings_prepare_a_revision_instead_of_completing_and_then_complete(env):
    ctx, cli, _ = env
    uid, root = to_integration_ready(ctx)
    iws = os.path.join(root, "integration")
    put_output(iws, uid)
    write_timings(ctx, "v1.4.0")
    cli.check["integration"] = {"ok": True, "updates": {uid: {"errors": [], "warnings": VERB, "coverage": {}}}}
    assert run(ctx, "finish") == 1
    assert "backfill-complete" not in cli.names() and item(ctx, "v1.4.0")["status"] == "PREPARED"
    e = read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]
    assert e["status"] == "REVISION_READY"
    rev = e["revisions"][0]
    assert rev["work"].endswith("work-rev1") and rev["ws"].endswith("workspace-rev1/integration")
    # ingest products are not copied, the first work dir is untouched
    assert not os.path.exists(os.path.join(rev["work"], "ingest-summary.json")) and os.path.exists(os.path.join(ctx.vdir("v1.4.0"), "work", "ingest-summary.json"))
    assert os.path.isfile(os.path.join(rev["work"], "analysis-input", uid + ".json"))
    req = open(os.path.join(rev["ws"], "REVISION_REQUEST.md"), encoding="utf-8").read()
    assert "| specific-changes-25 | en | 222 |" in req and "| compatibility-4 | en | 242 |" in req and "2 findings" in req
    wsj = read_json(os.path.join(rev["ws"], "WORKSPACE.json"))
    assert wsj["files"]["REVISION_REQUEST.md"] == sha256_text(req)
    assert os.path.isfile(os.path.join(rev["ws"], "output", uid + ".json"))
    prompt = open(rev["prompt"], encoding="utf-8").read()
    assert "REVISION" in prompt and "REVISION_REQUEST.md" in prompt and rev["ws"] in prompt and "Validate (the only way" in prompt
    # the agent finished the revision; no verbatim warning remains
    cli.check.pop("integration")
    cli.check["integration"] = {"ok": True, "updates": {uid: {"errors": [], "warnings": [], "coverage": {}}}}
    write_timings(ctx, "v1.4.0", A=300, B=250, INTEGRATION=400, REVISION_1=500)
    assert run(ctx, "finish") == 0
    regs = [c for c in cli.calls if c[0] == "dual-register-run" and "--revision" in c]
    assert len(regs) == 1 and regs[0][regs[0].index("--session-ref") + 1] == "subagent_coder-INTEGRATION-v1.4.0-rev1"
    done = [c for c in cli.calls if c[0] == "backfill-complete"][0]
    assert done[done.index("--out") + 1].endswith("work-rev1") and done[done.index("--agent-seconds") + 1] == "1450" and "--revision" not in done
    assert item(ctx, "v1.4.0")["status"] == "DONE"


def test_verbatim_warnings_remaining_after_the_revision_limit_need_a_decision(env):
    ctx, cli, _ = env
    uid, root = to_integration_ready(ctx)
    put_output(os.path.join(root, "integration"), uid)
    write_timings(ctx, "v1.4.0")
    cli.check["integration"] = {"ok": True, "updates": {uid: {"errors": [], "warnings": VERB, "coverage": {}}}}
    assert run(ctx, "finish") == 1
    assert run(ctx, "finish") == 1
    assert item(ctx, "v1.4.0")["status"] == "PREPARED"
    assert read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]["note"].startswith("verbatim findings remain")
    assert len(read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]["revisions"]) == 1


def test_revision_prompt_fails_loudly_when_the_template_moved():
    with pytest.raises(ValueError):
        BB.revision_prompt("something else", "u", "v1", 1)


def test_status_writes_progress_with_hash_resume_and_next_targets(env, tmp_path):
    ctx, cli, _ = env
    uid, root = to_integration_ready(ctx)
    assert run(ctx, "status") == 0
    for p in (os.path.join(ctx.wp6, "PROGRESS.md"), ctx.progress_committed):
        t = open(p, encoding="utf-8").read()
        assert BF.load_state(ctx.bf)["snapshot_sha256"] in t
        assert "Next targets (required order): v1.3.0, v1.2.0, v1.1.0" in t
        assert "Resume:" in t and "scripts/backfill_batch.py prepare" in t and "NOT_REUSED" in t
        assert "| v1.4.0 | FORMAL_RELEASE | STANDARD | PREPARED | 1 |" in t and "\u2014" not in t
    assert "backfill-status" in cli.names()


def test_progress_lists_the_history_of_failed_versions_and_says_when_nothing_is_left(env):
    ctx, cli, _ = env
    uid, root = to_integration_ready(ctx)
    man = read_json(ctx.manifest_path(1))
    man["versions"]["v1.4.0"]["failure_history"] = [{"failure": "COLLECTION_FAILED x", "fixed": "update id fixed"}]
    BB.write_json(ctx.manifest_path(1), man)
    assert run(ctx, "status") == 0
    t = open(os.path.join(ctx.wp6, "PROGRESS.md"), encoding="utf-8").read()
    assert "## History of failed or revised versions" in t and "v1.4.0 FAILED (batch 1): COLLECTION_FAILED x. Recovery: update id fixed" in t
    assert "nothing is left to resume" not in t


def test_metadata_builds_candidates_without_ai_and_never_publishes(env):
    ctx, cli, _ = env
    assert run(ctx, "metadata") in (0, 1)
    rep = read_json(os.path.join(ctx.wp6, "metadata", "report.json"))
    assert rep["analysis"] == "NONE" and [c["version"] for c in rep["candidates"]] == ["v0.1.0"]
    c = rep["candidates"][0]
    assert c["publishable"] is False and c["human_approval"] == "NOT_GRANTED" and c["gate_check"] in ("PASS", "FAIL")
    rec = read_json(os.path.join(ctx.wp6, "metadata", "candidates", "v0.1.0.json"))
    assert rec["record_kind"] == "METADATA_ONLY" and rec["analysis_state"] == "NOT_ANALYZED" and "summary" not in rec
    assert cli.calls == [] and item(ctx, "v0.1.0")["status"] == "PENDING"


def test_an_interrupted_prepare_is_resumed_in_the_same_batch(env):
    ctx, cli, _ = env
    orig = cli.__call__

    def killed(args):
        if args[0] == "analyze-prepare":
            raise KeyboardInterrupt
        return orig(args)
    ctx.cli = killed
    with pytest.raises(KeyboardInterrupt):
        run(ctx, "prepare", "--version", "v1.4.0")
    assert read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]["status"] == "SELECTED"
    ctx.cli = orig
    assert BB.next_batch_number(ctx) == 1
    assert run(ctx, "prepare") == 0 and BB.batch_numbers(ctx) == [1]
    assert read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]["status"] == "AGENTS_READY"


def failed_at_integration_prepare(ctx, cli):
    ready(ctx)
    uid = "aidlc-release-v1.4.0"
    root = os.path.join(ctx.vdir("v1.4.0"), "workspace")
    put_output(os.path.join(root, "agent-A"), uid)
    put_output(os.path.join(root, "agent-B"), uid)
    cli.fail["dual-integration-prepare"] = BB.Result(1, "", "REFUSED A: url: http://` in $.x")
    assert run(ctx, "integrate") == 1
    assert item(ctx, "v1.4.0")["status"] == "FAILED"
    del cli.fail["dual-integration-prepare"]
    return uid, root


def test_prepare_agent_revision_resets_a_failed_version_and_the_next_integrate_registers_the_revision(env):
    ctx, cli, _ = env
    uid, root = failed_at_integration_prepare(ctx, cli)
    ws = os.path.join(root, "agent-A")
    cli.check["agent-A"] = {"ok": True, "updates": {uid: {"errors": [], "warnings": []}}}
    assert run(ctx, "prepare-agent-revision", "--version", "v1.4.0", "--role", "A") == 1  # agent-check ok: nothing to revise
    cli.check["agent-A"] = {"ok": False, "updates": {uid: {"errors": ["url check: url: http:// in $.quick_summary[0].text.ja (scheme http is not https)"], "warnings": []}}}
    assert run(ctx, "prepare-agent-revision", "--version", "v1.4.0", "--role", "A") == 0
    it = item(ctx, "v1.4.0")
    assert it["status"] == "PREPARED" and it["error"] is None and "INTEGRATION_PREPARE_REFUSED" in it["failure_history"][0]["error"]
    e = read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]
    assert e["status"] == "AGENTS_READY" and "failure" not in e and "INTEGRATION_PREPARE_REFUSED" in e["failure_history"][0]["failure"]
    req = open(os.path.join(ws, "REVISION_REQUEST.md"), encoding="utf-8").read()
    assert "http://" in req and "not https" in req and "revision 1" in req
    assert "REVISION_REQUEST.md" in read_json(os.path.join(ws, "WORKSPACE.json"))["files"]
    pp = e["agent_revision_pending"]["A"]["prompt"]
    assert pp.endswith("prompts/agent-A-rev1.md")
    text = open(pp, encoding="utf-8").read()
    assert "REVISION of your analysis" in text and "REVISION_REQUEST.md" in text and "edit it in place" in text and "{{" not in text and ws in text
    assert run(ctx, "prepare-agent-revision", "--version", "v1.4.0", "--role", "A") == 1  # already prepared
    cli.check["agent-B"] = {"ok": False, "updates": {uid: {"errors": ["url check: x"], "warnings": []}}}
    assert run(ctx, "prepare-agent-revision", "--version", "v1.4.0", "--role", "B") == 0  # second role, no second reset
    e = read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]
    assert sorted(e["agent_revision_pending"]) == ["A", "B"] and len(e["failure_history"]) == 1 and len(item(ctx, "v1.4.0")["failure_history"]) == 1
    cli.check["agent-B"] = {"ok": True, "updates": {uid: {"errors": [], "warnings": []}}}
    # the revision is only registered once agent-check is ok, with --revision and a new session label
    assert run(ctx, "integrate") == 1 and "dual-register-run" not in [c[0] for c in cli.calls if "--revision" in c]
    cli.check["agent-A"] = {"ok": True, "updates": {uid: {"errors": [], "warnings": []}}}
    assert run(ctx, "integrate") == 0
    regs = [c for c in cli.calls if c[0] == "dual-register-run" and "--revision" in c]
    assert [c[c.index("--session-ref") + 1] for c in regs] == ["subagent_coder-A-v1.4.0-rev1", "subagent_coder-B-v1.4.0-rev1"] and "--reason" in regs[0]
    e = read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]
    assert e["status"] == "INTEGRATION_READY" and not e["agent_revision_pending"] and e["agent_revisions"][0]["revision"] == 1


def test_prepare_agent_revision_refuses_done_and_unfixable_failures(env):
    ctx, cli, _ = env
    ready(ctx)
    uid = "aidlc-release-v1.4.0"
    assert run(ctx, "prepare-agent-revision", "--version", "v1.4.0", "--role", "A") == 1  # not FAILED
    man, _ = BB.find_entry(ctx, "v1.4.0")
    BB.fail_version(ctx, man, "v1.4.0", "PINNED_COMMIT_MISMATCH: x")
    assert run(ctx, "prepare-agent-revision", "--version", "v1.4.0", "--role", "A") == 1
    assert item(ctx, "v1.4.0")["status"] == "FAILED"
    st = BF.load_state(ctx.bf)
    for _, i in BB.items_of(st, "v1.4.0"):
        i["status"] = "DONE"
    BF.save_state(ctx.bf, st)
    assert run(ctx, "prepare-agent-revision", "--version", "v1.4.0", "--role", "A") == 1
    assert item(ctx, "v1.4.0")["status"] == "DONE"


def set_instructions(ctx, text):
    with open(ctx.instructions_path, "w") as f:
        f.write(text)
    return BB.file_sha(ctx.instructions_path)


def test_prepare_records_the_instruction_sha_per_role(env):
    ctx, _, _ = env
    sha = BB.file_sha(ctx.instructions_path)
    assert run(ctx, "prepare") == 0
    e = read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]
    assert e["instructions"]["roles"] == {"A": sha, "B": sha}


def test_prepare_rebuilds_stale_workspaces_without_output_and_never_touches_one_with_output(env):
    ctx, cli, _ = env
    old = BB.file_sha(ctx.instructions_path)
    assert run(ctx, "prepare") == 0
    ws_a = os.path.join(ctx.vdir("v1.3.0"), "workspace", "agent-A")
    put_output(os.path.join(ctx.vdir("v1.3.0"), "workspace", "agent-B"), "aidlc-release-v1.3.0")  # an agent already wrote
    new = set_instructions(ctx, "instructions v2\n")
    calls = len(cli.calls)
    assert run(ctx, "prepare", "--batch", "1") == 0
    man = read_json(ctx.manifest_path(1))["versions"]
    for v in ("v1.4.0", "v1.2.0"):
        assert man[v]["instructions"]["roles"] == {"A": new, "B": new}
        assert man[v]["instruction_rebuilds"][0]["from_sha256"] == [old, old] and man[v]["instruction_rebuilds"][0]["to_sha256"] == new
        assert os.path.isdir(man[v]["instruction_rebuilds"][0]["kept_as"])
        assert BB.file_sha(os.path.join(ctx.vdir(v), "workspace", "agent-A", "INSTRUCTIONS.md")) == new
    # untouched: output exists in B, so both workspaces keep the old instructions
    assert "instruction_rebuilds" not in man["v1.3.0"] and man["v1.3.0"]["instructions"]["roles"] == {"A": old, "B": old}
    assert BB.file_sha(os.path.join(ws_a, "INSTRUCTIONS.md")) == old
    assert os.path.isfile(os.path.join(ctx.vdir("v1.3.0"), "workspace", "agent-B", "output", "aidlc-release-v1.3.0.json"))
    assert [c[0] for c in cli.calls[calls:]].count("dual-workspace") == 2
    # prompts are rendered again; a further prepare changes nothing
    assert os.path.isfile(man["v1.4.0"]["runs"][0]["prompt"])
    n = len(cli.calls)
    assert run(ctx, "prepare", "--batch", "1") == 0
    assert "dual-workspace" not in [c[0] for c in cli.calls[n:]]


def test_integrate_refuses_to_mix_instruction_versions_unless_accepted(env):
    ctx, cli, _ = env
    assert run(ctx, "prepare", "--version", "v1.4.0") == 0
    uid = "aidlc-release-v1.4.0"
    for r in ("agent-A", "agent-B"):
        put_output(os.path.join(ctx.vdir("v1.4.0"), "workspace", r), uid)
    old = BB.file_sha(ctx.instructions_path)
    new = set_instructions(ctx, "instructions v2\n")
    assert run(ctx, "integrate") == 1
    e = read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]
    assert e["status"] == "AGENTS_READY" and "differ" in e["note"] and "dual-workspace" not in cli.names()[-1:]
    assert not os.path.isdir(os.path.join(ctx.vdir("v1.4.0"), "workspace", "integration"))
    assert "dual-integration-prepare" not in cli.names()
    assert run(ctx, "integrate", "--accept-instruction-mix") == 0
    e = read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]
    assert e["instructions"]["roles"]["INTEGRATION"] == new and e["instructions"]["roles"]["A"] == old
    assert e["instructions"]["mix_accepted"]["roles"]


def test_integrate_with_one_instruction_version_records_it(env):
    ctx, _, _ = env
    assert run(ctx, "prepare", "--version", "v1.4.0") == 0
    for r in ("agent-A", "agent-B"):
        put_output(os.path.join(ctx.vdir("v1.4.0"), "workspace", r), "aidlc-release-v1.4.0")
    assert run(ctx, "integrate") == 0
    e = read_json(ctx.manifest_path(1))["versions"]["v1.4.0"]
    sha = BB.file_sha(ctx.instructions_path)
    assert e["instructions"] == {"roles": {"A": sha, "B": sha, "INTEGRATION": sha}, "version_sha256": sha}


def test_finish_refuses_a_mix_and_status_lists_the_shas(env):
    ctx, _, _ = env
    assert run(ctx, "prepare", "--version", "v1.4.0") == 0
    uid = "aidlc-release-v1.4.0"
    for r in ("agent-A", "agent-B"):
        put_output(os.path.join(ctx.vdir("v1.4.0"), "workspace", r), uid)
    assert run(ctx, "integrate") == 0
    put_output(os.path.join(ctx.vdir("v1.4.0"), "workspace", "integration"), uid)
    with open(os.path.join(ctx.vdir("v1.4.0"), "timings.json"), "w") as f:
        json.dump({"A": 10, "B": 10, "INTEGRATION": 10}, f)
    # the Integration workspace holds other instructions than A and B
    with open(os.path.join(ctx.vdir("v1.4.0"), "workspace", "integration", "INSTRUCTIONS.md"), "w") as f:
        f.write("other\n")
    assert run(ctx, "finish") == 1
    assert item(ctx, "v1.4.0")["status"] == "PREPARED"
    assert run(ctx, "status") == 0
    text = open(ctx.progress_committed, encoding="utf-8").read()
    assert "## Instructions sha256 used per role" in text and "| v1.4.0 |" in text and "DIFFERS" in text
    assert "| v2.12.0 | 43f0d17ef407 | 43f0d17ef407 | 43f0d17ef407 | INTEGRATION_REV1 `95de5d2281ba` | no |" in text
    assert run(ctx, "finish", "--accept-instruction-mix") == 0
    assert item(ctx, "v1.4.0")["status"] == "DONE"


def test_failure_label_separates_code_refusal_from_source_access():
    lab = BB.collection_failure_label
    assert lab(BB.Result(2, "", "analyze-prepare failed: not a NEW/CONTENT_UPDATE candidate: aidlc-release-v2.6.18")).startswith("SELECTION_REFUSED")
    assert "COLLECTION_FAILED" not in lab(BB.Result(2, "", "analyze-prepare failed: not a NEW/CONTENT_UPDATE candidate: x"))
    assert lab(BB.Result(2, "", "analyze-prepare failed: boom")).startswith("ANALYZE_PREPARE_REFUSED")
    assert lab(BB.Result(124, "", "timeout")).startswith("PLATFORM_LIMIT")
    assert lab(BB.Result(2, "package=aidlc state=COLLECTION_PARTIAL", "")).startswith("COLLECTION_FAILED")


def test_tag_only_version_uses_the_tag_update_id(env):
    ctx, cli, _ = env
    assert run(ctx, "prepare", "--version", "v0.9.1") == 0
    e = read_json(ctx.manifest_path(1))["versions"]["v0.9.1"]
    assert e["uid"] == "aidlc-tag-v0.9.1" and e["status"] == "AGENTS_READY"
    assert [c for c in cli.calls if c[0] == "analyze-prepare"][0][c_idx(cli, "--select")] == "aidlc-tag-v0.9.1"
    assert BB.uid_of("v1.4.0") == "aidlc-release-v1.4.0"


def c_idx(cli, flag):
    return [c for c in cli.calls if c[0] == "analyze-prepare"][0].index(flag) + 1


def test_reset_failed_keeps_history_and_never_resets_done(env):
    ctx, cli, _ = env
    cli.fail["analyze-prepare"] = BB.Result(2, "", "analyze-prepare failed: not a NEW/CONTENT_UPDATE candidate: aidlc-release-v0.9.1")
    assert run(ctx, "prepare", "--version", "v0.9.1") == 1
    assert item(ctx, "v0.9.1")["status"] == "FAILED"
    cli.fail.clear()
    assert run(ctx, "reset-failed", "--version", "v0.9.1", "--fixed", "uid") == 0
    it = item(ctx, "v0.9.1")
    assert it["status"] == "PENDING" and it["error"] is None and "SELECTION_REFUSED" in it["failure_history"][0]["error"]
    man = read_json(ctx.manifest_path(1))
    assert man["versions"]["v0.9.1"]["status"] == "SELECTED" and man["versions"]["v0.9.1"]["uid"] == "aidlc-tag-v0.9.1"
    assert "failure_history" in man["versions"]["v0.9.1"]
    assert run(ctx, "prepare", "--batch", "1") == 0
    assert read_json(ctx.manifest_path(1))["versions"]["v0.9.1"]["status"] == "AGENTS_READY"
    # not FAILED: refused; DONE: refused
    assert run(ctx, "reset-failed", "--version", "v0.9.1", "--fixed", "x") == 1
    st = BF.load_state(ctx.bf)
    for i in st["items"].values():
        if i["version"] == "v0.9.1":
            i["status"] = "DONE"
    BF.save_state(ctx.bf, st)
    assert run(ctx, "reset-failed", "--version", "v0.9.1", "--fixed", "x") == 1
    assert item(ctx, "v0.9.1")["status"] == "DONE"
