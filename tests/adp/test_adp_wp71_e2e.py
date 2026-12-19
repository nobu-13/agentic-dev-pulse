"""WP7.1-E synthetic end-to-end dry run (adp.kiro_dryrun). Synthetic fixtures only, no network, every artifact below tmp_path.

Fixtures: tests/adp/fixtures/kiro_synthetic/e2e (regenerate with `PYTHONPATH=src python3 tests/adp/test_adp_wp71_e2e.py`). Each test copies them
to tmp_path before changing anything. Also covers the WP7.1-E switches in kiro_backfill (require_synthetic) and kiro_view
(registry fingerprint, XR-1 v2 Minor 1).
"""
import ast
import copy
import json
import os
import shutil
import socket
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from adp import kiro_analysis as KA
from adp import kiro_approval as AP
from adp import kiro_backfill as B
from adp import kiro_dryrun as DR
from adp import kiro_identity as KI
from adp import kiro_pinning as KP
from adp import kiro_run_state as RS
from adp import kiro_scope as KS
from adp import kiro_transport as KT
from adp import kiro_view as KV
from adp import permission_gate as PG
from adp import schema
from adp.registry import Registry
from adp.util import canonical_json, sha256_bytes, sha256_text

REPO = Path(__file__).resolve().parents[2]
FX = REPO / "tests" / "adp" / "fixtures" / "kiro_synthetic" / "e2e"
NOW = datetime(2026, 12, 9, 0, 0, 0, tzinfo=timezone.utc)
FEED_A, FEED_B, PAGE_C = "https://feed-a.example/changelog.rss", "https://feed-b.example/changelog.atom", "https://page-c.example/changelog"
ENDPOINTS = [FEED_A, FEED_B, PAGE_C]
BODY = {FEED_A: "feed-a.rss.xml", FEED_B: "feed-b.atom.xml", PAGE_C: "page-c.html"}
CONTENT = ("inventory.json", "input-manifest.json")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)
    monkeypatch.delenv("ADP_KIRO_VIEW", raising=False)


# ------------------------------------------------------------------------------------------------------------- helpers

def fx(tmp_path):
    d = tmp_path / "fx"
    shutil.copytree(FX, d)
    return d


def load(d, name):
    return json.loads((Path(d) / name).read_text(encoding="utf-8"))


