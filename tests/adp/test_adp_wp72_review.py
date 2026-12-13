"""WP7.2-C/D: availability inference (XR-2), revision compatibility adapter, JA/EN structural parity stub, preview eligibility,
Gate-Artifact binding and the private Human Review Package. Synthetic data only, no network, no model.

Each control has at least one test that fails when the control is disabled (see docs/evidence/phase-2/wp7-2/feat003-mutation-results.json).
"""
import copy
import json
import os
import shutil
import socket
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from adp import kiro_analysis as KA
from adp import kiro_approval as AP
from adp import kiro_dryrun as DR
from adp import kiro_review as KR
from adp import kiro_revision_compat as RC
from adp import permission_gate as PG
from adp.registry import Registry
from adp_helpers import NOW
from kiro_release_fx import review_fx
from kiro_synth_registry import synthetic_registry

REPO = Path(__file__).resolve().parents[2]
FX = REPO / "tests" / "adp" / "fixtures" / "kiro_synthetic" / "e2e"
RUN_NOW = datetime(2026, 12, 9, 0, 0, 0, tzinfo=timezone.utc)
SID = "kiro-syn-src"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)


# ------------------------------------------------------------------------------------------------ availability (XR-2)
@pytest.mark.parametrize("text", [
    "Tokyo: Kiro is generally available.",
    "Pro plan: Kiro is generally available.",
    "Kiro is generally available\nfor Pro users.",
    "Kiro is generally available in\nTokyo only.",
    "Kiro is generally available.\nFor Pro users only.",
    "Kiro is generally available.\nIn Tokyo only.",
    "Kiro is generally available on macOS.",
    "Kiro is generally available outside the EU.",
    "Kiro will be generally available next year.",
    "Kiro was deprecated.", "Kiro was retired.",
    'A user wrote "Kiro is generally available".',
])
def test_availability_insufficient_or_scoped_evidence_is_unknown(text):
    r = KA.assess_availability(text)
    assert r["status"] == "UNKNOWN", r


@pytest.mark.parametrize("text", [
    "Kiro is generally available.", "Kiro is generally available as of today.", "Kiro is generally\navailable.",
    "Kiro is generally available in all regions.", "Kiro is generally available. In addition, docs were updated.",
])
def test_availability_unscoped_present_tense_claim_is_still_ga(text):
    assert KA.assess_availability(text)["status"] == "GA"


@pytest.mark.parametrize("text", ["Kiro CLI is generally available.", "The Foo product is generally available.",
                                  "Kiro and Foo are generally available."])
def test_availability_subject_mismatch_is_unknown_when_a_product_is_named(text):
    assert KA.assess_availability(text)["status"] == "GA"  # without a product the subject is not checked (legacy behaviour)
    r = KA.assess_availability(text, product="Kiro")
    assert r["status"] == "UNKNOWN" and "SUBJECT_MISMATCH" in r["reasons"]


def test_availability_subject_match_keeps_ga():
    assert KA.assess_availability("Kiro is generally available.", product="Kiro")["status"] == "GA"


# ------------------------------------------------------------------------------------------------ revision compatibility
def st(claims, **over):
    d = {"schema_version": RC.INPUT_SCHEMA, "synthetic": True, "record_id": "kiro-ide-syn1", "claims": claims, "scope_sha256": "s1",
         "evidence_sha256": "e1", "prompt_generation": "g1", "origin": "AGENT_ANALYSIS", "independent_reanalysis": False}
    d.update(over)
    return d


C1 = {"id": "c1", "type": "SOURCE_FACT", "text": "Kiro adds feature X."}
C2 = {"id": "c2", "type": "ORIGINAL_INSIGHT", "text": "This may help teams."}


def scen(prev, cur):
    return RC.classify_revision(prev, cur)


