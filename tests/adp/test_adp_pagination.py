"""Pagination, scope tracking, remote published state and prerelease defaults. SYNTHETIC fixtures only."""
import base64
import json

import pytest

from adp import adapters as A
from adp import collection as C
from adp import plan as P
from adp import remote_state as RS
from adp.package import load_package
from adp.util import branch_name
from adp_helpers import NOW, H, jresp, make_plan, make_registry, make_source

TAGS = "repos/example-org/example-repo/tags"
REL = "repos/example-org/example-repo/releases"
API = "https://api.github.com/"


def link(ep, page):
    return {"Link": '<%s%s?per_page=100&page=%d>; rel="next", <%s%s?page=9>; rel="last"' % (API, ep, page, API, ep)}


class PagedClient:
    """pages: {endpoint: [Response, ...]}. The page number comes from the `page=` query value (1 when absent)."""

    def __init__(self, pages):
        self.pages, self.calls = pages, []

    def get(self, endpoint):
        self.calls.append(endpoint)
        path, _, q = endpoint.partition("?")
        n = 1
        for kv in q.split("&"):
            if kv.startswith("page="):
                n = int(kv[5:])
        r = self.pages[path][n - 1]
        if isinstance(r, Exception):
            raise r
        return r


def tag_page(names, nxt=None, headers=None):
    h = dict(link(TAGS, nxt) if nxt else {})
    h.update(headers or {})
    return A.Response(200, json.dumps([{"name": n, "commit": {"sha": H("c" + n)[:40]}} for n in names]).encode(), h)


def rel_page(tags, nxt=None):
    items = [{"tag_name": t, "name": t, "published_at": "2026-12-01T00:00:00Z", "prerelease": False, "draft": False,
              "html_url": "https://github.com/example-org/example-repo/releases/tag/" + t} for t in tags]
    return A.Response(200, json.dumps(items).encode(), link(REL, nxt) if nxt else {})


def src(ep=TAGS, sid="syn-tags", budget=30):
    s = make_source(sid, endpoints=[ep])
    s["rate_limit"]["self_imposed"]["max_requests_per_run"] = budget
    return s


def fetch(client, source, **kw):
    return A.GitHubAdapter(client, **kw).fetch(source)


# ------------------------------------------------------------------ Link parsing
def test_next_link_relative_and_case_insensitive():
    assert A.next_link({"link": '<%srepos/o/r/tags?per_page=100&page=2>; rel="next"' % API}) == "repos/o/r/tags?per_page=100&page=2"
    assert A.next_link({"Link": '<%srepos/o/r/tags?page=9>; rel="last"' % API}) is None
    assert A.next_link({}) is None


def test_next_link_to_foreign_host_is_refused():
    with pytest.raises(A.AdapterError) as e:
        A.next_link({"link": '<https://evil.example/x?page=2>; rel="next"'})
    assert e.value.message_code == "BAD_NEXT_LINK"


def test_gh_client_include_headers_parses_status_and_link():
    out = b'HTTP/2.0 200 OK\r\nLink: <%srepos/o/r/tags?page=2>; rel="next"\r\nX-Ratelimit-Remaining: 7\r\n\r\n[]' % API.encode()
    calls = []
    c = A.GhApiClient(lambda a: (calls.append(a) or (0, out, b"")), include_headers=True)
    r = c.get("repos/o/r/tags")
    assert calls == [["gh", "api", "--method", "GET", "-i", "repos/o/r/tags"]]
    assert r.status == 200 and r.body == b"[]" and A.next_link(r.headers) == "repos/o/r/tags?page=2"
    assert r.headers["x-ratelimit-remaining"] == "7"


def test_gh_client_include_headers_error_status_from_stdout():
    out = b"HTTP/2.0 403 Forbidden\r\nX-Ratelimit-Remaining: 0\r\n\r\n{}"
    r = A.GhApiClient(lambda a: (1, out, b"gh: API rate limit exceeded"), include_headers=True).get("repos/o/r/tags")
    assert r.status == 403 and r.headers["x-ratelimit-remaining"] == "0"


