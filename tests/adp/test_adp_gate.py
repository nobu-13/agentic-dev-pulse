import copy
import os

import pytest
from adp import gate as G
from adp.util import branch_name
from adp_helpers import NOW, H, make_plan, make_record, make_registry, make_source, write_run

REG = make_registry(make_source())


def run(tmp_path, records=None, plan=None, config=None, reg=REG, published=None, open_prs=None, extra_files=None):
    records = [make_record()] if records is None else records
    plan = plan or make_plan(records)
    d = write_run(str(tmp_path / "run"), plan, records, extra_files)
    return G.run_gate(d, reg, config, published, open_prs, NOW)


def failed(res):
    return {c["id"] for c in res["checks"] if c["result"] == "FAILED"}


def test_clean_run_passes(tmp_path):
    res = run(tmp_path)
    assert res["verdict"] == "PASS" and res["reason_codes"] == []


def test_no_updates_empty_run_passes(tmp_path):
    res = run(tmp_path, records=[], plan=make_plan([]))
    assert res["verdict"] == "PASS"


def test_missing_plan_blocks(tmp_path):
    os.makedirs(tmp_path / "run")
    assert G.run_gate(str(tmp_path / "run"), REG, None, None, None, NOW)["verdict"] == "BLOCK"


def test_tampered_plan_blocks(tmp_path):
    r = make_record()
    p = make_plan([r])
    p["counts"]["new"] = 5
    assert run(tmp_path, [r], p)["verdict"] == "BLOCK"


def test_false_no_updates_in_plan_blocks(tmp_path):
    p = make_plan([], state="COLLECTION_FAILED", req_status="FAILED")
    p["outcome"] = "NO_UPDATES"
    res = run(tmp_path, [], p)
    assert res["verdict"] == "BLOCK" and "schema.plan" in failed(res)


def test_schema_invalid_record_blocks(tmp_path):
    r = make_record()
    del r["summary"]
    res = run(tmp_path, [r], make_plan([make_record()]))
    assert "schema.record" in failed(res) and res["verdict"] == "BLOCK"


def test_unreadable_record_blocks(tmp_path):
    r = make_record()
    d = write_run(str(tmp_path / "run"), make_plan([r]), [r])
    open(os.path.join(d, "updates", r["update_id"] + ".json"), "w").write("{broken")
    assert G.run_gate(d, REG, None, None, None, NOW)["verdict"] == "BLOCK"


def test_discussion_key_mismatch_blocks(tmp_path):
    r = make_record()
    r["discussion"]["key"] = "syn-release-other"
    assert "schema.record" in failed(run(tmp_path, [r], make_plan([make_record()])))


# ---- completeness
def test_collection_failed_blocks(tmp_path):
    p = make_plan([], state="COLLECTION_FAILED", req_status="FAILED")
    res = run(tmp_path, [], p)
    assert res["verdict"] == "BLOCK" and "completeness.failed" in failed(res)


def test_partial_with_records_is_blocked(tmp_path):
    r = make_record()
    p = make_plan([r], state="COLLECTION_PARTIAL")
    p["source_completeness"]["required"].append({"source_id": "x", "status": "FAILED", "inventory_count": 0})
    r["collection"]["status"] = "COLLECTION_PARTIAL"
    res = run(tmp_path, [r], p)
    assert res["verdict"] == "BLOCK" and failed(res) == {"completeness.partial", "completeness.failed"}


def test_partial_without_records_is_review_by_default(tmp_path):
    p = make_plan([], state="COLLECTION_PARTIAL")
    p["source_completeness"]["required"].append({"source_id": "x", "status": "FAILED", "inventory_count": 0})
    res = run(tmp_path, [], p)
    assert res["verdict"] == "REVIEW" and failed(res) == {"completeness.partial"}


def test_partial_can_be_escalated_by_config(tmp_path):
    r = make_record()
    p = make_plan([r], state="COLLECTION_PARTIAL")
    p["source_completeness"]["required"].append({"source_id": "x", "status": "FAILED", "inventory_count": 0})
    r["collection"]["status"] = "COLLECTION_PARTIAL"
    assert run(tmp_path, [r], p, config={"severity": {"completeness.partial": "BLOCK"}})["verdict"] == "BLOCK"


