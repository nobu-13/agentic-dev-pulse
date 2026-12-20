"""WP10 FEAT-002: General, Extensions and Mobile entries of kiro-changelog-md are reported under their own divisions, not under Models."""
import copy
import os

from adp import backfill_kiro as BK
from adp import division as DV
from adp.kiro_web import category_of, make_candidate
from adp.util import read_json

CFG = read_json("packages/kiro/package.json")
SRC = "kiro-changelog-md"


def _report(eligible=True):
    return {"divisions": {"models": {"sources": {SRC: {"status": "OK", "role": "REQUIRED"}}, "review_eligible": eligible, "collection_state": "COMPLETE"},
                          "ide": {"sources": {"kiro-changelog-ide-md": {"status": "OK", "role": "REQUIRED"}}, "review_eligible": True, "collection_state": "COMPLETE"}},
            "package_wide_sources": {}, "package_complete": False, "category_divisions": {
                n: {"source_id": SRC, "update_id_prefix": "kiro-changelog-%s-" % n, "source_division": "models", "collection_state": "COMPLETE", "review_eligible": eligible}
                for n in ("general", "extensions", "mobile")}}


def _plan(*pairs):
    return {"candidates": [{"update_id": u, "decision": "NEW", "source_ids": s} for u, s in pairs]}


def test_package_config_declares_category_divisions_and_validates():
    assert set(CFG["category_divisions"]) == {"general", "extensions", "mobile"}
    assert not set(CFG["category_divisions"]) & set(CFG["divisions"])
    assert DV.validate_divisions(CFG) == []
    assert {"general", "extensions", "mobile"} <= set(DV.KNOWN_DIVISIONS)
    # the source still belongs to exactly one division
    assert [d for d, v in CFG["divisions"].items() if SRC in v["source_ids"]] == ["models"]


def test_validation_rejects_bad_category_divisions():
    def codes(mut):
        c = copy.deepcopy(CFG)
        mut(c)
        return [x for x, _ in DV.validate_divisions(c)]
    assert "CATEGORY_DIVISION_UNKNOWN" in codes(lambda c: c["category_divisions"].update(bogus=c["category_divisions"]["general"]))
    assert "CATEGORY_DIVISION_ALSO_DIVISION" in codes(lambda c: c["category_divisions"].update(models=c["category_divisions"]["general"]))
    assert "CATEGORY_DIVISION_SOURCE_UNOWNED" in codes(lambda c: c["category_divisions"]["general"].update(source_id="kiro-docs"))
    assert "CATEGORY_DIVISION_FIELDS" in codes(lambda c: c["category_divisions"]["mobile"].pop("update_id_prefix"))
    assert "CATEGORY_DIVISION_PREFIX_OVERLAP" in codes(lambda c: c["category_divisions"]["mobile"].update(update_id_prefix="kiro-changelog-"))
    assert "CATEGORY_DIVISIONS" in codes(lambda c: c.update(category_divisions={}))


def test_update_review_reports_own_division_but_eligibility_follows_the_source_owner():
    plan = _plan(("kiro-changelog-general-add-on-credits", [SRC]), ("kiro-changelog-extensions-1-5-49", [SRC]), ("kiro-changelog-mobile-kiro-mobile-for-android", [SRC]),
                 ("kiro-changelog-models-amazon-ergo-preview", [SRC]), ("kiro-changelog-ide-1-7-54", ["kiro-changelog-ide-md", SRC]))
    out = DV.update_review(_report(), plan, {"per_update_publishability": "EVIDENCE_BASED"})
    assert out["kiro-changelog-general-add-on-credits"]["divisions"] == ["general"]
    assert out["kiro-changelog-extensions-1-5-49"]["divisions"] == ["extensions"]
    assert out["kiro-changelog-mobile-kiro-mobile-for-android"]["divisions"] == ["mobile"]
    assert out["kiro-changelog-models-amazon-ergo-preview"]["divisions"] == ["models"]
    assert out["kiro-changelog-ide-1-7-54"]["divisions"] == ["ide", "models"]
    assert out["kiro-changelog-general-add-on-credits"]["source_divisions"] == ["models"]
    assert all(v["review_eligible"] and v["publishable"] for v in out.values())
    bad = DV.update_review(_report(False), plan, {"per_update_publishability": "EVIDENCE_BASED"})
    assert not any(bad[u]["publishable"] for u in ("kiro-changelog-general-add-on-credits", "kiro-changelog-mobile-kiro-mobile-for-android"))


def test_update_review_without_category_divisions_is_unchanged():
    rep = _report()
    rep.pop("category_divisions")
    out = DV.update_review(rep, _plan(("kiro-changelog-general-x", [SRC])), {"per_update_publishability": "EVIDENCE_BASED"})
    assert out["kiro-changelog-general-x"] == {"divisions": ["models"], "review_eligible": True, "publishable": True}


def test_category_does_not_change_the_candidate_hash_or_update_id():
    src = {"source_id": SRC}
    base = make_candidate(src, "changelog", "general/add-on-credits", "https://kiro.dev/changelog/general/add-on-credits", "Add-on credits", "", None, "2026-01-01", 200, "r")
    assert base.update_id == "kiro-changelog-general-add-on-credits" and category_of(base) == "general"
    h = base.content_sha256
    again = make_candidate(src, "changelog", "general/add-on-credits", "https://kiro.dev/changelog/general/add-on-credits", "Add-on credits", "", None, "2026-01-01", 200, "r")
    assert again.content_sha256 == h


def test_division_counts_sum_to_total_and_split_models():
    items = [{"category": c, "update_id": "kiro-changelog-%s-x" % c} for c in ("ide", "cli", "web", "crew", "models", "general", "general", "extensions", "mobile", "blog")]
    items += [{"category": "tag", "update_id": "kiro-tag-v1.0.0"}, {"category": "file", "update_id": "kiro-file-x"},
              {"category": "web", "update_id": "kiro-changelog-web-authorize-powers-x"}]
    c = BK.division_counts(items)
    assert (c["models"], c["general"], c["extensions"], c["mobile"], c["crew"], c["blog"], c["powers"]) == (1, 2, 1, 1, 3, 1, 0)
    assert c["web"] == 2 and c["powers_mentions"] == ["kiro-changelog-web-authorize-powers-x"]
    assert sum(v for k, v in c.items() if k != "powers_mentions") == len(items)


def test_wp10_inventory_counts_reconcile_to_492_when_the_private_inventory_is_present():
    path = "/projects/sandbox/wp10-work/inventory/inv/kiro-backfill-inventory.json"
    if not os.path.exists(path):
        return
    snap = read_json(path)
    c = BK.division_counts(snap["items"])
    assert sum(v for k, v in c.items() if k != "powers_mentions") == snap["counts"]["candidates"] == 492
    assert (c["general"], c["extensions"], c["mobile"], c["models"]) == (29, 6, 3, 42)