# ------------------------------------------------------------------ pagination
def test_follows_next_links_to_complete_history_with_per_page():
    c = PagedClient({TAGS: [tag_page(["v1.0.0", "v1.1.0"], 2), tag_page(["v1.2.0"], 3), tag_page(["v1.3.0"])]})
    res = fetch(c, src(), per_page=100)
    assert [x.version for x in res.candidates] == ["v1.0.0", "v1.1.0", "v1.2.0", "v1.3.0"]
    assert res.scope == "COMPLETE_HISTORY" and res.pages == 3
    assert c.calls[0] == TAGS + "?per_page=100" and c.calls[1].endswith("page=2")


def test_page_cap_gives_limited_scope_and_partial_package_never_no_updates():
    c = PagedClient({TAGS: [tag_page(["v1.0.0"], 2), tag_page(["v1.1.0"], 3), tag_page(["v1.2.0"])]})
    res = fetch(c, src(), max_pages=2)
    assert res.scope == "LIMITED" and res.pages == 2 and len(res.candidates) == 2
    assert len(c.calls) == 2
    reg = make_registry(src())
    col = C.collect_package(reg, "syn", {"syn-tags": A.GitHubAdapter(c, max_pages=2)}, NOW)
    assert col.state == "COLLECTION_PARTIAL"
    plan = P.build_plan(col, "s", NOW, published={m.update_id: {"content_sha256": m.candidate.content_sha256,
                                                                "canonical_key": m.candidate.canonical_key}
                                                  for m in col.candidates})
    assert plan["counts"]["new"] == 0 and plan["outcome"] != "NO_UPDATES"
    assert plan["source_completeness"]["required"][0]["scope"] == "LIMITED"
    assert P.verify_plan(plan) == []


def test_request_budget_stops_paging_as_limited():
    c = PagedClient({TAGS: [tag_page(["v1.0.0"], 2), tag_page(["v1.1.0"], 3), tag_page(["v1.2.0"])]})
    res = fetch(c, src(budget=2), max_pages=10)
    assert res.scope == "LIMITED" and res.pages == 2


def test_rate_limit_403_midway_is_partial_and_stops():
    c = PagedClient({TAGS: [tag_page(["v1.0.0"], 2), A.Response(403, b"", {"x-ratelimit-remaining": "0"})]})
    with pytest.raises(A.AdapterPartial) as e:
        fetch(c, src())
    assert e.value.kind == "ACCESS_RESTRICTED" and e.value.partial.scope == "INCOMPLETE"
    assert [x.version for x in e.value.partial.candidates] == ["v1.0.0"]
    assert len(c.calls) == 2  # no retry


def test_low_remaining_header_stops_before_next_page():
    c = PagedClient({TAGS: [tag_page(["v1.0.0"], 2, {"x-ratelimit-remaining": "0"}), tag_page(["v1.1.0"])]})
    with pytest.raises(A.AdapterPartial) as e:
        fetch(c, src())
    assert e.value.message_code == "RATE_LIMIT_EXHAUSTED" and len(c.calls) == 1


def test_midway_failure_is_collection_partial_not_no_updates():
    c = PagedClient({TAGS: [tag_page(["v1.0.0"], 2), A.Response(500)]})
    col = C.collect_package(make_registry(src()), "syn", {"syn-tags": A.GitHubAdapter(c)}, NOW)
    o = col.outcomes[0]
    assert o.status == "FAILED" and o.scope == "INCOMPLETE" and o.inventory_count == 1
    assert col.state == "COLLECTION_FAILED"  # the only required source failed
    assert col.failures("REQUIRED")[0]["http_status"] == 500
    plan = P.build_plan(col, "s", NOW, published={col.candidates[0].update_id: {
        "content_sha256": col.candidates[0].candidate.content_sha256, "canonical_key": col.candidates[0].candidate.canonical_key}})
    assert plan["outcome"] == "COLLECTION_FAILED"


def test_network_error_midway_is_partial():
    c = PagedClient({TAGS: [tag_page(["v1.0.0"], 2), A.AdapterError("NETWORK", "GH_API_FAILED")]})
    with pytest.raises(A.AdapterPartial) as e:
        fetch(c, src())
    assert e.value.kind == "NETWORK"


def test_first_page_failure_stays_plain_error():
    c = PagedClient({TAGS: [A.Response(500)]})
    with pytest.raises(A.AdapterError) as e:
        fetch(c, src())
    assert not isinstance(e.value, A.AdapterPartial)


