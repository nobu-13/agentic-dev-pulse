"""WP7.2-E synthetic pipeline integration. Scenario matrix on the existing WP7.1 dry run (adp.kiro_dryrun) plus the WP7.2 A-D interfaces
(kiro_collect, kiro_revision_compat, kiro_review). Synthetic fixtures only, no network, no model, no production CLI or scheduler.

Every test works in its own temporary directory created with tempfile outside the repository (removed afterwards). The WP7.1 E2E file
(test_adp_wp71_e2e.py) is not changed; its helpers are reused.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

import pytest

from adp import kiro_analysis as KA
from adp import kiro_collect as KC
from adp import kiro_dryrun as DR
from adp import kiro_identity as KI
from adp import kiro_review as KR
from adp import kiro_revision_compat as RC
from adp import permission_gate as PG
from adp.util import canonical_json, sha256_bytes, sha256_text

from test_adp_wp71_e2e import (BODY, ENDPOINTS, FEED_A, FEED_B, FX, NOW, PAGE_C, REPO, assert_digests, edit, fx as _fx, load, ok_run, reapprove,
                               rel, revoke, run, run_files, set_bodies, set_transport, state, step)
import test_adp_wp72_collect as C
from kiro_release_fx import review_fx
from test_adp_wp72_review import FILES as GATE_FILES, bound, codes as binding_codes, gate as mk_gate, reg as rv_reg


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
    """Per test temporary directory made with tempfile, outside the repository, removed after the test."""
    with tempfile.TemporaryDirectory(prefix="wp72-e2e-") as d:
        p = Path(d).resolve()
        assert not str(p).startswith(str(REPO.resolve()) + os.sep)
        yield p


DAY = timedelta(days=1)


def no_preview(out, res):
    assert res["preview"] is None and not (Path(out) / "preview").exists()


def feed_only(d, url, variant):
    """Only one source copy changes: the other two stay at the base text."""
    shutil.copy(d / "bodies" / variant / BODY[url], d / "bodies" / "base" / BODY[url])


# ------------------------------------------------------------------------------------------------------ 1. first collection
def test_01_first_collection_through_the_existing_pipeline(tmp_path):
    d, out, res = ok_run(tmp_path)
    assert [s["status"] for s in res["steps"]] == ["OK"] * 17 and res["update_outcome"] == "UPDATES_FOUND"
    assert set(res["decisions"].values()) == {"NEW"} and res["transport_calls"] == ENDPOINTS
    assert_digests(out, res)
    # the Phase 2 review package is part of the run and is private
    p = json.loads(rel(out, "private-review/run-001/human-review-package.json"))
    assert KR.validate_package(p) == [] and p["state"] == "PENDING_HUMAN_REVIEW" and p["publishable"] is False


# --------------------------------------------------------------------------------------------- 2-3. feed and html update
def test_02_feed_update_reanalyses_the_changed_record_and_keeps_its_id(tmp_path):
    d, out, r1 = ok_run(tmp_path)
    feed_only(d, FEED_B, "updated")  # the Atom copy is the one the merged record takes its content from
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and r2["record_ids"] == r1["record_ids"] and r2["update_outcome"] == "UPDATES_FOUND"
    upd = [r for r, v in r2["decisions"].items() if v == "CONTENT_UPDATE"]
    assert len(upd) == 1 and r2["analysed"] == upd and len(r2["suppressed"]) == 1
    assert step(r2, 7)["id_changes"] == {}


def test_03_html_update_is_seen_by_the_manifest_and_reanalysed_when_all_copies_change(tmp_path):
    d, out, r1 = ok_run(tmp_path)
    feed_only(d, PAGE_C, "updated")
    r2 = run(d, out, "run-002", NOW + DAY)
    assert step(r2, 8)["changes"][PAGE_C] == "CONTENT_CHANGED_VALIDATORS_SAME"
    # FEAT-004 (Track C) changed this expectation. Before: the record content came from the Atom copy only, so a change visible only in
    # the HTML copy gave NO_UPDATES with every decision UNCHANGED (KNOWN LIMIT of WP7.1). After: the per source hash of the HTML copy
    # changed, so the record is a CONTENT_UPDATE and is analysed again (see update-detection-report.md).
    upd = [k for k, v in r2["decisions"].items() if v == "CONTENT_UPDATE"]
    assert r2["outcome"] == "COMPLETED" and r2["update_outcome"] == "UPDATES_FOUND" and len(upd) == 1 and r2["analysed"] == upd
    det = r2["update_detection"]["records"][upd[0]]
    assert det["classes"] == ["CONTENT_CHANGED"] and det["sources"]["CONTENT_CHANGED"] == ["syn-page-c|html"]
    set_bodies(d, "updated")
    r3 = run(d, out, "run-003", NOW + 2 * DAY)
    assert r3["outcome"] == "COMPLETED" and r3["record_ids"] == r1["record_ids"] and len(r3["analysed"]) == 1


def test_03b_update_in_two_of_three_copies_stops_safely_in_integration(tmp_path):
    """FEAT-004 (Track C) changed this expectation. Before: an update present in the RSS and Atom copies only made the integration step
    refuse (step 13 ANALYSIS_INVALID, QUOTE_DUPLICATED: the stub integration kept one anchor per (source, quote), so one verbatim quote
    found in two copies became two anchors). After: the integration keeps one anchor per quote (the first anchor's source contains it),
    so the record is analysed again and the final analysis validates. The test name is kept for traceability."""
    d, out, r1 = ok_run(tmp_path)
    feed_only(d, FEED_A, "updated")
    feed_only(d, FEED_B, "updated")
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "COMPLETED" and r2["update_outcome"] == "UPDATES_FOUND", r2["stop"]
    upd = [k for k, v in r2["decisions"].items() if v == "CONTENT_UPDATE"]
    assert len(upd) == 1 and r2["analysed"] == upd
    det = r2["update_detection"]["records"][upd[0]]
    assert det["sources"]["CONTENT_CHANGED"] == ["syn-feed-a|rss", "syn-feed-b|atom"]
    final = json.loads(rel(out, "kiro-analysis/%s/analysis.json" % upd[0]))
    quotes = [a["quote"] for a in final["anchors"]]
    assert len(quotes) == len(set(quotes))


# --------------------------------------------------------------------------------------------------- 4. github update
def test_04_github_update_new_then_moved_tag_then_unchanged():
    t1 = C.collect(C.tr(C.fx_pages(C.pages(2))))
    r1 = KC.detect_updates({}, t1.observations, complete=t1.complete)
    assert t1.complete and r1.outcome == "UPDATES" and r1.agents_required and r1.counts[KC.NEW] == 4
    # a new tag appears on page 1: only that key is NEW
    pl = C.pages(2)
    pl[0] = C.tags_page("v1.1.0", "v1.1.1", "v9.9.9", link=C.TAGS + "?page=2")
    t2 = C.collect(C.tr(C.fx_pages(pl)))
    r2 = KC.detect_updates(r1.next_prior, t2.observations, complete=t2.complete)
    assert [i["status"] for i in r2.items].count(KC.NEW) == 1 and r2.agents_required
    t3 = C.collect(C.tr(C.fx_pages(C.pages(2))))
    r3 = KC.detect_updates(r1.next_prior, t3.observations, complete=t3.complete)
    assert r3.outcome == "NO_UPDATES" and not r3.agents_required


# ---------------------------------------------------------------------------------------------------------- 5. no update
def test_05_no_update_rerun_analyses_nothing_and_a_validator_change_is_not_an_update(tmp_path):
    d, out, r1 = ok_run(tmp_path)
    set_bodies(d, "base", headers={"ETag": '"syn-2"'})
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["update_outcome"] == "NO_UPDATES" and r2["analysed"] == [] and set(r2["decisions"].values()) == {"UNCHANGED"}


# ---------------------------------------------------------------------------------------------------------------- 6. 304
def test_06_not_modified_reuses_the_verified_cache_and_a_forged_304_is_refused():
    d = C.FD()
    f1 = C._pinned(d)
    c = C.collect(C.tr({C.FILE: C.KT_resp(304, b"", {"ETag": '"e1"'})}), d, conditional={C.FILE: {"pin": f1.pin, "body": f1.body}})
    assert c.complete and c.reused_304 == [C.FILE] and len(c.entries) == 1
    r = KC.detect_updates({}, c.observations, complete=c.complete)
    again = KC.detect_updates(r.next_prior, c.observations, complete=c.complete)
    assert again.outcome == "NO_UPDATES"
    with pytest.raises(KC.CollectError) as e:  # a 304 for a pin the cache does not match is never trusted
        C.first_fetch(d, C.tr({C.FILE: C.KT_resp(304, b"", {"ETag": '"e1"'})}), pin=f1.pin, cached_body=f1.body + b" ")
    assert e.value.code == "CACHED_BODY_MISMATCH"


# --------------------------------------------------------------------------------------- 7-8. same version, no version
def test_07_same_version_duplicate_copies_are_not_a_second_update():
    o = C.obs_of("v1.0.0")[0]
    r = KC.detect_updates({}, [o, dict(o)], complete=True)
    assert r.counts[KC.NEW] == 1 and r.items[0]["duplicate_copies"]
    r2 = KC.detect_updates(r.next_prior, [o, dict(o)], complete=True)
    assert r2.outcome == "NO_UPDATES" and not r2.agents_required
    assert KC.compare_versions("v1.0.0", "1.0.0") == 0


def test_08_versionless_update_is_detected_by_content_and_order_stays_unknown():
    from adp.kiro_feed import Entry
    url = "https://github.com/example-org/example-repo/releases/tag/weekly"
    e = Entry(C.SID, "github", "weekly", url, url_scope="entry", version=None, text="", has_body=False)
    o1 = {"key": KC.D.entry_key(e), "ref": e.ref, "kind": "tag", "fingerprint": "f1", "fingerprint_class": "CONTENT",
          "title_sha256": e.content_sha256, "entry": e}
    r1 = KC.detect_updates({}, [o1], complete=True)
    r2 = KC.detect_updates(r1.next_prior, [dict(o1, fingerprint="f2")], complete=True)
    assert r2.items[0]["status"] == KC.CONTENT_UPDATE and r2.agents_required
    assert KC.compare_versions(None, "1.0.0") is None and KC.latest_version(["v1.0.0", "weekly"]) is None


# ------------------------------------------------------------------------------------------------ 9. content revision
def test_09_content_revision_needs_an_independent_reanalysis_and_is_never_approved(tmp_path):
    d, out, r1 = ok_run(tmp_path)
    feed_only(d, FEED_B, "updated")
    r2 = run(d, out, "run-002", NOW + DAY)
    rid = next(r for r, v in r2["decisions"].items() if v == "CONTENT_UPDATE")
    a = json.loads(rel(out, "kiro-analysis/%s/analysis.json" % rid))
    prev = {"schema_version": RC.INPUT_SCHEMA, "synthetic": True, "record_id": rid, "scope_sha256": "s", "evidence_sha256": "e1",
            "prompt_generation": "g", "origin": "AGENT_ANALYSIS", "independent_reanalysis": False,
            "claims": [{"id": "c1", "type": "SOURCE_FACT", "text": "Kiro adds feature X."}]}
    cur = dict(prev, evidence_sha256="e2", claims=[{"id": "c1", "type": "SOURCE_FACT", "text": "Kiro adds feature Y."}])
    res = RC.classify_revision(prev, cur)
    assert a["bundle_id"] == rid and "CORRECTION_CANDIDATE" in res["scenarios"] and res["awaiting_independent_reanalysis"] is True
    assert res["approval"] is None and res["state"] == "CANDIDATE_UNAPPROVED"


# ----------------------------------------------------------------------------------------------- 10. identity ambiguity
def test_10_identity_ambiguity_is_queued_and_learns_nothing():
    o = C.obs_of("v1.0.0")[0]
    r = KC.detect_updates({}, [o], complete=True)
    clash = KC.detect_updates(r.next_prior, [o, dict(o, fingerprint="other")], complete=True)
    assert clash.outcome == KC.IDENTITY_AMBIGUOUS and not clash.agents_required and clash.next_prior == r.next_prior
    blocked = KC.detect_updates({}, [o], complete=True, blocked_refs={o["ref"]})
    assert blocked.items[0]["status"] == KC.IDENTITY_AMBIGUOUS and blocked.next_prior == {}


# --------------------------------------------------------------------------------------------- 11. pagination, trace
def test_11_pagination_complete_collection_and_a_checked_trace(tmp_path):
    t = C.tr(C.fx_pages(C.pages(3)))
    c = C.collect(t)
    rep = KC.detect_updates({}, c.observations, complete=c.complete)
    assert c.complete and c.pages == 3 and len(c.entries) == 6
    tr = KC.build_trace(c, run_id="run-pg", generated_at=NOW, report=rep)
    assert KC.verify_trace(tr) == []
    p = tmp_path / "kiro-wp72" / "trace.json"
    KC.save_trace(str(p), tr)
    assert KC.load_trace(str(p)) == tr


# ------------------------------------------------------------------------------------------------- 12. partial collection
def test_12_partial_collection_never_reports_no_updates_and_the_trace_says_incomplete():
    pl = C.pages(3)
    pl[1] = C.KT_resp(429, b"{}", {"Retry-After": "60"})
    c = C.collect(C.tr(C.fx_pages(pl)))
    rep = KC.detect_updates({}, c.observations, complete=c.complete)
    assert not c.complete and rep.outcome == KC.COLLECTION_INCOMPLETE
    tr = KC.build_trace(c, run_id="run-part", generated_at=NOW, report=rep)
    assert KC.verify_trace(tr) == [] and tr["complete"] is False and tr["stop_code"] == "HTTP_429"
    forged = dict(tr, complete=True)  # claiming completeness after the fact fails the trace check
    forged["trace_sha256"] = sha256_text(canonical_json({k: v for k, v in forged.items() if k != "trace_sha256"}))
    assert KC.verify_trace(forged)


# -------------------------------------------------------------------------------------------------------- 13. 403 / 429
@pytest.mark.parametrize("status", [403, 429])
def test_13_blocked_access_stops_without_retry_and_needs_a_human_decision(tmp_path, status):
    d = _fx(tmp_path)
    set_transport(d, FEED_B, [{"status": status, "headers": {"Retry-After": "60"}}])
    out = tmp_path / "out"
    r1 = run(d, out)
    assert r1["stop"]["code"] == "HTTP_%d" % status and r1["stop"]["state_status"] == "BLOCKED_ACCESS"
    assert r1["transport_calls"] == [FEED_A, FEED_B]
    no_preview(out, r1)
    set_bodies(d, "base")
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["stop"]["code"] == "HUMAN_DECISION_REQUIRED" and r2["transport_calls"] == []


# ------------------------------------------------------------------------------------------------------------ 14. timeout
def test_14_timeout_is_an_interrupted_stop_not_a_skip(tmp_path):
    d = _fx(tmp_path)
    set_transport(d, PAGE_C, [{"raise": "TimeoutError"}])
    out = tmp_path / "out"
    r = run(d, out)
    assert r["outcome"] == "INTERRUPTED" and r["stop"]["code"] == "TIMEOUT" and r["artifacts"] == {}
    no_preview(out, r)
    assert state(out)["status"] == "INTERRUPTED"


# ------------------------------------------------------------------------------------------------------ 15. budget exceeded
def test_15_budget_exceeded_stops_before_the_extra_request(tmp_path):
    d = _fx(tmp_path)
    edit(d, "budgets.json", lambda doc: doc["budgets"][0].update(max_requests_per_session=1))
    reapprove(d)
    set_transport(d, FEED_A, [{"status": 503}, {"file": "bodies/base/feed-a.rss.xml"}])
    out = tmp_path / "out"
    r = run(d, out)
    assert r["stop"]["code"] == "REQUEST_LIMIT_SESSION" and r["transport_calls"] == [FEED_A] and state(out)["status"] == "BUDGET_EXHAUSTED"
    no_preview(out, r)


# ------------------------------------------------------------------------------------------------------------- 16. resume
def test_16_resume_gives_the_same_ids_and_preview_as_an_uninterrupted_run(tmp_path):
    _, ref_out, ref = ok_run(tmp_path, d=_fx(tmp_path / "ref"), out=tmp_path / "ref-out")
    d, out = _fx(tmp_path), tmp_path / "out"
    good = load(d, "dryrun.json")["transport"][PAGE_C]
    set_transport(d, PAGE_C, [{"raise": "ConnectionError"}])
    r1 = run(d, out)
    assert r1["outcome"] == "INTERRUPTED"
    set_transport(d, PAGE_C, good)
    r2 = run(d, out, now=NOW + timedelta(hours=1))
    assert r2["outcome"] == "COMPLETED" and r2["transport_calls"] == [PAGE_C] and r2["record_ids"] == ref["record_ids"]
    assert rel(out, r2["preview"]) == rel(ref_out, ref["preview"])
    # the GitHub side resumes after a block and matches one complete collection
    full = C.collect(C.tr(C.fx_pages(C.pages(3))))
    pl = C.pages(3)
    pl[1] = C.KT_resp(429, b"{}", {"Retry-After": "60"})
    first = C.collect(C.tr(C.fx_pages(pl)))
    second = KC.collect_github(C.SID, C.tr(C.fx_pages(C.pages(3))), C.doc(), NOW.replace(minute=5), resume=first.resume)
    merged = KC.merge_resumed(first, second)
    assert merged.complete and sorted(o["key"] for o in merged.observations) == sorted(o["key"] for o in full.observations)


# ----------------------------------------------------------------------------------------------- 17. permission revocation
@pytest.mark.parametrize("stage,step_no", [(PG.STAGE_PROCESS, 5), (PG.STAGE_PUBLISH, 11), (PG.STAGE_REDISTRIBUTE, 14)])
def test_17_permission_revocation_between_runs_stops_the_run_and_the_binding(tmp_path, stage, step_no):
    d, out, r1 = ok_run(tmp_path)
    revoke(d, "syn-feed-b", stage)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["step"] == step_no and "EVIDENCE_REVOKED" in r2["stop"]["detail"]
    assert r2["preview"] is None and not (out / "preview" / "run-002").exists()
    g, b = bound()
    assert "PERMISSION_REVOKED" in binding_codes(b, g, registry=rv_reg(stages=(PG.STAGE_PROCESS, PG.STAGE_REDISTRIBUTE)))


# ------------------------------------------------------------------------------------------------------ 18. invalid manifest
@pytest.mark.parametrize("kind,code", [("malformed", "PREVIOUS_MANIFEST_INVALID"), ("replaced", "PREVIOUS_MANIFEST_TAMPERED")])
def test_18_invalid_or_replaced_manifest_is_refused(tmp_path, kind, code):
    from adp import kiro_pinning as KP
    d, out, r1 = ok_run(tmp_path)
    p = out / "runs" / "run-001" / "input-manifest.json"
    m = json.loads(p.read_text(encoding="utf-8"))
    m["inputs"][0]["fetched_at"] = "2026-12-01T00:00:00Z"
    if kind == "replaced":
        m["inputs_sha256"] = sha256_text(canonical_json(m["inputs"]))
        m["manifest_sha256"] = KP.manifest_sha256(m)
    p.write_text(json.dumps(m), encoding="utf-8")
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["code"] == code and r2["preview"] is None


# ------------------------------------------------------------------------------------------------------ 19. evidence tamper
def test_19_evidence_tamper_is_detected_by_the_recorded_digests_and_the_trace(tmp_path):
    d, out, res = ok_run(tmp_path)
    assert_digests(out, res)
    ev = out / res["evidence"]
    ev.write_text(ev.read_text(encoding="utf-8").replace("SYNTHETIC", "REAL", 1), encoding="utf-8")
    assert sha256_bytes(ev.read_bytes()) != res["evidence_sha256"]
    inv = out / "runs" / "run-001" / "inventory.json"
    inv.write_text(inv.read_text(encoding="utf-8") + " ", encoding="utf-8")
    assert sha256_bytes(inv.read_bytes()) != res["artifacts"]["runs/run-001/inventory.json"]
    c = C.collect(C.tr(C.fx_pages(C.pages(1))))
    tr = KC.build_trace(c, run_id="run-t", generated_at=NOW)
    assert KC.verify_trace(dict(tr, pages=99))


# ---------------------------------------------------------------------------------------- 20. prompt generation mismatch
def test_20_prompt_generation_change_after_the_gate_is_refused(tmp_path, monkeypatch):
    real = DR._step14

    def hook(r, st):
        real(r, st)
        monkeypatch.setattr(DR, "PROMPT_GENERATION", "other-generation")
    monkeypatch.setattr(DR, "_step14", hook)
    out = tmp_path / "out"
    res = run(_fx(tmp_path), out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 15 and "PROMPT_GENERATION_MISMATCH" in res["stop"]["detail"]
    no_preview(out, res)
    g, b = bound()
    assert "PROMPT_GENERATION_MISMATCH" in binding_codes(b, g, prompt_generation="g2")


# ------------------------------------------------------------------------------------------------------- 21. JA/EN mismatch
@pytest.mark.parametrize("kind,code", [("numbers", "VIEW_PAIR_INCONSISTENT"), ("wording", "ANALYSIS_STORE_TAMPERED")])
def test_21_ja_en_mismatch_is_refused_in_the_pipeline_and_named_by_the_parity_stub(tmp_path, kind, code):
    d, out, r1 = ok_run(tmp_path)
    rid = r1["record_ids"][0]
    p = out / "kiro-analysis" / rid / "view.ja.json"
    v = json.loads(p.read_text(encoding="utf-8"))
    s = next(x for x in v["statements"] if x["type"] == "SOURCE_FACT")
    s["text"] += "（2 件）" if kind == "numbers" else "（改変）"
    p.write_text(json.dumps(v, ensure_ascii=False), encoding="utf-8")
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["outcome"] == "REFUSED" and r2["stop"]["step"] == 14 and r2["stop"]["code"] == code and r2["preview"] is None
    rep = RC.check_pairs([{"id": "a", "en": "Kiro adds 3 hooks.", "ja": "Kiro は 4 個のフックを追加します。", "en_type": "SOURCE_FACT",
                           "ja_type": "SOURCE_FACT"}])
    assert rep["ok"] is False and rep["translation_review"] == "NOT_EXECUTED"


# ------------------------------------------------------------------------------------------------------------ 22. gate REVIEW
def test_22_gate_review_the_candidate_path_refuses_and_writes_no_preview(tmp_path):
    out = tmp_path / "out"
    res = DR.run_publication_candidate(str(review_fx(tmp_path)), str(out), now=NOW, run_id="run-001")
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 11 and res["stop"]["code"] == "GATE_REVIEW_REFUSED"
    no_preview(out, res)
    assert res["analysed"] == [] and not (out / "kiro-analysis").exists()
    p = json.loads(rel(out, "private-review/run-001/human-review-package.json"))
    assert KR.validate_package(p) == [] and p["gate"]["verdict"] == "REVIEW" and p["preview_refusal_codes"] == ["GATE_REVIEW_REFUSED"]
    with pytest.raises(DR.DryRunError) as e:  # strictness cannot be switched off on this path
        DR.run_publication_candidate(str(_fx(tmp_path / "b")), str(tmp_path / "out-b"), now=NOW, run_id="run-001", strict_preview=False)
    assert str(e.value).startswith("STRICT_PREVIEW_REQUIRED") and not (tmp_path / "out-b").exists()


def test_22b_run_dry_default_now_refuses_review_like_the_candidate_path(tmp_path):
    """WP7.2 completion: this test used to record the legacy residual risk (run_dry default wrote a preview for a REVIEW gate). The
    default is now strict, so the same input is refused with GATE_REVIEW_REFUSED and no preview."""
    out = tmp_path / "out"
    res = run(review_fx(tmp_path), out)
    assert json.loads(rel(out, "runs/run-001/gate-result.json"))["verdict"] == "REVIEW"
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "GATE_REVIEW_REFUSED"
    no_preview(out, res)


# ------------------------------------------------------------------------------------------------------------- 23. gate BLOCK
@pytest.mark.parametrize("entry", ["run_dry", "candidate"])
def test_23_gate_block_stops_both_entry_points_without_preview(tmp_path, entry):
    d = _fx(tmp_path)
    t = "Kiro IDE 1.2.0 adds spec templates"
    for name in BODY.values():
        f = d / "bodies" / "base" / name
        f.write_text(f.read_text(encoding="utf-8").replace(t, t + " Authorization: Bearer abcdefghijklmnop"), encoding="utf-8")
    out = tmp_path / "out"
    fn = DR.run_dry if entry == "run_dry" else DR.run_publication_candidate
    res = fn(str(d), str(out), now=NOW, run_id="run-001")
    assert res["outcome"] == "REFUSED" and res["stop"]["code"] == "GATE_BLOCK" and "raw_text.secret" in res["stop"]["detail"]
    no_preview(out, res)
    assert (out / "private-review" / "run-001" / "human-review-package.json").is_file() and state(out)["analysed"] == {}


# ------------------------------------------------------------------------------------------------------- 24. artifact change
def test_24_artifact_changed_after_the_gate_is_refused(tmp_path, monkeypatch):
    real = DR._step14

    def hook(r, st):
        real(r, st)
        p = Path(r.path(r.gate_dir)) / "plan.json"
        p.write_text(p.read_text(encoding="utf-8") + " ", encoding="utf-8")
    monkeypatch.setattr(DR, "_step14", hook)
    out = tmp_path / "out"
    res = run(_fx(tmp_path), out)
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 15 and "ARTIFACT_HASH_MISMATCH" in res["stop"]["detail"]
    no_preview(out, res)


# --------------------------------------------------------------------------------------------------------- 25. stale approval
def test_25_stale_or_changed_approval_is_refused_and_a_hash_is_not_an_approval():
    from datetime import datetime, timezone
    from test_adp_wp72_review import RUN_NOW, _approval
    from adp import kiro_approval as AP
    r, budget, appr = _approval()
    AP.verify_budget_approval(budget, appr, r, RUN_NOW)
    g = mk_gate("PASS")
    b = KR.bind_gate(g, GATE_FILES, prompt_generation="g1", evidence_sha256="e", registry=r, source_ids=["syn-feed-a"], now=RUN_NOW,
                     validity_days=300, approvals=[(budget, appr)])
    base = dict(prompt_generation="g1", evidence_sha256="e", registry=r)
    assert KR.verify_binding(b, g, GATE_FILES, now=RUN_NOW, approvals=[(budget, appr)], **base) == []
    late = datetime(2027, 4, 2, tzinfo=timezone.utc)
    assert "APPROVAL_STALE" in KR.verify_binding(b, g, GATE_FILES, now=late, approvals=[(budget, appr)], **base)
    assert "APPROVAL_STALE" in KR.verify_binding(b, g, GATE_FILES, now=RUN_NOW, approvals=[], **base)
    assert b["approval_digests"] and not any(k in b for k in KR.FORBIDDEN_PACKAGE_KEYS)


# ------------------------------------------------------------------------------------------------- 26. human review package
def test_26_human_review_package_is_private_pending_and_cannot_carry_approval(tmp_path):
    out = tmp_path / "out"
    res = DR.run_publication_candidate(str(review_fx(tmp_path)), str(out), now=NOW, run_id="run-001")
    pf = out / "private-review" / "run-001" / "human-review-package.json"
    p = json.loads(pf.read_text(encoding="utf-8"))
    assert not str(pf.resolve()).startswith(str(REPO.resolve()))
    assert p["state"] == "PENDING_HUMAN_REVIEW" and p["publishable"] is False and KR.validate_package(p) == []
    for key in ("approved_by", "approval_token", "site_record"):
        assert KR.validate_package(dict(p, **{key: "x"})), key
    assert res["preview"] is None and not (REPO / "private-review").exists()


# ------------------------------------------------------------------------------------------------------ 27. idempotent rerun
def test_27_idempotent_rerun_is_byte_identical_and_runs_no_agent(tmp_path, monkeypatch):
    d, out, r1 = ok_run(tmp_path)
    map1 = rel(out, "kiro-identity/" + KI.MAP_FILE)
    store1 = {p: p.read_bytes() for p in (out / "kiro-analysis").rglob("*.json")}

    def no_agent(*a, **k):
        raise AssertionError("an agent ran although nothing changed")
    monkeypatch.setattr(KA, "stub_agent", no_agent)
    monkeypatch.setattr(KA, "integrate", no_agent)
    r2 = run(d, out, "run-002", NOW + DAY)
    assert r2["update_outcome"] == "NO_UPDATES" and r2["analysed"] == [] and rel(out, r2["preview"]) == rel(out, r1["preview"])
    assert rel(out, "kiro-identity/" + KI.MAP_FILE) == map1 and {p: p.read_bytes() for p in (out / "kiro-analysis").rglob("*.json")} == store1
    assert run_files(out, "run-002")[0] == "gate-result.json"


# -------------------------------------------------------------------------------------------------------------- boundaries
def test_no_artifact_under_the_repository_and_no_production_wiring():
    before = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout
    with tempfile.TemporaryDirectory(prefix="wp72-e2e-") as t:
        t = Path(t)
        shutil.copytree(FX, t / "fx")
        DR.run_publication_candidate(str(t / "fx"), str(t / "out"), now=NOW, run_id="run-001")
    after = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True).stdout
    assert before == after
    for rel_path in ("src/adp/cli.py", "src/adp/__main__.py"):
        p = REPO / rel_path
        if p.exists():
            assert "run_publication_candidate" not in p.read_text(encoding="utf-8")
    assert not [p for p in (REPO / ".github" / "workflows").glob("*.yml") if "kiro_dryrun" in p.read_text(encoding="utf-8")]