def test_record_claims_complete_but_plan_is_partial(tmp_path):
    r = make_record()
    p = make_plan([r], state="COLLECTION_PARTIAL")
    p["source_completeness"]["required"].append({"source_id": "x", "status": "FAILED", "inventory_count": 0})
    assert "completeness.claimed" in failed(run(tmp_path, [r], p))


# ---- coverage
def test_missing_record_for_plan_candidate_blocks(tmp_path):
    a, b = make_record("syn-release-a1"), make_record("syn-release-b1")
    res = run(tmp_path, [a], make_plan([a, b]))
    assert "coverage.plan" in failed(res) and res["verdict"] == "BLOCK"


def test_extra_record_not_in_plan_blocks(tmp_path):
    a, b = make_record("syn-release-a1"), make_record("syn-release-b1")
    assert "coverage.plan" in failed(run(tmp_path, [a, b], make_plan([a])))


def test_record_for_unchanged_candidate_blocks(tmp_path):
    a = make_record()
    assert "coverage.plan" in failed(run(tmp_path, [a], make_plan([a], decisions={a["update_id"]: "UNCHANGED"})))


def test_hash_differs_from_plan(tmp_path):
    a = make_record()
    p = make_plan([a])
    p["candidates"][0]["content_sha256"] = H("other")
    assert "coverage.hash" in failed(run(tmp_path, [a], p))


def test_content_update_needs_supersedes_hash(tmp_path):
    a = make_record()
    p = make_plan([a], decisions={a["update_id"]: "CONTENT_UPDATE"})
    assert "content_update.supersedes" in failed(run(tmp_path, [a], p))
    a["supersedes_content_sha256"] = H("old-" + a["update_id"])
    assert run(tmp_path, [a], p)["verdict"] == "PASS"
    a["supersedes_content_sha256"] = H("wrong")
    assert "content_update.supersedes" in failed(run(tmp_path, [a], p))


def test_unstable_hash_blocks(tmp_path):
    p = make_plan([], extra_candidates=[{"update_id": "syn-tag-v1", "content_sha256": H("1"), "canonical_key": "https://example.invalid/x",
                                         "source_ids": ["a"], "decision": "EXCLUDED", "reason_code": "UNSTABLE_CONTENT_HASH",
                                         "dedupe": {"published": False, "open_pr": None, "orphan_branch": None}}])
    assert "stability.hash" in failed(run(tmp_path, [], p))


# ---- evidence
def test_fact_without_evidence_blocks(tmp_path):
    r = make_record()
    r["claims"][0]["evidence_refs"] = []
    assert "evidence.fact" in failed(run(tmp_path, [r], make_plan([r])))


def test_fact_with_dangling_ref_blocks(tmp_path):
    r = make_record()
    r["claims"][0]["evidence_refs"] = ["nope"]
    assert "evidence.fact" in failed(run(tmp_path, [r], make_plan([r])))


def test_evidence_pointing_to_other_update_blocks(tmp_path):
    r = make_record()
    r["evidence_references"][0]["update_id"] = "syn-release-other"
    assert "evidence.fact" in failed(run(tmp_path, [r], make_plan([r])))


def test_inference_without_basis_is_review(tmp_path):
    r = make_record()
    del r["claims"][1]["basis"]
    res = run(tmp_path, [r], make_plan([r]))
    assert res["verdict"] == "REVIEW" and failed(res) == {"evidence.inference_basis"}


def test_usage_guidance_without_evidence_blocks(tmp_path):
    r = make_record(usage_guidance=[{"id": "g1", "kind": "INFERENCE", "text": {"ja": "活用方法です。", "en": "How to use."},
                                     "constraints": {"ja": "制約です。", "en": "Constraint."}, "evidence_refs": []}])
    assert "evidence.usage_guidance" in failed(run(tmp_path, [r], make_plan([r])))
    r["usage_guidance"][0]["evidence_refs"] = ["e1"]
    assert run(tmp_path, [r], make_plan([r]))["verdict"] == "PASS"