def test_duplicates_across_pages_collapse_but_changed_hash_is_kept():
    c = PagedClient({TAGS: [tag_page(["v1.0.0", "v1.1.0"], 2), tag_page(["v1.1.0", "v1.2.0"])]})
    res = fetch(c, src())
    assert [x.version for x in res.candidates] == ["v1.0.0", "v1.1.0", "v1.2.0"]
    changed = A.Response(200, json.dumps([{"name": "v1.0.0", "commit": {"sha": "f" * 40}}]).encode())
    c2 = PagedClient({TAGS: [tag_page(["v1.0.0"], 2), changed]})
    col = C.collect_package(make_registry(src()), "syn", {"syn-tags": A.GitHubAdapter(c2)}, NOW)
    assert col.candidates[0].unstable


def test_repositories_id_next_link_is_rebased_onto_registry_path():
    r1 = A.Response(200, json.dumps([{"name": "v1.0.0", "commit": {"sha": "a" * 40}}]).encode(),
                    {"link": '<%srepositories/123/tags?per_page=100&page=2>; rel="next"' % API})
    c = PagedClient({TAGS: [r1, tag_page(["v1.1.0"])]})
    res = fetch(c, src(), per_page=100)
    assert res.scope == "COMPLETE_HISTORY" and res.pages == 2
    assert c.calls[1] == TAGS + "?per_page=100&page=2"


def test_paged_endpoints_still_limited_to_registry():
    class Evil(PagedClient):
        pass
    r = A.Response(200, b"[]", {"link": '<%srepos/other/repo/tags?page=2>; rel="next"' % API})
    c = Evil({TAGS: [r]})
    with pytest.raises(A.AdapterPartial) as e:
        fetch(c, src())
    assert e.value.kind == "ENDPOINT_NOT_ALLOWED"


# ------------------------------------------------------------------ incremental
def test_incremental_stops_at_first_page_with_known_release():
    c = PagedClient({REL: [rel_page(["v3.0.0", "v2.0.0"], 2), rel_page(["v1.0.0"], 3), rel_page(["v0.1.0"])]})
    known = {"syn-release-v1.0.0"}
    res = fetch(c, src(REL, "syn-rel"), mode="incremental", known_ids=known)
    assert res.scope == "INCREMENTAL_REACHED_KNOWN" and res.pages == 2
    assert len(c.calls) == 2


def test_incremental_without_known_item_walks_to_cap_as_limited():
    c = PagedClient({REL: [rel_page(["v3.0.0"], 2), rel_page(["v2.0.0"], 3), rel_page(["v1.0.0"])]})
    res = fetch(c, src(REL, "syn-rel"), mode="incremental", known_ids=set(), max_pages=2)
    assert res.scope == "LIMITED"


def test_incremental_scope_supports_no_updates_when_nothing_new():
    c = PagedClient({REL: [rel_page(["v1.0.0"], 2), rel_page(["v0.9.0"])]})
    reg = make_registry(src(REL, "syn-rel"))
    ad = {"syn-rel": A.GitHubAdapter(c, mode="incremental", known_ids={"syn-release-v1.0.0"})}
    col = C.collect_package(reg, "syn", ad, NOW)
    assert col.state == "COMPLETE"
    pub = {m.update_id: {"content_sha256": m.candidate.content_sha256, "canonical_key": m.candidate.canonical_key}
           for m in col.candidates}
    plan = P.build_plan(col, "s", NOW, published=pub)
    assert plan["outcome"] == "NO_UPDATES" and P.verify_plan(plan) == []


def test_tags_ignore_incremental_stop():
    c = PagedClient({TAGS: [tag_page(["v1.0.0"], 2), tag_page(["v0.9.0"])]})
    res = fetch(c, src(), mode="incremental", known_ids={"syn-tag-v1.0.0"})
    assert res.scope == "COMPLETE_HISTORY" and res.pages == 2


def test_bad_adapter_options_rejected():
    for kw in ({"mode": "weekly"}, {"max_pages": 0}, {"per_page": 101}):
        with pytest.raises(ValueError):
            A.GitHubAdapter(object(), **kw)


# ------------------------------------------------------------------ plan guards
def test_verify_plan_rejects_no_updates_on_truncated_scope():
    p = make_plan([])
    p["source_completeness"]["required"][0]["scope"] = "LIMITED"
    assert any(c in ("STATE_INCONSISTENT", "OUTCOME_MISMATCH", "NO_UPDATES_UNSAFE") for c, _ in P.verify_plan(p))


# ------------------------------------------------------------------ remote state
def b64(obj):
    return {"content": base64.b64encode(json.dumps(obj).encode()).decode()}


