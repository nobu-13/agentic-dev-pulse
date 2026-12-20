"""WP8-B: package-scoped candidate rules (order, prerelease labels, product tags), source order and the latest-tags-page read."""
import pytest
from adp import adapters as A
from adp import collection as C
from adp import plan as P
from adp.package import load_package
from adp.registry import Registry
from adp_helpers import NOW, FakeClient, file_resp, jresp, make_registry, make_source, releases_resp, tags_resp, KIRO_DEV_ENABLED

TAGS = "repos/example-org/example-repo/tags"
REL = "repos/example-org/example-repo/releases"
CL = "repos/example-org/example-repo/contents/CHANGELOG.md"
PATTERNS = [r"^v?\d+\.\d+\.\d+(-(rc|beta|preview|alpha|insider)\.\d+)?$"]
RULES = {"order": "PRIORITY", "product_tag_patterns": PATTERNS}


def collect(releases=(), tags=(), changelog=None):
    srcs, ads = [], {}
    if changelog is not None:
        srcs.append(make_source(sid="syn-files", role="AUXILIARY", endpoints=[CL]))
        ads["syn-files"] = A.GitHubAdapter(FakeClient({CL: file_resp("CHANGELOG.md", changelog)}))
    if releases:
        srcs.append(make_source(sid="syn-rel", endpoints=[REL]))
        ads["syn-rel"] = A.GitHubAdapter(FakeClient({REL: releases_resp(*releases)}))
    if tags:
        srcs.append(make_source())
        ads["syn-tags"] = A.GitHubAdapter(FakeClient({TAGS: tags_resp(*tags)}))
    return C.collect_package(make_registry(*srcs), "syn", ads, NOW)


def plan(col, rules=RULES, policy="INCLUDE_LABELED", **kw):
    return P.build_plan(col, "s1", NOW, prerelease_policy=policy, rules=rules, **kw)


def by_id(p):
    return {d["update_id"]: d for d in p["candidates"]}


def test_stable_newest_first_then_rc_beta_preview_under_the_cap():
    rels = [("v0.9.0-preview.1", True, False), ("v0.10.0-rc.1", True, False), ("v0.2.0", False, False), ("v0.10.0", False, False),
            ("v0.3.0-beta.1", True, False), ("v0.1.0", False, False)]
    cl = "\n".join("## %s" % v for v in ("0.9.0-preview.1", "0.10.0-rc.1", "0.2.0", "0.10.0", "0.3.0-beta.1", "0.1.0"))
    p = plan(collect(releases=rels, changelog=cl), max_updates=4)
    d = by_id(p)
    chosen = [u for u in d if d[u]["decision"] == "NEW"]
    assert sorted(chosen) == sorted(["syn-release-v0.10.0", "syn-release-v0.2.0", "syn-release-v0.1.0", "syn-release-v0.10.0-rc.1"])
    assert sorted(p["limits"]["deferred"]) == ["syn-release-v0.3.0-beta.1", "syn-release-v0.9.0-preview.1"]
    assert P.verify_plan(p) == []


def test_order_ids_is_deterministic_and_ignores_update_id_order():
    col = collect(releases=[("v1.0.0", False, False), ("v2.0.0", False, False), ("v1.5.0-rc.1", True, False)])
    cands = {m.update_id: m.candidate for m in col.candidates}
    assert P.order_ids(cands, cands) == ["syn-release-v2.0.0", "syn-release-v1.0.0", "syn-release-v1.5.0-rc.1"]
    assert P.order_ids(reversed(list(cands)), cands) == P.order_ids(cands, cands)


def test_without_rules_the_update_id_order_and_policies_are_unchanged():
    col = collect(releases=[("v2", False, False), ("v1", False, False), ("v3-rc", True, False)])
    p = P.build_plan(col, "s1", NOW, max_updates=1)
    d = by_id(p)
    assert d["syn-release-v1"]["decision"] == "NEW" and d["syn-release-v2"]["reason_code"] == "SESSION_LIMIT"
    assert d["syn-release-v3-rc"]["reason_code"] == "PRERELEASE_POLICY_UNDECIDED"


def test_insider_and_version_only_prereleases_are_not_articled_and_never_pending():
    rels = [("v1.0.0-insider.3", True, False), ("v1.0.0-rc.1", True, False), ("v1.0.0-rc.2", True, False), ("v0.9.0", False, False)]
    d = by_id(plan(collect(releases=rels, changelog="## v1.0.0-rc.1\nAdds a CLI flag.\n")))
    assert d["syn-release-v1.0.0-insider.3"]["reason_code"] == "PRERELEASE_INSIDER_NOT_INDIVIDUAL"
    assert d["syn-release-v1.0.0-rc.2"]["reason_code"] == "PRERELEASE_NO_TECHNICAL_EVIDENCE"  # rc.2 must not match the rc.1 text and vice versa
    assert d["syn-release-v1.0.0-rc.1"]["decision"] == "NEW" and d["syn-release-v0.9.0"]["decision"] == "NEW"
    assert all(x["decision"] != "PENDING" for x in d.values())


