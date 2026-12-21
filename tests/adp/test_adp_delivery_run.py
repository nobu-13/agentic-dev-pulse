"""`adp.cli deliver` (WP1) and the publication payload (WP3). SYNTHETIC data, fake remotes only. No real GitHub call."""
import json
import os
import re
from pathlib import Path

import pytest

from adp import cli
from adp import delivery as D
from adp import delivery_run as DR
from adp import publish_check as PC
from adp import remote_state as RS
from adp.util import read_json, write_json
from adp_helpers import NOW
from test_adp_agentic import CFG, QUALITY, _ingest, _out, _out_c2, _prepare

ROOT = Path(__file__).resolve().parents[2]
SCHED = ROOT / "docs" / "ops" / "scheduled-tasks"


def _ingested(tmp_path, real=False):
    reg, out, uid, b = _prepare(tmp_path)
    o = _out(b)
    for it in o["fields"]["applicability"]:  # publication contract 2 needs a Japanese basis for an INFERENCE that shows a basis
        it["basis_i18n"] = {"en": it["basis"], "ja": "この行は破壊的変更だと述べています。"}
    s = _ingest(tmp_path, reg, out, o)
    assert s["accepted"] == [uid]
    if real:  # the synthetic flag is a fixture detail; --execute refuses synthetic records
        p = os.path.join(out, "run", "updates", uid + ".json")
        r = read_json(p)
        r["synthetic"] = False
        write_json(p, r)
    return reg, out, uid


def _run(reg, out, remote, execute=False, published=None, open_prs=None):
    return DR.run_delivery(reg, QUALITY, out, NOW, remote, published or {}, open_prs or set(), execute=execute, base_tip="0" * 40)


# ---------------------------------------------------------------- WP1: dry run default, execute, states
def test_dry_run_is_default_writes_nothing_and_names_the_three_files(tmp_path):
    reg, out, uid = _ingested(tmp_path)
    r = D.SimulatedRemote()
    res = _run(reg, out, r)
    assert res["mode"] == "DRY_RUN" and res["overall"] == "DRY_RUN_OK" and res["exit_code"] == 0
    assert r.log == [] and r.branches == {}
    only = res["results"][0]
    assert only["state"] == "DRY_RUN_OK"
    assert only["files"] == sorted(["data/site-data/index.json", "data/site-data/updates/%s.json" % uid,
                                    DR.record_path(read_json(os.path.join(out, "run", "updates", uid + ".json")))])


