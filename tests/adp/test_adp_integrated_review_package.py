"""Integrated content improvement WP7: reproducibility verification and the Human Review Package of the 34 revised candidates."""
import copy
import importlib.util
import json
import os

import pytest

from adp.publish_check import review_digest

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "scripts", name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


W = _load("integrated_wp7_verify")
P = _load("integrated_review_package")
TAG_ONLY = {"v2.1.1", "v2.1.2", "v2.1.3", "v2.1.4", "v2.1.5", "v2.1.6", "v2.1.7", "v2.2.0", "v2.3.0", "v2.6.18"}


@pytest.fixture(scope="module")
def offline():
    return W.build_offline()


@pytest.fixture(scope="module")
def built():
    return P.build()


def test_committed_offline_verification_equals_a_fresh_run(offline):
    with open(W.OFFLINE, encoding="utf-8") as f:
        assert f.read() == W.dump(offline), "wp7/offline-verification.json is stale: rerun scripts/integrated_wp7_verify.py"


def test_every_candidate_passes_every_reproducibility_check(offline):
    s = offline["summary"]
    assert s["complete"] and s["problems"] == []
    assert (s["candidates"], s["analyzed"], s["metadata_only"], s["tag_only"]) == (34, 27, 7, 10)
    assert s["unique_update_ids"] and s["unique_review_digests"]
    for r in offline["rows"]:
        assert all(r["checks"].values()), (r["version"], [k for k, v in r["checks"].items() if not v])
    assert {r["version"] for r in offline["rows"] if r["tag_only"]} == TAG_ONLY


def test_quality_gate_has_no_block_and_publication_gate_refuses_all(offline):
    assert offline["summary"]["quality_gate_block"] == [] and offline["summary"]["publication_gate_refused_all"]
    for r in offline["rows"]:
        assert r["quality_gate"]["block"] == [] and "NO_HUMAN_REVIEW" in r["publication_gate"]["codes"]
        if r["kind"] == "ANALYZED":
            assert r["quality_gate"]["verdict"] == "REVIEW"


def test_latest_review_digests_are_new_and_not_reused_from_old_candidates(offline):
    old = W.earlier_hashes()
    assert offline["summary"]["review_digests_found_in_earlier_evidence"] == []
    for r in offline["rows"]:
        rec = W.rj(os.path.join(ROOT, r["revised"]["record"]))
        assert review_digest(rec) == r["revised"]["review_digest"] != r["base"]["review_digest"]
        assert r["revised"]["review_digest"] not in old
    # the old digests of the reproducible recovery are in the scanned set
    for s in W.rj(W.STATE)["versions"]:
        assert s["review_digest"] in old


def test_live_rebuild_reproduced_every_bundle_and_integration_input_at_the_base_commit():
    live = W.rj(W.LIVE)
    s = live["summary"]
    assert (s["analyzed"], s["bundle_match"], s["refused"], s["not_executed"]) == (27, 27, 0, 0)
    assert s["integration_input_matches_at_base_commit"] == 27
    off = {r["version"]: r for r in W.rj(W.OFFLINE)["rows"]}
    for r in live["rows"]:
        o = off[r["version"]]
        assert r["rebuilt_input_bundle_sha256"] == o["input_bundle_sha256"] and r["blob_sha_verified"] == o["changelog"]["blob_sha"]
        assert r["integration_input"]["bound"] == o["integration_input"]["sha256"]
        assert r["integration_input"]["base_commit_generator"]["fingerprint_sha256"] == o["integration_input"]["bound_generator_fingerprint_sha256"]
    assert "CHANGELOG" not in json.dumps([r for r in live["rows"]])


def test_unlogged_edit_is_detected():
    v = "v2.1.3"
    s = next(x for x in W.rj(W.STATE)["versions"] if x["version"] == v)
    base = W.rj(os.path.join(ROOT, s["evidence_dir"], "record.json"))
    rev = W.rj(os.path.join(W.CAND, v, "record.json"))
    log = W.rj(os.path.join(W.CAND, v, "change-log.json"))
    assert W.unlogged_changes(base, rev, log) == []
    bad = copy.deepcopy(rev)
    bad["claims"][0]["text"]["en"] += " (silent edit)"
    assert W.unlogged_changes(base, bad, log) == ["claims/%s/text/en" % bad["claims"][0]["claim_id"]]
    bad = copy.deepcopy(rev)
    bad["source_metadata"]["dual_analysis"]["dual_run_id"] = "dual-other"
    assert W.unlogged_changes(base, bad, log) == ["source_metadata/dual_analysis/dual_run_id"]


def test_edited_record_is_marked_as_edit_and_never_as_new_analysis():
    for v in os.listdir(W.CAND):
        rec = W.rj(os.path.join(W.CAND, v, "record.json"))
        log = W.rj(os.path.join(W.CAND, v, "change-log.json"))
        assert log["is_new_analysis"] is False and log["reanalysis_run"] is False
        assert rec["review_status"] == "REVIEW_REQUIRED" and "human_review" not in rec and "HUMAN_APPROVED" not in json.dumps(rec)
        if rec.get("record_kind") != "METADATA_ONLY":
            cr = rec["source_metadata"]["content_revision"]
            assert cr["is_new_analysis"] is False and cr["kind"] == "LIMITED_EDIT_OF_AGENT_OUTPUT" and cr["base_output_sha256"]