# ---- permissions per stage
def reg_with(**perm):
    s = make_source()
    for k, v in perm.items():
        s[k]["state"] = v
    return make_registry(s)


def test_processing_not_granted_blocks(tmp_path):
    res = run(tmp_path, reg=reg_with(processing_permission="UNCONFIRMED"))
    assert failed(res) == {"permission.process"} and res["verdict"] == "BLOCK"


def test_publication_not_granted_blocks(tmp_path):
    res = run(tmp_path, reg=reg_with(publication_permission="CONDITIONAL"))
    assert failed(res) == {"permission.publish"}


def test_source_disabled_after_collection_blocks(tmp_path):
    res = run(tmp_path, reg=make_registry(make_source(enabled=False)))
    assert "permission.collect" in failed(res)


def test_unknown_source_blocks(tmp_path):
    r = make_record(source_id="no-such-source")
    assert "permission.source" in failed(run(tmp_path, [r], make_plan([r])))


def test_manual_origin_needs_manual_registration(tmp_path):
    r = make_record()
    r["source_references"][0].update(origin="MANUAL", http_status=None, raw_sha256=None)
    s = make_source(enabled=False)
    assert run(tmp_path, [r], make_plan([r]), reg=make_registry(s))["verdict"] == "PASS"
    s2 = make_source(enabled=False)
    s2["manual_registration"]["allowed"] = False
    assert "permission.collect" in failed(run(tmp_path / "b", [r], make_plan([r]), reg=make_registry(s2)))


def test_redistribution_not_required(tmp_path):
    s = make_source()
    s["redistribution_permission"]["state"] = "NOT_GRANTED"
    assert run(tmp_path, reg=make_registry(s))["verdict"] == "PASS"


# ---- raw text
@pytest.mark.parametrize("payload,check", [
    ("<!DOCTYPE html><html><body>x</body></html>", "raw_text.html"),
    ("<div>raw</div>", "raw_text.html"),
    ("see /tmp/adp-private-abc/file.txt", "raw_text.path"),
    ("at /home/someone/work", "raw_text.path"),
    ("C:\\Users\\someone\\x", "raw_text.path"),
    ("Authorization: token abc", "raw_text.secret"),
    ("ghp_" + "a" * 30, "raw_text.secret"),
    ("Bearer abcdefghijkl", "raw_text.secret"),
])
def test_raw_text_patterns_in_any_file_block(tmp_path, payload, check):
    res = run(tmp_path, extra_files={"notes.md": payload})
    assert check in failed(res) and res["verdict"] == "BLOCK"


def test_html_file_name_and_raw_dir_block(tmp_path):
    assert "raw_text.html" in failed(run(tmp_path, extra_files={"page.html": "ok"}))
    assert "raw_text.html" in failed(run(tmp_path / "b", extra_files={"raw/x.txt": "ok"}))


def test_raw_text_inside_record_field_blocks(tmp_path):
    r = make_record()
    r["summary"]["en"] = "<script>alert(1)</script> summary"
    assert "raw_text.html" in failed(run(tmp_path, [r], make_plan([r])))
    r = make_record()
    r["summary"]["en"] = "x" * 2000
    assert "raw_text.long_string" in failed(run(tmp_path / "b", [r], make_plan([r])))


def test_temp_path_of_run_detected(tmp_path):
    import tempfile
    res = run(tmp_path, extra_files={"n.txt": "path %s/zzz" % os.path.realpath(tempfile.gettempdir())})
    assert "raw_text.path" in failed(res)


def test_symlink_blocks(tmp_path):
    r = make_record()
    d = write_run(str(tmp_path / "run"), make_plan([r]), [r])
    os.symlink("/etc/hostname", os.path.join(d, "link.txt"))
    assert "path.symlink" in failed(G.run_gate(d, REG, None, None, None, NOW))