def save(d, name, obj):
    (Path(d) / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def edit(d, name, fn):
    obj = load(d, name)
    fn(obj)
    save(d, name, obj)


def set_bodies(d, variant, headers=None):
    def f(doc):
        for url, name in BODY.items():
            doc["transport"][url] = [{"file": "bodies/%s/%s" % (variant, name), "headers": headers or {"ETag": '"syn-1"'}}]
    edit(d, "dryrun.json", f)


def set_transport(d, url, outcomes):
    edit(d, "dryrun.json", lambda doc: doc["transport"].__setitem__(url, outcomes))


def reapprove(d):
    """Approval records bound to the current budgets and registry (kiro_approval), for tests that change a budget."""
    reg = Registry(load(d, "registry.json")["registry"], now=NOW)
    budgets = load(d, "budgets.json")["budgets"]

    def f(doc):
        for a in doc["approvals"]:
            b = next(x for x in budgets if x["budget_id"] == a["budget_id"])
            a["budget_digest"] = AP.budget_digest(b)
            a["permission_evidence_ref"] = AP.permission_evidence_ref(reg, b["source_id"], NOW)
    edit(d, "approvals.json", f)


def source(doc, sid):
    return next(s for s in doc["registry"]["sources"] if s["source_id"] == sid)


def revoke(d, sid, stage):
    def f(doc):
        ev = source(doc, sid)["permission_evidence"][stage]
        ev["revoked"], ev["revoked_at"] = True, "2026-12-05"
    edit(d, "registry.json", f)


def run(d, out, run_id="run-001", now=NOW, **kw):
    return DR.run_dry(str(d), str(out), now=now, run_id=run_id, **kw)


def step(res, n):
    s = res["steps"][n - 1]
    assert s["step"] == n
    return s


def rel(out, p):
    return (Path(out) / p).read_bytes()


def run_files(out, run_id):
    base = Path(out) / "runs" / run_id
    return sorted(str(p.relative_to(base)) for p in base.rglob("*") if p.is_file()) if base.exists() else []


def assert_digests(out, res):
    """Every artifact the run recorded is on disk with the recorded sha256, and nothing is under the repository."""
    assert res["artifacts"]
    for r, h in res["artifacts"].items():
        p = (Path(out) / r).resolve()
        assert not str(p).startswith(str(REPO.resolve()) + os.sep)
        assert sha256_bytes(p.read_bytes()) == h, r
    ev = json.loads(rel(out, res["evidence"]))
    assert ev["artifacts"] == res["artifacts"] and ev["steps"] == res["steps"] and ev["data_origin"] == "SYNTHETIC"
    assert sha256_bytes(rel(out, res["evidence"])) == res["evidence_sha256"]
    assert not str((Path(out) / res["evidence"]).resolve()).startswith(str(REPO / "docs"))


def state(out):
    return RS.load(str(Path(out) / "kiro-run"))


def ok_run(tmp_path, d=None, out=None, run_id="run-001", now=NOW):
    d = d or fx(tmp_path)
    out = out or tmp_path / "out"
    res = run(d, out, run_id, now)
    assert res["outcome"] == "COMPLETED", res["stop"]
    return d, out, res


# ------------------------------------------------------------------------------------------------- scenario: success

def test_first_collection_runs_all_seventeen_steps_and_writes_checked_artifacts(tmp_path):
    d, out, res = ok_run(tmp_path)
    assert [(s["step"], s["name"], s["status"]) for s in res["steps"]] == [(n, name, "OK") for n, name, _ in DR.STEPS]
    assert res["stop"] is None and res["update_outcome"] == "UPDATES_FOUND"
    assert len(res["record_ids"]) == 2 and all(r.startswith("kiro-ide-") for r in res["record_ids"])
    assert set(res["decisions"].values()) == {"NEW"} and res["analysed"] == sorted(res["record_ids"]) and res["suppressed"] == []
    assert res["transport_calls"] == ENDPOINTS
    assert_digests(out, res)
    # identity map, inventory, manifest
    m = KI.load_map(str(out / "kiro-identity" / KI.MAP_FILE))
    assert sorted(m["records"]) == res["record_ids"] and all(r["status"] == KI.CONFIRMED for r in m["records"].values())
    inv = json.loads(rel(out, "runs/run-001/inventory.json"))
    assert schema.validate(inv, "kiro-inventory.schema.json") == [] and [r["record_id"] for r in inv["records"]] == res["record_ids"]
    man = json.loads(rel(out, "runs/run-001/input-manifest.json"))
    assert KP.verify_manifest(man) == [] and [p["url"] for p in man["inputs"]] == ENDPOINTS
    # scoped gate: unchanged gate, partial scope waived by the approved declaration, never BLOCK
    gate = json.loads(rel(out, "runs/run-001/gate-result.json"))
    assert gate["verdict"] != "BLOCK" and "completeness.partial" in gate["scope_declaration"]["waived"]
    assert step(res, 11)["scope_state"] == KS.PARTIAL_SCOPE_DECLARED
    # preview: synthetic, schema valid, both items with statements; JA/EN stored views are a consistent pair
    view = json.loads(rel(out, res["preview"]))
    assert res["preview"] == "preview/run-001/kiro-view.synthetic.json"
    assert schema.validate(view, KV.SCHEMA_FILE) == [] and view["data_origin"] == "SYNTHETIC" and view["whole_product_coverage"] is False
    assert [i["update_id"] for i in view["items"]] == res["record_ids"] and {i["division"] for i in view["items"]} == {"ide"}
    for rid in res["record_ids"]:
        en = json.loads(rel(out, "kiro-analysis/%s/view.en.json" % rid))
        ja = json.loads(rel(out, "kiro-analysis/%s/view.ja.json" % rid))
        assert KA.check_rendered_pair(en, ja) == []
    st = state(out)
    assert st["status"] == "COMPLETE" and RS.check_consistency(st) == [] and set(st["analysed"]) == set(res["record_ids"])
    assert not (out / "kiro-run" / RS.LOCK_FILE).exists()


def test_full_step_list_is_in_the_step_log_and_evidence(tmp_path):
    d, out, res = ok_run(tmp_path)
    ev = json.loads(rel(out, res["evidence"]))
    assert [s["step"] for s in ev["steps"]] == list(range(1, 18))
    assert [s["name"] for s in ev["steps"]] == [n for _, n, _ in DR.STEPS] and all(s["status"] == "OK" for s in ev["steps"])
    assert all(s["module"] for s in ev["steps"])


def test_rerun_identical_is_byte_identical_and_suppresses_analysis(tmp_path, monkeypatch):
    d, out, r1 = ok_run(tmp_path)
    map1 = rel(out, "kiro-identity/" + KI.MAP_FILE)
    store1 = {p: p.read_bytes() for p in (out / "kiro-analysis").rglob("*.json")}

    def no_agent(*a, **k):
        raise AssertionError("an agent ran although nothing changed")
    monkeypatch.setattr(KA, "stub_agent", no_agent)
    monkeypatch.setattr(KA, "integrate", no_agent)
    r2 = run(d, out, "run-002", NOW + timedelta(days=1))
    assert r2["outcome"] == "COMPLETED" and r2["update_outcome"] == "NO_UPDATES"
    assert r2["record_ids"] == r1["record_ids"] and set(r2["decisions"].values()) == {"UNCHANGED"}
    assert r2["analysed"] == [] and r2["suppressed"] == r1["record_ids"]
    for name in CONTENT:
        assert rel(out, "runs/run-002/" + name) == rel(out, "runs/run-001/" + name), name
    assert rel(out, r2["preview"]) == rel(out, r1["preview"])
    assert rel(out, "kiro-identity/" + KI.MAP_FILE) == map1
    assert {p: p.read_bytes() for p in (out / "kiro-analysis").rglob("*.json")} == store1
    assert step(r2, 8)["changes"] == {u: KP.UNCHANGED for u in ENDPOINTS}
    assert json.loads(rel(out, "runs/run-002/gate-run/plan.json"))["counts"]["to_process"] == 0
    assert run_files(out, "run-002") == ["gate-result.json", "gate-run/plan.json", "input-manifest.json", "inventory.json",
                                         "scope-evaluation.json"]
    assert_digests(out, r2)


def test_no_update_with_changed_validators_analyses_nothing(tmp_path):
    d, out, r1 = ok_run(tmp_path)
    set_bodies(d, "base", headers={"ETag": '"syn-2"'})
    r2 = run(d, out, "run-002", NOW + timedelta(days=1))
    assert r2["outcome"] == "COMPLETED" and r2["update_outcome"] == "NO_UPDATES" and r2["analysed"] == []
    assert step(r2, 8)["changes"] == {u: KP.VALIDATORS_CHANGED_CONTENT_SAME for u in ENDPOINTS}
    assert r2["record_ids"] == r1["record_ids"]
    i1, i2 = (json.loads(rel(out, "runs/%s/inventory.json" % r))["records"] for r in ("run-001", "run-002"))
    assert i1 == i2
    assert json.loads(rel(out, r2["preview"]))["items"] == json.loads(rel(out, r1["preview"]))["items"]


def test_new_record_is_the_only_one_analysed_and_old_ids_are_unchanged(tmp_path):
    d, out, r1 = ok_run(tmp_path)
    set_bodies(d, "added")
    r2 = run(d, out, "run-002", NOW + timedelta(days=1))
    assert r2["outcome"] == "COMPLETED" and len(r2["record_ids"]) == 3
    new = sorted(set(r2["record_ids"]) - set(r1["record_ids"]))
    assert set(r1["record_ids"]) < set(r2["record_ids"]) and len(new) == 1
    assert r2["analysed"] == new and r2["decisions"][new[0]] == "NEW"
    assert {r2["decisions"][x] for x in r1["record_ids"]} == {"UNCHANGED"}
    assert run_files(out, "run-002").count("gate-run/updates/%s.json" % new[0]) == 1
    assert len([f for f in run_files(out, "run-002") if f.startswith("gate-run/updates/")]) == 1
    assert [i["update_id"] for i in json.loads(rel(out, r2["preview"]))["items"]] == r2["record_ids"]
    m = KI.load_map(str(out / "kiro-identity" / KI.MAP_FILE))
    assert sorted(m["records"]) == r2["record_ids"]


def test_existing_record_update_keeps_its_id_and_is_reanalysed(tmp_path):
    d, out, r1 = ok_run(tmp_path)
    old_hash = state(out)["analysed"]
    set_bodies(d, "updated")
    r2 = run(d, out, "run-002", NOW + timedelta(days=1))
    assert r2["outcome"] == "COMPLETED" and r2["record_ids"] == r1["record_ids"]
    upd = [r for r, v in r2["decisions"].items() if v == "CONTENT_UPDATE"]
    assert len(upd) == 1 and r2["analysed"] == upd
    rec = json.loads(rel(out, "runs/run-002/gate-run/updates/%s.json" % upd[0]))
    assert rec["supersedes_content_sha256"] == old_hash[upd[0]] != rec["content_sha256"]
    assert "Update: templates now include steering examples." in rel(out, "kiro-analysis/%s/bundle.json" % upd[0]).decode()
    assert state(out)["analysed"][upd[0]] == rec["content_sha256"]
    assert step(r2, 7)["id_changes"] == {}


def test_rss_atom_and_html_copies_merge_into_one_record(tmp_path):
    d, out, res = ok_run(tmp_path)
    assert step(res, 4)["entries"] == 6 and res["counts"]["entries"] == 6
    assert step(res, 6)["members"] == {r: 3 for r in res["record_ids"]}
    inv = json.loads(rel(out, "runs/run-001/inventory.json"))
    for r in inv["records"]:
        assert sorted((s[0], s[1]) for s in r["source_refs"]) == [("syn-feed-a", "rss"), ("syn-feed-b", "atom"), ("syn-page-c", "html")]
    for rid in res["record_ids"]:
        assert len(json.loads(rel(out, "runs/run-001/gate-run/updates/%s.json" % rid))["source_references"]) == 3


# ---------------------------------------------------------------------------------------------- scenario: refusals

def test_unapproved_source_is_refused_at_acquire_before_any_transport_call(tmp_path):
    d = fx(tmp_path)

    def add(doc):
        s = copy.deepcopy(source(doc, "syn-feed-a"))
        s["source_id"], s["endpoints"] = "syn-feed-d", ["https://feed-d.example/changelog.rss"]
        # collection-first: a missing evidence record no longer refuses (old: del evidence -> GATE_EVIDENCE_MISSING); a known prohibition does
        s["classification"] = {"scope": "IN_SCOPE", "prohibition_review": "RESOLVED", "scope_reason": "synthetic", "confirmed_terms": [], "unconfirmed": [], "collectable_range": "synthetic",
                             "technical_method": "synthetic", "known_prohibitions": [{"stages": ["ACQUIRE"], "text": "synthetic known prohibition"}]}
        doc["registry"]["sources"].append(s)
    edit(d, "registry.json", add)
    edit(d, "dryrun.json", lambda doc: doc["divisions"]["divisions"]["ide"]["source_ids"].append("syn-feed-d"))
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 2 and res["stop"]["code"] == "GATE_KNOWN_PROHIBITION"
    assert "syn-feed-d" in res["stop"]["detail"] and res["transport_calls"] == []
    assert res["artifacts"] == {} and not (out / "runs").exists() and not (out / "preview").exists()
    assert [step(res, n)["status"] for n in range(3, 16)] == ["NOT_RUN"] * 13
    st = state(out)
    assert st["status"] == "BLOCKED_GATE" and st["block"]["code"] == "GATE_KNOWN_PROHIBITION"
    assert json.loads(rel(out, res["evidence"]))["stop"]["code"] == "GATE_KNOWN_PROHIBITION"


@pytest.mark.parametrize("fault,code,calls", [([{"status": 503}], "HTTP_503", 3), ([{"raise": "ConnectionError"}], "TRANSPORT_ERROR", 1),
                                              ([{"raise": "TimeoutError"}], "TIMEOUT", 3)])
def test_mid_run_failure_then_resume_gives_the_ids_of_an_uninterrupted_run(tmp_path, fault, code, calls):
    _, ref_out, ref = ok_run(tmp_path, d=fx(tmp_path / "ref"), out=tmp_path / "ref-out")
    d, out = fx(tmp_path), tmp_path / "out"
    good = load(d, "dryrun.json")["transport"][PAGE_C]
    set_transport(d, PAGE_C, fault)
    r1 = run(d, out)
    assert r1["outcome"] == "INTERRUPTED" and r1["stop"] == {"step": 4, "name": "adapters", "code": code, "detail": r1["stop"]["detail"],
                                                             "state_status": "INTERRUPTED"}
    assert r1["transport_calls"] == [FEED_A, FEED_B] + [PAGE_C] * calls
    assert r1["artifacts"] == {} and not (out / "runs").exists() and not (out / "kiro-identity").exists()
    st = state(out)
    assert st["status"] == "INTERRUPTED" and sorted(u for u, p in st["pages"].items() if p["status"] == "DONE") == [FEED_A, FEED_B]
    set_transport(d, PAGE_C, good)
    r2 = run(d, out, now=NOW + timedelta(hours=1))
    assert r2["outcome"] == "COMPLETED" and r2["transport_calls"] == [PAGE_C]
    assert step(r2, 4)["resumed"] == [FEED_A, FEED_B] and step(r2, 16)["resumed"] is True
    assert r2["record_ids"] == ref["record_ids"]
    assert rel(out, r2["preview"]) == rel(ref_out, ref["preview"])
    assert sorted(KI.load_map(str(out / "kiro-identity" / KI.MAP_FILE))["records"]) == ref["record_ids"]


def test_budget_session_limit_stops_before_the_extra_request(tmp_path):
    d = fx(tmp_path)
    edit(d, "budgets.json", lambda doc: doc["budgets"][0].update(max_requests_per_session=1))
    reapprove(d)
    set_transport(d, FEED_A, [{"status": 503}, {"file": "bodies/base/feed-a.rss.xml"}])
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "REQUEST_LIMIT_SESSION" and res["stop"]["state_status"] == "BUDGET_EXHAUSTED"
    assert res["transport_calls"] == [FEED_A]  # no retry, no other source
    assert res["artifacts"] == {} and state(out)["status"] == "BUDGET_EXHAUSTED"


def test_budget_total_limit_refuses_a_later_run_without_requests(tmp_path):
    d = fx(tmp_path)
    edit(d, "budgets.json", lambda doc: doc["budgets"][0].update(max_requests_total=1))
    reapprove(d)
    d, out, r1 = ok_run(tmp_path, d=d)
    r2 = run(d, out, "run-002", NOW + timedelta(days=1))
    assert r2["outcome"] == "REFUSED" and r2["stop"]["code"] == "REQUEST_LIMIT_TOTAL" and r2["transport_calls"] == []
    assert not (out / "runs" / "run-002").exists() and not (out / "preview" / "run-002").exists()


def test_changed_budget_without_new_approval_is_refused(tmp_path):
    d = fx(tmp_path)
    edit(d, "budgets.json", lambda doc: doc["budgets"][1].update(max_requests_total=59))
    res = run(d, tmp_path / "out")
    assert res["stop"]["step"] == 2 and res["stop"]["code"] == "APPROVAL_DIGEST_MISMATCH" and res["transport_calls"] == []


@pytest.mark.parametrize("stage,stop_step,code,present", [
    (PG.STAGE_PROCESS, 5, "PROCESS_NOT_PERMITTED", []),
    (PG.STAGE_PUBLISH, 11, "SCOPE_DECLARATION_INVALID", ["input-manifest.json", "inventory.json", "scope-evaluation.json"]),
    (PG.STAGE_REDISTRIBUTE, 14, "REDISTRIBUTE_NOT_PERMITTED",
     ["gate-result.json", "gate-run/plan.json", "input-manifest.json", "inventory.json", "scope-evaluation.json"]),
])
def test_permission_revoked_between_runs_is_refused_at_that_stage(tmp_path, stage, stop_step, code, present):
    d, out, r1 = ok_run(tmp_path)
    map1 = rel(out, "kiro-identity/" + KI.MAP_FILE)
    revoke(d, "syn-feed-b", stage)
    r2 = run(d, out, "run-002", NOW + timedelta(days=1))
    assert r2["outcome"] == "REFUSED" and r2["stop"]["step"] == stop_step and r2["stop"]["code"] == code
    assert "syn-feed-b" in r2["stop"]["detail"] and "EVIDENCE_REVOKED" in r2["stop"]["detail"]
    assert r2["transport_calls"] == ENDPOINTS  # ACQUIRE is still permitted
    assert run_files(out, "run-002") == present
    assert not (out / "preview" / "run-002").exists() and r2["preview"] is None
    assert [step(r2, n)["status"] for n in range(stop_step + 1, 16)] == ["NOT_RUN"] * (15 - stop_step)
    assert rel(out, "kiro-identity/" + KI.MAP_FILE) == map1
    st = state(out)
    assert st["status"] == "BLOCKED_GATE" and st["block"]["step"] == stop_step and st["dryrun"]["last_complete_run"] == "run-001"


def test_acquire_revoked_between_runs_is_refused_before_any_request(tmp_path):
    d, out, r1 = ok_run(tmp_path)
    revoke(d, "syn-page-c", PG.STAGE_ACQUIRE)
    r2 = run(d, out, "run-002", NOW + timedelta(days=1))
    assert r2["stop"]["step"] == 2 and r2["stop"]["code"] == "GATE_EVIDENCE_REVOKED" and r2["transport_calls"] == []


def test_publication_refused_when_publish_is_not_permitted(tmp_path):
    d = fx(tmp_path)
    # collection-first: popping the evidence no longer refuses (old behaviour); a known PUBLISH prohibition does
    edit(d, "registry.json", lambda doc: source(doc, "syn-page-c").update(classification={"scope": "IN_SCOPE", "prohibition_review": "RESOLVED", "scope_reason": "synthetic", "confirmed_terms": [], "unconfirmed": [], "collectable_range": "synthetic",
                             "technical_method": "synthetic", "known_prohibitions": [{"stages": ["PUBLISH"], "text": "synthetic known prohibition"}]}))
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 11
    assert "SOURCE_PERMISSION_NOT_PERMITTED" in res["stop"]["detail"] and "PUBLISH" in res["stop"]["detail"]
    assert res["preview"] is None and not (out / "preview").exists() and not (out / "kiro-analysis").exists()
    ev = json.loads(rel(out, "runs/run-001/scope-evaluation.json"))
    assert ev["scope_state"] == KS.DECLARATION_INVALID


@pytest.mark.parametrize("kind,code", [("malformed", "PREVIOUS_MANIFEST_INVALID"), ("replaced", "PREVIOUS_MANIFEST_TAMPERED")])
def test_tampered_manifest_is_refused(tmp_path, kind, code):
    d, out, r1 = ok_run(tmp_path)
    p = out / "runs" / "run-001" / "input-manifest.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    m["inputs"][0]["fetched_at"] = "2026-12-01T00:00:00Z"
    if kind == "replaced":  # well formed with recomputed hashes: only the digest recorded in the run state shows it
        m["inputs_sha256"] = sha256_text(canonical_json(m["inputs"]))
        m["manifest_sha256"] = KP.manifest_sha256(m)
        assert KP.verify_manifest(m) == []
    p.write_text(json.dumps(m), encoding="utf-8")
    r2 = run(d, out, "run-002", NOW + timedelta(days=1))
    assert r2["outcome"] == "REFUSED" and r2["stop"]["step"] == 8 and r2["stop"]["code"] == code
    assert run_files(out, "run-002") == [] and r2["preview"] is None


def test_quality_gate_block_stops_publication(tmp_path):
    d = fx(tmp_path)
    t = "Kiro IDE 1.2.0 adds spec templates"
    for name in BODY.values():
        f = d / "bodies" / "base" / name
        f.write_text(f.read_text(encoding="utf-8").replace(t, t + " Authorization: Bearer abcdefghijklmnop"), encoding="utf-8")
    out = tmp_path / "out"
    res = run(d, out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 11 and res["stop"]["code"] == "GATE_BLOCK"
    assert "raw_text.secret" in res["stop"]["detail"]
    gate = json.loads(rel(out, "runs/run-001/gate-result.json"))
    assert gate["verdict"] == "BLOCK" and "raw_text.secret" in gate["reason_codes"]
    assert not (out / "preview").exists() and not (out / "kiro-analysis").exists()
    assert [step(res, n)["status"] for n in range(12, 16)] == ["NOT_RUN"] * 4
    assert state(out)["analysed"] == {}


@pytest.mark.parametrize("kind,code", [("numbers", "VIEW_PAIR_INCONSISTENT"), ("wording", "ANALYSIS_STORE_TAMPERED")])
def test_tampered_ja_view_is_refused(tmp_path, kind, code):
    d, out, r1 = ok_run(tmp_path)
    rid = r1["record_ids"][0]
    p = out / "kiro-analysis" / rid / "view.ja.json"
    v = json.loads(p.read_text(encoding="utf-8"))
    s = next(x for x in v["statements"] if x["type"] == "SOURCE_FACT")
    s["text"] = s["text"] + ("（2 件）" if kind == "numbers" else "（改変）")
    p.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    r2 = run(d, out, "run-002", NOW + timedelta(days=1))
    assert r2["outcome"] == "REFUSED" and r2["stop"]["step"] == 14 and r2["stop"]["code"] == code and rid in r2["stop"]["detail"]
    assert r2["preview"] is None and not (out / "preview" / "run-002").exists()


def test_out_dir_inside_repo_or_outside_temp_is_refused_and_nothing_is_written(tmp_path):
    d = fx(tmp_path)
    for target in (REPO / "data" / "kiro-dryrun-x", REPO / "docs" / "evidence" / "x", REPO / "site" / "x", REPO / "packages" / "x",
                   REPO / "x-dryrun"):
        with pytest.raises(DR.DryRunError) as e:
            run(d, target)
        assert e.value.code == "OUT_DIR_IN_REPO" and not target.exists()
    link = tmp_path / "link-into-repo"
    os.symlink(str(REPO / "site"), str(link))
    with pytest.raises(DR.DryRunError) as e:
        run(d, link / "out")
    assert e.value.code == "OUT_DIR_IN_REPO"
    with pytest.raises(DR.DryRunError) as e:
        DR.check_out_dir("/opt/kiro-dryrun-not-temp")
    assert e.value.code == "OUT_DIR_NOT_TEMP" and not os.path.exists("/opt/kiro-dryrun-not-temp")
    with pytest.raises(DR.DryRunError) as e:
        DR.check_out_dir(tmp_path, repo_root=tmp_path / "x")  # an out dir that contains the repository
    assert e.value.code == "OUT_DIR_IN_REPO"


def test_production_view_environment_is_refused(tmp_path, monkeypatch):
    d = fx(tmp_path)
    monkeypatch.setenv("ADP_KIRO_VIEW", str(REPO / "site" / "tests" / "fixtures" / "kiro-synthetic" / "view.json"))
    with pytest.raises(DR.DryRunError) as e:
        run(d, tmp_path / "out")
    assert e.value.code == "ENV_PRODUCTION_VIEW" and not (tmp_path / "out").exists()


@pytest.mark.parametrize("new_id", ["aidlc-tags", "kiro-changelog-feed", "kiro-made-up"])
def test_real_or_kiro_registry_ids_are_refused(tmp_path, new_id):
    d = fx(tmp_path)
    edit(d, "registry.json", lambda doc: source(doc, "syn-feed-a").update(source_id=new_id))
    res = run(d, tmp_path / "out")
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 1 and res["stop"]["code"] == "REAL_SOURCE_ID"
    assert res["stop"]["detail"] == new_id and res["transport_calls"] == [] and res["artifacts"] == {}


def test_real_registry_object_is_refused(tmp_path):
    res = run(fx(tmp_path), tmp_path / "out", registry=Registry.load(now=NOW))
    assert res["stop"]["step"] == 1 and res["stop"]["code"] == "REAL_SOURCE_ID" and res["transport_calls"] == []


@pytest.mark.parametrize("name", ["dryrun.json", "registry.json", "declaration.json", "budgets.json", "approvals.json"])
def test_fixtures_without_the_synthetic_marker_are_refused(tmp_path, name):
    d = fx(tmp_path)
    edit(d, name, lambda doc: doc.pop("synthetic"))
    res = run(d, tmp_path / "out")
    assert res["stop"]["step"] == 1 and res["stop"]["code"] == "FIXTURE_NOT_SYNTHETIC" and res["stop"]["detail"] == name
    assert res["transport_calls"] == [] and res["artifacts"] == {}


def test_non_reserved_hosts_are_refused(tmp_path):
    d = fx(tmp_path)
    edit(d, "dryrun.json", lambda doc: doc["transport"].__setitem__("https://kiro.dev/changelog", [{"status": 200}]))
    res = run(d, tmp_path / "out")
    assert res["stop"]["step"] == 3 and res["stop"]["code"] == KT.TRANSPORT_NOT_SYNTHETIC and res["transport_calls"] == []
    d2 = fx(tmp_path / "b")
    edit(d2, "registry.json", lambda doc: source(doc, "syn-feed-a").update(endpoints=["https://kiro.dev/feed.xml"]))
    res = run(d2, tmp_path / "out2")
    assert res["stop"]["step"] == 1 and res["stop"]["code"] == "ENDPOINT_NOT_RESERVED"


def test_fixture_paths_cannot_escape_the_fixture_directory(tmp_path):
    d = fx(tmp_path)
    set_transport(d, FEED_A, [{"file": "../../../../sources.json"}])
    res = run(d, tmp_path / "out")
    assert res["stop"]["code"] == "FIXTURE_PATH_INVALID" and res["transport_calls"] == []


def test_duplicate_run_and_completed_run_id_are_refused(tmp_path):
    d, out, r1 = ok_run(tmp_path)
    again = run(d, out, "run-001", NOW + timedelta(days=1))
    assert again["stop"]["step"] == 16 and again["stop"]["code"] == "RUN_ID_ALREADY_COMPLETE" and again["transport_calls"] == []
    RS.acquire_lock(str(out / "kiro-run"), "other-run", NOW)
    res = run(d, out, "run-002", NOW)
    assert res["stop"]["step"] == 16 and res["stop"]["code"] == "DUPLICATE_RUN" and res["transport_calls"] == []
    assert not (out / "runs" / "run-002").exists()


def test_blocked_access_needs_a_human_decision(tmp_path):
    d = fx(tmp_path)
    set_transport(d, FEED_B, [{"status": 429, "headers": {"Retry-After": "60"}}])
    out = tmp_path / "out"
    r1 = run(d, out)
    assert r1["stop"]["code"] == "HTTP_429" and r1["stop"]["state_status"] == "BLOCKED_ACCESS" and r1["transport_calls"] == [FEED_A, FEED_B]
    set_bodies(d, "base")
    r2 = run(d, out, "run-002", NOW + timedelta(days=1))
    assert r2["stop"]["code"] == "HUMAN_DECISION_REQUIRED" and r2["transport_calls"] == []


@pytest.mark.parametrize("header_name,value,days_ok", [
    ("Retry-After", "999999", 12),   # about 11.6 days: refused the next day, accepted after it has passed
    ("retry-after", "999999", 12),   # header name is case-insensitive, as in kiro_backfill._fetch_page
    ("Retry-After", "soon", None),   # invalid value: far future, never acknowledged
    ("Retry-After", "1.5", None),
])
def test_dryrun_block_keeps_retry_after_so_acknowledge_block_applies_it(tmp_path, header_name, value, days_ok):
    """XR-2 v1 Minor 2: the dry-run 403/429 block carries status, retry_after (raw header) and blocked_at like kiro_backfill."""
    d = fx(tmp_path)
    set_transport(d, FEED_B, [{"status": 429, "headers": {header_name: value}}])
    out = tmp_path / "out"
    r1 = run(d, out)
    assert r1["stop"]["code"] == "HTTP_429" and r1["stop"]["state_status"] == "BLOCKED_ACCESS"
    root = str(out / "kiro-run")
    blk = RS.load(root)["block"]
    assert blk["status"] == 429 and blk["retry_after"] == value and blk["blocked_at"] == "2026-12-09T00:00:00Z"
    assert blk["code"] == "HTTP_429" and blk["step"] == 4 and blk["url"] == FEED_B
    with pytest.raises(B.BackfillError) as ei:
        B.acknowledge_block(root, "synthetic-operator", NOW + timedelta(days=1))
    assert ei.value.code == "ACK_TOO_EARLY"
    assert RS.load(root)["status"] == "BLOCKED_ACCESS"
    with pytest.raises(B.BackfillError):
        B.acknowledge_block(root, "synthetic-operator", NOW + timedelta(days=11))
    if days_ok is None:
        with pytest.raises(B.BackfillError) as ei:
            B.acknowledge_block(root, "synthetic-operator", NOW + timedelta(days=3650))
        assert ei.value.code == "ACK_TOO_EARLY" and "fail closed" in str(ei.value)
    else:
        st = B.acknowledge_block(root, "synthetic-operator", NOW + timedelta(days=days_ok))
        assert st["status"] == "INTERRUPTED" and st["block_history"][-1]["retry_after"] == value


def test_dryrun_block_without_retry_after_keeps_the_same_day_rule_only(tmp_path):
    d = fx(tmp_path)
    set_transport(d, FEED_B, [{"status": 403, "headers": {}}])
    out = tmp_path / "out"
    assert run(d, out)["stop"]["code"] == "HTTP_403"
    root = str(out / "kiro-run")
    blk = RS.load(root)["block"]
    assert blk["status"] == 403 and blk["retry_after"] is None and blk["blocked_at"] == "2026-12-09T00:00:00Z"
    with pytest.raises(B.BackfillError):
        B.acknowledge_block(root, "synthetic-operator", NOW + timedelta(hours=1))
    assert B.acknowledge_block(root, "synthetic-operator", NOW + timedelta(days=1))["status"] == "INTERRUPTED"


# --------------------------------------------------------------------------------------------- static and module checks

def test_dryrun_module_imports_no_network_module_and_is_not_wired_into_cli_or_scheduler():
    src = (REPO / "src" / "adp" / "kiro_dryrun.py").read_text(encoding="utf-8")
    mods = set()
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0:
            mods.add((n.module or "").split(".")[0])
        elif isinstance(n, ast.ImportFrom):
            assert n.module != "cli"
    assert not mods & KT.NETWORK_MODULES, mods
    assert "--publish" not in src and "publish=" not in src
    assert "kiro_dryrun" not in (REPO / "src" / "adp" / "cli.py").read_text(encoding="utf-8")
    sched = REPO / "docs" / "ops" / "scheduled-tasks"
    for p in (sched.rglob("*") if sched.exists() else []):
        if p.is_file():
            assert "kiro_dryrun" not in p.read_text(encoding="utf-8", errors="ignore"), p
    assert "_testing_permit" not in src  # the runner never replaces the real permission gate


def test_no_artifact_is_written_under_the_repository(tmp_path):
    before = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=str(REPO), capture_output=True, text=True).stdout
    d, out, res = ok_run(tmp_path)
    paths = [(out / r).resolve() for r in list(res["artifacts"]) + [res["evidence"]]]
    assert paths and all(not str(p).startswith(str(REPO.resolve()) + os.sep) for p in paths)
    after = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=str(REPO), capture_output=True, text=True).stdout
    assert before == after