def test_execute_delivers_payload_then_rerun_is_pending_not_a_second_pr(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    r = D.SimulatedRemote()
    res = _run(reg, out, r, execute=True)
    assert res["overall"] == "DELIVERED" and res["results"][0]["state"] == "DELIVERED" and res["exit_code"] == 0
    assert r.log == ["write_branch", "create_pr"]
    (name, files), = r.branches.items()
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    assert set(files) == {DR.record_path(rec), "data/site-data/updates/%s.json" % uid, DR.SITE_INDEX_PATH}
    stored = json.loads(files[DR.record_path(rec)])
    assert stored == DR.merge_gated_record(rec, NOW) and stored["approval"]["approved_by"] == "github-pr-merge"
    assert r.count_prs(name) == 1
    again = _run(reg, out, r, execute=True)
    assert again["overall"] == "PENDING" and again["exit_code"] == 0
    assert again["results"][0]["state"] == "STOPPED_BRANCH_EXISTS" and r.count_prs(name) == 1


def test_execute_refuses_synthetic_records_and_local_dry_run_data(tmp_path):
    reg, out, uid = _ingested(tmp_path)  # synthetic fixture
    r = D.SimulatedRemote()
    res = _run(reg, out, r, execute=True)
    assert res["results"][0]["state"] == "REFUSED_RECORD" and res["results"][0]["reason_code"] == "SYNTHETIC_RECORD"
    assert res["overall"] == "REFUSED" and res["exit_code"] == 1 and r.log == []
    s = read_json(os.path.join(out, "ingest-summary.json"))
    s["local_dry_run"] = True
    write_json(os.path.join(out, "ingest-summary.json"), s)
    res = _run(reg, out, r, execute=True)
    assert res["overall"] == "REFUSED" and res["exit_code"] == 2 and r.log == []
    assert _run(reg, out, r)["overall"] == "DRY_RUN_OK"  # a dry run of local dry-run data is allowed


def test_gate_block_refuses_and_tampered_record_is_not_delivered(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    p = os.path.join(out, "run", "updates", uid + ".json")
    rec = read_json(p)
    rec["claims"][0]["text"]["en"] = "Edited after validation."
    write_json(p, rec)
    r = D.SimulatedRemote()
    res = _run(reg, out, r, execute=True)
    assert res["gate_verdict"] == "BLOCK" and r.log == []
    assert res["results"][0]["state"] in ("REFUSED_RECORD", "REFUSED_GATE") and res["exit_code"] == 1


def test_template_or_approved_record_is_never_delivered(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    p = os.path.join(out, "run", "updates", uid + ".json")
    base = read_json(p)
    for mutate, code in ((lambda r: r["source_metadata"]["analysis"].update(origin="DETERMINISTIC_TEMPLATE"), "NOT_VALIDATED_AGENT_ANALYSIS"),
                         (lambda r: r.update(review_status="PUBLISHED"), "NOT_REVIEW_REQUIRED")):
        rec = json.loads(json.dumps(base))
        mutate(rec)
        assert DR.record_problems(rec, uid, True)[0] == code or code in DR.record_problems(rec, uid, True)


def test_failed_write_and_readback_are_reported_with_branch_may_exist(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    r = D.SimulatedRemote()
    r.corrupt_readback = True
    res = _run(reg, out, r, execute=True)
    it = res["results"][0]
    assert it["state"] == "FAILED_READBACK" and it["branch_may_exist"] is True
    assert res["overall"] == "FAILED_DELIVERY" and res["exit_code"] == 1 and "create_pr" not in r.log


def test_delivery_states_are_closed_set():
    assert set(DR.RECORD_STATES) >= set(D.STATES) and set(DR.PENDING_STATES) <= set(D.STATES)


# ---------------------------------------------------------------- CLI gates for real writes
def test_cli_execute_needs_env_flag_and_makes_no_remote_call(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv(D.WRITE_ENV, raising=False)
    monkeypatch.setattr(cli.RS, "load_remote_state", lambda *a, **k: pytest.fail("remote read before the write guard"))
    code = cli.main(["deliver", "--package", "aidlc", "--out", str(tmp_path), "--repo", "o/r", "--execute"])
    assert code == 2 and "REMOTE_WRITES_NOT_ENABLED" in capsys.readouterr().err


def test_cli_deliver_remote_state_failure_exits_2_without_writing(tmp_path, monkeypatch, capsys):
    def boom(*a, **k):
        raise RS.RemoteStateError("REMOTE_STATE_READ_FAILED", "x")
    monkeypatch.setattr(cli.RS, "load_remote_state", boom)
    code = cli.main(["deliver", "--package", "aidlc", "--out", str(tmp_path), "--repo", "o/r"])
    assert code == 2 and "remote published state unreadable" in capsys.readouterr().err
    assert not (tmp_path / "delivery-result.json").exists()


def test_cli_deliver_dry_run_uses_remote_state_and_writes_result(tmp_path, monkeypatch, capsys):
    reg, out, uid = _ingested(tmp_path)
    sim = D.SimulatedRemote(main_tip="a" * 40)
    monkeypatch.setattr(cli.RS, "load_remote_state", lambda c, repo: {"published": {}, "open_prs": set()})
    monkeypatch.setattr(cli.D, "GhApiRemote", lambda repo, runner, enabled=False, env=None: sim)
    monkeypatch.setattr(cli, "load_package", lambda pkg, reg_: (CFG, QUALITY))
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: reg))
    code = cli.main(["deliver", "--package", "syn", "--out", out, "--repo", "o/r"])
    assert code == 0 and sim.log == []
    res = read_json(os.path.join(out, "delivery-result.json"))
    assert res["mode"] == "DRY_RUN" and res["overall"] == "DRY_RUN_OK" and res["published_origin"] == "REMOTE_MAIN:o/r"
    assert "delivery=DRY_RUN_OK" in capsys.readouterr().out


# ---------------------------------------------------------------- GhApiRemote requests (fake runner)
class Runner:
    def __init__(self, main_index=None):
        self.calls, self.inputs, self.main_index = [], [], main_index

    def __call__(self, args, input=None):
        self.calls.append(args)
        self.inputs.append(input)
        flat = " ".join(args)
        if "git/ref/heads/main" in flat:
            return 0, json.dumps({"object": {"sha": "a" * 40}}).encode(), b""
        if "contents/data/site-data/index.json?ref=adp/" in flat:
            return 0, json.dumps({"sha": "b" * 40}).encode(), b""  # exists on the new branch (copied from main)
        if "contents/" in flat and "--method GET" in flat:
            return 1, b"", b"gh: Not Found (HTTP 404)"
        return 0, b"{}", b""


def test_ghapi_update_of_existing_file_sends_blob_sha_and_new_files_do_not():
    run = Runner()
    g = D.GhApiRemote("o/r", run, enabled=True, env={D.WRITE_ENV: "1"}, write_authorization="WRITE_CONDITIONS_MET")
    br = "adp/syn-release-v1.0.0/abcd1234"
    g.write_branch(br, {"data/site-data/index.json": b"{}", "data/updates/x/abcd1234/data.json": b"{}"})
    puts = [(" ".join(a), json.loads(i)) for a, i in zip(run.calls, run.inputs) if "--method PUT" in " ".join(a)]
    assert len(puts) == 2
    assert [p for p in puts if p[1].get("sha") == "b" * 40 and "site-data/index.json" in p[0]]
    assert not [p for p in puts if "data/updates/x" in p[0] and "sha" in p[1]]


def test_ghapi_read_main_file_404_is_none_and_other_errors_raise():
    g = D.GhApiRemote("o/r", lambda a: (1, b"", b"gh: Not Found (HTTP 404)"), enabled=True, env={})
    assert g.read_main_file("data/site-data/index.json") is None
    g = D.GhApiRemote("o/r", lambda a: (1, b"", b"HTTP 502"), enabled=True, env={})
    with pytest.raises(D.DeliveryError):
        g.read_main_file("data/site-data/index.json")


# ---------------------------------------------------------------- WP3: PR payload == publication data, no automatic approval
def test_payload_carries_pr_merge_marker_and_publish_check_is_context_gated(tmp_path):
    """The delivery code (not the AI) writes the PR_MERGE marker: pending on a PR, refused without a context, accepted on main."""
    reg, out, uid = _ingested(tmp_path, real=True)
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    files = DR.build_files(rec, None, NOW)
    idx = json.loads(files[DR.SITE_INDEX_PATH])
    det = json.loads(files["data/site-data/updates/%s.json" % uid])
    assert idx["published"] is True and idx["preview_not_published"] is False and det["labels"]["preview_not_published"] is False
    m = det["human_review"]
    assert m == idx["items"][0]["human_review"] and m["approval_mode"] == "PR_MERGE" and m["reviewed_by"] == "github-pr-merge"
    assert det["record"]["review_status"] == "APPROVED" and det["record"]["content_sha256"] == rec["content_sha256"]
    body = DR.pr_body(rec, {"verdict": "REVIEW", "reason_codes": ["review.unknowns"]}, files)
    assert "unreviewed AI draft" in body and "PENDING_MERGE" in body
    for p, b in files.items():
        t = tmp_path / "pub" / p
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(b)
    data = str(tmp_path / "pub" / "data")
    def found(ctx):
        return {c for c, _ in PC.check_published(data, registry=reg, allow_any_dir=True, merge_context=ctx)}
    assert found("pr") == set()  # valid, reported as pending merge
    assert PC.pending_merge_ids(data) == [uid]
    assert "MERGE_APPROVAL_CONTEXT" in found(None)
    assert found("main") == set()


def test_ai_output_cannot_carry_the_marker_or_an_approval(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    assert "APPROVAL_IN_AI_OUTPUT" not in DR.record_problems(rec, uid, False)
    for key, val in (("approval", {"approved_by": "github-pr-merge"}), ("human_review", {"approval_mode": "PR_MERGE"}), ("publication", {})):
        assert "APPROVAL_IN_AI_OUTPUT" in DR.record_problems(dict(rec, **{key: val}), uid, False)


def test_publish_check_rejects_an_edit_made_in_only_one_of_record_store_and_site_data(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    files = DR.build_files(rec, None, NOW)
    for p, b in files.items():
        t = tmp_path / "pub" / p
        t.parent.mkdir(parents=True, exist_ok=True)
        t.write_bytes(b)
    data = str(tmp_path / "pub" / "data")
    assert "RECORD_STORE_MISMATCH" not in {c for c, _ in PC.check_published(data, allow_any_dir=True)}
    store = tmp_path / "pub" / DR.record_path(rec)
    edited = json.loads(store.read_text(encoding="utf-8"))
    edited["summary"]["en"] = "Edited in the record store only."
    store.write_text(json.dumps(edited), encoding="utf-8")
    assert "RECORD_STORE_MISMATCH" in {c for c, _ in PC.check_published(data, allow_any_dir=True)}


def test_pr_content_becomes_publishable_only_after_the_human_edits_it(tmp_path):
    """Merge == publication: the PR payload plus the reviewer's edits (played by this test) is exactly what publish-check accepts."""
    reg, out, uid = _ingested(tmp_path, real=True)
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    files = DR.build_files(rec, None, NOW)
    root = tmp_path / "pub"
    for p, b in files.items():
        (root / p).parent.mkdir(parents=True, exist_ok=True)
        (root / p).write_bytes(b)
    data = str(root / "data")
    assert PC.check_published(data, registry=reg, allow_any_dir=True)  # as delivered: refused
    # --- the human reviewer's edit in the PR (no code path of adp writes this) ---
    pub = json.loads(json.dumps(rec))
    pub.update(review_status="PUBLISHED", approval={"approved_by": "test-human", "approved_at": "2026-12-09T00:00:00Z", "approval_ref": "https://example.invalid/pr/1"},
               publication={"published_at": "2026-12-09T00:00:00Z", "deployment_ref": "https://example.invalid/pr/1"})
    marker = {"decision": "APPROVED", "reviewed_by": "test-human", "reviewed_at": "2026-12-09T00:00:00Z",
              "reviewed_content_sha256": pub["content_sha256"], "reviewed_record_sha256": PC.review_digest(pub)}
    (root / DR.record_path(rec)).write_text(json.dumps(pub), encoding="utf-8")
    dp = root / "data" / "site-data" / "updates" / (uid + ".json")
    d = json.loads(dp.read_text(encoding="utf-8"))
    d["record"] = pub
    d["labels"]["preview_not_published"] = False
    d["human_review"] = marker
    dp.write_text(json.dumps(d), encoding="utf-8")
    ip = root / "data" / "site-data" / "index.json"
    idx = json.loads(ip.read_text(encoding="utf-8"))
    idx.update(published=True, preview_not_published=False)
    idx["items"][0].update(review_status="PUBLISHED", human_review=marker)
    ip.write_text(json.dumps(idx), encoding="utf-8")
    errs = PC.check_published(data, registry=reg, allow_any_dir=True)
    assert errs == [], errs
    # a later edit of the record without a new review is refused (hash binding)
    pub["summary"]["en"] = "Changed after review."
    d["record"] = pub
    dp.write_text(json.dumps(d), encoding="utf-8")
    (root / DR.record_path(rec)).write_text(json.dumps(pub), encoding="utf-8")
    assert "RECORD_CHANGED_AFTER_REVIEW" in {c for c, _ in PC.check_published(data, registry=reg, allow_any_dir=True)}


def test_index_merge_keeps_other_items_and_replaces_same_id(tmp_path):
    reg, out, uid = _ingested(tmp_path, real=True)
    rec = read_json(os.path.join(out, "run", "updates", uid + ".json"))
    other = {"update_id": "aaa-other", "review_status": "PUBLISHED", "human_review": {"decision": "APPROVED"}, "data_origin": "REAL"}
    stale = {"update_id": uid, "review_status": "PUBLISHED", "title": "old"}
    main = {"schema_version": "adp-site-data/v1", "published": True, "preview_not_published": False, "items": [other, stale]}
    merged = json.loads(DR.build_files(rec, main, NOW)[DR.SITE_INDEX_PATH])
    assert [i["update_id"] for i in merged["items"]] == ["aaa-other", uid]
    assert merged["items"][0] == other and merged["items"][1]["review_status"] == "APPROVED"
    assert merged["items"][1]["human_review"]["approval_mode"] == "PR_MERGE" and merged["published"] is True
    with pytest.raises(D.DeliveryError):
        DR.build_files(rec, {"schema_version": "other", "items": []}, NOW)


# ---------------------------------------------------------------- remote/local published-state agreement
def test_local_and_remote_published_state_read_the_same_layout(tmp_path):
    from test_adp_pagination import H1, H2, SHA1, SHA2, UID, entry, good_client, rec as mk
    from adp import pipeline as PL
    for h, sup in ((H1, None), (H2, H1)):
        p = tmp_path / "data" / "updates" / UID / h[:8]
        p.mkdir(parents=True)
        (p / "data.json").write_text(json.dumps(mk(UID, h, supersedes=sup)), encoding="utf-8")
    (tmp_path / "data" / "site-data" / "updates").mkdir(parents=True)  # site data is not a record store
    (tmp_path / "data" / "site-data" / "updates" / (UID + ".json")).write_text("{}", encoding="utf-8")
    local = PL.load_published(str(tmp_path / "data"))
    remote = RS.load_remote_state(good_client(), "o/r")["published"]
    assert local == remote
    # GhApiRemote.run_on_main asks for the path layout that load_remote_state reads
    seen = []
    g = D.GhApiRemote("o/r", lambda a: (seen.append(" ".join(a)) or (0, b"{}", b"")), enabled=True, env={})
    g.run_on_main("%s/%s" % (UID, H2[:8]))
    assert "contents/data/updates/%s/%s/data.json?ref=main" % (UID, H2[:8]) in seen[0]
    assert RS._PATH_RE.match("data/updates/%s/%s/data.json" % (UID, H2[:8]))


def test_ingest_with_repo_reads_remote_state_not_local_data(tmp_path, monkeypatch, capsys):
    reg, out, uid, b = _prepare(tmp_path)
    os.makedirs(os.path.join(out, "analysis-output"))
    write_json(os.path.join(out, "analysis-output", uid + ".json"), _out_c2(b))
    seen = {}
    monkeypatch.setattr(cli.RS, "load_remote_state", lambda c, repo: seen.setdefault("st", {"published": {}, "open_prs": set()}))
    monkeypatch.setattr(cli.PL, "load_published", lambda d: pytest.fail("local data/ used although --repo was given"))
    monkeypatch.setattr(cli.D, "GhApiRemote", lambda repo, runner, enabled=False, env=None: D.SimulatedRemote())
    monkeypatch.setattr(cli, "load_package", lambda pkg, reg_: (CFG, QUALITY))
    monkeypatch.setattr(cli.Registry, "load", classmethod(lambda cls, now=None: reg))
    code = cli.main(["analyze-ingest", "--package", "syn", "--out", out, "--repo", "o/r"])
    assert code == 0 and "st" in seen
    s = read_json(os.path.join(out, "ingest-summary.json"))
    assert s["published_origin"] == "REMOTE_MAIN:o/r" and s["delivery_dry_run"] == ["DRY_RUN_OK"]
    # remote failure: exit 2, no summary
    os.remove(os.path.join(out, "ingest-summary.json"))
    def boom(c, repo):
        raise RS.RemoteStateError("REMOTE_STATE_READ_FAILED")
    monkeypatch.setattr(cli.RS, "load_remote_state", boom)
    assert cli.main(["analyze-ingest", "--package", "syn", "--out", out, "--repo", "o/r"]) == 2
    assert not os.path.exists(os.path.join(out, "ingest-summary.json"))


# ---------------------------------------------------------------- prompt, definitions and CLI agree on STEP 14 (delivery)
def _step12_texts():
    prompt = (SCHED / "run-prompt.md").read_text(encoding="utf-8")
    p12 = prompt[prompt.index("14. Delivery:"):prompt.index("15. Human Gate")]
    out = {"prompt": p12}
    for pkg in ("aidlc", "kiro"):
        d = json.loads((SCHED / (pkg + ".json")).read_text(encoding="utf-8"))
        out[pkg] = next(s["action"] for s in d["steps"] if s["id"] == "delivery")
        assert d["delivery"]["mode_default"] == "DRY_RUN" and "--execute" in d["delivery"]["execute_requires"]
    return out


def test_step12_prompt_definitions_and_cli_agree():
    texts = _step12_texts()
    cli_src = (ROOT / "src" / "adp" / "cli.py").read_text(encoding="utf-8")
    for who, t in texts.items():
        cmd = re.search(r"adp\.cli (deliver) ([^`]*)`", t)
        assert cmd, who
        flags = set(re.findall(r"--[a-z-]+", " ".join(re.findall(r"adp\.cli deliver ([^`]*)`", t))))
        assert {"--package", "--out", "--repo", "--execute"} <= flags
        for f in flags:
            assert '"%s"' % f in cli_src, (who, f)  # every flag named in the prompt exists in the CLI
        # every state the command can report is named, and no unknown state is named
        named = set(re.findall(r"\b(?:DRY_RUN_OK|DELIVERED|STOPPED_[A-Z_]+|REFUSED_[A-Z_]+|FAILED_[A-Z_]+|DUPLICATE_PR_DETECTED|NOT_ATTEMPTED|CARRIED_OVER)\b", t))
        named -= {"FAILED_DELIVERY", "FAILED_REMOTE_STATE", "FAILED_TRUST", "FAILED_HANDOFF"}
        assert named == set(DR.RECORD_STATES), (who, named ^ set(DR.RECORD_STATES))
        assert "FAILED_DELIVERY" in t and "FAILED_REMOTE_STATE" in t and "DRY_RUN" in t
        assert "ADP_ENABLE_REMOTE_WRITES=1" in t and "delivery-result.json" in t
    assert "DELIVERY_MODE: DRY_RUN" in (SCHED / "run-prompt.md").read_text(encoding="utf-8")
    # the aidlc and kiro definitions say the same thing except the package id
    assert texts["aidlc"].replace("aidlc", "<P>") == texts["kiro"].replace("kiro", "<P>")


def test_step12_exit_codes_match_the_command():
    # the overall results and exit codes the prompt relies on
    assert (DR.EXIT_OK, DR.EXIT_FAILED, DR.EXIT_CANNOT_START) == (0, 1, 2)
    t = _step12_texts()["prompt"]
    assert "Exit 0" in t and "Exit 1: FAILED_DELIVERY" in t and "Exit 2" in t
