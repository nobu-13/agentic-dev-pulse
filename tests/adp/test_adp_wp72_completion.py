"""WP7.2 completion (Tracks A and E): the Quality Gate is enforced on every preview path of the dry run, and release_status is bound to
source evidence so that the real collection level gate can reach PASS. Synthetic fixtures only, no network, no model.

No test here replaces the gate: every verdict comes from the unchanged AI-DLC gate (kiro_scope.run_gate_scoped). Only the refusal
tests that need a verdict the real gate cannot produce for these fixtures (UNKNOWN, missing) patch the gate, and they say so.
"""
import json
import os
import socket
import tempfile
from datetime import timedelta
from pathlib import Path

import pytest

from adp import kiro_dryrun as DR
from adp import kiro_release as KRL
from adp import kiro_review as KR
from kiro_release_fx import STATEMENT, copy_fx, only_in_entry, review_fx, rewrite
from test_adp_wp71_e2e import NOW, REPO, rel, step


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)
    monkeypatch.delenv("ADP_KIRO_VIEW", raising=False)


@pytest.fixture
def tmp_path():
    with tempfile.TemporaryDirectory(prefix="wp72-completion-") as d:
        yield Path(d).resolve()


def go(d, out, run_id="run-001", **kw):
    return DR.run_dry(str(d), str(out), now=NOW, run_id=run_id, **kw)


def gate(out, run_id="run-001"):
    return json.loads(rel(out, "runs/%s/gate-result.json" % run_id))


def no_preview(out, res):
    assert res["preview"] is None and not (Path(out) / "preview").exists()
    assert not list(Path(out).rglob("kiro-view.synthetic.json"))


def gate_records(out, run_id="run-001"):
    base = Path(out) / "runs" / run_id / "gate-run" / "updates"
    return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(base.glob("*.json"))]


def reason_codes(res):
    return res["stop"]["detail"]


# ------------------------------------------------------------------------------------------- Track E: the seven scenarios
def test_e1_evidence_backed_status_reaches_pass_and_a_preview_through_the_real_gate(tmp_path):
    out = tmp_path / "out"
    res = go(copy_fx(tmp_path), out)  # default run_dry, shared fixture, no hook, no patch
    g = gate(out)
    assert g["verdict"] == "PASS" and g["reason_codes"] == [] and res["outcome"] == "COMPLETED" and res["preview"]
    assert (out / res["preview"]).is_file() and json.loads(rel(out, res["preview"]))["data_origin"] == "SYNTHETIC"
    recs = gate_records(out)
    assert len(recs) == 2
    for rec in recs:
        b = rec["source_metadata"]["release_status_basis"]
        assert rec["release_status"] == "stable" and rec["source_metadata"]["release_status_code"] is None
        assert b["statement"] == "Release status: stable." and b["anchor"].startswith("https://docs.example/")
        assert b["product"] == "ide" and b["version"] in ("1.2.0", "1.3.0") and b["scope"] == "record" and b["confirmed_at"].startswith("2026-")
        assert b["source_id"].startswith("syn-")
    assert gate(out)["scope_declaration"]["waived"], "the scope is partial and the waiver is recorded, it is not what makes this PASS"
    assert KR.validate_package(json.loads(rel(out, "private-review/run-001/human-review-package.json"))) == []


def test_e2_missing_evidence_stays_unknown_and_the_gate_says_review(tmp_path):
    out = tmp_path / "out"
    res = go(review_fx(tmp_path), out)
    assert gate(out)["verdict"] == "REVIEW" and "review.unknown_status" in gate(out)["reason_codes"]
    assert res["stop"]["code"] == "GATE_REVIEW_REFUSED"
    no_preview(out, res)
    # the version of 1.2.0 says "public preview" about a feature: that is not a release statement and is not read as one
    for rec in gate_records(out):
        assert rec["release_status"] == "unknown" and rec["source_metadata"]["release_status_basis"] is None
        assert rec["source_metadata"]["release_status_code"] == KRL.NO_STATEMENT