def test_cli_entry_point_has_no_publish_flag(tmp_path):
    env = dict(os.environ, PYTHONPATH=str(REPO / "src"))
    env.pop("ADP_KIRO_VIEW", None)
    base = [sys.executable, "-m", "adp.kiro_dryrun", "--fixtures", str(FX), "--now", "2026-12-09T00:00:00Z"]
    ok = subprocess.run(base + ["--out", str(tmp_path / "out")], capture_output=True, text=True, env=env, cwd=str(tmp_path))
    assert ok.returncode == 0, ok.stderr
    assert json.loads(ok.stdout)["outcome"] == "COMPLETED"
    bad = subprocess.run(base + ["--out", str(tmp_path / "o2"), "--publish"], capture_output=True, text=True, env=env, cwd=str(tmp_path))
    assert bad.returncode == 2 and "unrecognized arguments: --publish" in bad.stderr and not (tmp_path / "o2").exists()
    repo = subprocess.run(base + ["--out", str(REPO / "data" / "x")], capture_output=True, text=True, env=env, cwd=str(tmp_path))
    assert repo.returncode == 2 and json.loads(repo.stdout)["code"] == "OUT_DIR_IN_REPO" and not (REPO / "data" / "x").exists()


def test_committed_approvals_are_bound_to_the_committed_budgets_and_registry():
    reg = Registry(load(FX, "registry.json")["registry"], now=NOW)
    budgets = {b["budget_id"]: b for b in load(FX, "budgets.json")["budgets"]}
    for a in load(FX, "approvals.json")["approvals"]:
        assert AP.verify_budget_approval(budgets[a["budget_id"]], a, reg, NOW)["approval_id"] == a["approval_id"]
    decl = load(FX, "declaration.json")["declaration"]
    assert decl["digest"] == KS.declaration_digest(decl) == decl["approval"]["digest"]
    for s in reg.doc["sources"]:
        assert all(KT.reserved_target(e) for e in s["endpoints"]) and not s["source_id"].startswith("kiro-")