def test_new_unchanged_and_candidate_state():
    r = scen(None, st([C1]))
    assert r["scenarios"] == ["NEW"] and not r["awaiting_independent_reanalysis"]
    assert r["state"] == "CANDIDATE_UNAPPROVED" and r["approval"] is None and r["phase11_contract"] == "NOT_ADOPTED"
    r = scen(st([C1]), st([C1]))
    assert r["scenarios"] == ["UNCHANGED"] and not r["awaiting_independent_reanalysis"]


@pytest.mark.parametrize("name,cur,expected", [
    ("claim added", st([C1, C2]), {"CORRECTION_CANDIDATE", "CLAIM_ADDED"}),
    ("claim removed", st([]), {"CORRECTION_CANDIDATE", "CLAIM_REMOVED"}),
    ("type change", st([dict(C1, type="TECHNICAL_INTERPRETATION")]), {"CORRECTION_CANDIDATE", "CLAIM_TYPE_CHANGED"}),
    ("text change", st([dict(C1, text="Kiro adds feature Y.")]), {"CORRECTION_CANDIDATE", "CLAIM_TEXT_CHANGED"}),
    ("scope change", st([C1], scope_sha256="s2"), {"SCOPE_CHANGED"}),
    ("evidence change", st([C1], evidence_sha256="e2"), {"CORRECTION_CANDIDATE", "EVIDENCE_CHANGED"}),
    ("prompt change", st([C1], prompt_generation="g2"), {"PROMPT_CHANGED"}),
    ("hand edit", st([C1], origin="HAND_EDIT"), {"CORRECTION_CANDIDATE", "HAND_EDIT"}),
])
def test_every_revision_scenario_awaits_an_independent_reanalysis(name, cur, expected):
    r = scen(st([C1]), cur)
    assert set(r["scenarios"]) == expected, name
    assert r["awaiting_independent_reanalysis"] is True and r["approval"] is None and r["state"] == "CANDIDATE_UNAPPROVED"


def test_independent_reanalysis_clears_the_wait_but_a_hand_edit_never_does():
    # FEAT-004 (Track D) changed this expectation. Before: independent_reanalysis=True cleared the wait (False). After: the boolean is
    # self-asserted and ignored, so the wait stays (True) and independence is not proven; see revision-provenance-hardening.md.
    r = scen(st([C1]), st([C1], prompt_generation="g2", independent_reanalysis=True))
    assert r["awaiting_independent_reanalysis"] is True and r["independence"] == "NOT_PROVEN"
    assert r["self_asserted_flag"] == {"value": True, "effect": "IGNORED"} and r["independence_verified"] is False
    r = scen(st([C1]), st([C1], origin="HAND_EDIT", independent_reanalysis=True))
    assert r["awaiting_independent_reanalysis"] is True


def test_phase11_candidates_are_not_ingested_and_phase2_shape_is_strict():
    for doc in (dict(st([C1]), schema_version="adp-revision/1"), dict(st([C1]), content_revision={"x": 1}), dict(st([C1]), is_new_analysis=True)):
        with pytest.raises(RC.CompatError) as e:
            RC.classify_revision(None, doc)
        assert e.value.code == "PHASE11_CANDIDATE_NOT_INGESTED"
    for doc, code in ((st([C1], synthetic=False), "INPUT_NOT_SYNTHETIC"), (dict(st([C1]), extra=1), "INPUT_UNKNOWN_KEYS"),
                      (st([C1], origin="MODEL"), "INPUT_ORIGIN_INVALID"), (st([C1, C1]), "INPUT_MALFORMED"),
                      (st([dict(C1, type="FACT")]), "INPUT_MALFORMED"), (dict(st([C1]), schema_version="x"), "INPUT_SCHEMA_UNKNOWN")):
        with pytest.raises(RC.CompatError) as e:
            RC.classify_revision(None, doc)
        assert e.value.code == code
    with pytest.raises(RC.CompatError) as e:
        RC.classify_revision(st([C1]), st([C1], record_id="kiro-ide-other"))
    assert e.value.code == "RECORD_ID_MISMATCH"


