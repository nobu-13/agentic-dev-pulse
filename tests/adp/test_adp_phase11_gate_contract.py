"""Phase 1.1 recovery WP2: PHASE11_RULES wired into the Publication Gate with a revision-aware contract.
Contract 1 (legacy): the 34 revisions approved before Phase 1.1, pinned by update_id, content_sha256 and the recomputed approved_review_digest.
Contract 2: everything else. An old approval is not proof of conformance to contract 2. N = negative, P = positive, B = boundary."""
import copy
import json
import os

import pytest

from adp import generator_contracts as GC
from adp import metadata_only as MO
from adp import publish_check as PC
from adp import quality as Q
from adp.util import REPO_ROOT, write_json
from adp_helpers import registered_era_data

ROOT = str(REPO_ROOT)
DATA = os.path.join(ROOT, "data")
EVID = os.path.join(ROOT, "docs", "evidence", "phase-1.1", "content-quality-hardening")


def rj(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def data(tmp_path):
    # the pinned legacy contract concerns the registered approved revisions (adp_helpers.registered_era_data)
    return registered_era_data(tmp_path)


@pytest.fixture(scope="module")
def era(tmp_path_factory):
    return registered_era_data(tmp_path_factory.mktemp("era"))


def _codes(data):
    return {c for c, _ in PC.check_published(data, allow_any_dir=True)}


def _detail(data, uid):
    return os.path.join(data, "site-data", "updates", uid + ".json")


def _analyzed(data):
    return next(i["update_id"] for i in rj(os.path.join(data, "site-data", "index.json"))["items"] if i.get("record_kind") != "METADATA_ONLY")


# --- P: the existing approved articles stay publishable under their original contract
def test_P_existing_approved_articles_still_publish(era):
    assert PC.check_published(era, allow_any_dir=True) == []
    assert PC.check_published(DATA, merge_context="main") == []


def test_P_the_merge_gated_content_updates_meet_contract_2():
    for it in rj(os.path.join(DATA, "site-data", "index.json"))["items"]:
        d = rj(_detail(DATA, it["update_id"]))
        if "metadata_only_record" not in d:
            assert PC.is_merge_marker(d["human_review"]) and not [f for f in Q.phase11_findings(d["record"]) if f["severity"] == "BLOCK"]


def test_P_all_34_approved_revisions_are_pinned_legacy_and_the_digest_is_recomputed(era):
    legacy = GC.load_legacy_revisions()
    idx = rj(os.path.join(era, "site-data", "index.json"))
    assert len(legacy) == len(idx["items"]) == 34
    for it in idx["items"]:
        d = rj(_detail(era, it["update_id"]))
        if "metadata_only_record" in d:
            rec, dig = d["metadata_only_record"], MO.approved_review_digest(d["metadata_only_record"])
        else:
            rec, dig = d["record"], PC.approved_review_digest(d["record"])
        assert GC.publication_contract_for(rec["update_id"], rec["content_sha256"], dig, legacy) == GC.PUBLICATION_CONTRACT_LEGACY


def test_P_old_approval_is_not_proof_of_conformance_and_is_recorded_as_such(era):
    """The approved analyzed records do not meet contract 2 (claims without basis_i18n.ja). They publish only because they are pinned."""
    nonconforming = 0
    for it in rj(os.path.join(era, "site-data", "index.json"))["items"]:
        d = rj(_detail(era, it["update_id"]))
        if "metadata_only_record" in d:
            continue
        if any(f["severity"] == "BLOCK" for f in Q.phase11_findings(d["record"])):
            nonconforming += 1
    assert nonconforming > 0
    assert "not proof of conformance" in rj(GC.LEGACY_REVISIONS_PATH)["note"]


# --- N: an unapproved or edited revision never publishes through an old approval
def test_N_new_revision_with_old_approval_marker_is_refused(data):
    uid = _analyzed(data)
    p = _detail(data, uid)
    d = rj(p)
    d["record"]["summary"]["en"] += " New revision text."
    write_json(p, d)
    c = _codes(data)
    assert c & {"RECORD_CHANGED_AFTER_REVIEW", "APPROVAL_TARGET_MISMATCH", "INDEX_DETAIL_MISMATCH"}


def test_N_new_content_hash_with_copied_old_marker_digest_is_not_legacy(data):
    """The pin uses the digest recomputed from the record, not the marker's claim."""
    uid = _analyzed(data)
    p = _detail(data, uid)
    d = rj(p)
    old_digest = d["human_review"]["approved_review_digest"]
    d["record"]["content_sha256"] = "0" * 64
    assert PC.approved_review_digest(d["record"]) != old_digest
    assert GC.publication_contract_for(uid, "0" * 64, old_digest) == GC.PUBLICATION_CONTRACT_CURRENT
    write_json(p, d)
    assert _codes(data)


def test_N_edit_with_every_marker_digest_recomputed_is_judged_by_contract_2(data):
    uid = _analyzed(data)
    p = _detail(data, uid)
    d = rj(p)
    d["record"]["summary"]["en"] += " Edited."
    for m in (d["human_review"],):
        m.update(reviewed_record_sha256=PC.review_digest(d["record"]), approved_review_digest=PC.approved_review_digest(d["record"]))
    write_json(p, d)
    ip = os.path.join(data, "site-data", "index.json")
    idx = rj(ip)
    for it in idx["items"]:
        if it["update_id"] == uid:
            it["human_review"] = d["human_review"]
            it["summary"] = d["record"]["summary"]
    write_json(ip, idx)
    assert "PHASE11_MISSING_LANGUAGE_FIELD" in _codes(data)


def test_N_unapproved_revision_status_never_publishes(data):
    uid = _analyzed(data)
    p = _detail(data, uid)
    d = rj(p)
    d["record"]["review_status"] = "REVIEW_REQUIRED"
    write_json(p, d)
    assert "REVIEW_STATUS" in _codes(data)


def test_N_legacy_list_is_closed_and_cannot_be_rewritten_by_the_script(tmp_path):
    import subprocess
    import sys
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "phase1_1_legacy_revisions.py"), "write"], capture_output=True, text=True,
                       env=dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src")))
    assert r.returncode == 1 and "closed" in r.stdout