# ----------------------------------------------------------------------- WP7.1-E switches in kiro_backfill and kiro_view

def test_backfill_refuses_an_attribute_only_simulated_transport(tmp_path):
    from test_adp_wp6_backfill import approval, budget, registry, rss

    class OldFake:  # the shape the WP6 tests used before WP7.1-E: an attribute, not an issued transport
        simulated = True

        def __call__(self, url):
            return B.Response(200, rss(1))
    bud, reg = budget(), registry()
    with pytest.raises(B.BackfillError) as e:
        B.run_backfill(tmp_path / "kiro-state", bud, reg, OldFake(), NOW, sleep=lambda s: None, approval=approval(bud, reg))
    assert e.value.code == "TRANSPORT_NOT_SIMULATED" and str(e.value).endswith(KT.TRANSPORT_NOT_SYNTHETIC)
    assert not (tmp_path / "kiro-state").exists()


def test_backfill_checks_the_transport_again_right_before_each_request(tmp_path, monkeypatch):
    from test_adp_wp6_backfill import PAGES, Sim, approval, budget, registry
    real, n = KT.require_synthetic, []

    def second_call_refuses(t):
        n.append(1)
        if len(n) >= 2:
            raise KT.TransportError(KT.TRANSPORT_NOT_SYNTHETIC, "revoked mid session")
        return real(t)
    sim = Sim()
    monkeypatch.setattr(B.KT, "require_synthetic", second_call_refuses)
    bud, reg = budget(), registry()
    r = B.run_backfill(tmp_path / "kiro-state", bud, reg, sim, NOW, sleep=lambda s: None, approval=approval(bud, reg))
    assert r["status"] == "FAILED" and r["stop_code"] == "TRANSPORT_NOT_SIMULATED" and sim.calls == []
    assert r["requests_total"] == 0 and RS.load(str(tmp_path / "kiro-state"))["block"]["url"] == PAGES[0]


