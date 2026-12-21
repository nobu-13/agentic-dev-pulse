"""WP4 scope declaration, PARTIAL_SCOPE_DECLARED, publication contract and scoped gate. completeness-design.md section 6.
Synthetic data only, no network. The Quality Gate (src/adp/gate.py) is exercised unchanged."""
import copy
import hashlib
import json
import os
import socket
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from adp import collection as C
from adp import division as DV
from adp import gate as G
from adp import kiro_scope as KS
from adp import permission_gate as PG
from adp.registry import REGISTRY_PATH
from adp.util import REPO_ROOT, read_json
from adp_helpers import NOW, make_plan, make_record, make_registry, make_source, write_run
from test_adp_permission_gate import reg_doc, synth

GATE_SRC = os.path.join(str(REPO_ROOT), "src", "adp", "gate.py")
GATE_BLOB_SHA = "07596fc8401bbca55adc97be4970f52bc18006ea"  # git blob sha of src/adp/gate.py (WP4 baseline 24cdebeb...; updated for EVIDENCE_BASED per update publishability)
LOCKED_SHA = "9811f9831b2d1b608fdd5cf04ad5717cd7ed718a5cb9a71fec5c940c188b1a0a"  # sha256 of sorted(LOCKED_BLOCK)
AIDLC_GOLDEN_SHA256 = "b39022ef7e1c35ea829f028ebb9b7e05b85c882090baaa4bd783d86db94857bb"
REG = make_registry(make_source())
ALL = KS.KD.ITEMS


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)


def permit_all(sid, stage):
    return PG.Decision(True, PG.PERMITTED, "PERMITTED", stage, sid, "")


@pytest.fixture(autouse=True)
def permit_all_hook():
    """The only way to replace the Permission Gate is this module private, pytest-only context manager. It is not a public parameter."""
    with KS._testing_permit(permit_all):
        yield


@pytest.fixture
def real_gate():
    with KS._testing_permit(None):  # None: the real gate, nested inside the autouse hook
        yield


def report(crew_status="OK", crew_scope="COMPLETE_HISTORY", base_ok=True, extra_wide=None):
    cfg = {"divisions": {"ide": {"required_for_package": True, "verified_in_phase1": False, "source_ids": []},
                         "crew": {"required_for_package": True, "verified_in_phase1": True, "source_ids": ["syn-tags"]}},
           "package_wide_source_ids": list(extra_wide or [])}
    outs = [C.SourceOutcome("syn-tags", "REQUIRED", crew_status, 1, scope=crew_scope)]
    col = C.CollectionResult("syn", C.completeness(outs), outs, [], {})
    return DV.evaluate(cfg, col)


def declaration(**over):
    d = {"schema_version": KS.DECLARATION_SCHEMA, "package": "syn", "declared_at": "2026-12-01", "valid_until": "2027-06-01",
         "package_snapshot": {"ide": [], "crew": ["syn-tags"]},
         "approved_scope": [{"division": "crew", "source_id": "syn-tags",
                             "window": {"from": "2026-01-01", "to": "2026-12-01", "basis": "APPROVED_BACKFILL"}}],
         "declared_unsupported": [{"item": i, "reason_code": "NO_SOURCE", "review_date": "2026-12-01"}
                                  for i in ALL if i != "crew"],
         "public_statement_ref": "statement-v1"}
    d.update(over)
    return KS.approve(d, "human-reviewer", "2026-12-02")


def codes(errs):
    return {c for c, _ in errs}


def check(decl, rep=None, now=NOW):
    return KS.validate_declaration(decl, rep or report(), None, now)


# ------------------------------------------------------------------ section 6 declaration tests
def test_t1_no_declaration_divisions_uncovered_blocks_as_today(tmp_path):
    rep = report()
    assert rep["package_state"] == "COLLECTION_PARTIAL" and rep["blocking_divisions"] == ["ide"]
    r = make_record()
    d = write_run(str(tmp_path / "run"), make_plan([r], state="COLLECTION_PARTIAL"), [r])
    plain = G.run_gate(d, REG, None, None, None, NOW)
    scoped = KS.run_gate_scoped(d, REG, None, rep, None, None, None, NOW)
    assert scoped == plain and plain["verdict"] == "BLOCK"
    ev = KS.evaluate_scope(None, rep)
    assert ev["scope_state"] == KS.NO_DECLARATION and ev["package_state"] == "COLLECTION_PARTIAL"