# ------------------------------------------------------------------------------------------------ JA / EN parity (stub)
def par(en, ja, et="SOURCE_FACT", jt="SOURCE_FACT"):
    return RC.check_claim_parity(en, ja, et, jt)


def test_parity_accepts_a_structurally_equal_pair():
    assert par("Kiro 1.2 adds 3 hooks.", "Kiro 1.2 は 3 個のフックを追加します。") == []


@pytest.mark.parametrize("en,ja,et,jt,code", [
    ("Kiro adds 3 hooks.", "Kiro は 4 個のフックを追加します。", "SOURCE_FACT", "SOURCE_FACT", "NUMBER_MISMATCH"),
    ("Kiro 1.2 adds hooks.", "Kiro 1.3 はフックを追加します。", "SOURCE_FACT", "SOURCE_FACT", "NUMBER_MISMATCH"),
    ("Kiro v1.2 adds hooks.", "Kiro 2.0 はフックを追加します。", "SOURCE_FACT", "SOURCE_FACT", "VERSION_MISMATCH"),
    ("Kiro adds hooks.", "新機能としてフックを追加します。", "SOURCE_FACT", "SOURCE_FACT", "PRODUCT_MISMATCH"),
    ("The Pro plan adds hooks.", "フックを追加します。Kiro", "SOURCE_FACT", "SOURCE_FACT", "PLAN_MISMATCH"),
    ("Kiro is available in Tokyo.", "Kiro は利用できます。", "SOURCE_FACT", "SOURCE_FACT", "REGION_MISMATCH"),
    ("Kiro is available in us-east-1.", "Kiro は eu-west-1 で利用できます。", "SOURCE_FACT", "SOURCE_FACT", "REGION_MISMATCH"),
    ("Kiro does not support hooks.", "Kiro はフックに対応しています。", "SOURCE_FACT", "SOURCE_FACT", "NEGATION_MISMATCH"),
    ("Kiro supports hooks.", "Kiro はフックに対応していません。", "SOURCE_FACT", "SOURCE_FACT", "NEGATION_MISMATCH"),
    ("Kiro hooks are not stated.", "Kiro のフックは記載がありません。", "UNKNOWN", "SOURCE_FACT", "UNKNOWN_MISMATCH"),
    ("Kiro hooks help.", "Kiro のフックは役立ちます。", "SOURCE_FACT", "ORIGINAL_INSIGHT", "FACT_INSIGHT_MISMATCH"),
])
def test_parity_mismatches_are_named(en, ja, et, jt, code):
    assert code in par(en, ja, et, jt)


def test_parity_pairs_report_is_labelled_a_stub_and_does_not_claim_a_translation_review():
    r = RC.check_pairs([{"id": "a", "en": "Kiro adds 3 hooks.", "ja": "Kiro は 4 個のフックを追加します。", "en_type": "SOURCE_FACT",
                         "ja_type": "SOURCE_FACT"}])
    assert r["label"] == "STRUCTURAL_STUB" and r["ok"] is False and r["translation_review"] == "NOT_EXECUTED" and "a" in r["mismatches"]


# ------------------------------------------------------------------------------------------------ preview eligibility
def gate(verdict, **kw):
    return dict({"verdict": verdict, "reason_codes": [], "checks": []}, **kw)


def test_only_pass_allows_a_preview():
    assert KR.preview_eligibility(gate("PASS")) == {"allowed": True, "code": "PASS"}
    assert KR.preview_eligibility(gate("REVIEW")) == {"allowed": False, "code": "GATE_REVIEW_REFUSED"}
    assert KR.preview_eligibility(gate("BLOCK")) == {"allowed": False, "code": "GATE_BLOCK"}
    for bad in (gate("UNKNOWN"), gate("pass"), gate(None), gate("WAIVED"), {"checks": []}):
        assert KR.preview_eligibility(bad) == {"allowed": False, "code": "GATE_VERDICT_UNKNOWN" if isinstance(bad.get("verdict"), str) else "GATE_MISSING"}
    for missing in (None, {}, [], "PASS"):
        assert KR.preview_eligibility(missing) == {"allowed": False, "code": "GATE_MISSING"}