# --- N: a rule-violating new revision is refused by the Publication Gate
def _new_revision_tree(tmp_path, edit):
    from test_adp_publish_check import granted_registry, write_tree
    uid = "syn-release-v2-0-0"

    def e(index, item, detail, rec):
        edit(rec)
    root = write_tree(tmp_path, edit=e, uid=uid)
    return root, granted_registry()


def _gate(root, reg):
    return {c for c, _ in PC.check_published(root, reg, allow_any_dir=True)}


def test_P_conforming_new_revision_publishes(tmp_path):
    root, reg = _new_revision_tree(tmp_path, lambda r: None)
    assert PC.check_published(root, reg, allow_any_dir=True) == []


def test_N_new_revision_without_ja_basis_is_blocked(tmp_path):
    root, reg = _new_revision_tree(tmp_path, lambda r: r["claims"][1].pop("basis_i18n"))
    assert "PHASE11_MISSING_LANGUAGE_FIELD" in _gate(root, reg)


def test_N_new_revision_with_english_in_ja_is_blocked(tmp_path):
    def edit(r):
        r["claims"][0]["text"]["ja"] = "This release now reads the configuration file before it starts the workflow."
    root, reg = _new_revision_tree(tmp_path, edit)
    assert "PHASE11_UNINTENDED_LANGUAGE_FALLBACK" in _gate(root, reg)


def test_N_new_revision_with_invalid_classification_is_blocked(tmp_path):
    root, reg = _new_revision_tree(tmp_path, lambda r: r["claims"][1].update(classification="DIRECT_IMPACT"))
    assert "PHASE11_INVALID_CLASSIFICATION" in _gate(root, reg)


def test_N_new_revision_with_unapproved_evidence_source_is_blocked(tmp_path):
    root, reg = _new_revision_tree(tmp_path, lambda r: r["evidence_references"][0].update(source_id="not-an-approved-source"))
    assert "PHASE11_UNAPPROVED_SOURCE_USE" in _gate(root, reg)