def partial_record(**over):
    """A record that states its own collection honestly (COLLECTION_PARTIAL). The gate check completeness.claimed is not waived."""
    r = make_record(**over)
    r["collection"]["status"] = "COLLECTION_PARTIAL"
    return r


def scoped_run(tmp_path, decl, rep=None, rec=None, plan=None, name="run"):
    r = rec or partial_record()
    p = plan or make_plan([r], state="COLLECTION_PARTIAL")
    d = write_run(str(tmp_path / name), p, [r])
    return KS.run_gate_scoped(d, REG, decl, rep or report(), None, None, None, NOW), d


def test_t2_valid_declaration_partial_scope_and_package_completeness_waived(tmp_path):
    decl = declaration()
    assert check(decl) == []
    res, d = scoped_run(tmp_path, decl)
    assert res["verdict"] == "PASS" and res["scope_declaration"]["applied"] is True
    assert sorted(res["scope_declaration"]["waived"]) == ["completeness.failed", "completeness.partial"]
    assert {c["id"] for c in res["checks"] if c["result"] == "WAIVED"} == {"completeness.failed", "completeness.partial"}
    assert G.run_gate(d, REG, None, None, None, NOW)["verdict"] == "BLOCK"  # the gate itself is unchanged
    ev = KS.evaluate_scope(decl, report(), None, NOW)
    assert ev["scope_state"] == KS.PARTIAL_SCOPE_DECLARED and ev["package_state"] == "PARTIAL_SCOPE_DECLARED"
    assert ev["scope_completeness"] == {"state": "COMPLETE", "approved_items": ["crew"]}


def test_t3_declaration_omits_a_division_fails():
    decl = declaration(declared_unsupported=[u for u in declaration()["declared_unsupported"] if u["item"] != "mobile"])
    assert "ITEM_OMITTED" in codes(check(decl))
    decl = declaration(declared_unsupported=[u for u in declaration()["declared_unsupported"] if u["item"] != "ide"])
    assert ("ITEM_OMITTED", "ide") in check(decl)
    assert KS.evaluate_scope(decl, report(), None, NOW)["scope_state"] == KS.DECLARATION_INVALID


def test_item_in_both_lists_or_unknown_item_fails():
    dup = declaration()["declared_unsupported"] + [{"item": "crew", "reason_code": "NO_SOURCE", "review_date": "2026-12-01"}]
    assert "ITEM_DUPLICATED" in codes(check(declaration(declared_unsupported=dup)))
    odd = declaration()["declared_unsupported"] + [{"item": "wearables", "reason_code": "NO_SOURCE", "review_date": "2026-12-01"}]
    assert "ITEM_UNKNOWN" in codes(check(declaration(declared_unsupported=odd)))


def test_t4_unconfirmed_permission_fails_real_registry_and_synthetic_registry(real_gate):
    decl = declaration()
    only_acquire = reg_doc(synth("ACQUIRE", "GRANTED", "good", sid="syn-tags", valid_registry=True))
    # collection-first: unconfirmed PROCESS and PUBLISH would be allowed, so they are recorded as known prohibitions to keep the refusal
    only_acquire["sources"][0]["classification"] = {
        "scope": "IN_SCOPE", "prohibition_review": "RESOLVED", "scope_reason": "synthetic", "confirmed_terms": [], "unconfirmed": [], "collectable_range": "synthetic",
        "technical_method": "synthetic", "known_prohibitions": [{"stages": ["PROCESS", "PUBLISH"], "text": "synthetic"}]}
    errs = KS.validate_declaration(decl, report(), only_acquire, NOW)
    perm = [d for c, d in errs if c == "SOURCE_PERMISSION_NOT_PERMITTED"]
    assert len(perm) == 2 and all("syn-tags" in d for d in perm) and not any("ACQUIRE" in d for d in perm)
    unregistered = KS.validate_declaration(decl, report(), reg_doc(), NOW)
    assert "SOURCE_PERMISSION_NOT_PERMITTED" in codes(unregistered)
    real = KS.validate_declaration(decl, report(), None, NOW)  # real sources.json knows no syn-tags
    assert "SOURCE_PERMISSION_NOT_PERMITTED" in codes(real)