def test_committed_package_equals_a_fresh_build(built):
    files, _ = built
    assert sorted(os.listdir(P.PKG)) == sorted(os.path.basename(n) for n in files if os.path.dirname(n) == P.PKG)
    for name, text in files.items():
        with open(name, encoding="utf-8") as f:
            assert f.read() == text, "%s is stale: rerun scripts/integrated_review_package.py" % os.path.relpath(name, ROOT)


def test_package_scan_is_clean(built):
    files, recs = built
    assert P.RRP.scan({os.path.basename(k): t for k, t in files.items()}, recs) == []


def test_entries_carry_every_required_part(built):
    files, _ = built
    by = {os.path.basename(k): t for k, t in files.items()}
    assert len([n for n in by if n.startswith("v")]) == 34
    for n, t in by.items():
        if not n.startswith("v"):
            continue
        for part in ("Latest Record Hash", "Latest Review Digest", "Fix content (change log)", "Original finding ids", "Quality Gate after the fix",
                     "Publication Gate without a human approval: refused **True**", "Independent re-review", "Human confirmation items",
                     "not valid for approval", "REVIEW_REQUIRED"):
            assert part in t, (n, part)
    t = by["v2.11.0.md"]
    for part in ("en title:", "ja title:", "Quick Summary", "FACT to Evidence mapping", "Reproducible Input Manifest", "Bundle generator", "Fixed commit",
                 "CHANGELOG blob SHA", "Input Bundle Hash", "Agent A output", "Integration input hash", "Edited, not a new analysis", "**MATCH**"):
        assert part in t, part
    assert "Metadata-only" in by["v0.1.0.md"] and "no EN or JA article" in by["v0.1.0.md"]


def test_tag_only_link_is_never_named_as_a_release(built):
    files, _ = built
    by = {os.path.basename(k): t for k, t in files.items()}
    for v in TAG_ONLY:
        t = by[v + ".md"]
        assert "GitHub page of the git tag %s. **No GitHub Release exists**" % v in t
        assert "Fixed commit of the tag (evidence link) | https://github.com/awslabs/aidlc-workflows/commit/" in t
        assert "GitHub Release page of %s" % v not in t
    assert "GitHub Release page of v2.11.0" in by["v2.11.0.md"]


def test_every_safety_review_item_is_triaged_and_fixes_are_logged(built):
    files, _ = built
    by = {os.path.basename(k): t for k, t in files.items()}
    fixed = [t for t in P.TRIAGE if t[4] == "REAL_ISSUE_FIXED"]
    assert len(P.TRIAGE) == 16 and len(fixed) == 3
    for t in fixed:
        log = W.rj(os.path.join(W.CAND, t[0], "change-log.json"))
        assert any(t[5] in c["finding_ids"] and c["target"].startswith("claims.%s.text" % t[2]) for c in log["changes"]), t
    qg = W.rj(os.path.join(W.ICI, "quality-gate-after.json"))["rows"]
    triaged = {(t[0], t[1], t[2]) for t in P.TRIAGE}
    for v, r in qg.items():
        for s in r.get("safety_critical", []):
            assert (v, s["code"], s["where"]) in triaged, (v, s)
    assert "[v2.1.3](v2.1.3.md)" in by["triage.md"]


def test_re_review_result_is_used_only_for_the_current_digest(built, monkeypatch):
    _, _, _, cands = P.load()
    c = dict(next(x for x in cands if x["v"] == "v2.1.1"))
    c["rr"] = None
    assert P.re_review_state(c)[0] == "PENDING"
    c["rr"] = {"result": "PASS", "reviewed_review_digest": "0" * 64}
    assert P.re_review_state(c)[0] == "STALE"
    c["rr"] = {"result": "PASS", "reviewed_review_digest": review_digest(c["rec"]), "reviewer": "review agent"}
    assert P.re_review_state(c)[0] == "PASS"


def test_independent_re_review_results_file():
    rr = W.rj(P.RE_REVIEW)["versions"]
    _, _, _, cands = P.load()
    assert sorted(rr) == sorted(c["v"] for c in cands) and len(rr) == 34
    for v, e in rr.items():
        assert set(e) == {"result", "reviewer", "model", "notes", "reviewed_review_digest"}, v
        assert e["result"] in ("PASS", "PASS_WITH_NOTES", "FAIL") and e["model"] == "UNKNOWN"
        assert "different-model review" not in e["reviewer"].replace("not a different-model review", "")
    # v2.11.4 was edited after review v2 (REVIEW-V2-01, -02); its entry keeps the digest the reviewer saw and is shown as STALE; all others match
    stale = {c["v"] for c in cands if P.re_review_state(c)[0] == "STALE"}
    assert stale == {"v2.11.4"}