def test_e3_contradicting_sources_block(tmp_path):
    d = copy_fx(tmp_path)
    f = d / "bodies" / "base" / "feed-a.rss.xml"  # the RSS copy of 1.2.0 says preview, the Atom and HTML copies say stable
    t = f.read_text(encoding="utf-8")
    head, tail = t.split("Kiro IDE 1.3.0", 1)
    f.write_text(head.replace(STATEMENT, " Release status: preview.") + "Kiro IDE 1.3.0" + tail, encoding="utf-8")
    out = tmp_path / "out"
    res = go(d, out)
    g = gate(out)
    assert g["verdict"] == "BLOCK" and KRL.GATE_CHECK_CONTRADICTION in g["reason_codes"]
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "GATE_BLOCK"
    no_preview(out, res)
    p = json.loads(rel(out, "private-review/run-001/human-review-package.json"))
    assert p["gate"]["verdict"] == "BLOCK" and p["preview_refusal_codes"] == ["GATE_BLOCK"]
    assert g["scope_declaration"]["waived"], "PARTIAL_SCOPE_DECLARED did not waive the contradiction"


def test_e4_scope_limited_statement_applies_only_where_it_names(tmp_path):
    ok = copy_fx(tmp_path / "ok")
    rewrite(ok, lambda t: t.replace(STATEMENT, " Release status: stable (product: ide)."))
    out = tmp_path / "out-ok"
    res = go(ok, out)
    assert gate(out)["verdict"] == "PASS" and res["preview"]
    assert {r["source_metadata"]["release_status_basis"]["scope"] for r in gate_records(out)} == {"product=ide"}
    other = copy_fx(tmp_path / "other")  # the same sentence for another product: it says nothing about this record
    rewrite(other, lambda t: t.replace(STATEMENT, " Release status: stable (product: cli)."))
    out2 = tmp_path / "out-other"
    res2 = go(other, out2)
    assert gate(out2)["verdict"] == "REVIEW" and res2["stop"]["code"] == "GATE_REVIEW_REFUSED"
    assert {r["source_metadata"]["release_status_code"] for r in gate_records(out2)} == {KRL.SCOPE_MISMATCH}
    no_preview(out2, res2)
    ver = copy_fx(tmp_path / "ver")  # a version qualifier that names another version
    rewrite(ver, lambda t: t.replace(STATEMENT, " Release status: stable (version: 9.9.9)."))
    out3 = tmp_path / "out-ver"
    assert go(ver, out3)["stop"]["code"] == "GATE_REVIEW_REFUSED"


def test_e4b_one_entry_without_a_statement_keeps_the_whole_run_in_review(tmp_path):
    d = copy_fx(tmp_path)
    only_in_entry(d, "1.3.0", "")
    out = tmp_path / "out"
    res = go(d, out)
    assert gate(out)["verdict"] == "REVIEW" and res["stop"]["code"] == "GATE_REVIEW_REFUSED"
    codes = {r["version"]: r["source_metadata"]["release_status_code"] for r in gate_records(out)}
    assert codes == {"1.2.0": None, "1.3.0": KRL.NO_STATEMENT}
    no_preview(out, res)


@pytest.mark.parametrize("label", ["almost stable", "GA-ish", "released", "latest", "production ready"])
def test_e5_an_unknown_label_is_invalid_and_never_guessed(tmp_path, label):
    d = copy_fx(tmp_path)
    rewrite(d, lambda t: t.replace(STATEMENT, " Release status: %s." % label))
    out = tmp_path / "out"
    res = go(d, out)
    assert gate(out)["verdict"] == "REVIEW" and res["stop"]["code"] == "GATE_REVIEW_REFUSED"
    assert {r["release_status"] for r in gate_records(out)} == {"unknown"}
    assert {r["source_metadata"]["release_status_code"] for r in gate_records(out)} == {KRL.INVALID}
    no_preview(out, res)