def test_real_kiro_sources_are_unconfirmed_so_a_declaration_naming_them_fails():
    reg = read_json(str(REGISTRY_PATH))
    for sid in ("kiro-crew-release-meta", "kiro-changelog-page"):  # disabled sources: refused at every required stage
        for st in KS.REQUIRED_STAGES:
            assert not PG.permit(sid, st, reg, NOW).allowed
    for st in KS.REQUIRED_STAGES:  # the owner-enabled Crew source is allowed, but never as a recorded grant
        d = PG.permit("kiro-crew-git-tags", st, reg, NOW)
        assert d.allowed and d.state == "UNCONFIRMED" and d.code == PG.COLLECTABLE_CODE


def test_t5_in_scope_source_collection_partial_blocks():
    decl = declaration()
    rep = report(crew_status="FAILED")
    assert rep["divisions"]["crew"]["collection_state"] != "COMPLETE"
    assert {"IN_SCOPE_NOT_COMPLETE", "SOURCE_NOT_OK", "BASE_NOT_COMPLETE"} <= codes(check(decl, rep))
    rep = report(crew_scope="LIMITED")
    assert rep["divisions"]["crew"]["collection_state"] == "COLLECTION_PARTIAL"
    assert "IN_SCOPE_NOT_COMPLETE" in codes(check(decl, rep))


def test_t5b_scoped_gate_does_not_waive_when_a_source_failed(tmp_path):
    rep = report(crew_status="FAILED")
    p = make_plan([make_record()], state="COLLECTION_PARTIAL", req_status="FAILED")
    res, _ = scoped_run(tmp_path, declaration(), rep=rep, plan=p)
    assert res["verdict"] == "BLOCK" and res["scope_declaration"]["applied"] is False


def test_t6_declaration_edited_after_approval_invalidates_approval():
    decl = declaration()
    edited = copy.deepcopy(decl)
    edited["approved_scope"][0]["window"]["to"] = "2026-12-31"
    assert "DIGEST_MISMATCH" in codes(check(edited))
    re_digested = dict(edited, digest=KS.declaration_digest(edited))  # digest recomputed but approval still bound to the old one
    assert "APPROVAL_DIGEST_MISMATCH" in codes(check(re_digested))
    noappr = {k: v for k, v in decl.items() if k != "approval"}
    assert check(noappr)[0][0] == "DECLARATION_SCHEMA"
    blank = copy.deepcopy(decl)
    blank["approval"]["approved_by"] = " "
    assert "APPROVAL_MISSING" in codes(check(blank))


def test_t6b_edited_declaration_blocks_in_scoped_gate(tmp_path):
    edited = declaration()
    edited["valid_until"] = "2030-01-01"
    res, _ = scoped_run(tmp_path, edited)
    assert res["verdict"] == "BLOCK" and res["scope_declaration"]["reason"] == "DECLARATION_NOT_VALID"


def test_t7_expired_declaration_blocks(tmp_path):
    decl = declaration(valid_until="2026-12-05")
    assert "DECLARATION_EXPIRED" in codes(check(decl))
    res, _ = scoped_run(tmp_path, decl)
    assert res["verdict"] == "BLOCK" and res["scope_declaration"]["applied"] is False
    assert "DECLARATION_DATES" in codes(check(declaration(valid_until="2026-11-01")))


def test_t8_declared_unsupported_item_counted_as_covered_fails():
    decl = declaration()
    ev = KS.evaluate_scope(decl, report(), None, NOW)
    cov = ev["product_coverage"]
    assert KS.verify_coverage_report(cov, decl) == []
    assert cov["items"]["ide"] == KS.UNSUPPORTED_DECLARED and cov["items"]["crew"] == KS.COVERED
    assert cov["counts"] == {"COVERED": 1, "NOT_COVERED": 0, "UNSUPPORTED_DECLARED": 8, "UNKNOWN": 0}
    bad = copy.deepcopy(cov)
    bad["items"]["ide"] = KS.COVERED
    assert {"DECLARED_ITEM_COUNTED_COVERED", "COVERED_COUNT_MISMATCH"} <= codes(KS.verify_coverage_report(bad, decl))
    bad = copy.deepcopy(cov)
    bad["all_products_complete"] = True
    assert "ALL_COMPLETE_WITH_UNCOVERED_ITEM" in codes(KS.verify_coverage_report(bad, decl))