@pytest.mark.parametrize("verdict", ["REVIEW", "BLOCK"])
def test_partial_scope_declared_exempts_nothing(verdict):
    g = gate(verdict, scope_declaration={"scope_state": "PARTIAL_SCOPE_DECLARED", "applied": True, "waived": ["completeness.partial"]})
    assert KR.preview_eligibility(g)["allowed"] is False


# ------------------------------------------------------------------------------------------------ gate artifact binding
FILES = {"plan.json": '{"a": 1}', "updates/u1.json": '{"b": 2}'}


def reg(stages=(PG.STAGE_PROCESS, PG.STAGE_PUBLISH, PG.STAGE_REDISTRIBUTE)):
    return synthetic_registry([SID], stages)


def ctx(**over):
    d = dict(prompt_generation="g1", evidence_sha256="e" * 64, registry=reg(), now=NOW)
    d.update(over)
    return d


def bound(g=None, **over):
    g = g or gate("PASS")
    kw = dict(prompt_generation="g1", evidence_sha256="e" * 64, registry=reg(), source_ids=[SID], now=NOW)
    kw.update(over)
    return g, KR.bind_gate(g, FILES, **kw)


def codes(binding, g, files=None, **over):
    c = ctx()
    c.update(over)
    return KR.verify_binding(binding, g, FILES if files is None else files, **c)


def test_an_untouched_binding_holds_and_allows_the_preview_but_grants_no_approval():
    g, b = bound()
    assert codes(b, g) == []
    r = KR.authorize_preview(g, b, FILES, **ctx())
    assert r == {"allowed": True, "codes": []}
    assert "approval" not in json.dumps(b).lower() or b["approval_digests"] == []
    assert not any(k in b for k in KR.FORBIDDEN_PACKAGE_KEYS)


def test_review_and_block_and_missing_gate_are_refused_even_with_an_intact_binding():
    for v, code in (("REVIEW", "GATE_REVIEW_REFUSED"), ("BLOCK", "GATE_BLOCK")):
        g, b = bound(gate(v))
        r = KR.authorize_preview(g, b, FILES, **ctx())
        assert r["allowed"] is False and code in r["codes"]
    r = KR.authorize_preview(None, None, FILES, **ctx())
    assert r["allowed"] is False and "GATE_MISSING" in r["codes"] and "BINDING_MISSING" in r["codes"]
    with pytest.raises(KR.ReviewError):
        KR.bind_gate(None, FILES, **dict(prompt_generation="g", evidence_sha256="e", registry=reg(), source_ids=[SID], now=NOW))


def test_artifact_changed_after_the_gate_is_refused_and_the_same_hash_is_not_approval():
    g, b = bound()
    changed = dict(FILES, **{"updates/u1.json": '{"b": 3}'})
    assert "ARTIFACT_HASH_MISMATCH" in codes(b, g, changed)
    assert "ARTIFACT_HASH_MISMATCH" in codes(b, g, dict(FILES, extra="x"))
    assert "ARTIFACT_HASH_MISMATCH" in codes(b, g, {k: v for k, v in FILES.items() if k != "plan.json"})
    # an equal hash only says "same bytes": a REVIEW gate over the same bytes is still refused, and no approval appears
    g2, b2 = bound(gate("REVIEW"))
    assert b2["artifact_sha256"] == b["artifact_sha256"]
    assert KR.authorize_preview(g2, b2, FILES, **ctx())["allowed"] is False
    assert b2["approval_digests"] == [] and "approval" not in b2


