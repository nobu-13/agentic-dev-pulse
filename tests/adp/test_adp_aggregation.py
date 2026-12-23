"""OPS-005: two independent aggregation axes over one population, with exclusivity and sum checks."""
import copy
import json

import pytest

from adp import adapters as A
from adp import aggregation as AGG
from adp import collection as C
from adp import plan as P
from adp import pipeline as PL
from adp_helpers import NOW, FakeClient, file_resp, make_registry, make_source, releases_resp, tags_resp

REL = "repos/example-org/example-repo/releases"
TAGS = "repos/example-org/example-repo/tags"
FILE = "repos/example-org/example-repo/contents/CHANGELOG.md"
CHANGELOG = "# Changelog\n\n## [1.1.0] - 2026-12-01\n\nnotes\n"
CFG = {"id": "syn", "product": "Synthetic", "repository": "example-org/example-repo", "display_name": "SYN",
       "max_updates_per_session": 5, "prerelease_policy": "EXCLUDE_MVP", "changelog_file": "CHANGELOG.md"}


def _reg():
    return make_registry(make_source("syn-tags", endpoints=[TAGS]), make_source("syn-rel", endpoints=[REL]),
                         make_source("syn-files", role="AUXILIARY", endpoints=[FILE]),
                         make_source("syn-release-notes", role="AUXILIARY", endpoints=[REL]))


def _col(releases, tags=None, with_file=True):
    tag_names = [r[0] for r in releases] if tags is None else tags
    resp = {TAGS: tags_resp(*tag_names), REL: releases_resp(*releases)}
    if with_file:
        resp[FILE] = file_resp("CHANGELOG.md", CHANGELOG)
    client = FakeClient(resp)
    ads = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    store = C.PrivateStore()
    try:
        return C.collect_package(_reg(), "syn", ads, NOW, store)
    finally:
        store.cleanup()


def _plan(col, max_updates=10 ** 6, published=None):
    return P.build_plan(col, "s", NOW, published=published, max_updates=max_updates, synthetic=True, prerelease_policy="EXCLUDE_MVP")


MIXES = {
    "releases_tags_files": dict(releases=[("v1.2.0", False, False), ("v1.1.0", False, False)], tags=["v1.2.0", "v1.1.0", "v0.9.0"]),
    "drafts_and_prereleases": dict(releases=[("v1.3.0", False, True), ("v1.2.0", True, False), ("v1.1.0", False, False)]),
    "only_file": dict(releases=[], tags=[]),
}


@pytest.mark.parametrize("name", sorted(MIXES))
def test_consistent_plans_verify_clean(name):
    col = _col(**MIXES[name])
    plan = _plan(col)
    agg = AGG.build_aggregation(col, plan)
    assert AGG.verify_aggregation(agg, plan) == []
    assert P.verify_plan(plan) == []
    assert agg["by_decision"]["classes"] == {k.upper(): plan["counts"][k] for k in
                                             ("new", "content_update", "unchanged", "pending", "excluded")}
    for ax in ("by_kind", "by_decision"):
        assert agg[ax]["population"] == agg["population"] == plan["counts"]["candidates"]
        assert agg[ax]["exclusive"] and agg[ax]["total_ok"]
        assert sum(agg[ax]["classes"].values()) == agg["population"]
    assert agg["to_process"] == plan["counts"]["to_process"]


def test_empty_population():
    col = _col(**MIXES["only_file"])
    col.candidates = []
    plan = _plan(col)
    agg = AGG.build_aggregation(col, plan)
    assert agg["population"] == 0 and AGG.verify_aggregation(agg, plan) == []
    assert agg["by_kind"]["total_ok"] and agg["by_decision"]["total_ok"]


def test_session_limit_deferral_and_reason_codes():
    col = _col([("v1.3.0", False, False), ("v1.2.0", False, False), ("v1.1.0", False, False)])
    plan = _plan(col, max_updates=2)
    agg = AGG.build_aggregation(col, plan)
    assert AGG.verify_aggregation(agg, plan) == []
    assert agg["reason_codes"]["PENDING:SESSION_LIMIT"] == 1
    assert sum(agg["reason_codes"].values()) == plan["counts"]["excluded"] + plan["counts"]["pending"]
    assert agg["to_process"] == 2