def _scope_inputs(tmp_path):
    d, out, res = ok_run(tmp_path)
    reg = Registry(load(FX, "registry.json")["registry"], now=NOW)
    decl = load(FX, "declaration.json")["declaration"]
    ev = json.loads(rel(out, "runs/run-001/scope-evaluation.json"))
    return reg, decl, ev


def test_view_refuses_a_registry_other_than_the_one_the_scope_was_evaluated_with(tmp_path):
    reg, decl, ev = _scope_inputs(tmp_path)
    assert ev[KV.REGISTRY_FINGERPRINT_KEY] == KV.registry_fingerprint(reg)
    assert KV.build_view(ev, decl, [], reg, now=NOW)["scope"]["sentence"] == KS.NOT_COMPLETE_SENTENCE
    other = copy.deepcopy(reg.doc)
    other["sources"][0]["reeval_due"] = "2027-05-31"
    for wrong in (Registry(other, now=NOW), None):
        with pytest.raises(KV.ViewError, match=KV.VIEW_REGISTRY_MISMATCH):
            KV.build_view(ev, decl, [], wrong, now=NOW)
    with pytest.raises(KV.ViewError, match=KV.VIEW_REGISTRY_MISMATCH):
        KV.build_view(dict(ev, **{KV.REGISTRY_FINGERPRINT_KEY: None}), decl, [], reg, now=NOW)