def test_swapped_gate_result_is_refused():
    g, b = bound(gate("REVIEW", reason_codes=["x"]))
    other = gate("PASS")
    assert "GATE_RESULT_MISMATCH" in codes(b, other)
    assert "GATE_RESULT_MISMATCH" in codes(b, dict(g, reason_codes=[]))
    g_pass, b_pass = bound()
    forged = dict(b_pass, verdict="PASS")
    assert "BINDING_SELF_HASH_MISMATCH" in codes(forged | {"gate_result_sha256": "0" * 64}, g_pass)


def test_binding_tamper_and_malformed_binding():
    g, b = bound()
    assert codes(dict(b, artifact_sha256="0" * 64), g) == ["BINDING_SELF_HASH_MISMATCH"]
    assert codes({"x": 1}, g) == ["BINDING_MALFORMED"] and codes("x", g) == ["BINDING_MALFORMED"] and codes(None, g) == ["BINDING_MISSING"]


def test_stale_gate_is_refused():
    g, b = bound()
    assert codes(b, g, now=NOW + timedelta(days=1)) == []
    assert "GATE_STALE" in codes(b, g, now=NOW + timedelta(days=2))
    assert "GATE_STALE" in codes(b, g, now=NOW - timedelta(days=1))


def test_prompt_generation_change_is_refused():
    g, b = bound()
    assert "PROMPT_GENERATION_MISMATCH" in codes(b, g, prompt_generation="g2")


def test_evidence_change_is_refused():
    g, b = bound()
    assert "EVIDENCE_MISMATCH" in codes(b, g, evidence_sha256="f" * 64)


def test_registry_change_is_refused():
    g, b = bound()
    other = synthetic_registry([SID, "kiro-syn-other"])
    assert "REGISTRY_MISMATCH" in codes(b, g, registry=other)


def test_permission_revocation_is_refused():
    g, b = bound()
    got = codes(b, g, registry=reg(stages=(PG.STAGE_PROCESS, PG.STAGE_REDISTRIBUTE)))
    assert "PERMISSION_REVOKED" in got
    doc = copy.deepcopy(reg().doc)
    doc["sources"][0]["permission_evidence"]["PUBLISH"].update(revoked=True, revoked_at="2026-12-02")
    assert "PERMISSION_REVOKED" in codes(b, g, registry=Registry(doc, now=NOW))
    assert "PERMISSION_REVOKED" in codes(b, g, registry=synthetic_registry(["kiro-syn-other"]))  # source no longer registered


def _approval():
    def load(n):
        return json.loads((FX / n).read_text(encoding="utf-8"))
    r = Registry(load("registry.json")["registry"], now=RUN_NOW)
    budget = next(x for x in load("budgets.json")["budgets"] if x["budget_id"] == "syn-budget-feed-a")
    appr = next(x for x in load("approvals.json")["approvals"] if x["budget_id"] == "syn-budget-feed-a")
    return r, budget, appr


def test_stale_and_changed_approval_is_refused():
    r, budget, appr = _approval()
    AP.verify_budget_approval(budget, appr, r, RUN_NOW)
    g = gate("PASS")
    b = KR.bind_gate(g, FILES, prompt_generation="g1", evidence_sha256="e", registry=r, source_ids=["syn-feed-a"], now=RUN_NOW,
                     validity_days=300, approvals=[(budget, appr)])
    base = dict(prompt_generation="g1", evidence_sha256="e", registry=r)
    assert KR.verify_binding(b, g, FILES, now=RUN_NOW, approvals=[(budget, appr)], **base) == []
    late = datetime(2027, 4, 2, tzinfo=timezone.utc)  # approval expires_on is 2027-03-31
    assert "APPROVAL_STALE" in KR.verify_binding(b, g, FILES, now=late, approvals=[(budget, appr)], **base)
    changed = dict(budget, max_pages_per_run=budget.get("max_pages_per_run", 1) + 1) if "max_pages_per_run" in budget else dict(budget, note="x")
    assert "APPROVAL_STALE" in KR.verify_binding(b, g, FILES, now=RUN_NOW, approvals=[(changed, appr)], **base)
    assert "APPROVAL_STALE" in KR.verify_binding(b, g, FILES, now=RUN_NOW, approvals=[], **base)
    assert "APPROVAL_STALE" in KR.verify_binding(b, g, FILES, now=RUN_NOW, approvals=[(budget, dict(appr, approved_by=budget["approver"]))], **base)