def test_duplicate_canonical_key_is_counted_once():
    col = _col([("v1.1.0", False, False)])
    rel = next(m for m in col.candidates if m.candidate.kind == "release")
    plan = _plan(col, published={"other-id": {"content_sha256": "0" * 64, "canonical_key": rel.candidate.canonical_key}})
    agg = AGG.build_aggregation(col, plan)
    assert AGG.verify_aggregation(agg, plan) == []
    assert any(k.endswith("DUPLICATE_CANONICAL_KEY") or "IDENTITY" in k or "AMBIGUOUS" in k for k in agg["reason_codes"])


def _fixture():
    col = _col(**MIXES["releases_tags_files"])
    plan = _plan(col)
    return plan, AGG.build_aggregation(col, plan)


def _codes(agg, plan):
    return {c for c, _ in AGG.verify_aggregation(agg, plan)}


def test_tampering_is_detected_per_code():
    plan, agg = _fixture()
    t = copy.deepcopy(agg)
    t["by_kind"]["population"] += 1
    assert "AGG_POPULATION_MISMATCH" in _codes(t, plan)
    t = copy.deepcopy(agg)
    t["by_decision"]["exclusive"] = False  # a stored flag is not trusted: nothing is wrong with the numbers
    assert "AGG_NOT_EXCLUSIVE" not in _codes(t, plan)
    dup = copy.deepcopy(plan)
    dup["candidates"].append(copy.deepcopy(dup["candidates"][0]))  # duplicate update_id, recomputed from the plan
    assert "AGG_NOT_EXCLUSIVE" in _codes(agg, dup)
    t = copy.deepcopy(agg)
    t["by_kind"]["classes"]["bogus"] = 1
    assert "AGG_NOT_EXCLUSIVE" in _codes(t, plan)
    t = copy.deepcopy(agg)
    t["by_kind"]["classes"]["release"] += 1
    assert "AGG_SUM_MISMATCH" in _codes(t, plan)
    t = copy.deepcopy(agg)
    t["by_decision"]["classes"]["NEW"] += 1
    t["by_decision"]["classes"]["UNCHANGED"] -= 1 if t["by_decision"]["classes"]["UNCHANGED"] else 0
    assert "AGG_COUNTS_DISAGREE_WITH_PLAN" in _codes(t, plan)
    t = copy.deepcopy(agg)
    t["cross"]["release"]["NEW"] += 1
    assert "AGG_CROSS_MISMATCH" in _codes(t, plan)
    t = copy.deepcopy(agg)
    t["to_process"] += 1
    assert "AGG_COUNTS_DISAGREE_WITH_PLAN" in _codes(t, plan)


def test_cross_table_row_and_column_sums_are_checked_independently():
    plan, agg = _fixture()
    cross = agg["cross"]
    kinds = [k for k in cross if cross[k]]
    assert len(kinds) >= 2
    # Move one count between decisions inside a kind row: the row sum is unchanged, only the decision columns break.
    k = next(k for k in kinds if any(cross[k].values()))
    d1 = next(d for d in sorted(cross[k]) if cross[k][d] > 0)
    d2 = next(d for d in sorted(cross[k]) if d != d1)
    t = copy.deepcopy(agg)
    t["cross"][k][d1] -= 1
    t["cross"][k][d2] += 1
    msgs = [m for c, m in AGG.verify_aggregation(t, plan) if c == "AGG_CROSS_MISMATCH"]
    assert msgs and all(m.startswith("decision ") for m in msgs)
    # Move one count between kinds inside a decision column: the column sum is unchanged, only the kind rows break.
    k1, d = next((k2, d) for k2 in kinds for d in sorted(cross[k2]) if cross[k2][d] > 0)
    k2 = next(x for x in kinds if x != k1)
    t = copy.deepcopy(agg)
    t["cross"][k1][d] -= 1
    t["cross"][k2][d] += 1
    msgs = [m for c, m in AGG.verify_aggregation(t, plan) if c == "AGG_CROSS_MISMATCH"]
    assert msgs and all(m.startswith("kind ") for m in msgs)


