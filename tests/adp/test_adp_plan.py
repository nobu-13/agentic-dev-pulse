import copy

import pytest
from adp import adapters as A
from adp import collection as C
from adp import plan as P
from adp.util import branch_name
from adp_helpers import NOW, FakeClient, H, make_registry, make_source, releases_resp, tags_resp

TAGS = "repos/example-org/example-repo/tags"
REL = "repos/example-org/example-repo/releases"


def collect(*names, state_fail=None, releases=None):
    srcs = [make_source()]
    ads = {"syn-tags": A.GitHubAdapter(FakeClient({TAGS: A.Response(state_fail) if state_fail else tags_resp(*names)}))}
    if releases is not None:
        srcs.append(make_source(sid="syn-rel", endpoints=[REL]))
        ads["syn-rel"] = A.GitHubAdapter(FakeClient({REL: releases}))
    return C.collect_package(make_registry(*srcs), "syn", ads, NOW)


def plan_for(col, **kw):
    return P.build_plan(col, "s1", NOW, **kw)


def test_new_candidates_and_counts_reconcile():
    p = plan_for(collect("v1", "v2"))
    assert p["outcome"] == "UPDATES" and p["counts"]["new"] == 2 and p["counts"]["to_process"] == 2
    assert P.verify_plan(p) == []


def test_no_updates_only_when_all_required_healthy_and_nothing_new():
    col = collect("v1")
    pub = {m.update_id: {"content_sha256": m.candidate.content_sha256, "canonical_key": m.candidate.canonical_key} for m in col.candidates}
    p = plan_for(col, published=pub)
    assert p["outcome"] == "NO_UPDATES" and p["counts"]["unchanged"] == 1
    assert P.verify_plan(p) == []


def test_empty_but_healthy_is_no_updates():
    assert plan_for(collect())["outcome"] == "NO_UPDATES"


def test_required_failure_is_never_no_updates():
    p = plan_for(collect(state_fail=500))
    assert p["package_state"] == "COLLECTION_FAILED" and p["outcome"] == "COLLECTION_FAILED"
    p2 = plan_for(collect("v1", releases=A.Response(500)))
    assert p2["package_state"] == "COLLECTION_PARTIAL" and p2["outcome"] == "UPDATES"
    pub = {m.update_id: {"content_sha256": m.candidate.content_sha256, "canonical_key": m.candidate.canonical_key} for m in collect("v1").candidates}
    p3 = plan_for(collect("v1", releases=A.Response(500)), published=pub)
    assert p3["outcome"] == "COLLECTION_FAILED" and p3["outcome"] != "NO_UPDATES"


def test_disabled_required_source_is_not_no_updates():
    col = C.collect_package(make_registry(make_source(enabled=False)), "syn", {}, NOW)
    p = plan_for(col)
    assert p["package_state"] == "NOT_ENABLED" and p["outcome"] == "COLLECTION_FAILED"
    assert p["source_completeness"]["required"][0]["status"] == "DISABLED"


def test_content_update_when_hash_changes():
    col = collect("v1")
    c = col.candidates[0].candidate
    p = plan_for(col, published={c.update_id: {"content_sha256": H("old"), "canonical_key": c.canonical_key}})
    d = p["candidates"][0]
    assert d["decision"] == "CONTENT_UPDATE" and d["previous_content_sha256"] == H("old") and p["outcome"] == "UPDATES"
    assert P.verify_plan(p) == []


def test_duplicate_canonical_key_under_other_id_excluded():
    col = collect("v1")
    c = col.candidates[0].candidate
    p = plan_for(col, published={"syn-tag-other": {"content_sha256": H("x"), "canonical_key": c.canonical_key}})
    assert p["candidates"][0]["decision"] == "EXCLUDED" and p["candidates"][0]["reason_code"] == "DUPLICATE_CANONICAL_KEY"


def test_open_pr_and_orphan_branch_are_pending():
    col = collect("v1", "v2")
    c1, c2 = (m.candidate for m in col.candidates)
    p = plan_for(col, open_prs={branch_name(c1.update_id, c1.content_sha256)},
                 orphan_branches={branch_name(c2.update_id, c2.content_sha256)})
    d = {x["update_id"]: x for x in p["candidates"]}
    assert d[c1.update_id]["reason_code"] == "OPEN_PR_EXISTS" and d[c1.update_id]["dedupe"]["open_pr"]
    assert d[c2.update_id]["reason_code"] == "ORPHAN_BRANCH" and d[c2.update_id]["dedupe"]["orphan_branch"]
    assert p["counts"]["pending"] == 2 and p["outcome"] == "NO_UPDATES"