def test_binary_file_blocks(tmp_path):
    r = make_record()
    d = write_run(str(tmp_path / "run"), make_plan([r]), [r])
    open(os.path.join(d, "blob.bin"), "wb").write(b"\xff\xfe\x00")
    assert G.run_gate(d, REG, None, None, None, NOW)["verdict"] == "BLOCK"


# ---- quote limit
def test_quote_over_limit_blocks(tmp_path):
    r = make_record()
    r["evidence_references"][0]["excerpt"] = "q" * 201
    res = run(tmp_path, [r], make_plan([r]))
    assert "quote.limit" in failed(res)


def test_quote_limit_from_config_and_source_policy(tmp_path):
    r = make_record()
    r["evidence_references"][0]["excerpt"] = "q" * 100
    assert run(tmp_path, [r], make_plan([r]))["verdict"] == "PASS"
    assert "quote.limit" in failed(run(tmp_path / "b", [r], make_plan([r]), config={"quote_limit_chars": 50}))
    s = make_source()
    s["project_policy"]["quote_limit_chars"] = 10
    assert "quote.limit" in failed(run(tmp_path / "c", [r], make_plan([r]), reg=make_registry(s)))


# ---- parity
def test_missing_language_blocks(tmp_path):
    r = make_record()
    r["summary"]["ja"] = "   "
    assert "parity.missing" in failed(run(tmp_path, [r], make_plan([r])))
    r = make_record()
    r["claims"][0]["text"]["en"] = ""
    assert run(tmp_path / "b", [r], make_plan([r]))["verdict"] == "BLOCK"


def test_untranslated_is_review(tmp_path):
    r = make_record()
    r["title"]["ja"] = r["title"]["en"]
    res = run(tmp_path, [r], make_plan([r]))
    assert res["verdict"] == "REVIEW" and "parity.untranslated" in failed(res)


def test_japanese_without_japanese_chars_is_review(tmp_path):
    r = make_record()
    r["summary"]["ja"] = "This is not Japanese text at all."
    assert "parity.ja_script" in failed(run(tmp_path, [r], make_plan([r])))


# ---- dedupe
def test_already_published_same_hash_blocks(tmp_path):
    r = make_record()
    pub = {r["update_id"]: {"content_sha256": r["content_sha256"], "canonical_key": r["canonical_key"]}}
    assert "dedupe.published" in failed(run(tmp_path, [r], make_plan([r]), published=pub))


def test_open_pr_blocks(tmp_path):
    r = make_record()
    assert "dedupe.open_pr" in failed(run(tmp_path, [r], make_plan([r]), open_prs={branch_name(r["update_id"], r["content_sha256"])}))


def test_same_canonical_key_in_run_blocks(tmp_path):
    a, b = make_record("syn-release-a1"), make_record("syn-release-b1")
    b["canonical_key"] = a["canonical_key"]
    assert "dedupe.in_run" in failed(run(tmp_path, [a, b], make_plan([a, b])))


def test_duplicate_claim_id_blocks_and_dup_key_review(tmp_path):
    r = make_record()
    r["claims"][1]["claim_id"] = "c1"
    assert "dedupe.claim_id" in failed(run(tmp_path, [r], make_plan([r])))
    r = make_record()
    r["claims"][0]["dedupe_key"] = r["claims"][1]["dedupe_key"] = "k"
    res = run(tmp_path / "b", [r], make_plan([r]))
    assert res["verdict"] == "REVIEW" and "dedupe.claim_key" in failed(res)


# ---- review items
def test_flagged_unknown_status_are_review(tmp_path):
    r = make_record(release_status="unknown", flagged_claims=[{"claim_id": "f1", "kind": "FACT", "text": {"ja": "疑わしい主張です。", "en": "Doubtful."}}])
    r["claims"].append({"claim_id": "u1", "kind": "UNKNOWN", "text": {"ja": "不明な点です。", "en": "Unknown point."}})
    res = run(tmp_path, [r], make_plan([r]))
    assert res["verdict"] == "REVIEW"
    assert failed(res) == {"review.flagged_claims", "review.unknown_status", "review.unknowns"}