def test_e5b_a_record_value_outside_the_enum_or_with_a_forged_basis_is_refused():
    class M:
        source_id, url, text = "syn-feed-a", "https://docs.example/x", "Kiro IDE 1.2.0 is out. Release status: stable."
    good = KRL.derive([M], "ide", "1.2.0", {"syn-feed-a": "2026-12-09T00:00:00Z"})
    assert good["release_status"] == "stable" and KRL.verify_basis("stable", good["basis"], [M], "ide", "1.2.0") == []
    for bad in ("GA", "Stable", "general", "", None, 1):
        assert KRL.verify_basis(bad, None, [M], "ide", "1.2.0") == ["RELEASE_STATUS_INVALID"]
    assert KRL.verify_basis("stable", None, [M], "ide", "1.2.0") == ["RELEASE_STATUS_BASIS_MISSING"]
    assert KRL.verify_basis("unknown", good["basis"], [M], "ide", "1.2.0") == ["RELEASE_STATUS_BASIS_UNEXPECTED"]
    assert "RELEASE_STATUS_BASIS_NOT_IN_SOURCE" in KRL.verify_basis("prerelease", good["basis"], [M], "ide", "1.2.0")
    assert "RELEASE_STATUS_BASIS_TARGET" in KRL.verify_basis("stable", good["basis"], [M], "ide", "1.3.0")
    assert "RELEASE_STATUS_BASIS_HASH" in KRL.verify_basis("stable", dict(good["basis"], statement="Release status: stable"), [M], "ide", "1.2.0")


def test_e5c_nothing_is_inferred_from_a_version_a_feature_label_or_a_missing_word():
    class M:
        source_id, url = "syn-feed-a", "https://docs.example/x"
        text = "Kiro IDE 1.0.0 is generally available to everyone. The feature is in public preview. Stable behaviour is expected."
    r = KRL.derive([M], "ide", "1.0.0", {"syn-feed-a": "2026-12-09T00:00:00Z"})
    assert r["release_status"] == "unknown" and r["basis"] is None and r["code"] == KRL.NO_STATEMENT
    assert KRL.derive([], "ide", "1.0.0", {})["release_status"] == "unknown"