def test_changelog_evidence_needs_a_whole_version_token():
    assert P._in_changelog("v1.0.0-rc.1", "## 1.0.0-rc.1")
    assert not P._in_changelog("v1.0.0-rc.1", "## 1.0.0-rc.10")
    assert not P._in_changelog("v1.0.0", "see 11.0.0 and 1.0.0.1")
    assert not P._in_changelog("v1.0.0-rc.1", None)


def test_unknown_tags_are_held_and_come_back_when_a_pattern_is_added():
    tags = ["v0.16.0", "ffmpeg-decoder-7.1.1-r1", "kirocrew-client-v1.0.0a0", "lts-v0.1.0", "surfaces-poc-ref"]
    col = collect(tags=tags)
    d = by_id(plan(col))
    assert d["syn-tag-v0.16.0"]["decision"] == "NEW"
    for t in tags[1:]:
        assert d["syn-tag-" + t]["decision"] == "EXCLUDED" and d["syn-tag-" + t]["reason_code"] == "PRODUCT_TAG_UNCONFIRMED"
    d2 = by_id(plan(col, rules={**RULES, "product_tag_patterns": PATTERNS + [r"^lts-v\d+\.\d+\.\d+$"]}))
    assert d2["syn-tag-lts-v0.1.0"]["decision"] == "NEW"


def test_a_held_candidate_that_is_already_published_stays_unchanged():
    col = collect(tags=["lts-v0.1.0"])
    c = col.candidates[0].candidate
    d = by_id(plan(col, published={c.update_id: {"content_sha256": c.content_sha256, "canonical_key": c.canonical_key}}))
    assert d[c.update_id]["decision"] == "UNCHANGED"


def test_include_labeled_is_a_known_policy_and_unknown_ones_still_fail():
    assert "INCLUDE_LABELED" in P.PRERELEASE_POLICIES and "EXCLUDE_MVP" in P.PRERELEASE_POLICIES
    with pytest.raises(ValueError):
        P.build_plan(collect(releases=[("v1", False, False)]), "s", NOW, prerelease_policy="NOPE")


def test_prerelease_tag_patterns_cover_pep440_and_prefixed_names_for_opted_in_packages_only():
    for n in ("v1.0.0a0", "kirocrew-client-v1.0.0a1", "v1.2.3-rc.1", "kiro-crew-ts-v1.0.0-preview.0"):
        assert A.PRERELEASE_TAG_RE_WIDE.match(n), n
    assert not A.PRERELEASE_TAG_RE_WIDE.match("v1.0.0") and not A.PRERELEASE_TAG_RE_WIDE.match("surfaces-poc-ref")
    assert not A.PRERELEASE_TAG_RE.match("v1.0.0a0")  # the narrow form is kept for every other package


def test_prerelease_labels():
    assert [P.prerelease_label(n) for n in ("v1.0.0-insider.4", "v1.0.0-rc.1", "v1.0.0-beta.2", "v1.0.0-preview.0", "v1.0.0a0", "v1.0.0")] == \
        ["insider", "rc", "beta", "preview", "alpha", "other"]


def test_a_304_is_never_a_normal_completion():
    ad = A.GitHubAdapter(FakeClient({TAGS: A.Response(304, b"", {})}))
    with pytest.raises(A.AdapterError) as e:
        ad.fetch(make_source())
    assert e.value.message_code == "NOT_MODIFIED_NO_PREVIOUS_DATA" and e.value.http_status == 304
    ad = A.GitHubAdapter(FakeClient({CL: A.Response(304, b"", {})}))
    with pytest.raises(A.AdapterError):
        ad.fetch(make_source(sid="f", endpoints=[CL]))


def test_tag_pages_reads_only_the_latest_tags_page():
    class Paged(FakeClient):
        def get(self, endpoint):
            r = super().get(endpoint)
            return A.Response(r.status, r.body, {"link": '<https://api.github.com/%s?page=2>; rel="next"' % TAGS})
    cl = Paged({TAGS: tags_resp("v1.0.0")})
    res = A.GitHubAdapter(cl, tag_pages=1).fetch(make_source())
    assert len(cl.calls) == 1 and res.scope == "LIMITED" and res.pages == 1
    with pytest.raises(ValueError):
        A.GitHubAdapter(cl, tag_pages=0)


