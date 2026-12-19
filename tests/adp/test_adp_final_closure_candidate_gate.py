"""Final closure WP3 and WP4: Phase 1.1 rules at candidate generation, approval contract binding, prompt contract generations.

SYNTHETIC data and temporary copies only. Nothing under data/ is written. No real GitHub call: SimulatedRemote only.
"""
import copy
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from adp import adapters as A
from adp import analysis as AN
from adp import candidate_gate as CG
from adp import delivery as D
from adp import delivery_run as DR
from adp import gate as G
from adp import generator_contracts as GC
from adp import pinning as PIN
from adp import pipeline as PL
from adp import publish_check as PC
from adp import quality as Q
from adp.util import read_json, write_json
from adp_helpers import registered_era_data
from adp_helpers import NOW, FakeClient, file_resp, make_plan, make_record, make_registry, make_source, releases_resp, tags_resp, write_run
from test_adp_agentic import CFG, QUALITY, _ingest, _out, _out_c2, _prepare

ROOT = Path(__file__).resolve().parents[2]
DATA = str(ROOT / "data")
REG = make_registry(make_source())
BASE_COMMIT = "e2aea21c420b76867e6718f86115508d95a11359"  # origin/main, merge base of Phase 1.1


def _git(*args):
    try:
        return subprocess.run(["git", "-C", str(ROOT)] + list(args), capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None


def _cg(tmp_path, records, reg=REG, base_records=None, name="run"):
    d = write_run(str(tmp_path / name), make_plan(records), records)
    return CG.run_candidate_gate(d, reg, None, None, None, NOW, base_records=base_records), d


def _failed(res):
    return {c["id"] for c in res["checks"] if c["result"] == "FAILED"}


def _no_basis_i18n(o):
    for it in o["fields"]["applicability"]:
        it.pop("basis_i18n", None)
    return o


def _real(out, uid):
    p = os.path.join(out, "run", "updates", uid + ".json")
    r = read_json(p)
    r["synthetic"] = False
    write_json(p, r)


# ================================================================== call path: every candidate path uses the Candidate Gate
def test_call_path_candidate_paths_use_the_candidate_gate_and_reproductions_use_the_quality_gate():
    for rel in ("src/adp/pipeline.py", "src/adp/agentic.py", "src/adp/delivery_run.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "CG.run_candidate_gate(" in src and "G.run_gate(" not in src.replace("CG.run_candidate_gate(", ""), rel
    for rel in ("scripts/backfill_gate_rerun.py", "scripts/integrated_wp7_verify.py"):  # historical reproductions keep the gate of that time
        assert "G.run_gate(" in (ROOT / rel).read_text(encoding="utf-8")
    # The Quality Gate source is pinned by blob (Phase 2 pins it too, GATE_BLOB_SHA; the generator contract hashes its rule set). origin/main was
    # 24cdebeb; the only change since is the EVIDENCE_BASED per update completeness of COLLECTION_PARTIAL (Kiro only, rule set unchanged).
    assert PIN.git_blob_sha((ROOT / "src/adp/gate.py").read_bytes()) == "07596fc8401bbca55adc97be4970f52bc18006ea"


def test_call_path_publish_check_still_wires_phase11_findings():
    src = (ROOT / "src/adp/publish_check.py").read_text(encoding="utf-8")
    assert "Q.phase11_findings(" in src and "_check_phase11(rec, approved_review_digest(rec), registry, bad)" in src


# ================================================================== E2E: PASS, REVIEW, BLOCK
def test_E2E_pass_candidate(tmp_path):
    res, _ = _cg(tmp_path, [make_record()])
    assert res["verdict"] == "PASS" and res["reason_codes"] == []
    ids = {c["id"] for c in res["checks"]}
    assert {CG.check_id(c) for c in CG.TREE_CODES} | {CG.PROMPT_CHECK} <= ids
    assert res["candidate_gate"]["legacy_exemption"] is False
    assert res["candidate_gate"]["publication_contract"] == GC.PUBLICATION_CONTRACT_CURRENT
    assert res["candidate_gate"]["phase11_ruleset_sha256"] == GC.phase11_ruleset_sha256()


def test_E2E_review_candidate_reaches_the_draft_pr_dry_run(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    s = _ingest(tmp_path, reg, out, _out_c2(b))
    assert s["accepted"] == [uid] and s["gate_verdict"] == "REVIEW" and s["delivery_dry_run"] == []
    assert not [c for c in s["gate_reason_codes"] if c.startswith("phase11.") or c == CG.PROMPT_CHECK]
    res = DR.run_delivery(reg, QUALITY, out, NOW, D.SimulatedRemote(), {}, set(), execute=False, base_tip="0" * 40)
    assert res["gate_verdict"] == "REVIEW" and res["results"][0]["state"] == "DRY_RUN_OK"


def test_E2E_block_candidate_is_blocked_at_ingest_and_never_exported(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    s = _ingest(tmp_path, reg, out, _no_basis_i18n(_out(b)))
    assert s["accepted"] == [uid]  # the validator accepts the output; the Candidate Gate decides
    assert s["gate_verdict"] == "BLOCK" and "phase11.missing_language_field" in s["gate_reason_codes"]
    assert s["exported_items"] == 0 and s["delivery_dry_run"] == []
    gr = read_json(os.path.join(out, "gate-result.json"))
    assert gr["candidate_gate"]["quality_gate_verdict"] == "REVIEW"  # the Quality Gate alone would have let it through
    assert G.run_gate(os.path.join(out, "run"), reg, QUALITY, None, None, NOW)["verdict"] == "REVIEW"


@pytest.mark.parametrize("execute", [False, True])
def test_E2E_block_candidate_draft_pr_submission_is_refused(tmp_path, execute):
    reg, out, uid, b = _prepare(tmp_path)
    _ingest(tmp_path, reg, out, _no_basis_i18n(_out(b)))
    _real(out, uid)  # --execute refuses synthetic records first; make the BLOCK the only reason
    remote = D.SimulatedRemote()
    res = DR.run_delivery(reg, QUALITY, out, NOW, remote, {}, set(), execute=execute, base_tip="0" * 40)
    assert res["gate_verdict"] == "BLOCK" and res["results"][0]["state"] == "REFUSED_GATE"
    assert res["overall"] == "REFUSED" and remote.log == [] and remote.branches == {} and remote.main_writes == 0


def test_E2E_block_candidate_in_the_collect_and_build_pipeline(tmp_path, monkeypatch):
    real = AN.build_record

    def no_ja_basis(*a, **k):
        rec = real(*a, **k)
        for c in rec["claims"]:
            c.pop("basis_i18n", None)
        return rec
    monkeypatch.setattr(AN, "build_record", no_ja_basis)
    TAGS, REL, FILE = ("repos/example-org/example-repo/tags", "repos/example-org/example-repo/releases",
                       "repos/example-org/example-repo/contents/CHANGELOG.md")
    reg = make_registry(make_source("syn-tags", endpoints=[TAGS]), make_source("syn-rel", endpoints=[REL]),
                        make_source("syn-files", role="AUXILIARY", endpoints=[FILE]))
    client = FakeClient({TAGS: tags_resp("v1.1.0"), REL: releases_resp(("v1.1.0", False, False)),
                         FILE: file_resp("CHANGELOG.md", "# Changelog\n\n## [1.1.0] - 2026-12-01\n\nCompatibility: breaking for scripts\n")})
    ad = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    remote = D.SimulatedRemote()
    s = PL.run_package(reg, CFG, {"prerelease_policy": "EXCLUDE_MVP"}, ad, NOW, str(tmp_path / "out"), remote=remote, synthetic=True,
                       delivery_target="SIMULATED")
    assert s["gate_verdict"] == "BLOCK" and "phase11.missing_language_field" in s["gate_reason_codes"]
    assert s["delivery"] == "NOT_RUN" and remote.log == []
    monkeypatch.setattr(AN, "build_record", real)
    s2 = PL.run_package(reg, CFG, {"prerelease_policy": "EXCLUDE_MVP"}, ad, NOW, str(tmp_path / "out2"), remote=D.SimulatedRemote(),
                        synthetic=True, delivery_target="SIMULATED")
    assert s2["gate_verdict"] in ("PASS", "REVIEW") and s2["delivery"] == "DRY_RUN_OK"


# ================================================================== unapproved candidates never publish
def test_E2E_unapproved_candidate_output_is_refused_by_the_publication_gate(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    s = _ingest(tmp_path, reg, out, _out_c2(b))
    assert s["gate_verdict"] == "REVIEW" and s["exported_items"] == 1
    assert PC.check_published(out, allow_any_dir=True)  # REVIEW_REQUIRED preview, no human marker: refused


def test_E2E_candidate_added_to_the_published_tree_without_approval_is_refused(tmp_path):
    data = str(tmp_path / "data")
    shutil.copytree(DATA, data)
    reg, out, uid, b = _prepare(tmp_path)
    _ingest(tmp_path, reg, out, _out_c2(b))
    shutil.copy(os.path.join(out, "site-data", "updates", uid + ".json"), os.path.join(data, "site-data", "updates", uid + ".json"))
    ip = os.path.join(data, "site-data", "index.json")
    idx = read_json(ip)
    idx["items"].append(read_json(os.path.join(out, "site-data", "index.json"))["items"][0])
    write_json(ip, idx)
    assert PC.check_published(data, allow_any_dir=True)


# ================================================================== old approvals do not cover new candidates
def _analyzed_detail(data):
    idx = read_json(os.path.join(data, "site-data", "index.json"))
    uid = next(i["update_id"] for i in idx["items"] if i.get("record_kind") != "METADATA_ONLY")
    return uid, os.path.join(data, "site-data", "updates", uid + ".json")


def test_legacy_exemption_is_bound_to_both_the_closed_list_and_the_approval_registry():
    legacy, items = GC.load_legacy_revisions(), GC.registry_legacy_items()
    assert len(legacy) == len(items) == 34 and {(u, d) for u, _s, d in legacy} == items
    # Exactly one approval maps to contract 1, and it is the registered one.
    assert [v["contract"] for v in GC.APPROVAL_PUBLICATION_CONTRACTS.values()] == [GC.PUBLICATION_CONTRACT_LEGACY]
    reg = read_json(GC.APPROVAL_REGISTRY_PATH)
    assert [GC.approval_contract_for(e) for e in reg["approvals"]] == [GC.PUBLICATION_CONTRACT_LEGACY]
    u, s, d = sorted(legacy)[0]
    assert GC.publication_contract_for(u, s, d) == GC.PUBLICATION_CONTRACT_LEGACY
    assert GC.publication_contract_for(u, s, d, registry_items=set()) == GC.PUBLICATION_CONTRACT_CURRENT  # list alone is not enough
    assert GC.publication_contract_for(u, s, d, legacy=set(), registry_items=items) == GC.PUBLICATION_CONTRACT_CURRENT  # registry alone neither


def test_a_future_approval_is_judged_by_contract_2():
    e = copy.deepcopy(read_json(GC.APPROVAL_REGISTRY_PATH)["approvals"][0])
    e.update(approval_id="phase1-aidlc-34", manifest_sha256="1" * 64, manifest="docs/approvals/next-manifest.json", expected_total=35)
    assert GC.approval_contract_for(e) == GC.PUBLICATION_CONTRACT_CURRENT  # same id, other manifest: not legacy
    e2 = copy.deepcopy(read_json(GC.APPROVAL_REGISTRY_PATH)["approvals"][0])
    e2["expected_total"] = 35
    assert GC.approval_contract_for(e2) == GC.PUBLICATION_CONTRACT_CURRENT


@pytest.mark.parametrize("tamper", ["manifest_sha256", "manifest_file", "registry_missing", "target"])
def test_tampered_registry_or_manifest_yields_no_legacy_revision(tmp_path, tamper):
    root = tmp_path / "repo"
    mp = root / "docs/evidence/phase-1/approved-content-registration/approval-manifest.json"
    mp.parent.mkdir(parents=True)
    shutil.copy(ROOT / "docs/evidence/phase-1/approved-content-registration/approval-manifest.json", mp)
    rp = root / "docs/approvals/registry.json"
    rp.parent.mkdir(parents=True)
    reg = read_json(GC.APPROVAL_REGISTRY_PATH)
    assert GC.registry_legacy_items(str(_write(rp, reg))) == GC.registry_legacy_items()
    if tamper == "manifest_sha256":
        reg["approvals"][0]["manifest_sha256"] = "0" * 64
    elif tamper == "manifest_file":
        m = read_json(str(mp))
        m["items"][0]["review_digest"] = "0" * 64
        write_json(str(mp), m)
    elif tamper == "target":
        reg["approvals"][0]["approval_target_head"] = "f" * 40
    _write(rp, reg)
    if tamper == "registry_missing":
        rp.unlink()
    assert GC.registry_legacy_items(str(rp)) == set()


def _write(p, doc):
    p.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    return p


def test_an_approved_legacy_revision_resubmitted_as_a_candidate_gets_no_exemption(tmp_path):
    """The exact approved revision is LEGACY at publish time, but as a candidate it is judged by contract 2 (no exemption in generation)."""
    uid, p = _analyzed_detail(registered_era_data(tmp_path))  # the registered revisions (adp_helpers)
    rec = read_json(p)["record"]
    assert GC.publication_contract_for(uid, rec["content_sha256"], PC.approved_review_digest(rec)) == GC.PUBLICATION_CONTRACT_LEGACY
    blocking = [f for f in Q.phase11_findings(rec, approved_source_ids=set()) if f["severity"] == "BLOCK"]
    assert blocking  # the approved revision does not meet contract 2
    res = CG.apply_phase11({"verdict": "PASS", "checks": [], "reason_codes": []}, [rec], make_registry(make_source()))
    assert res["verdict"] == "BLOCK" and res["candidate_gate"]["legacy_exemption"] is False


def test_new_revision_reusing_an_old_approval_digest_is_not_legacy():
    legacy = sorted(GC.load_legacy_revisions())
    u, s, d = legacy[0]
    assert GC.publication_contract_for(u, "0" * 64, d) == GC.PUBLICATION_CONTRACT_CURRENT
    assert GC.publication_contract_for(u, s, "0" * 64) == GC.PUBLICATION_CONTRACT_CURRENT
    assert GC.publication_contract_for(legacy[1][0], s, d) == GC.PUBLICATION_CONTRACT_CURRENT  # another id with the old pair


def test_edited_approved_record_with_recomputed_markers_is_refused_at_publish(tmp_path):
    data = registered_era_data(tmp_path)  # the registered revisions (adp_helpers)
    uid, p = _analyzed_detail(data)
    d = read_json(p)
    d["record"]["summary"]["en"] += " Edited."
    d["human_review"].update(reviewed_record_sha256=PC.review_digest(d["record"]), approved_review_digest=PC.approved_review_digest(d["record"]))
    write_json(p, d)
    ip = os.path.join(data, "site-data", "index.json")
    idx = read_json(ip)
    for it in idx["items"]:
        if it["update_id"] == uid:
            it["human_review"], it["summary"] = d["human_review"], d["record"]["summary"]
    write_json(ip, idx)
    assert "PHASE11_MISSING_LANGUAGE_FIELD" in {c for c, _ in PC.check_published(data, allow_any_dir=True)}


# ================================================================== old prompt version bypass
def test_old_prompt_version_candidate_is_blocked(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    _ingest(tmp_path, reg, out, _out_c2(b))
    p = os.path.join(out, "run", "updates", uid + ".json")
    rec = read_json(p)
    for old in ("agentic-analysis-prompt/v2", "agentic-analysis-prompt/v1", None):
        r = copy.deepcopy(rec)
        a = r["source_metadata"]["analysis"]
        a["rules_prompt_version"] = old
        assert CG.prompt_version_problem(r)
        assert not Q.is_strict_record(r)  # the Quality Gate would skip its strict checks for it
        write_json(p, r)
        res = CG.run_candidate_gate(os.path.join(out, "run"), reg, QUALITY, None, None, NOW)
        assert res["verdict"] == "BLOCK" and CG.PROMPT_CHECK in res["reason_codes"]
    assert CG.prompt_version_problem(rec) is None and Q.is_strict_record(rec)


def test_old_prompt_version_bundle_does_not_reach_a_draft_pr(tmp_path):
    reg, out, uid, b = _prepare(tmp_path)
    bp = os.path.join(out, "analysis-input", uid + ".json")
    b2 = read_json(bp)
    b2["prompt_version"] = "agentic-analysis-prompt/v2"
    write_json(bp, b2)
    o = _out_c2(b2)  # otherwise conformant: the old prompt version is the only defect
    o["input_sha256"] = __import__("adp.agentic", fromlist=["x"]).input_sha256(b2)
    o["model"]["prompt_version"] = "agentic-analysis-prompt/v2"
    s = _ingest(tmp_path, reg, out, o)
    # The validator takes the looser legacy path for a v2 bundle and accepts the output, and the Quality Gate skips its strict checks
    # (REVIEW only). The Candidate Gate refuses it.
    assert s["accepted"] == [uid]
    assert G.run_gate(os.path.join(out, "run"), reg, QUALITY, None, None, NOW)["verdict"] == "REVIEW"
    assert s["gate_verdict"] == "BLOCK" and CG.PROMPT_CHECK in s["gate_reason_codes"]
    assert s["delivery_dry_run"] == [] and s["exported_items"] == 0
    _real(out, uid)
    res = DR.run_delivery(reg, QUALITY, out, NOW, D.SimulatedRemote(), {}, set(), execute=True, base_tip="0" * 40)
    assert res["results"][0]["state"] == "REFUSED_GATE"


def test_template_records_carry_no_prompt_version_and_are_not_flagged():
    assert CG.prompt_version_problem(make_record()) is None


# ================================================================== each Phase 1.1 rule fires in the Candidate Gate
def _mutants():
    def missing(r):
        r["summary"] = {"en": r["summary"]["en"]}

    def fallback(r):
        r["summary"]["ja"] = "This is plainly an English sentence that was copied into the Japanese field."

    def classification(r):
        r["claims"][0]["classification"] = "SOMETIMES"

    def summary_ref(r):
        r["source_metadata"] = {"analysis": {"quick_summary": [{"kind": "FACT", "claim_ids": ["c-missing"], "text": {"en": "x", "ja": "x"}}]}}

    def unapproved(r):
        r["source_references"][0]["source_id"] = "syn-unapproved"

    def scope(r):
        r["evidence_references"][0].update(path="../etc/passwd", source_id="syn-tags")
    return {"MISSING_LANGUAGE_FIELD": missing, "UNINTENDED_LANGUAGE_FALLBACK": fallback, "INVALID_CLASSIFICATION": classification,
            "SUMMARY_REFERENCE_MISMATCH": summary_ref, "UNAPPROVED_SOURCE_USE": unapproved, "SOURCE_SCOPE_VIOLATION": scope}


def _reg_with_unapproved():
    s = make_source("syn-unapproved")
    s["publication_permission"] = dict(s["publication_permission"], state="NOT_GRANTED")
    return make_registry(make_source(), s)


def _detects(tmp_path, code, name="run"):
    """True when the Candidate Gate BLOCKs the record that violates `code` and reports the rule's own check id."""
    rec = make_record()
    _mutants()[code](rec)
    res = CG.apply_phase11({"verdict": "PASS", "checks": [], "reason_codes": []}, [rec], _reg_with_unapproved())
    return res["verdict"] == "BLOCK" and CG.check_id(code) in _failed(res)


@pytest.mark.parametrize("code", sorted(_mutants()))
def test_each_rule_blocks_its_violation(tmp_path, code):
    assert _detects(tmp_path, code)


def test_every_block_tree_rule_has_a_violation_fixture():
    assert set(_mutants()) == {c for c in CG.TREE_CODES if Q.PHASE11_RULES[c] == "BLOCK"}


def test_evidence_mutation_blocks_a_correction_candidate(tmp_path):
    base = make_record()
    cand = make_record()
    cand["evidence_references"][0]["excerpt"] = "v9.9.9"
    res = CG.apply_phase11({"verdict": "PASS", "checks": [], "reason_codes": []}, [cand], REG, base_records={base["update_id"]: base})
    assert res["verdict"] == "BLOCK" and "phase11.evidence_mutated" in _failed(res)
    ok = CG.apply_phase11({"verdict": "PASS", "checks": [], "reason_codes": []}, [copy.deepcopy(base)], REG, base_records={base["update_id"]: base})
    assert ok["verdict"] == "PASS"


class _Main:
    def __init__(self, files):
        self.files = files

    def read_main_file(self, path):
        return self.files.get(path)


def test_correction_candidate_is_compared_with_its_base_on_main_and_fails_closed():
    base = make_record()
    cand = make_record(supersedes_content_sha256=base["content_sha256"])
    path = "data/updates/%s/%s/data.json" % (base["update_id"], base["content_sha256"][:8])
    blank = {"verdict": "PASS", "checks": [], "reason_codes": []}
    ok = CG.base_records_from_main(_Main({path: json.dumps(base).encode()}), [cand])
    assert ok[base["update_id"]] == base and CG.apply_phase11(blank, [cand], REG, ok)["verdict"] == "PASS"
    mutated = copy.deepcopy(cand)
    mutated["evidence_references"][0]["excerpt"] = "v9.9.9"
    assert "phase11.evidence_mutated" in CG.apply_phase11(blank, [mutated], REG, ok)["reason_codes"]
    other = dict(base, content_sha256="9" * 64)
    for files in ({}, {path: b"not json"}, {path: json.dumps(other).encode()}):
        res = CG.apply_phase11(blank, [cand], REG, CG.base_records_from_main(_Main(files), [cand]))
        assert res["verdict"] == "BLOCK" and "phase11.evidence_mutated" in res["reason_codes"]
    assert CG.base_records_from_main(_Main({}), [base]) == {}  # a NEW candidate has no base


def test_draft_pr_step_reads_the_base_of_a_correction_candidate():
    src = (ROOT / "src/adp/delivery_run.py").read_text(encoding="utf-8")
    assert "base_records=CG.base_records_from_main(remote," in src


def test_aws_impact_class_mismatch_stays_review_and_the_result_never_gets_weaker():
    res = CG.apply_phase11({"verdict": "BLOCK", "checks": [{"id": "x", "severity": "BLOCK", "result": "FAILED", "update_id": None, "detail": ""}],
                            "reason_codes": ["x"]}, [make_record()], REG)
    assert res["verdict"] == "BLOCK"
    assert Q.PHASE11_RULES["AWS_IMPACT_CLASS_MISMATCH"] == "REVIEW"


def test_content_review_switch_does_not_turn_the_phase11_checks_off(tmp_path):
    rec = make_record()
    _mutants()["MISSING_LANGUAGE_FIELD"](rec)
    d = write_run(str(tmp_path / "run"), make_plan([rec]), [rec])
    res = CG.run_candidate_gate(d, REG, {"content_review": False}, None, None, NOW)
    assert res["verdict"] == "BLOCK" and "phase11.missing_language_field" in res["reason_codes"]


# ================================================================== gate bypass mutation tests (each mutant must be detected)
@pytest.mark.parametrize("code,fn", [("MISSING_LANGUAGE_FIELD", "language_field_findings"), ("UNINTENDED_LANGUAGE_FALLBACK", "language_field_findings"),
                                     ("INVALID_CLASSIFICATION", "classification_findings"), ("SUMMARY_REFERENCE_MISMATCH", "summary_reference_findings"),
                                     ("UNAPPROVED_SOURCE_USE", "source_use_findings")])
def test_mutant_disabled_rule_function_is_detected(tmp_path, monkeypatch, code, fn):
    assert _detects(tmp_path, code)
    monkeypatch.setattr(Q, fn, lambda *a, **k: [])
    assert not _detects(tmp_path, code, "mutant")


def test_mutant_disabled_scope_check_is_detected(tmp_path, monkeypatch):
    assert _detects(tmp_path, "SOURCE_SCOPE_VIOLATION")
    monkeypatch.setattr(CG, "scope_findings", lambda *a, **k: [])
    assert not _detects(tmp_path, "SOURCE_SCOPE_VIOLATION", "mutant")


@pytest.mark.parametrize("code", sorted(c for c, s in Q.PHASE11_RULES.items() if s == "BLOCK"))
def test_mutant_downgraded_or_removed_rule_fails_closed(monkeypatch, code):
    monkeypatch.setitem(Q.PHASE11_RULES, code, "REVIEW")
    with pytest.raises(GC.ContractError) as e:
        CG.apply_phase11({"verdict": "PASS", "checks": [], "reason_codes": []}, [make_record()], REG)
    assert e.value.code == "PHASE11_RULES_CHANGED"
    monkeypatch.delitem(Q.PHASE11_RULES, code)
    with pytest.raises(GC.ContractError):
        CG.apply_phase11({"verdict": "PASS", "checks": [], "reason_codes": []}, [make_record()], REG)


def test_mutant_verdict_that_ignores_block_is_detected(tmp_path, monkeypatch):
    assert _detects(tmp_path, "MISSING_LANGUAGE_FIELD")
    monkeypatch.setattr(CG, "_verdict", lambda checks: "REVIEW")
    assert not _detects(tmp_path, "MISSING_LANGUAGE_FIELD", "mutant")


def test_mutant_pipeline_using_the_bare_quality_gate_is_detected(tmp_path, monkeypatch):
    reg, out, uid, b = _prepare(tmp_path)
    monkeypatch.setattr(CG, "run_candidate_gate", lambda run_dir, reg, config=None, published=None, open_prs=None, now=None, base_records=None:
                        G.run_gate(run_dir, reg, config, published, open_prs, now))
    s = _ingest(tmp_path, reg, out, _no_basis_i18n(_out(b)))
    assert s["gate_verdict"] != "BLOCK"  # the mutant lets the BLOCK candidate through, so the E2E BLOCK test above would fail


def test_mutant_legacy_exemption_everywhere_is_detected(tmp_path, monkeypatch):
    data = registered_era_data(tmp_path)  # the registered revisions (adp_helpers)
    uid, p = _analyzed_detail(data)
    d = read_json(p)
    d["record"]["summary"]["en"] += " Edited."
    d["human_review"].update(reviewed_record_sha256=PC.review_digest(d["record"]), approved_review_digest=PC.approved_review_digest(d["record"]))
    write_json(p, d)
    ip = os.path.join(data, "site-data", "index.json")
    idx = read_json(ip)
    for it in idx["items"]:
        if it["update_id"] == uid:
            it["human_review"], it["summary"] = d["human_review"], d["record"]["summary"]
    write_json(ip, idx)
    assert "PHASE11_MISSING_LANGUAGE_FIELD" in {c for c, _ in PC.check_published(data, allow_any_dir=True)}
    monkeypatch.setattr(GC, "publication_contract_for", lambda *a, **k: GC.PUBLICATION_CONTRACT_LEGACY)
    assert "PHASE11_MISSING_LANGUAGE_FIELD" not in {c for c, _ in PC.check_published(data, allow_any_dir=True)}


def test_mutant_registry_items_accepting_any_digest_is_detected(monkeypatch):
    u, s, d = sorted(GC.load_legacy_revisions())[0]
    fake = (u, s, "e" * 64)
    assert GC.publication_contract_for(*fake, legacy=GC.load_legacy_revisions() | {fake}) == GC.PUBLICATION_CONTRACT_CURRENT
    monkeypatch.setattr(GC, "registry_legacy_items", lambda *a, **k: {(u, "e" * 64)})
    assert GC.publication_contract_for(*fake, legacy=GC.load_legacy_revisions() | {fake}) == GC.PUBLICATION_CONTRACT_LEGACY


def test_mutant_prompt_check_removed_is_detected(tmp_path, monkeypatch):
    r = make_record()
    r["source_metadata"] = {"analysis": {"origin": "AGENT_INFERENCE", "rules_prompt_version": "agentic-analysis-prompt/v2",
                                         "prompt_version": "agentic-analysis-prompt/v2"}}
    blank = {"verdict": "PASS", "checks": [], "reason_codes": []}
    assert CG.PROMPT_CHECK in CG.apply_phase11(blank, [r], REG)["reason_codes"]
    monkeypatch.setattr(CG, "prompt_version_problem", lambda rec: None)
    assert CG.PROMPT_CHECK not in CG.apply_phase11(blank, [r], REG)["reason_codes"]


# ================================================================== WP4: prompt contract generations
def test_prompt_contract_current_entry_matches_the_files_and_the_wire_identifier():
    cur = GC.current_prompt_contract()
    assert cur["generation"] == "prompt-contract-v3-u" and cur["prompt_version"] == "agentic-analysis-prompt/v3"
    assert [p["status"] for p in GC.PROMPT_CONTRACTS].count(GC.CURRENT) == 1
    assert Q.STRICT_PROMPT == __import__("adp.agentic", fromlist=["x"]).PROMPT_VERSION


def test_editing_prompt_and_instruction_text_breaks_nothing(tmp_path):
    """Architecture simplification (Option B): the prompt, the instruction text and the scheduled definitions are ordinary Git-tracked text.
    An edit needs no new generation, no re-stamp and no pin. The files still have to parse (a broken definition is a real defect)."""
    for rel in list(GC.PROMPT_CONTRACT_FILES.values()) + ["docs/ops/scheduled-tasks/aidlc.json", "docs/ops/scheduled-tasks/kiro.json"]:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
        p = tmp_path / rel
        if rel.endswith(".md"):
            p.write_text(p.read_text(encoding="utf-8") + "\nNew rule.\n", encoding="utf-8")
    assert GC.current_prompt_contract(str(tmp_path))["generation"] == "prompt-contract-v3-u"
    assert (ROOT / "docs/ops/scheduled-tasks/run-prompt.md").read_text(encoding="utf-8").strip()
    for rel in ("docs/ops/scheduled-tasks/aidlc.json", "docs/ops/scheduled-tasks/kiro.json", "schemas/agentic-analysis.schema.json"):
        assert isinstance(json.loads((ROOT / rel).read_text(encoding="utf-8")), dict), rel


def test_legacy_prompt_contract_is_the_base_commit_and_is_not_rewritten():
    old = next(p for p in GC.PROMPT_CONTRACTS if p["generation"] == "prompt-contract-v3")
    for key, rel in GC.PROMPT_CONTRACT_FILES.items():
        text = _git("show", "%s:%s" % (old["commit"], rel))
        assert text is not None, "git history for %s is required (CI python job uses fetch-depth: 0)" % old["commit"]
        assert hashlib.sha256(text.encode("utf-8")).hexdigest() == old[key], rel


def test_scheduled_task_definitions_are_unchanged():
    """Pins per prompt contract generation. The old generation keeps 2821a058 / e16d429f, verified in git history at the commit where it was
    current (never against the disk). The CURRENT generation pins the definitions as they are now (OPS Hotfix). Semantic invariants of the
    definitions are in test_adp_scheduled_definition_generations.py."""
    sha = lambda rel: hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()  # noqa: E731
    old = GC.SCHEDULED_DEFINITION_PINS["prompt-contract-v3-s"]
    assert old == {"docs/ops/scheduled-tasks/aidlc.json": "2821a058de1e3002d460e3df98f895f50a0c44497108f9509ba6364050bdd6bc",
                   "docs/ops/scheduled-tasks/kiro.json": "e16d429ffbb098842ebe9c716147e38f6e12148fc4564c73f7be5a35ca100e2b"}
    assert GC.verify_historical_generation("prompt-contract-v3-s")["verified"] is True  # git objects at 34fbe617
    mid = GC.SCHEDULED_DEFINITION_PINS["prompt-contract-v3-t"]  # LEGACY since the verification receipt step: values unchanged, verified in git
    assert mid != old
    assert mid["docs/ops/scheduled-tasks/aidlc.json"] == "d14f2c7ecb96f361b4c4b9e5a68f0a9bfd8d38f99789c873e9fb7d4ce0b0e007"
    assert mid["docs/ops/scheduled-tasks/kiro.json"] == "5c42e03f86297db155a9aadb42c3dfa030c507d4f0ee9a703a2cff94556066f8"
    assert GC.verify_historical_generation("prompt-contract-v3-t")["verified"] is True  # git objects at 849cdd28
    assert "prompt-contract-v3-u" not in GC.SCHEDULED_DEFINITION_PINS  # the CURRENT generation has no definition pin any more


def test_approved_records_are_unchanged_against_the_base_commit():
    # Tree ID of data/ at BASE_COMMIT, pinned: no history needed, no skip in a shallow checkout.
    # Since the final publication closure (FEAT-004) data/ holds merge-gated content updates on top of the registered revisions: the
    # pinned tree is the data/ of the registered revision era, and nothing but those content updates changed since (adp_helpers).
    from adp_helpers import data_changes_beyond_content_updates, registered_era_tree
    assert registered_era_tree() == "79f51a892b2b4068a7b282eee72931156545cd63"
    assert data_changes_beyond_content_updates() == []
    assert PC.check_published(DATA, merge_context="main") == []


def test_phase2_golden_bundle_and_record_hashes_still_hold(tmp_path):
    """Phase 2 (PR #18) pins these two hashes over `_prepare` and `_out` (tests/adp/test_adp_wp5_analysis.py at 2b78fb6). The contract-2
    fixture is the separate `_out_c2`, so the pinned fixture and its record stay identical."""
    from adp import agentic as AG
    from adp.util import canonical_json
    _, _, _, b = _prepare(tmp_path)
    rec = AG.build_record_from_output(_out(b), b, NOW)
    assert hashlib.sha256(canonical_json(b).encode()).hexdigest() == "d743bd7269d42d9b91763fbc47d56e1f27633bb1c74662309b87e026a9550406"
    assert hashlib.sha256(canonical_json(rec).encode()).hexdigest() == "6ae73f6b9d8ebbe56ef1a3d0f5b315887ed39b1e8af6f3b0fd0cdca4987b93e5"