def test_legacy_evaluation_needs_process_and_publish_for_scope_sources_in_the_view_registry(tmp_path):
    reg, decl, ev = _scope_inputs(tmp_path)
    legacy = {k: v for k, v in ev.items() if k != KV.REGISTRY_FINGERPRINT_KEY}
    assert KV.build_view(legacy, decl, [], reg, now=NOW)["scope"] is not None
    doc = copy.deepcopy(reg.doc)
    doc["sources"][2]["classification"] = {"scope": "IN_SCOPE", "prohibition_review": "RESOLVED", "scope_reason": "synthetic", "confirmed_terms": [], "unconfirmed": [], "collectable_range": "synthetic",
                             "technical_method": "synthetic", "known_prohibitions": [{"stages": ["PUBLISH"], "text": "synthetic known prohibition"}]}  # old: pop the PUBLISH evidence
    with pytest.raises(KV.ViewError, match="VIEW_REGISTRY_MISMATCH: scope source syn-page-c PUBLISH"):
        KV.build_view(legacy, decl, [], Registry(doc, now=NOW), now=NOW)


# ------------------------------------------------------------------------------------------- fixture regeneration
# `PYTHONPATH=src python3 tests/adp/test_adp_wp71_e2e.py` rewrites the committed fixtures (bodies, registry, budgets, approvals, declaration).

