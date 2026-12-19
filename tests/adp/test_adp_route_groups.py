"""Alternate route groups (WP8b B1): RSS, Atom and HTML routes to the same content. Synthetic outcomes only, no network."""
import copy

import pytest

from adp import division as DV
from adp.collection import CollectionResult, SourceOutcome
from adp.package import load_package
from adp.registry import Registry
from adp.util import read_json

ROUTES = [{"source_id": "syn-feed", "format": "RSS_OR_ATOM"}, {"source_id": "syn-page", "format": "HTML"}]


def cfg(required=True, groups=True):
    div_ide = {"required_for_package": True, "verified_in_phase1": False, "source_ids": []}
    if required:
        div_ide["required_route_groups"] = ["changelog"]
    c = {"id": "syn", "source_ids": ["syn-feed", "syn-page", "syn-crew"], "package_wide_source_ids": ["syn-feed", "syn-page"],
         "whole_product_coverage": False,
         "divisions": {"ide": div_ide, "crew": {"required_for_package": True, "verified_in_phase1": True, "source_ids": ["syn-crew"]}}}
    if groups:
        c["route_groups"] = {"changelog": {"routes": copy.deepcopy(ROUTES)}}
    return c


def out(sid, status="OK", role="AUXILIARY", scope="COMPLETE_HISTORY"):
    return SourceOutcome(sid, role, status, scope=scope if status == "OK" else "NOT_COLLECTED")


def col(feed="OK", page="OK", crew="OK", feed_scope="COMPLETE_HISTORY"):
    outs = [out("syn-feed", feed, scope=feed_scope), out("syn-page", page), out("syn-crew", crew, "REQUIRED")]
    return CollectionResult("syn", "COMPLETE" if crew == "OK" else "COLLECTION_FAILED", outs, [], {})


def report(**kw):
    return DV.evaluate(cfg(), col(**kw))


@pytest.mark.parametrize("feed,page", [("OK", "OK"), ("OK", "FAILED"), ("FAILED", "OK"), ("OK", "DISABLED"), ("DISABLED", "OK")])
def test_one_valid_route_is_enough(feed, page):
    d = report(feed=feed, page=page)["divisions"]["ide"]
    assert d["collection_state"] == "COMPLETE" and d["route_groups"]["changelog"]["state"] == "COMPLETE"
    assert d["route_groups"]["changelog"]["valid_routes"] == [s for s, st in (("syn-feed", feed), ("syn-page", page)) if st == "OK"]


@pytest.mark.parametrize("feed,page,state", [("FAILED", "FAILED", "COLLECTION_FAILED"), ("DISABLED", "DISABLED", "NOT_ENABLED"),
                                             ("DISABLED", "FAILED", "COLLECTION_FAILED")])
def test_all_routes_failing_is_never_complete(feed, page, state):
    rep = report(feed=feed, page=page)
    d = rep["divisions"]["ide"]
    assert d["collection_state"] == state and d["route_groups"]["changelog"]["state"] == "NO_VALID_ROUTE"
    assert rep["package_complete"] is False and "ide" in rep["blocking_divisions"]


def test_a_truncated_route_does_not_count_as_covering_the_scope():
    rep = report(feed_scope="LIMITED", page="FAILED")
    assert rep["divisions"]["ide"]["collection_state"] == "COLLECTION_PARTIAL"
    assert report(feed_scope="LIMITED", page="OK")["divisions"]["ide"]["collection_state"] == "COMPLETE"


def test_a_route_that_did_not_run_is_not_valid():
    c = col()
    c.outcomes = [o for o in c.outcomes if o.source_id != "syn-page"]
    c.outcomes[0].status = "FAILED"
    assert DV.evaluate(cfg(), c)["divisions"]["ide"]["route_groups"]["changelog"]["routes"]["syn-page"]["status"] == "NOT_RUN"


def test_crew_is_unaffected_by_route_failures_and_by_the_group():
    for feed, page in (("FAILED", "FAILED"), ("OK", "OK")):
        c = DV.evaluate(cfg(), col(feed=feed, page=page))["divisions"]["crew"]
        assert c["collection_state"] == "COMPLETE" and "route_groups" not in c and c["review_eligible"] is True
    # a package that defines the group but no division requiring it is evaluated exactly as without the group
    assert DV.evaluate(cfg(required=False), col(feed="FAILED", page="FAILED"))["divisions"]["ide"]["collection_state"] == DV.NOT_COVERED


def test_a_division_without_routes_or_sources_keeps_not_covered():
    assert DV.evaluate(cfg(required=False), col())["divisions"]["ide"]["collection_state"] == DV.NOT_COVERED


@pytest.mark.parametrize("mut,code", [
    (lambda c: c["route_groups"]["changelog"]["routes"][0].update(format="PDF"), "ROUTE_FIELDS"),
    (lambda c: c["route_groups"]["changelog"]["routes"][0].update(source_id="nope"), "ROUTE_SOURCE_UNKNOWN"),
    (lambda c: c["route_groups"]["changelog"]["routes"].append(dict(ROUTES[0])), "ROUTE_DUPLICATE"),
    (lambda c: c["route_groups"]["changelog"].update(routes=[]), "ROUTE_GROUP_FIELDS"),
    (lambda c: c["divisions"]["ide"].update(required_route_groups=["other"]), "DIVISION_ROUTE_GROUP_UNKNOWN"),
    (lambda c: c.update(route_groups={}), "ROUTE_GROUPS"),
])
def test_config_validation(mut, code):
    c = cfg()
    mut(c)
    assert code in {e[0] for e in DV.validate_divisions(c)}
    assert DV.validate_divisions(cfg()) == []


def test_shipped_kiro_package_declares_the_changelog_group_and_requires_no_division_to_use_it_yet():
    reg = Registry.load()
    pkg, _ = load_package("kiro", reg)
    ids = [r["source_id"] for r in pkg["route_groups"]["kiro-changelog"]["routes"]]
    assert ids == ["kiro-changelog-feed", "kiro-changelog-page"]
    assert {r["format"] for r in pkg["route_groups"]["kiro-changelog"]["routes"]} == {"RSS_OR_ATOM", "HTML"}
    assert [reg.get(s)["enabled"] for s in ids] == [True, False]  # WP9: the feed is enabled, the HTML page stays disabled
    assert all("required_route_groups" not in d for d in pkg["divisions"].values())
    assert read_json("packages/kiro/package.json")["source_role_overrides"].keys() >= set(ids)