# --- N: the rules are not weakened
def test_N_phase11_rules_ids_and_severities_are_pinned():
    assert dict(Q.PHASE11_RULES) == GC.PINNED_PHASE11_RULES
    assert sorted(k for k, v in Q.PHASE11_RULES.items() if v == "REVIEW") == ["AWS_IMPACT_CLASS_MISMATCH"]
    assert GC.require_phase11_rules_unweakened() == GC.phase11_ruleset_sha256()


def test_N_a_downgraded_or_removed_rule_is_refused_by_the_gate(monkeypatch, tmp_path):
    weak = dict(Q.PHASE11_RULES, MISSING_LANGUAGE_FIELD=Q.REVIEW)
    monkeypatch.setattr(Q, "PHASE11_RULES", weak)
    with pytest.raises(GC.ContractError):
        GC.require_phase11_rules_unweakened()
    root, reg = _new_revision_tree(tmp_path, lambda r: None)
    with pytest.raises(GC.ContractError):
        PC.check_published(root, reg, allow_any_dir=True)
    short = {k: v for k, v in GC.PINNED_PHASE11_RULES.items() if k != "EVIDENCE_MUTATED"}
    monkeypatch.setattr(Q, "PHASE11_RULES", short)
    with pytest.raises(GC.ContractError):
        GC.require_phase11_rules_unweakened()


# --- the Metadata-only root cause fix is a scope fix, not a relaxation
def _mo():
    return rj(os.path.join(EVID, "candidates", "aidlc-metadata-only-v0.1.0", "record.candidate.json"))


def test_P_metadata_only_record_has_no_language_finding():
    assert Q.language_field_findings(_mo()) == []


def test_N_metadata_only_exemption_does_not_cover_a_broken_summary_or_claims():
    r = _mo()
    r["summary"] = {"en": "Only English."}
    assert [f["code"] for f in Q.language_field_findings(r)] == ["MISSING_LANGUAGE_FIELD"]
    r = _mo()
    r["claims"] = [{"claim_id": "c1", "kind": "FACT", "text": {"en": "x"}, "evidence_refs": []}]
    assert "MISSING_LANGUAGE_FIELD" in {f["code"] for f in Q.language_field_findings(r)}


def test_N_analyzed_record_without_summary_is_still_blocked():
    r = _mo()
    r["record_kind"], r["analysis_state"] = "ANALYZED", "ANALYZED"
    assert [f["code"] for f in Q.language_field_findings(r)] == ["MISSING_LANGUAGE_FIELD"]


def test_P_site_never_renders_the_reason_detail():
    """The stored English reason detail is data; the site shows only the code. If this changes, the detail needs ja and en."""
    import glob
    for f in glob.glob(os.path.join(ROOT, "site", "src", "**", "*"), recursive=True):
        if f.endswith((".ts", ".astro")) and os.path.isfile(f):
            with open(f, encoding="utf-8") as fh:
                assert "reason_not_analyzable?.detail" not in fh.read() and "reason_not_analyzable.detail" not in open(f, encoding="utf-8").read()


# --- merge keeps the localized basis (generator root cause)
def test_P_agentic_merge_keeps_basis_i18n(tmp_path):
    from adp import agentic as AG
    from adp_helpers import NOW
    from test_adp_agentic import _out, _prepare
    _, _, _, b = _prepare(tmp_path)
    o = _out(b)
    o["fields"]["applicability"][0]["basis_i18n"] = {"en": "The line says breaking.", "ja": "この行は破壊的変更だと述べています。"}
    rec = AG.build_record_from_output(o, b, NOW)
    claim = next(c for c in rec["claims"] if c["claim_id"] == "applicability-1")
    assert claim["basis_i18n"]["ja"] and claim["basis"] == "The line says breaking."
    plain = AG.build_record_from_output(_out(b), b, NOW)
    assert "basis_i18n" not in next(c for c in plain["claims"] if c["claim_id"] == "applicability-1")


# --- report-only run now shows BLOCK 0 over the candidates
def test_P_candidates_have_no_block_findings():
    rep = rj(os.path.join(EVID, "phase11-report-only-findings.json"))
    assert rep["totals"]["BLOCK"] == 0 and rep["candidates_checked"] == 34
    assert rep["totals"]["REVIEW"] == 1