def _regenerate(target):  # pragma: no cover - maintenance helper
    from adp import kiro_division as KD
    from kiro_synth_registry import synthetic_source
    srcs = [("syn-feed-a", "OFFICIAL_FEED", FEED_A), ("syn-feed-b", "OFFICIAL_FEED", FEED_B), ("syn-page-c", "PERMITTED_WEB", PAGE_C)]
    entries = {
        "e1": ("Kiro IDE 1.2.0 adds spec templates", "1-2-0", "2026-03-01", "Sun, 01 Mar 2026 09:00:00 GMT",
               "Kiro IDE 1.2.0 introduces spec templates for teams. The spec template editor is in public preview. It requires a paid plan. "
               "To use it, open the spec panel and run the template command."),
        "e2": ("Kiro IDE 1.3.0 changes the default steering location", "1-3-0", "2026-04-15", "Wed, 15 Apr 2026 09:00:00 GMT",
               "Kiro IDE 1.3.0 changed the default steering file location. Existing projects remain compatible and no migration is "
               "required. A new agent hook runs on save."),
        "e3": ("Kiro IDE 1.4.0 adds a headless build command", "1-4-0", "2026-06-10", "Wed, 10 Jun 2026 09:00:00 GMT",
               "Kiro IDE 1.4.0 adds a headless build command for CI/CD pipelines. The command is only available in the terminal "
               "bridge. Configure it in the workspace settings."),
    }
    url = "https://docs.example/kiro-syn/changelog/%s"

    def rss(items):
        out = ['<?xml version="1.0" encoding="UTF-8"?>', '<rss version="2.0">', "  <channel>",
               "    <title>Synthetic Kiro changelog feed A (invented test data)</title>", "    <link>https://feed-a.example/</link>",
               "    <description>Invented test data. Not a real feed.</description>"]
        for k, text in items:
            t, sl, dd, rfc, _ = entries[k]
            out += ["    <item>", "      <title>%s</title>" % t, "      <link>%s</link>" % (url % sl),
                    '      <guid isPermaLink="false">syn-a-%s</guid>' % sl, "      <pubDate>%s</pubDate>" % rfc,
                    "      <category>IDE</category>", "      <description>%s</description>" % text, "    </item>"]
        return "\n".join(out + ["  </channel>", "</rss>", ""])

    def atom(items):
        out = ['<?xml version="1.0" encoding="utf-8"?>', '<feed xmlns="http://www.w3.org/2005/Atom">',
               "  <title>Synthetic Kiro changelog feed B (invented test data)</title>", "  <id>urn:syn:feed-b</id>",
               "  <updated>2026-06-10T09:00:00Z</updated>"]
        for k, text in items:
            t, sl, dd, rfc, _ = entries[k]
            out += ["  <entry>", "    <title>%s</title>" % t, '    <link rel="alternate" href="%s"/>' % (url % sl),
                    "    <id>urn:syn:b:%s</id>" % sl, "    <published>%sT09:00:00Z</published>" % dd,
                    "    <updated>%sT09:00:00Z</updated>" % dd, '    <content type="text">%s</content>' % text, "  </entry>"]
        return "\n".join(out + ["</feed>", ""])

    def html(items):
        out = ["<!doctype html>", '<html lang="en">', "<head><title>Synthetic Kiro changelog page C (invented test data)</title></head>",
               "<body>", "<main>"]
        for k, text in items:
            t, sl, dd, rfc, _ = entries[k]
            out += ['  <article data-product="ide">', "    <h2>%s</h2>" % t, '    <time datetime="%s">%s</time>' % (dd, dd),
                    '    <a rel="bookmark" href="%s">Permalink</a>' % (url % sl), "    <p>%s</p>" % text, "  </article>"]
        return "\n".join(out + ["</main>", "</body>", "</html>", ""])

    variants = {"base": ["e1", "e2"], "added": ["e1", "e2", "e3"], "updated": ["e1", "e2"]}
    for v, keys in variants.items():
        items = [(k, entries[k][4] + (" Update: templates now include steering examples." if v == "updated" and k == "e1" else ""))
                 for k in keys]
        for fn, text in (("feed-a.rss.xml", rss(items)), ("feed-b.atom.xml", atom(items)), ("page-c.html", html(items))):
            p = Path(target) / "bodies" / v / fn
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
    sources = []
    for n, (sid, method, ep) in enumerate(srcs):
        s = synthetic_source(sid, stages=PG.STAGES, n=n)
        s.update(method=method, endpoints=[ep], package_id="kiro")
        sources.append(s)
    doc = {"schema_version": "adp-sources/v1", "sources": sources}
    reg = Registry(doc, now=NOW)
    save(target, "registry.json", {"synthetic": True, "note": "Invented sources for the WP7.1-E dry run. Not real registry entries.",
                                   "registry": doc})
    budgets = [{"budget_id": "syn-budget-%s" % sid[4:], "source_id": sid, "pages": [ep], "max_requests_total": 60,
                "max_requests_per_session": 4, "max_pages": 1, "batch_size": 1, "max_sessions": 20, "min_delay_seconds": 1,
                "max_retries": 2, "max_analysis_per_session": 10, "approver": "synthetic-human", "approved_on": "2026-12-01",
                "expires_on": "2027-03-31", "terms_ref": "synthetic-terms-v1"} for sid, _, ep in srcs]
    save(target, "budgets.json", {"synthetic": True, "budgets": budgets})
    save(target, "approvals.json", {"synthetic": True, "approvals": [
        {"schema_version": AP.SCHEMA_VERSION, "approval_id": "syn-approval-%s" % b["source_id"][4:], "budget_id": b["budget_id"],
         "budget_digest": AP.budget_digest(b), "source_id": b["source_id"], "approved_by": "synthetic-human-approver",
         "approved_at": "2026-12-01T00:00:00Z", "expires_on": "2027-03-31",
         "permission_evidence_ref": AP.permission_evidence_ref(reg, b["source_id"], NOW)} for b in budgets]})
    ids = sorted(s[0] for s in srcs)
    decl = {"schema_version": KS.DECLARATION_SCHEMA, "package": "kiro", "declared_at": "2026-12-01", "valid_until": "2027-06-01",
            "package_snapshot": {"ide": ids, "cli": []},
            "approved_scope": [{"division": "ide", "source_id": sid,
                                "window": {"from": "2026-01-01", "to": "2026-12-31", "basis": "APPROVED_BACKFILL"}} for sid in ids],
            "declared_unsupported": [{"item": i, "reason_code": "NO_SOURCE", "review_date": "2027-01-15"} for i in KD.ITEMS if i != "ide"],
            "public_statement_ref": "syn-statement-v1"}
    save(target, "declaration.json", {"synthetic": True, "declaration": KS.approve(decl, "synthetic-human-reviewer", "2026-12-02")})
    save(target, "dryrun.json", {
        "schema_version": DR.FIXTURES_SCHEMA, "synthetic": True, "package": "kiro",
        "note": "WP7.1-E synthetic end-to-end dry run fixtures. Every host is reserved (RFC 2606); every source id is invented.",
        "registry": "registry.json", "declaration": "declaration.json", "budgets": "budgets.json", "approvals": "approvals.json",
        "divisions": {"divisions": {"ide": {"required_for_package": True, "verified_in_phase1": True, "source_ids": ids},
                                    "cli": {"required_for_package": True, "verified_in_phase1": False, "source_ids": []}},
                      "package_wide_source_ids": []},
        "limits": {"max_updates_per_run": 20},
        "transport": {u: [{"file": "bodies/base/%s" % BODY[u], "headers": {"ETag": '"syn-1"'}}] for u in ENDPOINTS}})


if __name__ == "__main__":  # pragma: no cover
    _regenerate(FX)