def test_prerelease_pending_draft_excluded():
    p = plan_for(_rel_collect(("v1", False, False), ("v2-rc", True, False), ("v3", False, True)))
    d = {x["update_id"]: x for x in p["candidates"]}
    assert d["syn-release-v1"]["decision"] == "NEW"
    assert d["syn-release-v2-rc"]["reason_code"] == "PRERELEASE_POLICY_UNDECIDED"
    assert d["syn-release-v3"]["reason_code"] == "DRAFT_RELEASE"


def _rel_collect(*items):
    s = make_source(sid="syn-rel", endpoints=[REL])
    return C.collect_package(make_registry(s), "syn", {"syn-rel": A.GitHubAdapter(FakeClient({REL: releases_resp(*items)}))}, NOW)


def test_session_limit_defers_and_counts_reconcile():
    p = plan_for(collect(*["v%d" % i for i in range(1, 9)]), max_updates=5)
    assert p["counts"]["new"] == 5 and p["counts"]["pending"] == 3 and len(p["limits"]["deferred"]) == 3
    assert all(d["reason_code"] == "SESSION_LIMIT" for d in p["candidates"] if d["decision"] == "PENDING")
    assert P.verify_plan(p) == []


def test_invalid_session_limit():
    for bad in (0, -1, "5", None):
        with pytest.raises(ValueError):
            plan_for(collect("v1"), max_updates=bad)


def test_unstable_hash_excluded():
    s2 = make_source(sid="syn-tags2")
    reg = make_registry(make_source(), s2)
    other = A.Response(200, b'[{"name":"v1","commit":{"sha":"' + b"f" * 40 + b'"}}]')
    col = C.collect_package(reg, "syn", {"syn-tags": A.GitHubAdapter(FakeClient({TAGS: tags_resp("v1")})),
                                         "syn-tags2": A.GitHubAdapter(FakeClient({TAGS: other}))}, NOW)
    p = plan_for(col)
    assert p["candidates"][0]["reason_code"] == "UNSTABLE_CONTENT_HASH"


def test_plan_contains_no_text():
    import json
    s = json.dumps(plan_for(collect("v1")))
    assert "SECRET" not in s


# ------------------------------------------------------------ verify_plan catches tampering
def tampered(**edit):
    p = plan_for(collect("v1", "v2"))
    for k, v in edit.items():
        p[k] = v
    return p


def test_verify_catches_count_mismatch():
    p = plan_for(collect("v1"))
    p["counts"]["new"] = 0
    assert any(c == "COUNT_MISMATCH" for c, _ in P.verify_plan(p))


def test_verify_catches_false_no_updates():
    p = plan_for(collect("v1"))
    p["outcome"] = "NO_UPDATES"
    assert any(c in ("OUTCOME_MISMATCH", "NO_UPDATES_UNSAFE") for c, _ in P.verify_plan(p))
    f = plan_for(collect(state_fail=500))
    f["outcome"] = "NO_UPDATES"
    codes = {c for c, _ in P.verify_plan(f)}
    assert "NO_UPDATES_UNSAFE" in codes


def test_verify_catches_state_lies():
    p = plan_for(collect(state_fail=500))
    p["package_state"] = "COMPLETE"
    codes = {c for c, _ in P.verify_plan(p)}
    assert "STATE_INCONSISTENT" in codes


def test_verify_catches_missing_reason_and_previous():
    p = plan_for(collect("v1"))
    p["candidates"][0]["decision"] = "EXCLUDED"
    assert any(c == "PLAN_SCHEMA" for c, _ in P.verify_plan(p))
    p = plan_for(collect("v1"))
    p["candidates"][0]["decision"] = "CONTENT_UPDATE"
    p["counts"].update(new=0, content_update=1)
    assert any(c == "CONTENT_UPDATE_NO_PREVIOUS" for c, _ in P.verify_plan(p))


def test_verify_catches_over_limit_and_deferred_mismatch_and_duplicates():
    p = plan_for(collect("v1", "v2"), max_updates=2)
    p["limits"]["max_updates_per_session"] = 1
    assert any(c == "SESSION_LIMIT_EXCEEDED" for c, _ in P.verify_plan(p))
    p = plan_for(collect(*["v%d" % i for i in range(1, 8)]), max_updates=5)
    p["limits"]["deferred"] = []
    assert any(c == "DEFERRED_MISMATCH" for c, _ in P.verify_plan(p))
    p = plan_for(collect("v1"))
    p["candidates"].append(copy.deepcopy(p["candidates"][0]))
    assert any(c in ("DUPLICATE_CANDIDATE", "COUNT_MISMATCH") for c, _ in P.verify_plan(p))


def test_verify_rejects_schema_violations():
    p = plan_for(collect("v1"))
    del p["counts"]
    assert P.verify_plan(p)[0][0] == "PLAN_SCHEMA"