def rec(uid, content, key="https://example.invalid/" , supersedes=None):
    r = {"update_id": uid, "content_sha256": content, "canonical_key": key + uid}
    if supersedes:
        r["supersedes_content_sha256"] = supersedes
    return r


class RemoteClient:
    def __init__(self, tree, blobs, prs=None, branches=None, fail=None):
        self.tree, self.blobs = tree, blobs
        self.prs = prs if prs is not None else [[]]
        self.branches = branches if branches is not None else [[]]
        self.fail, self.calls = fail or {}, []

    def get(self, ep):
        self.calls.append(ep)
        for k, v in self.fail.items():
            if k in ep:
                if isinstance(v, Exception):
                    raise v
                return A.Response(v)
        path, _, q = ep.partition("?")
        if "/git/trees/" in path:
            return jresp(self.tree)
        if "/git/blobs/" in path:
            return jresp(b64(self.blobs[path.rsplit("/", 1)[1]]))
        n = next((int(kv[5:]) for kv in q.split("&") if kv.startswith("page=")), 1)
        pages = self.prs if path.endswith("/pulls") else self.branches
        h = {"link": '<%s%s?page=%d>; rel="next"' % (API, path, n + 1)} if n < len(pages) else {}
        return A.Response(200, json.dumps(pages[n - 1]).encode(), h)


def entry(uid, h8, sha, mode="100644"):
    return {"path": "data/updates/%s/%s/data.json" % (uid, h8), "type": "blob", "mode": mode, "sha": sha}


UID = "syn-release-v1.0.0"
H1, H2 = H("one"), H("two")
SHA1, SHA2 = "a" * 40, "b" * 40


def good_client(**kw):
    tree = {"truncated": False, "tree": [{"path": "README.md", "type": "blob", "mode": "100644", "sha": "c" * 40},
                                         entry(UID, H1[:8], SHA1), entry(UID, H2[:8], SHA2)]}
    blobs = {SHA1: rec(UID, H1), SHA2: rec(UID, H2, supersedes=H1)}
    return RemoteClient(tree, blobs, **kw)


def test_remote_state_success_heads_chains_prs_orphans_duplicates():
    c = good_client(prs=[[{"head": {"ref": "adp/x/aaaaaaaa"}}, {"head": {"ref": "feature/y"}}], [{"head": {"ref": "adp/z/bbbbbbbb"}}]],
                    branches=[[{"name": "main"}, {"name": "adp/x/aaaaaaaa"}], [{"name": "adp/orphan/cccccccc"}]])
    st = RS.load_remote_state(c, "o/r")
    assert st["published"][UID]["content_sha256"] == H2
    assert st["chains"][UID] == [H1, H2]
    assert st["open_prs"] == {"adp/x/aaaaaaaa", "adp/z/bbbbbbbb"}
    assert st["orphan_branches"] == {"adp/orphan/cccccccc"}
    assert st["counts"]["versions"] == 2 and st["duplicate_candidates"] == []


def test_remote_state_duplicate_canonical_keys_reported():
    c = good_client()
    c.blobs[SHA2]["canonical_key"] = c.blobs[SHA1]["canonical_key"] = "https://example.invalid/same"
    other = "syn-tag-v1.0.0"
    c.tree["tree"].append(entry(other, H("o")[:8], "d" * 40))
    c.blobs["d" * 40] = rec(other, H("o"), key="https://example.invalid/same")
    c.blobs["d" * 40]["canonical_key"] = "https://example.invalid/same"
    assert RS.load_remote_state(c, "o/r")["duplicate_candidates"] == [[UID, other]]


def test_remote_state_empty_data_dir_is_empty_not_failure():
    c = RemoteClient({"truncated": False, "tree": [{"path": "README.md", "type": "blob", "mode": "100644", "sha": "c" * 40}]}, {})
    assert RS.load_remote_state(c, "o/r")["published"] == {}


@pytest.mark.parametrize("fail", [{"/git/trees/": 404}, {"/git/trees/": 500}, {"/git/blobs/": 500}, {"/pulls": 403},
                                  {"/branches": A.AdapterError("NETWORK", "GH_API_FAILED")}])
def test_remote_state_read_failures_raise(fail):
    with pytest.raises(RS.RemoteStateError):
        RS.load_remote_state(good_client(fail=fail), "o/r")