def test_e6_evidence_replaced_after_the_gate_is_refused(tmp_path, monkeypatch):
    real = DR._step14

    def swap(r, st):
        real(r, st)
        p = next((Path(r.path(r.gate_dir)) / "updates").glob("*.json"))
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["source_metadata"]["release_status_basis"]["statement"] = "Release status: stable (forged)."
        p.write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(DR, "_step14", swap)
    out = tmp_path / "out"
    res = go(copy_fx(tmp_path), out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 15 and res["stop"]["code"] == "PREVIEW_BINDING_REFUSED"
    assert "ARTIFACT_HASH_MISMATCH" in reason_codes(res)
    no_preview(out, res)
    assert (out / "private-review" / "run-001" / "human-review-package.json").is_file()


def test_e6b_the_manifest_replaced_after_the_gate_is_refused(tmp_path, monkeypatch):
    real = DR._step14

    def swap(r, st):
        real(r, st)
        p = Path(r.path("runs/run-001/input-manifest.json"))
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["generated_at"] = "2026-01-01T00:00:00Z"
        p.write_text(json.dumps(doc), encoding="utf-8")
    monkeypatch.setattr(DR, "_step14", swap)
    out = tmp_path / "out"
    res = go(copy_fx(tmp_path), out)
    assert res["stop"]["step"] == 15 and "EVIDENCE_MISMATCH" in reason_codes(res)
    no_preview(out, res)


def test_e7_prompt_generation_mismatch_is_refused(tmp_path, monkeypatch):
    real = DR._step14

    def swap(r, st):
        real(r, st)
        monkeypatch.setattr(DR, "PROMPT_GENERATION", "another-generation")
    monkeypatch.setattr(DR, "_step14", swap)
    out = tmp_path / "out"
    res = go(copy_fx(tmp_path), out)
    assert res["stop"]["step"] == 15 and "PROMPT_GENERATION_MISMATCH" in reason_codes(res)
    no_preview(out, res)


# ------------------------------------------------------------------------------------------- Track A: the enforcement
@pytest.mark.parametrize("verdict,code", [("REVIEW", "GATE_REVIEW_REFUSED"), ("BLOCK", "GATE_BLOCK"), ("UNKNOWN", "GATE_VERDICT_UNKNOWN"),
                                          ("pass", "GATE_VERDICT_UNKNOWN"), ("", "GATE_VERDICT_UNKNOWN"), (None, "GATE_MISSING"),
                                          (["PASS"], "GATE_MISSING")])
@pytest.mark.parametrize("entry", ["run_dry", "run_publication_candidate"])
def test_a1_only_pass_writes_a_preview_on_both_entry_points(tmp_path, monkeypatch, verdict, code, entry):
    """Patches the gate to a verdict it cannot produce for this fixture (this proves the refusal, not the PASS path: see e1)."""
    real = DR.KS.run_gate_scoped

    def odd(*a, **k):
        return dict(real(*a, **k), verdict=verdict)
    monkeypatch.setattr(DR.KS, "run_gate_scoped", odd)
    out = tmp_path / "out"
    res = getattr(DR, entry)(str(copy_fx(tmp_path)), str(out), now=NOW, run_id="run-001")
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 11 and res["stop"]["code"] == code
    no_preview(out, res)
    assert res["analysed"] == [] and not (out / "kiro-analysis").exists()


def test_a2_a_missing_gate_result_at_the_preview_write_is_refused(tmp_path, monkeypatch):
    real = DR._step14

    def drop(r, st):
        real(r, st)
        r.gate_res = None
    monkeypatch.setattr(DR, "_step14", drop)
    out = tmp_path / "out"
    res = go(copy_fx(tmp_path), out)
    assert res["stop"]["step"] == 15 and res["stop"]["code"] == "GATE_MISSING" and "GATE_MISSING" in reason_codes(res)
    no_preview(out, res)


@pytest.mark.parametrize("what,code", [("binding", "BINDING_MISSING"), ("forged", "GATE_RESULT_MISMATCH"), ("stale", "GATE_STALE")])
def test_a3_missing_forged_and_stale_bindings_are_refused(tmp_path, monkeypatch, what, code):
    real = DR._step14

    def hook(r, st):
        real(r, st)
        if what == "binding":
            r.gate_binding = None
        elif what == "forged":  # a PASS that is not the result the binding was made for
            r.gate_res = dict(r.gate_res, reason_codes=["forged"])
        else:  # the gate result is reused three days later
            r.now = r.now + timedelta(days=3)
    monkeypatch.setattr(DR, "_step14", hook)
    out = tmp_path / "out"
    res = go(copy_fx(tmp_path), out)
    assert res["stop"]["step"] == 15 and code in reason_codes(res)
    no_preview(out, res)


def test_a4_the_gate_result_file_changed_after_the_gate_is_refused(tmp_path, monkeypatch):
    real = DR._step14

    def hook(r, st):
        real(r, st)
        p = Path(r.path("runs/run-001/gate-result.json"))
        p.write_text(p.read_text(encoding="utf-8").replace("PASS", "PASS ", 1), encoding="utf-8")
    monkeypatch.setattr(DR, "_step14", hook)
    out = tmp_path / "out"
    res = go(copy_fx(tmp_path), out)
    assert res["stop"]["step"] == 15 and "GATE_RESULT_MISMATCH" in reason_codes(res)
    no_preview(out, res)


def test_a5_an_exception_in_the_binding_check_is_a_refusal_not_a_preview(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("binding check broke")
    monkeypatch.setattr(DR.KR, "verify_binding", boom)
    out = tmp_path / "out"
    res = go(copy_fx(tmp_path), out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 15
    no_preview(out, res)


def test_a6_the_preview_writer_cannot_be_reached_without_the_authorization(tmp_path):
    r = DR._Run(str(tmp_path), str(tmp_path / "out"), NOW, "run-001", str(tmp_path / "out" / "kiro-run"))
    with pytest.raises(DR.DryRunError) as e:
        r.write("preview/run-001/kiro-view.synthetic.json", b"{}")
    assert e.value.code == "PREVIEW_WRITE_UNAUTHORIZED" and not (tmp_path / "out" / "preview").exists()
    with pytest.raises(DR._Stop) as s:  # no gate result on the run at all
        DR._write_preview(r, "preview/run-001/kiro-view.synthetic.json", b"{}")
    assert s.value.code == "GATE_MISSING" and not (tmp_path / "out" / "preview").exists()


def test_a7_partial_scope_declaration_never_exempts(tmp_path):
    out = tmp_path / "out"
    res = go(review_fx(tmp_path), out)
    g = gate(out)
    assert g["scope_declaration"]["scope_state"] == "PARTIAL_SCOPE_DECLARED" and g["scope_declaration"]["waived"]
    assert res["stop"]["code"] == "GATE_REVIEW_REFUSED"
    assert KR.preview_eligibility(dict(g, verdict="REVIEW"))["allowed"] is False
    no_preview(out, res)


def test_a8_refusals_still_write_diagnostics_in_a_different_place_and_state(tmp_path):
    out = tmp_path / "out"
    res = go(review_fx(tmp_path), out)
    pf = out / "private-review" / "run-001" / "human-review-package.json"
    p = json.loads(pf.read_text(encoding="utf-8"))
    assert p["state"] == "PENDING_HUMAN_REVIEW" and p["private"] is True and p["publishable"] is False and p["approval"] is None
    assert p["schema_version"] != "adp-kiro-view/v1" and pf.parent.parent.name != "preview"
    assert (out / "evidence").is_dir() and (out / "runs" / "run-001" / "gate-result.json").is_file() and res["evidence"]
    assert not (REPO / "private-review").exists()


def test_a9_no_stale_gate_is_reused_between_runs(tmp_path):
    d = copy_fx(tmp_path)
    out = tmp_path / "out"
    r1 = go(d, out)
    assert r1["preview"]
    rewrite(d, lambda t: t.replace(STATEMENT, ""), "updated")  # the next run is judged again, from its own artifacts
    from test_adp_wp71_e2e import set_bodies
    set_bodies(d, "updated")
    r2 = go(d, out, "run-002", )
    assert r2["outcome"] == "REFUSED" and r2["stop"]["code"] == "GATE_REVIEW_REFUSED" and not (out / "preview" / "run-002").exists()
    assert (out / "preview" / "run-001").is_dir()


def test_a10_the_opt_out_does_not_exist(tmp_path):
    import inspect
    assert inspect.signature(DR.run_dry).parameters["strict_preview"].default is True
    for n, entry in enumerate((DR.run_dry, DR.run_publication_candidate)):
        with pytest.raises(DR.DryRunError) as e:
            entry(str(copy_fx(tmp_path / str(n))), str(tmp_path / "o"), now=NOW, run_id="run-001", strict_preview=False)
        assert e.value.code == "STRICT_PREVIEW_REQUIRED"
    assert not (tmp_path / "o").exists()


@pytest.mark.parametrize("fixture,exit_code,preview", [(copy_fx, 0, True), (review_fx, 1, False)])
@pytest.mark.parametrize("flag", [[], ["--strict-preview"]])
def test_a11_cli_has_no_bypass(tmp_path, capsys, fixture, exit_code, preview, flag):
    out = tmp_path / "out"
    rc = DR.main(["--fixtures", str(fixture(tmp_path)), "--out", str(out), "--now", "2026-12-09T00:00:00Z"] + flag)
    doc = json.loads(capsys.readouterr().out)
    assert rc == exit_code and bool(doc["preview"]) is preview and (out / "preview").exists() is preview
    if not preview:
        assert doc["outcome"] == "REFUSED" and doc["stop"]["code"] == "GATE_REVIEW_REFUSED"
    with pytest.raises(SystemExit):
        DR.main(["--fixtures", str(tmp_path), "--out", str(out), "--publish"])


def test_a12_the_gate_and_the_threshold_are_unchanged():
    from adp import gate as G
    assert G.DEFAULT_SEVERITY["review.unknown_status"] == "REVIEW" and G.DEFAULT_CONFIG["prerelease_policy"] == "UNDECIDED"
