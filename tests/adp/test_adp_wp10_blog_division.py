"""WP10 FEAT-002: the blog division (kiro-blog-feed, AUXILIARY, evidence reviewable) and backfill-skip (DUPLICATE_OF, INSUFFICIENT_SOURCES). Offline, no network, no model."""
import copy

import pytest
from adp import backfill as BF
from adp import backfill_kiro as BK
from adp import cli
from adp import division as DV
from adp import kiro_scope as KS
from adp.collection import SourceOutcome
from adp.kiro_web import category_of, make_candidate
from adp.util import read_json, sha256_bytes
from adp_helpers import NOW
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)

CFG = read_json("packages/kiro/package.json")
BLOG = "kiro-blog-feed"


def _report(blog_status="OK", blog_scope="LIMITED"):
    outs = [SourceOutcome(BLOG, "AUXILIARY", blog_status, scope=blog_scope if blog_status == "OK" else None)]
    return DV._evidence_eligible(outs, {})


def test_the_package_holds_the_blog_feed_in_its_own_division_and_validates():
    d = CFG["divisions"]["blog"]
    assert d["source_ids"] == [BLOG] and d["evidence_reviewable"] is True and d["verified_in_phase1"] is False and d["required_for_package"] is False
    assert BLOG not in CFG["package_wide_source_ids"] and CFG["source_role_overrides"][BLOG] == "AUXILIARY"
    assert "blog" in DV.KNOWN_DIVISIONS and DV.validate_divisions(CFG) == []
    assert "Publishability decision" in d["note"] and "重複" in d["note_ja"]


def test_the_blog_division_is_review_eligible_only_when_its_own_source_was_read_ok():
    assert _report("OK") is True
    assert _report("FAILED") is False
    assert _report("DISABLED") is False
    assert DV._evidence_eligible([], {}) is False  # a division without a source (powers) is never eligible
    # unchanged for a division that has a REQUIRED source: an AUXILIARY failure beside it still does not matter
    outs = [SourceOutcome("a", "REQUIRED", "OK", scope="COMPLETE_HISTORY"), SourceOutcome("b", "AUXILIARY", "FAILED")]
    assert DV._evidence_eligible(outs, {}) is True


def test_the_no_required_source_rule_is_general_but_only_blog_uses_it_in_the_kiro_package():
    """WP11: a division without a REQUIRED source is judged by the sources it holds (every one OK, scope exhaustive or LIMITED, route groups complete)."""
    ok = SourceOutcome("a", "AUXILIARY", "OK", scope="LIMITED")
    assert DV._evidence_eligible([ok, SourceOutcome("b", "AUXILIARY", "OK", scope="COMPLETE_HISTORY")], {}) is True
    assert DV._evidence_eligible([ok, SourceOutcome("b", "AUXILIARY", "FAILED")], {}) is False  # one failed source closes it
    assert DV._evidence_eligible([ok, SourceOutcome("b", "AUXILIARY", "OK", scope="INCOMPLETE")], {}) is False
    assert DV._evidence_eligible([ok], {"g": {"state": "PARTIAL"}}) is False  # a route group that is not complete closes it
    # with a REQUIRED source the rule does not apply: a failed REQUIRED source closes it, an AUXILIARY one beside it does not matter
    assert DV._evidence_eligible([SourceOutcome("r", "REQUIRED", "FAILED"), ok], {}) is False
    # restriction in the shipped package: the only division that holds sources and has none of them REQUIRED is blog
    roles = CFG["source_role_overrides"]
    aux_only = {k for k, d in CFG["divisions"].items() if d["source_ids"] and all(roles.get(s) == "AUXILIARY" for s in d["source_ids"])}
    assert aux_only == {"blog"} and {k for k, d in CFG["divisions"].items() if not d["required_for_package"]} == {"blog"}
    assert CFG["divisions"]["powers"]["source_ids"] == []  # stays closed


def _rep(eligible=True):
    return {"divisions": {"blog": {"sources": {BLOG: {"status": "OK", "role": "AUXILIARY"}}, "review_eligible": eligible, "collection_state": "NOT_ENABLED"},
                          "models": {"sources": {"kiro-changelog-md": {"status": "OK", "role": "REQUIRED"}}, "review_eligible": True, "collection_state": "COMPLETE"}},
            "package_wide_sources": {"kiro-changelog-feed": {"status": "OK", "role": "REQUIRED"}}, "package_complete": False}


def test_a_blog_post_is_reported_under_blog_and_is_publishable_by_its_own_evidence_not_by_the_package():
    plan = {"candidates": [{"update_id": "kiro-blog-ergo", "decision": "NEW", "source_ids": [BLOG]}]}
    out = DV.update_review(_rep(), plan, {"per_update_publishability": "EVIDENCE_BASED"})
    assert out["kiro-blog-ergo"] == {"divisions": ["blog"], "review_eligible": True, "publishable": True}
    assert DV.update_review(_rep(False), plan, {"per_update_publishability": "EVIDENCE_BASED"})["kiro-blog-ergo"]["publishable"] is False
    assert DV.update_review(_rep(), plan, {})["kiro-blog-ergo"]["publishable"] is False  # PACKAGE_COMPLETE default: the package is not complete


def test_the_division_does_not_change_the_candidate_hash_or_update_id():
    mk = lambda: make_candidate({"source_id": BLOG}, "blog", "ergo", "https://kiro.dev/blog/ergo", "Amazon Ergo", "", None, "2026-12-01", 200, "r")  # noqa: E731
    c = mk()
    assert c.update_id == "kiro-blog-ergo" and category_of(c) == "blog" and mk().content_sha256 == c.content_sha256