def test_source_order_puts_the_changelog_source_first():
    srcs = [make_source(), make_source(sid="syn-rel", endpoints=[REL]), make_source(sid="syn-files", role="AUXILIARY", endpoints=[CL])]
    seen = []

    class Rec(A.GitHubAdapter):
        def fetch(self, source):
            seen.append(source["source_id"])
            return super().fetch(source)
    ads = {"syn-tags": Rec(FakeClient({TAGS: tags_resp("v1.0.0")})), "syn-rel": Rec(FakeClient({REL: releases_resp(("v1.0.0", False, False))})),
           "syn-files": Rec(FakeClient({CL: file_resp("CHANGELOG.md", "x")}))}
    C.collect_package(make_registry(*srcs), "syn", ads, NOW, source_order=["syn-files", "syn-rel", "syn-tags"])
    assert seen == ["syn-files", "syn-rel", "syn-tags"]


def test_the_shipped_kiro_config_loads_with_the_rules_and_only_the_two_crew_sources_enabled():
    reg = Registry.load()
    cfg, gate = load_package("kiro", reg)
    assert cfg["prerelease_policy"] == gate["prerelease_policy"] == "INCLUDE_LABELED"
    assert cfg["source_order"][:3] == ["kiro-crew-git-files", "kiro-crew-release-meta", "kiro-crew-git-tags"] and cfg["initial_tag_pages"] == 1 and cfg["backfill"]["initial_tag_pages"] == 3  # WP9: the kiro.dev sources follow; 1 daily tag page, 3 for the manual backfill
    pats = cfg["candidate_rules"]["product_tag_patterns"]
    import re
    ok = ["v0.1.0", "v0.16.0", "v0.16.0-rc.1", "v0.16.0-insider.12", "v0.17.0-rc.2"]
    held = ["lts-v0.1.0", "surfaces-poc-ref", "kirocrew-client-v1.0.0a0", "kiro-crew-ts-v1.0.0-preview.0", "ffmpeg-decoder-7.1.1-r1", "v1.0.0a0"]
    assert all(any(re.match(x, t) for x in pats) for t in ok) and not any(re.match(x, t) for x in pats for t in held)
    assert {s["source_id"] for s in reg.sources("kiro") if s["enabled"]} == {"kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # owner enablement 2026-12-19; release-meta stays disabled
    assert load_package("aidlc", reg)[0]["prerelease_policy"] == "EXCLUDE_MVP" and "candidate_rules" not in load_package("aidlc", reg)[0]


EV_RULES = {**RULES, "changelog_file": "CHANGELOG.md", "stable_evidence": "CHANGELOG_SECTION"}


def test_stable_without_changelog_section_is_deferred_and_the_evidenced_one_is_selected():
    tags = ["v0.3.0", "v0.2.0", "v0.1.0"]
    cl = "# Changelog\n\n## [0.2.0] - 2026-01-01\nAdds X.\n\n## 0.1.0\nFirst. Mentions 0.3.0 in the body.\n"
    p = plan(collect(tags=tags, changelog=cl), rules=EV_RULES, max_updates=1)
    d = by_id(p)
    assert d["syn-tag-v0.3.0"]["decision"] == "EXCLUDED" and d["syn-tag-v0.3.0"]["reason_code"] == "CHANGELOG_SECTION_NOT_FOUND"
    assert d["syn-tag-v0.2.0"]["decision"] == "NEW" and d["syn-tag-v0.1.0"]["reason_code"] == "SESSION_LIMIT"
    assert p["counts"]["to_process"] == 1 and P.verify_plan(p) == []
    # a section added later re-qualifies it (nothing was recorded)
    p2 = plan(collect(tags=tags, changelog="## v0.3.0\nFix.\n" + cl), rules=EV_RULES, max_updates=1)
    assert by_id(p2)["syn-tag-v0.3.0"]["decision"] == "NEW"


def test_no_evidenced_candidate_is_no_updates_and_missing_changelog_is_an_anomaly():
    p = plan(collect(tags=["v0.3.0"], changelog="## 0.2.0\nX\n"), rules=EV_RULES)
    assert p["outcome"] == "NO_UPDATES" and p["counts"]["to_process"] == 0 and P.verify_plan(p) == []
    p = plan(collect(tags=["v0.3.0"]), rules=EV_RULES)
    assert by_id(p)["syn-tag-v0.3.0"]["reason_code"] == "CHANGELOG_UNAVAILABLE"
    assert p["outcome"] == "COLLECTION_FAILED" and P.verify_plan(p) == []


def test_stable_evidence_is_opt_in_and_validated():
    p = plan(collect(tags=["v0.3.0"], changelog="## 0.2.0\nX\n"))
    assert by_id(p)["syn-tag-v0.3.0"]["decision"] == "NEW"
    cfg, _ = load_package("kiro", Registry.load())
    assert cfg["candidate_rules"]["stable_evidence"] == "CHANGELOG_SECTION"
    assert "stable_evidence" not in (load_package("aidlc", Registry.load())[0].get("candidate_rules") or {})