def test_t9_aidlc_package_unchanged_golden():
    rows = []
    from adp_helpers import aidlc_details
    for x in aidlc_details():  # the AI-DLC records only; records of other packages are validated generically
        r = x["record"]
        rows.append([r["update_id"], r["source_url"], r.get("canonical_key"), r.get("content_sha256"), x["human_review"].get("reviewed_content_sha256")])
    assert len(rows) == 34
    # the golden pins the registered revisions; the current data differs only by merge-gated content updates (adp_helpers, test-contract-mapping.md)
    from adp_helpers import aidlc_34_contract_problems
    assert aidlc_34_contract_problems(AIDLC_GOLDEN_SHA256) == []


def test_t9b_aidlc_has_no_declaration_so_scoped_gate_equals_gate(tmp_path):
    for state in ("COMPLETE", "COLLECTION_PARTIAL"):
        r = make_record()
        d = write_run(str(tmp_path / state), make_plan([r], state=state), [r])
        assert KS.run_gate_scoped(d, REG, None, None, None, None, None, NOW) == G.run_gate(d, REG, None, None, None, NOW)


def test_gate_is_not_edited_and_locked_checks_are_not_weakened():
    blob = hashlib.sha1(b"blob %d\0" % os.path.getsize(GATE_SRC) + open(GATE_SRC, "rb").read()).hexdigest()
    assert blob == GATE_BLOB_SHA
    assert {"completeness.failed", "completeness.claimed", "coverage.plan", "permission.publish", "quote.limit"} <= G.LOCKED_BLOCK
    assert hashlib.sha256(json.dumps(sorted(G.LOCKED_BLOCK)).encode()).hexdigest() == LOCKED_SHA
    with pytest.raises(G.ConfigError):
        G.resolve_severity({"severity": {"completeness.failed": "REVIEW"}})
    kq = read_json(os.path.join(str(REPO_ROOT), "packages", "kiro", "quality.json"))
    assert kq["severity"] == {"completeness.partial": "REVIEW", "review.unknowns": "REVIEW", "review.unknown_status": "REVIEW"}


# ------------------------------------------------------------------ never COMPLETE with an uncovered division
def test_package_never_complete_with_an_uncovered_division():
    rep = report()
    for decl in (None, declaration()):
        ev = KS.evaluate_scope(decl, rep, None, NOW)
        assert ev["package_state"] != "COMPLETE" and ev["product_coverage"]["all_products_complete"] is False
    assert KS.evaluate_scope(declaration(), rep, None, NOW)["package_state"] == "PARTIAL_SCOPE_DECLARED"
    # the real kiro package: every required division but crew has no source
    cfg = read_json(os.path.join(str(REPO_ROOT), "packages", "kiro", "package.json"))
    outs = [C.SourceOutcome("kiro-crew-git-tags", "REQUIRED", "OK", 1, scope="COMPLETE_HISTORY")]
    krep = DV.evaluate(cfg, C.CollectionResult("kiro", "COMPLETE", outs, [], {}))
    ev = KS.evaluate_scope(None, krep)
    assert krep["package_complete"] is False and ev["package_state"] == "COLLECTION_PARTIAL"
    assert ev["product_coverage"]["items"]["mobile"] == KS.UNKNOWN and ev["product_coverage"]["items"]["ide"] == KS.NOT_COVERED


def test_all_five_divisions_covered_is_still_not_all_products_complete():
    cfg = {"divisions": {d: {"required_for_package": True, "verified_in_phase1": True, "source_ids": ["s-" + d]} for d in KS.KD.PACKAGE_DIVISIONS}}
    outs = [C.SourceOutcome("s-" + d, "REQUIRED", "OK", 1, scope="COMPLETE_HISTORY") for d in KS.KD.PACKAGE_DIVISIONS]
    rep = DV.evaluate(cfg, C.CollectionResult("x", "COMPLETE", outs, [], {}))
    ev = KS.evaluate_scope(None, rep)
    assert rep["package_complete"] is True and ev["product_coverage"]["all_products_complete"] is False
    assert ev["product_coverage"]["counts"]["UNKNOWN"] == 4  # Extensions, Models, Mobile, Agents