def test_the_scope_policy_and_declaration_list_blog_in_the_snapshot_but_not_as_an_approved_window():
    for obj in (KS.committed_policy("kiro"), KS.committed_declaration("kiro")):
        assert obj["package_snapshot"]["blog"] == [BLOG]
        assert "blog" not in {a["division"] for a in obj["approved_scope"]}  # a LIMITED latest-25 feed is never COMPLETE, so no approved window and no waiver
        assert {u["item"]: u["reason_code"] for u in obj["declared_unsupported"]}["blog"] == "NOT_YET_BUILT"
    assert KS.validate_policy(KS.committed_policy("kiro"), NOW) == []


def test_validation_rejects_the_blog_feed_when_it_is_also_package_wide():
    c = copy.deepcopy(CFG)
    c["package_wide_source_ids"].append(BLOG)
    assert "DIVISION_SOURCE_SHARED" in [x for x, _ in DV.validate_divisions(c)]


def _state(tmp_path):
    items = {}
    for u, st in (("kiro-blog-a", "PREPARED"), ("kiro-blog-b", "PENDING"), ("kiro-changelog-x", "DONE"), ("kiro-tag-v1.0.0", "FAILED"), ("kiro-tag-v2.0.0", "DONE")):
        items["%s@1" % u] = {"kind": BK.KIND, "version": u, "update_id": u, "category": "blog", "status": st, "attempts": 1, "error": None, "candidate": None, "tier": "STANDARD",
                             "tier_reason": "x", "origin_content_sha256": sha256_bytes(u.encode()), "input_sha256": "0" * 64, "finished_at": None}
    st = {"schema_version": BF.STATE_SCHEMA, "package": "kiro", "items": items}
    BF.save_state(str(tmp_path), st)
    return str(tmp_path)


def test_skip_item_ends_as_skipped_with_a_re_evaluable_note_and_never_as_failed(tmp_path):
    w = _state(tmp_path)
    it = BK.skip_item(w, "kiro-blog-a", "DUPLICATE_OF", "kiro-changelog-x", "same announcement; set PENDING to re-evaluate", NOW)
    assert (it["status"], it["error"]) == ("SKIPPED", "DUPLICATE_OF:kiro-changelog-x") and "re-evaluate" in it["tier_reason"]
    it = BK.skip_item(w, "kiro-blog-b", "INSUFFICIENT_SOURCES", "SECTION_TOO_SHORT", "only one line", NOW)
    assert (it["status"], it["error"]) == ("SKIPPED", "INSUFFICIENT_SOURCES:SECTION_TOO_SHORT")
    assert BK.skip_item(w, "kiro-tag-v1.0.0", "INSUFFICIENT_SOURCES", "R", "a FAILED item may be re-classified", NOW)["status"] == "SKIPPED"
    st = BF.load_state(w)
    assert sorted(i["status"] for i in st["items"].values()) == ["DONE", "DONE", "SKIPPED", "SKIPPED", "SKIPPED"]


def test_skip_item_refuses_done_items_unknown_codes_missing_notes_and_a_duplicate_of_something_not_done(tmp_path):
    w = _state(tmp_path)
    for args, why in ((("kiro-tag-v2.0.0", "INSUFFICIENT_SOURCES", "R", "n"), "no single"), (("kiro-blog-a", "FAILED", "R", "n"), "needs a code"),
                      (("kiro-blog-a", "DUPLICATE_OF", "kiro-changelog-x", " "), "needs a code"), (("kiro-blog-a", "DUPLICATE_OF", "kiro-blog-b", "n"), "DONE item"),
                      (("kiro-blog-a", "DUPLICATE_OF", "kiro-nope", "n"), "DONE item")):
        with pytest.raises(BF.BackfillError, match=why):
            BK.skip_item(w, *args, NOW)
    assert BF.load_state(w)["items"]["kiro-blog-a@1"]["status"] == "PREPARED"


def test_backfill_skip_needs_the_human_flag_and_prints_the_result(tmp_path, capsys):
    w = _state(tmp_path)
    base = ["backfill-skip", "--work-dir", w, "--version", "kiro-blog-b", "--code", "INSUFFICIENT_SOURCES", "--ref", "R", "--note", "n"]
    assert cli.main(base) == 2 and BF.load_state(w)["items"]["kiro-blog-b@1"]["status"] == "PENDING"
    capsys.readouterr()
    assert cli.main(base + [BF.HUMAN_START_FLAG]) == 0
    assert "backfill-skip version=kiro-blog-b status=SKIPPED error=INSUFFICIENT_SOURCES:R" in capsys.readouterr().out


def test_the_committed_wp10_state_has_no_failed_item_and_every_blog_item_has_a_reason():
    st = read_json("docs/ops/wp10-results/backfill/backfill-state.json")["items"].values()
    assert sum(1 for i in st) == 492 and not [i for i in st if i["status"] == "FAILED"]
    blog = [i for i in st if i["category"] == "blog"]
    assert len(blog) == 25
    for i in blog:
        if i["status"] == "SKIPPED":
            assert i["error"].startswith("DUPLICATE_OF:") and i["tier_reason"]
            assert any(j["update_id"] == i["error"].split(":", 1)[1] and j["status"] == "DONE" for j in st)
    by = {i["update_id"]: i for i in st}
    for u in ("kiro-tag-v0.1.3", "kiro-tag-v0.7.2"):
        assert by[u]["status"] == "SKIPPED" and by[u]["error"].startswith("INSUFFICIENT_SOURCES:") and "Re-evaluate" in by[u]["tier_reason"]