# ------------------------------------------------------------------------------------------------ human review package
def pkg(**kw):
    g = gate("REVIEW", reason_codes=["review.unknown_status"],
             checks=[{"id": "review.unknown_status", "severity": "REVIEW", "result": "FAILED", "detail": "release_status unknown", "unit": "u1"}])
    return KR.build_package("run-x", g, refusal_codes=["GATE_REVIEW_REFUSED"], artifact_sha256="a" * 64, source_ids=[SID], registry=reg(), now=NOW,
                            **kw)


def test_package_is_pending_private_unpublishable_and_has_no_approval():
    p = pkg()
    assert p["state"] == "PENDING_HUMAN_REVIEW" and p["private"] is True and p["publishable"] is False and p["approval"] is None
    assert p["gate"]["verdict"] == "REVIEW" and p["preview_refusal_codes"] == ["GATE_REVIEW_REFUSED"]
    assert p["diagnostics"][0]["id"] == "review.unknown_status" and p["data_origin"] == "SYNTHETIC"
    assert "Same hash does not imply human approval" in p["statement"]
    assert KR.validate_package(p) == []
    assert "\u2014" not in json.dumps(p, ensure_ascii=False)


def test_package_validator_refuses_approval_state_and_site_conversion_fields():
    p = pkg()
    for mut in (dict(p, state="APPROVED"), dict(p, approval={"by": "x"}), dict(p, publishable=True), dict(p, private=False),
                dict(p, approval_token="t"), dict(p, items=[{"approved_record": {}}]), dict(p, site_data={}), dict(p, data_origin="REAL")):
        assert KR.validate_package(mut), mut
    with pytest.raises(KR.ReviewError):
        KR.write_package("/tmp/never-written", str(REPO), dict(p, state="APPROVED"))


def test_package_is_written_outside_the_repository_only(tmp_path):
    p = pkg()
    path = KR.write_package(str(tmp_path), str(REPO), p)
    assert path.endswith("private-review/run-x/human-review-package.json") and json.loads(Path(path).read_text(encoding="utf-8")) == p
    for out in (str(REPO / "site"), str(REPO / "data"), str(REPO)):
        with pytest.raises(KR.ReviewError) as e:
            KR.write_package(out, str(REPO), p)
        assert e.value.code == "PACKAGE_PATH_INSIDE_REPO"
    assert not (REPO / "private-review").exists() and not (REPO / "site" / "private-review").exists()
    with pytest.raises(KR.ReviewError):
        KR.write_package(str(tmp_path), str(REPO), dict(p, run_id="../x"))


# ------------------------------------------------------------------------------------------------ dry run wiring
def fx(tmp_path):
    d = tmp_path / "fx"
    shutil.copytree(FX, d)
    return d


def run(tmp_path, **kw):
    out = tmp_path / "out"
    return out, DR.run_dry(str(fx(tmp_path)), str(out), now=RUN_NOW, run_id="run-001", **kw)


def run_review(tmp_path, **kw):
    out = tmp_path / "out"
    return out, DR.run_dry(str(review_fx(tmp_path)), str(out), now=RUN_NOW, run_id="run-001", **kw)