def test_package_changed_new_division_or_source_returns_to_existing_behavior():
    decl = declaration()
    rep = report()
    rep2 = copy.deepcopy(rep)
    rep2["divisions"]["crew"]["sources"]["syn-new"] = {"status": "OK", "role": "REQUIRED"}
    assert "PACKAGE_CHANGED" in codes(check(decl, rep2))
    rep3 = copy.deepcopy(rep)
    rep3["divisions"]["web"] = copy.deepcopy(rep["divisions"]["ide"])
    assert "PACKAGE_CHANGED" in codes(check(decl, rep3))


def test_window_basis_feed_only_and_bad_windows_rejected():
    for basis in ("FEED_ONLY", "RSS"):
        d = declaration()
        a = copy.deepcopy(d["approved_scope"])
        a[0]["window"]["basis"] = basis
        base = {k: v for k, v in d.items() if k not in ("digest", "approval")}
        assert "WINDOW_BASIS_INVALID" in codes(check(KS.approve(dict(base, approved_scope=a), "h", "2026-12-02")))
    a = declaration()["approved_scope"]
    a[0]["window"] = {"from": "2026-12-02", "to": "2026-01-01", "basis": "APPROVED_BACKFILL"}
    assert "WINDOW_INVALID" in codes(check(declaration(approved_scope=a)))


def test_source_must_belong_to_division_and_every_source_named():
    a = [{"division": "crew", "source_id": "other", "window": {"from": "2026-01-01", "to": "2026-12-01", "basis": "APPROVED_BACKFILL"}}]
    assert {"SOURCE_NOT_IN_DIVISION", "SOURCE_OMITTED"} <= codes(check(declaration(approved_scope=a)))
    a = [{"division": "mobile", "source_id": "syn-tags", "window": {"from": "2026-01-01", "to": "2026-12-01", "basis": "APPROVED_BACKFILL"}}]
    assert "ITEM_NOT_A_DIVISION" in codes(check(declaration(approved_scope=a)))


def test_bad_unsupported_reason_and_date_rejected():
    u = declaration()["declared_unsupported"]
    u[0] = dict(u[0], reason_code="BECAUSE")
    u[1] = dict(u[1], review_date="2026-13-45")
    assert {"UNSUPPORTED_REASON", "UNSUPPORTED_REVIEW_DATE"} <= codes(check(declaration(declared_unsupported=u)))


def test_base_state_partial_is_not_waivable_including_package_wide_sources():
    cfg = {"divisions": {"ide": {"required_for_package": True, "verified_in_phase1": False, "source_ids": []},
                         "crew": {"required_for_package": True, "verified_in_phase1": True, "source_ids": ["syn-tags"]}},
           "package_wide_source_ids": ["syn-wide"]}
    outs = [C.SourceOutcome("syn-tags", "REQUIRED", "OK", 1, scope="COMPLETE_HISTORY"), C.SourceOutcome("syn-wide", "REQUIRED", "DISABLED", 0)]
    rep = DV.evaluate(cfg, C.CollectionResult("syn", C.completeness(outs), outs, [], {}))
    assert rep["base_package_state"] != "COMPLETE"
    decl = declaration(package_snapshot={"ide": [], "crew": ["syn-tags"]})
    assert "BASE_NOT_COMPLETE" in codes(check(decl, rep))


# ------------------------------------------------------------------ scoped gate: nothing else is waived
def test_other_checks_still_apply_under_a_valid_declaration(tmp_path):
    r = partial_record()
    r["claims"][0]["evidence_refs"] = ["missing-ref"]
    res, _ = scoped_run(tmp_path, declaration(), rec=r)
    assert res["verdict"] == "BLOCK" and res["scope_declaration"]["applied"] is True
    failed = {c["id"] for c in res["checks"] if c["result"] == "FAILED"}
    assert failed and not failed & {"completeness.partial"}