def test_remote_state_truncated_tree_and_broken_chain_and_mismatch_raise():
    c = good_client()
    c.tree["truncated"] = True
    with pytest.raises(RS.RemoteStateError) as e:
        RS.load_remote_state(c, "o/r")
    assert e.value.code == "REMOTE_TREE_TRUNCATED"
    c = good_client()
    c.blobs[SHA2].pop("supersedes_content_sha256")
    with pytest.raises(RS.RemoteStateError) as e:
        RS.load_remote_state(c, "o/r")
    assert e.value.code == "SUPERSEDES_CHAIN_BROKEN"
    c = good_client()
    c.blobs[SHA1]["update_id"] = "other-id"
    with pytest.raises(RS.RemoteStateError):
        RS.load_remote_state(c, "o/r")
    c = good_client()
    c.tree["tree"][1]["mode"] = "120000"
    with pytest.raises(RS.RemoteStateError):
        RS.load_remote_state(c, "o/r")


def test_remote_state_pr_page_cap_is_failure_not_truncation():
    c = good_client(prs=[[], [], []])
    with pytest.raises(RS.RemoteStateError):
        RS.load_remote_state(c, "o/r", max_pages=2)


def test_remote_state_rejects_bad_repo():
    with pytest.raises(RS.RemoteStateError):
        RS.load_remote_state(good_client(), "o/r; rm")


def test_remote_open_pr_feeds_plan_as_pending():
    st = RS.load_remote_state(good_client(prs=[[{"head": {"ref": branch_name("syn-tag-v1.0.0", H("t"))}}]]), "o/r")
    assert branch_name("syn-tag-v1.0.0", H("t")) in st["open_prs"]


# ------------------------------------------------------------------ prerelease policy
def test_prerelease_default_is_stable_only_and_configurable(tmp_path):
    from adp.registry import Registry
    from adp.util import REPO_ROOT
    reg = Registry.load()
    base = REPO_ROOT / "packages" / "aidlc"
    for policy, expect in ((None, "EXCLUDE_MVP"), ("UNDECIDED", "UNDECIDED"), ("EXCLUDE_MVP", "EXCLUDE_MVP")):
        d = tmp_path / ("p-" + str(policy)) / "aidlc"
        d.mkdir(parents=True)
        quality = json.loads((base / "quality.json").read_text())
        quality.pop("prerelease_policy")
        (d / "quality.json").write_text(json.dumps(quality))
        cfg = json.loads((base / "package.json").read_text())
        cfg.pop("prerelease_policy")
        if policy:
            cfg["prerelease_policy"] = policy
        (d / "package.json").write_text(json.dumps(cfg))
        got, gate_cfg = load_package("aidlc", reg, d.parent)
        assert got["prerelease_policy"] == expect and gate_cfg["prerelease_policy"] == expect


# ------------------------------------------------------------------ CLI and run summary
def test_cli_remote_state_failure_exits_2_without_summary(monkeypatch, tmp_path, capsys):
    from adp import cli

    def boom(client, repo):
        raise RS.RemoteStateError("REMOTE_STATE_READ_FAILED", "tree: HTTP 500")
    monkeypatch.setattr(RS, "load_remote_state", boom)
    out = tmp_path / "out"
    assert cli.main(["run", "--package", "aidlc", "--out", str(out), "--repo", "o/r", "--local-enable"]) == 2
    assert not out.exists() and "REMOTE_STATE_READ_FAILED" in capsys.readouterr().err


def test_run_summary_records_measured_scope(tmp_path):
    from adp import pipeline as PL
    c = PagedClient({TAGS: [tag_page(["v1.0.0"], 2), tag_page(["v1.1.0"], 3), tag_page(["v1.2.0"])]})
    reg = make_registry(src())
    from test_adp_aidlc import _syn_cfg
    cfg, gate_cfg = _syn_cfg(), {"prerelease_policy": "EXCLUDE_MVP"}
    s = PL.run_package(reg, cfg, gate_cfg, {"syn-tags": A.GitHubAdapter(c, max_pages=2)}, NOW, str(tmp_path), synthetic=True,
                       refresh_mode="initial", max_pages=2)
    sc = s["inventory_scope"]
    assert sc["exhaustive"] is False and sc["sources"]["syn-tags"] == {"scope": "LIMITED", "pages": 2}
    assert s["package_state"] == "COLLECTION_PARTIAL" and s["outcome"] != "NO_UPDATES"