def test_reason_code_sum_must_equal_excluded_plus_pending():
    col = _col([("v1.3.0", False, False), ("v1.2.0", False, False), ("v1.1.0", False, False)])
    plan = _plan(col, max_updates=2)
    agg = AGG.build_aggregation(col, plan)
    assert AGG.verify_aggregation(agg, plan) == []
    t = copy.deepcopy(agg)
    t["reason_codes"]["PENDING:SESSION_LIMIT"] += 1
    assert _codes(t, plan) == {"AGG_SUM_MISMATCH"}
    t = copy.deepcopy(agg)
    t["reason_codes"]["PENDING:SESSION_LIMIT"] -= 1
    assert _codes(t, plan) == {"AGG_SUM_MISMATCH"}


def test_axes_are_not_interchangeable():
    plan, agg = _fixture()
    t = copy.deepcopy(agg)
    t["by_decision"]["classes"] = dict(agg["by_kind"]["classes"])  # kind classes presented as decision classes
    assert _codes(t, plan)
    t = copy.deepcopy(agg)
    t["by_kind"]["classes"] = dict(agg["by_decision"]["classes"])
    assert "AGG_NOT_EXCLUSIVE" in _codes(t, plan)
    # kind classes plus decision classes double count the population: it is not a valid total
    assert sum(agg["by_kind"]["classes"].values()) + sum(agg["by_decision"]["classes"].values()) == 2 * agg["population"]


def test_deterministic():
    col = _col(**MIXES["releases_tags_files"])
    plan = _plan(col)
    a = json.dumps(AGG.build_aggregation(col, plan), sort_keys=True)
    assert a == json.dumps(AGG.build_aggregation(col, copy.deepcopy(plan)), sort_keys=True)


def test_plan_summary_has_additive_aggregation(tmp_path):
    client = FakeClient({TAGS: tags_resp("v1.1.0"), REL: releases_resp(("v1.1.0", False, False)),
                         FILE: file_resp("CHANGELOG.md", CHANGELOG)})
    ads = {s: A.GitHubAdapter(client) for s in ("syn-tags", "syn-rel", "syn-files")}
    s = PL.plan_only(_reg(), CFG, ads, NOW, str(tmp_path), synthetic=True)
    assert s["aggregation_check"] == "OK"
    assert s["aggregation"]["population"] == s["counts"]["candidates"]
    assert s["counts"]["to_process"] == s["aggregation"]["to_process"] == len(s["to_process"])


def _mixed_kinds(kinds):
    """Synthetic collection and plan with one NEW candidate per kind (no source access)."""
    from types import SimpleNamespace as NS
    cands = [NS(update_id="u%d" % i, candidate=NS(kind=k)) for i, k in enumerate(kinds)]
    n = len(cands)
    plan = {"candidates": [{"update_id": c.update_id, "decision": "NEW"} for c in cands],
            "counts": {"candidates": n, "to_process": n, "new": n, "content_update": 0, "unchanged": 0, "pending": 0, "excluded": 0}}
    return NS(candidates=cands), plan


def test_kiro_kinds_are_known_and_exclusive():
    assert {"release", "tag", "file", "changelog", "blog"} <= set(AGG.KINDS)
    col, plan = _mixed_kinds(["release", "tag", "file", "changelog", "blog", "blog"])
    agg = AGG.build_aggregation(col, plan)
    assert AGG.verify_aggregation(agg, plan) == []
    assert agg["by_kind"]["exclusive"] and agg["by_kind"]["total_ok"]
    assert agg["by_kind"]["classes"] == {"release": 1, "tag": 1, "file": 1, "changelog": 1, "blog": 2}
    assert "UNKNOWN" not in agg["cross"] and AGG.summary_fields(col, plan)["aggregation_check"] == "OK"


def test_unknown_kind_is_still_flagged():
    col, plan = _mixed_kinds(["release", "blog", "podcast"])
    agg = AGG.build_aggregation(col, plan)
    assert agg["by_kind"]["classes"]["UNKNOWN"] == 1 and not agg["by_kind"]["exclusive"]
    assert "AGG_NOT_EXCLUSIVE" in _codes(agg, plan)
    assert AGG.summary_fields(col, plan)["aggregation_check"] != "OK"


def test_aidlc_kind_counts_unchanged_by_new_kinds():
    col = _col(**MIXES["releases_tags_files"])
    agg = AGG.build_aggregation(col, _plan(col))
    classes = agg["by_kind"]["classes"]
    assert classes["changelog"] == 0 and classes["blog"] == 0
    assert (classes["release"], classes["tag"], classes["file"]) == (2, 3, 1)