def test_record_claiming_complete_in_a_partial_package_is_not_waived(tmp_path):
    res, _ = scoped_run(tmp_path, declaration(), rec=make_record())  # collection.status COMPLETE
    assert res["verdict"] == "BLOCK" and "completeness.claimed" in {c["id"] for c in res["checks"] if c["result"] == "FAILED"}


def test_quote_limit_dedupe_and_schema_still_block(tmp_path):
    r = partial_record()
    r["evidence_references"][0]["excerpt"] = "word " * 60
    res, _ = scoped_run(tmp_path, declaration(), rec=r)
    assert res["verdict"] == "BLOCK" and "quote.limit" in {c["id"] for c in res["checks"] if c["result"] == "FAILED"}
    r2 = partial_record()
    d = write_run(str(tmp_path / "dup"), make_plan([r2], state="COLLECTION_PARTIAL"), [r2])
    out = KS.run_gate_scoped(d, REG, declaration(), report(),
                             None, {r2["update_id"]: {"content_sha256": r2["content_sha256"], "canonical_key": "other"}}, None, NOW)
    assert "dedupe.published" in {c["id"] for c in out["checks"] if c["result"] == "FAILED"} and out["verdict"] == "BLOCK"


def test_record_outside_scope_or_window_is_not_waived(tmp_path):
    for i, (why, rec) in enumerate({
        "RECORD_OUT_OF_SCOPE": partial_record(source_id="other-src"),
        "RECORD_OUT_OF_WINDOW": partial_record(published_date={"value": "2027-01-01", "precision": "day", "source": "synthetic"}),
    }.items()):
        res, _ = scoped_run(tmp_path, declaration(), rec=rec, plan=make_plan([rec], state="COLLECTION_PARTIAL"), name="r%d" % i)
        assert res["verdict"] == "BLOCK" and res["scope_declaration"]["reason"] == "RECORD_OUT_OF_SCOPE", why
    r = partial_record()
    p = make_plan([r], state="COLLECTION_PARTIAL")
    d = write_run(str(tmp_path / "w"), p, [partial_record(published_date={"value": "2027-01-01", "precision": "day", "source": "synthetic"})])
    errs = KS.records_in_scope(d, read_json(os.path.join(d, "plan.json")), declaration(), report())
    assert errs[0][0] == "RECORD_OUT_OF_WINDOW"


def test_plan_conditions_for_waiver(tmp_path):
    decl = declaration()
    r = partial_record()
    cases = {"PLAN_STATE_NOT_PARTIAL": make_plan([r], state="COLLECTION_FAILED", req_status="FAILED")}
    p = make_plan([r], state="COLLECTION_PARTIAL")
    p["package"] = "other"
    cases["PACKAGE_MISMATCH"] = p
    p = make_plan([r], state="COLLECTION_PARTIAL")
    p["source_completeness"]["required"].append({"source_id": "rogue", "status": "OK", "inventory_count": 0})
    cases["PLAN_SOURCE_UNKNOWN_TO_REPORT"] = p
    p = make_plan([r], state="COLLECTION_PARTIAL")
    p["source_completeness"]["required"][0]["scope"] = "LIMITED"
    cases["REQUIRED_SOURCE_NOT_HEALTHY"] = p
    for i, (why, plan) in enumerate(cases.items()):
        res, _ = scoped_run(tmp_path, decl, rec=r, plan=plan, name="p%d" % i)
        assert res["verdict"] == "BLOCK" and res["scope_declaration"]["applied"] is False
        if why != "PLAN_STATE_NOT_PARTIAL":
            assert res["scope_declaration"]["reason"] in (why, "PLAN_STATE_NOT_PARTIAL"), why


def test_a_flag_inside_plan_json_cannot_bypass(tmp_path):
    r = partial_record()
    p = make_plan([r], state="COLLECTION_PARTIAL")
    p["package_state"] = "PARTIAL_SCOPE_DECLARED"
    d = write_run(str(tmp_path / "flag"), p, [r])
    res = G.run_gate(d, REG, None, None, None, NOW)
    assert res["verdict"] == "BLOCK" and "schema.plan" in res["reason_codes"]
    p["partial_scope_declared"] = True
    p["package_state"] = "COLLECTION_PARTIAL"
    d = write_run(str(tmp_path / "flag2"), p, [r])
    assert G.run_gate(d, REG, None, None, None, NOW)["verdict"] == "BLOCK"