# ---- config
def test_config_cannot_weaken_safety_checks():
    for cid in ("permission.process", "raw_text.html", "schema.record", "coverage.plan", "evidence.fact", "quote.limit"):
        with pytest.raises(G.ConfigError):
            G.resolve_severity({"severity": {cid: "REVIEW"}})


def test_config_rejects_unknown_check_and_value():
    with pytest.raises(G.ConfigError):
        G.resolve_severity({"severity": {"nope.x": "BLOCK"}})
    with pytest.raises(G.ConfigError):
        G.resolve_severity({"severity": {"parity.untranslated": "OFF"}})


def test_config_can_escalate_review_check(tmp_path):
    r = make_record()
    r["title"]["ja"] = r["title"]["en"]
    res = run(tmp_path, [r], make_plan([r]), config={"severity": {"parity.untranslated": "BLOCK"}})
    assert res["verdict"] == "BLOCK"


def test_gate_result_has_no_source_text(tmp_path):
    r = make_record()
    r["summary"]["en"] = "<div>LEAK-CANARY</div>"
    import json
    assert "LEAK-CANARY" not in json.dumps(run(tmp_path, [r], make_plan([r])))


def test_v1_record_in_run_is_rejected(tmp_path):
    from test_adp_record import V1
    v1 = copy.deepcopy(V1)
    p = make_plan([make_record("kiro-changelog-x", package="kiro")])
    p["candidates"][0]["content_sha256"] = v1["content_sha256"]
    res = run(tmp_path, [v1], p)
    assert res["verdict"] == "BLOCK" and "schema.record" in failed(res)


# ---- EVIDENCE_BASED per update publishability (Kiro only): COLLECTION_PARTIAL alone does not block a record
EV = {"per_update_publishability": "EVIDENCE_BASED"}


def _partial_run(tmp_path, state="COLLECTION_PARTIAL", div_state="COMPLETE", report=True, config=None):
    r = make_record()
    r["collection"]["status"] = "COLLECTION_PARTIAL"
    p = make_plan([r], state=state)
    if report:
        rep = {"divisions": {
            "own": {"sources": {"syn-tags": {"status": "OK", "role": "REQUIRED"}}, "collection_state": div_state, "review_eligible": div_state == "COMPLETE"},
            "other": {"sources": {}, "collection_state": "NOT_COVERED", "review_eligible": False}},
            "package_wide_sources": {}, "base_package_state": "COMPLETE", "package_state": state, "package_complete": False}
        os.makedirs(tmp_path, exist_ok=True)
        import json
        (tmp_path / "prepare-summary.json").write_text(json.dumps({"divisions": rep}))
    return run(tmp_path, [r], p, config=config)


def test_evidence_based_partial_with_publishable_record_passes_completeness(tmp_path):
    res = _partial_run(tmp_path, config=EV)
    assert failed(res) == {"completeness.partial"} and res["verdict"] == "REVIEW"  # reported for the Human Gate, not blocked
    assert "completeness.failed" not in res["reason_codes"]


def test_evidence_based_partial_with_unpublishable_record_blocks(tmp_path):
    res = _partial_run(tmp_path, div_state="PARTIAL", config=EV)
    assert res["verdict"] == "BLOCK" and "completeness.failed" in failed(res)


def test_evidence_based_partial_without_division_report_blocks(tmp_path):
    res = _partial_run(tmp_path, report=False, config=EV)
    assert res["verdict"] == "BLOCK" and "completeness.failed" in failed(res)


def test_evidence_based_collection_failed_still_blocks(tmp_path):
    p = make_plan([], state="COLLECTION_FAILED", req_status="FAILED")
    res = run(tmp_path, [], p, config=EV)
    assert res["verdict"] == "BLOCK" and "completeness.failed" in failed(res)


def test_default_package_partial_with_records_still_blocks_even_with_report(tmp_path):
    res = _partial_run(tmp_path)
    assert res["verdict"] == "BLOCK" and failed(res) == {"completeness.partial", "completeness.failed"}