def test_strict_preview_refuses_review_with_diagnostics_and_a_private_package_and_no_preview(tmp_path):
    out, res = run_review(tmp_path, strict_preview=True)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 11 and res["stop"]["code"] == "GATE_REVIEW_REFUSED"
    assert res["preview"] is None and not (out / "preview").exists() and res["analysed"] == []
    p = json.loads((out / "private-review" / "run-001" / "human-review-package.json").read_text(encoding="utf-8"))
    assert KR.validate_package(p) == [] and p["state"] == "PENDING_HUMAN_REVIEW" and p["gate"]["verdict"] == "REVIEW"
    assert p["preview_refusal_codes"] == ["GATE_REVIEW_REFUSED"] and any(d["id"] == "review.unknown_status" for d in p["diagnostics"])
    gate_result = json.loads((out / "runs" / "run-001" / "gate-result.json").read_text(encoding="utf-8"))
    assert gate_result["scope_declaration"]["waived"], "PARTIAL_SCOPE_DECLARED waived the partial checks and still did not allow the preview"


def test_default_run_refuses_review_and_still_writes_a_private_package(tmp_path):
    """WP7.2 completion: the default used to continue on REVIEW and write a preview (legacy behaviour). It now refuses."""
    out, res = run_review(tmp_path)
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "GATE_REVIEW_REFUSED" and res["preview"] is None
    assert not (out / "preview").exists()
    p = json.loads((out / "private-review" / "run-001" / "human-review-package.json").read_text(encoding="utf-8"))
    assert p["state"] == "PENDING_HUMAN_REVIEW" and p["publishable"] is False
    assert not (REPO / "private-review").exists()


def test_block_verdict_stops_without_preview_and_with_a_package(tmp_path, monkeypatch):
    real = DR.KS.run_gate_scoped

    def blocked(*a, **k):
        r = dict(real(*a, **k))
        r["verdict"], r["reason_codes"] = "BLOCK", ["raw_text.secret"]
        return r
    monkeypatch.setattr(DR.KS, "run_gate_scoped", blocked)
    out, res = run(tmp_path)
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "GATE_BLOCK" and res["preview"] is None and not (out / "preview").exists()
    assert (out / "private-review" / "run-001" / "human-review-package.json").is_file()


@pytest.mark.parametrize("verdict", ["UNKNOWN", None])
def test_unknown_or_missing_verdict_stops_even_without_strict(tmp_path, monkeypatch, verdict):
    real = DR.KS.run_gate_scoped

    def odd(*a, **k):
        r = dict(real(*a, **k))
        r["verdict"] = verdict
        return r
    monkeypatch.setattr(DR.KS, "run_gate_scoped", odd)
    out, res = run(tmp_path)
    assert res["outcome"] == "REFUSED" and res["preview"] is None and not (out / "preview").exists()


@pytest.mark.parametrize("tamper", ["artifact", "prompt", "registry_permission"])
def test_preview_is_refused_when_the_binding_no_longer_holds_at_step_15(tmp_path, monkeypatch, tamper):
    real = DR._step14

    def hook(r, st):
        real(r, st)
        if tamper == "artifact":
            p = Path(r.path(r.gate_dir)) / "plan.json"
            p.write_text(p.read_text(encoding="utf-8") + " ", encoding="utf-8")
        elif tamper == "prompt":
            monkeypatch.setattr(DR, "PROMPT_GENERATION", "other-generation")
        else:
            sid = DR._scope_source_ids(r.decl)[0]
            r.registry.get(sid)["permission_evidence"]["PUBLISH"].update(revoked=True, revoked_at="2026-12-02")
    monkeypatch.setattr(DR, "_step14", hook)
    out, res = run(tmp_path)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] in (14, 15), res["stop"]
    assert res["preview"] is None and not (out / "preview").exists()
    if res["stop"]["step"] == 15:  # a revoked permission is refused by the permission gate before the binding check
        assert res["stop"]["code"] == ("PUBLISH_NOT_PERMITTED" if tamper == "registry_permission" else "PREVIEW_BINDING_REFUSED")