def test_waiver_without_records_still_waives_only_the_partial_check(tmp_path):
    p = make_plan([], state="COLLECTION_PARTIAL")
    d = write_run(str(tmp_path / "empty"), p, [])
    res = KS.run_gate_scoped(d, REG, declaration(), report(), None, None, None, NOW)
    assert res["verdict"] == "PASS" and res["scope_declaration"]["waived"] == ["completeness.partial"]


# ------------------------------------------------------------------ publication contract and statement
def test_publication_contract_and_public_statement():
    decl = declaration()
    ev = KS.evaluate_scope(decl, report(), None, NOW)
    c = KS.publication_contract(ev, decl)
    assert c["allowed"] is True and c["all_other_checks_apply"] is True and c["locked_checks_unchanged"] is True
    assert c["public_statement"]["sentence"] == "This list is not a complete record of Kiro changes."
    st = c["public_statement"]
    assert st["declared_at"] == "2026-12-01" and len(st["declared_unsupported"]) == 8 and st["approved_scope"][0]["division"] == "crew"
    assert {u["reason_code"] for u in st["declared_unsupported"]} == {"NO_SOURCE"}
    none = KS.publication_contract(KS.evaluate_scope(None, report()), decl)
    assert none["allowed"] is False and none["waivable_checks"] == [] and none["public_statement"] is None
    bad = KS.publication_contract(KS.evaluate_scope(declaration(valid_until="2026-12-05"), report(), None, NOW), decl)
    assert bad["allowed"] is False


def test_no_em_dash_in_new_modules_and_schemas():
    for rel in ("src/adp/kiro_pinning.py", "src/adp/kiro_division.py", "src/adp/kiro_scope.py",
                "schemas/kiro-input-manifest.schema.json", "schemas/kiro-scope-declaration.schema.json"):
        assert "\u2014" not in open(os.path.join(str(REPO_ROOT), rel), encoding="utf-8").read()


# ------------------------------------------------------------------ XR-1 v1 Major 3: no public override of the Permission Gate
def test_no_public_permit_parameter_replaces_the_gate(real_gate):
    import inspect
    for fn in (KS.validate_declaration, KS.evaluate_scope, KS.run_gate_scoped):
        assert "permit" not in inspect.signature(fn).parameters, fn.__name__
        assert not any(p.kind is p.VAR_KEYWORD for p in inspect.signature(fn).parameters.values()), fn.__name__
    with pytest.raises(TypeError):
        KS.validate_declaration(declaration(), report(), None, NOW, permit_all)  # the old positional override is gone
    with pytest.raises(TypeError):
        KS.evaluate_scope(declaration(), report(), None, NOW, permit=permit_all)
    # without the private test hook the real gate runs, and the real registry knows no syn-tags
    assert "SOURCE_PERMISSION_NOT_PERMITTED" in codes(KS.validate_declaration(declaration(), report(), None, NOW))


def test_only_tests_assign_the_private_hook():
    # WP7.1: the hook is no longer a module global, so no assignment can enable it, and nothing outside tests/ references it
    assert not hasattr(KS, "_TEST_PERMIT_HOOK")
    for top in ("src", "scripts", "site"):
        for root, dirs, files in os.walk(os.path.join(str(REPO_ROOT), top)):
            dirs[:] = [d for d in dirs if d not in ("node_modules", "__pycache__", ".git", "dist")]
            for f in files:
                if f.endswith((".py", ".mjs", ".js", ".ts", ".sh")):
                    with open(os.path.join(root, f), encoding="utf8", errors="replace") as fh:
                        text = fh.read()
                    assert "_TEST_PERMIT_HOOK" not in text, f
                    if f != "kiro_scope.py":
                        assert "_testing_permit" not in text and "_active_test_hook" not in text, f
    with open(os.path.join(str(REPO_ROOT), "src", "adp", "kiro_scope.py"), encoding="utf8") as fh:
        text = fh.read()
    code = [ln.strip() for ln in text.splitlines() if "_testing_permit" in ln and not ln.strip().startswith("#")]
    assert code == ["_testing_permit, _active_test_hook, _testing_permit_uses = _make_test_hook()"]  # defined once, never used in src
