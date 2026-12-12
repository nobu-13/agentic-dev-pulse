"""API fetch control (source-eligibility-final WP3). SYNTHETIC data only, no network, no real sleeping.

Checks that the self-imposed limits of the registry are actually enforced by code:
  max_requests_per_run  -> EndpointGuard (REQUEST_BUDGET_EXCEEDED, LIMITED/INCOMPLETE scope, never COMPLETE)
  min_interval_s        -> GhApiClient.pace / UrllibFetch._pace (added in this work; before it was declared but not enforced)
  conditional_get       -> NOT implemented anywhere in src (known gap); the proposed registry must not claim it
and that a Release `body` returned by the API is received but never read, hashed into a candidate field, stored or sent to analysis.
"""
import json
import pathlib

import pytest
from adp import adapters as A
from adp import collection as C
from adp import inventory as INV
from adp import plan as P
from adp.registry import Registry
from adp_helpers import NOW, make_registry, make_source

ROOT = pathlib.Path(__file__).resolve().parents[2]
TAGS = "repos/example-org/example-repo/tags"
REL = "repos/example-org/example-repo/releases"
API = "https://api.github.com/"


class Clock:
    def __init__(self):
        self.t, self.slept = 100.0, []

    def now(self):
        return self.t

    def sleep(self, s):
        self.slept.append(round(s, 6))
        self.t += s


def gh_client(clock, pages):
    """Runner returning the next prepared `gh api -i` output for every call; each call also takes 0.1 s of fake time."""
    calls = []

    def runner(args):
        calls.append(args[-1])
        clock.t += 0.1
        return 0, pages[len(calls) - 1], b""
    c = A.GhApiClient(runner, include_headers=True, clock=clock.now, sleep=clock.sleep)
    c.calls = calls
    return c


def page(names, nxt=None, extra=""):
    h = 'HTTP/2.0 200 OK\r\nX-Ratelimit-Remaining: 4000\r\n%s' % extra
    if nxt:
        h += 'Link: <%s%s?per_page=100&page=%d>; rel="next"\r\n' % (API, TAGS, nxt)
    body = json.dumps([{"name": n, "commit": {"sha": "a" * 40}} for n in names])
    return (h + "\r\n" + body).encode()


def src(budget=30, interval=1):
    s = make_source(endpoints=[TAGS])
    s["rate_limit"]["self_imposed"].update(max_requests_per_run=budget, min_interval_s=interval)
    return s


# ---------------------------------------------------------------- the registry declares the values
@pytest.mark.parametrize("sid", ["aidlc-git-files", "aidlc-release-meta", "aidlc-tags"])
def test_registry_declares_the_scheduled_run_limits(sid):
    si = Registry.load().get(sid)["rate_limit"]["self_imposed"]
    assert si["max_requests_per_run"] == 30 and si["min_interval_s"] == 1


# ---------------------------------------------------------------- min_interval_s
def test_min_interval_is_enforced_between_requests_of_one_run():
    clk = Clock()
    c = gh_client(clk, [page(["v1"], 2), page(["v2"], 3), page(["v3"])])
    res = A.GitHubAdapter(c).fetch(src())
    assert res.scope == "COMPLETE_HISTORY" and res.pages == 3 and len(c.calls) == 3
    # no wait before the first request; the interval is measured from the end of the previous request, so a full 1 s before each later one
    assert clk.slept == [1.0, 1.0]


def test_min_interval_zero_or_missing_does_not_wait():
    clk = Clock()
    c = gh_client(clk, [page(["v1"], 2), page(["v2"])])
    A.GitHubAdapter(c).fetch(src(interval=0))
    assert clk.slept == []


def test_failed_request_still_counts_for_the_interval():
    clk = Clock()

    def runner(args):
        clk.t += 0.1
        raise OSError("boom")
    c = A.GhApiClient(runner, clock=clk.now, sleep=clk.sleep)
    with pytest.raises(OSError):
        c.get("repos/o/r/tags")
    c.pace(1)
    assert clk.slept == [1.0]


def test_clients_without_pace_are_not_slowed_down():
    from adp_helpers import FakeClient, tags_resp
    g = A.EndpointGuard(FakeClient({TAGS: tags_resp("v1")}), src())
    g.get(TAGS)
    g.get(TAGS)  # FakeClient has no pace(): synthetic tests never sleep


def test_inventory_fetcher_paces_its_requests():
    clk = Clock()
    f = INV.UrllibFetch(min_interval_s=1.0, clock=clk.now, sleep=clk.sleep)
    f._pace()
    assert clk.slept == []
    f._last = clk.now()
    clk.t += 0.25
    f._pace()
    assert clk.slept == [0.75]


# ---------------------------------------------------------------- max_requests_per_run and limit states
def test_request_budget_is_per_source_per_run_and_never_ends_complete():
    clk = Clock()
    c = gh_client(clk, [page(["v1"], 2), page(["v2"], 3), page(["v3"])])
    reg = make_registry(src(budget=2))
    col = C.collect_package(reg, "syn", {"syn-tags": A.GitHubAdapter(c, max_pages=10)}, NOW)
    assert len(c.calls) == 2  # the third request is never made
    assert col.state == "COLLECTION_PARTIAL" and col.outcomes[0].scope == "LIMITED"
    plan = P.build_plan(col, "s", NOW, published={})
    assert plan["outcome"] not in ("NO_UPDATES",) and P.verify_plan(plan) == []


def test_http_429_with_retry_after_is_not_retried_and_is_partial():
    clk = Clock()
    rate = b"HTTP/2.0 429 Too Many Requests\r\nRetry-After: 60\r\nX-Ratelimit-Remaining: 12\r\n\r\n{}"

    def runner(args, _calls=[]):
        _calls.append(1)
        return (0, page(["v1"], 2), b"") if len(_calls) == 1 else (1, rate, b"gh: secondary rate limit")
    c = A.GhApiClient(runner, include_headers=True, clock=clk.now, sleep=clk.sleep)
    reg = make_registry(src())
    col = C.collect_package(reg, "syn", {"syn-tags": A.GitHubAdapter(c)}, NOW)
    o = col.outcomes[0]
    assert o.status == "FAILED" and o.scope == "INCOMPLETE" and o.failure["http_status"] == 429
    assert col.state != "COMPLETE" and col.stopped_sources == ["syn-tags"]
    assert 60 not in clk.slept  # the run stops; it does not sleep and retry inside the run


# ---------------------------------------------------------------- conditional_get
def test_conditional_get_is_not_implemented_so_the_proposed_registry_must_not_claim_it():
    code = "\n".join(p.read_text(encoding="utf-8").lower() for p in (ROOT / "src" / "adp").glob("*.py"))
    implemented = "if-none-match" in code or "if-modified-since" in code
    proposed = ROOT / "docs" / "evidence" / "phase-1" / "source-eligibility-final" / "sources.proposed.json"
    if proposed.exists():
        for s in json.loads(proposed.read_text(encoding="utf-8"))["sources"]:
            # only the three proposed entries; every other (disabled) source still declares conditional_get true and is out of scope here
            if s["source_id"] in ("aidlc-git-files", "aidlc-release-meta", "aidlc-tags") and s["rate_limit"]["self_imposed"].get("conditional_get"):
                assert implemented, "%s claims conditional_get but no code sends conditional headers" % s["source_id"]


# ---------------------------------------------------------------- Release body is received, never used
BODY = "RELEASE-BODY-MARKER-31337 body text that must never be read"


def test_release_body_is_never_used_hashed_into_candidates_or_stored(tmp_path):
    items = [{"tag_name": "v1.0.0", "name": "v1.0.0", "published_at": "2026-12-01T00:00:00Z", "prerelease": False, "draft": False,
              "html_url": "https://github.com/example-org/example-repo/releases/tag/v1.0.0", "body": BODY}]
    resp = A.Response(200, json.dumps(items).encode(), {})
    from adp_helpers import FakeClient
    s = make_source("syn-rel", endpoints=[REL])
    res = A.GitHubAdapter(FakeClient({REL: resp})).fetch(s)
    c = res.candidates[0]
    # content_sha256 covers only the metadata fields, so editing the body cannot change it
    items2 = [dict(items[0], body="changed body")]
    res2 = A.GitHubAdapter(FakeClient({REL: A.Response(200, json.dumps(items2).encode(), {})})).fetch(s)
    assert res2.candidates[0].content_sha256 == c.content_sha256
    assert c.text == "" and BODY not in json.dumps(c.public())
    store = C.PrivateStore(str(tmp_path / "private"))
    col = C.collect_package(make_registry(s), "syn", {"syn-rel": A.GitHubAdapter(FakeClient({REL: resp}))}, NOW, store=store)
    blob = json.dumps(col.inventory) + json.dumps(col.collection_block()) + "".join(m.candidate.text for m in col.candidates)
    assert BODY not in blob
    stored = [f for f in (tmp_path / "private").rglob("*") if f.is_file()]
    assert stored == [] and col.candidates  # PrivateStore only writes Candidate.text, which is empty for releases


def test_inventory_never_stores_release_body():
    import adp_helpers  # noqa: F401
    rel = {"tag_name": "v1.0.0", "published_at": "2026-12-01T00:00:00Z", "prerelease": False, "draft": False,
           "html_url": "https://github.com/o/r/releases/tag/v1.0.0", "body": BODY}

    class Fake:
        def __call__(self, url):
            if "/releases" in url:
                return A.Response(200, json.dumps([rel]).encode(), {})
            if "/tags" in url:
                return A.Response(200, json.dumps([{"name": "v1.0.0", "commit": {"sha": "b" * 40}}]).encode(), {})
            return A.Response(404)
    snap = INV.build_snapshot(Fake(), NOW, "o/r")
    assert BODY not in json.dumps(snap) and snap["release_notes_body_used"] is False


# ---------------------------------------------------------------- tracker-repo reads (remote state) are paced too
def test_remote_state_page_reads_are_paced():
    clk = Clock()
    c = gh_client(clk, [page(["v1"], 2), page(["v2"])])
    out = A.get_all_pages(c, TAGS)
    assert [t["name"] for t in out] == ["v1", "v2"] and clk.slept == [1.0]


def test_remote_state_single_reads_are_paced():
    from adp import remote_state as RS
    clk = Clock()
    c = gh_client(clk, [page(["v1"]), page(["v2"])])
    RS._get_json(c, TAGS, "a")
    RS._get_json(c, TAGS, "b")
    assert clk.slept == [1.0]


# ---------------------------------------------------------------- source registry activation WP3: API-only path, scope, 403/429, spacing
import base64  # noqa: E402

from adp import pinning as PIN  # noqa: E402
from adp.util import iso  # noqa: E402
from adp_helpers import FakeClient, file_resp  # noqa: E402

FILE_EP = "repos/awslabs/aidlc-workflows/contents/CHANGELOG.md"
COMMIT = "c" * 40


def real_files():
    return Registry.load().get("aidlc-git-files")


def test_no_raw_githubusercontent_path_remains_in_runtime_fetch_code():
    for p in (ROOT / "src" / "adp").glob("*.py"):
        assert "raw.githubusercontent.com" not in p.read_text(encoding="utf-8"), p.name
    assert INV.ALLOWED_HOSTS == ("api.github.com",)


def test_scope_allows_only_changelog_at_a_full_commit_through_contents_api():
    client = FakeClient({FILE_EP: file_resp("CHANGELOG.md", "# c\n\n## [1.0.0]\n- x\n")})
    pf = PIN.fetch_pinned_file(client, real_files(), "awslabs/aidlc-workflows", "CHANGELOG.md", COMMIT)
    assert client.calls == [FILE_EP + "?ref=" + COMMIT] and pf.commit_sha == COMMIT


@pytest.mark.parametrize("path", ["README.md", "docs/guide.md", "core/scopes/aidlc-infra.md", "LICENSE", "sub/CHANGELOG.md"])
def test_out_of_scope_path_is_rejected_before_any_request_even_with_package_prefixes_and_supplements(path):
    client = FakeClient({})
    with pytest.raises(PIN.PinError):
        PIN.fetch_pinned_file(client, real_files(), "awslabs/aidlc-workflows", path, COMMIT, ["docs/", "core/"],
                              ["core/scopes/aidlc-infra.md", "README.md", "sub/CHANGELOG.md"])
    assert client.calls == []


def test_unpinned_ref_is_rejected():
    for bad in ("main", "abc123", "", None):
        with pytest.raises(PIN.PinError):
            PIN.fetch_pinned_file(FakeClient({}), real_files(), "awslabs/aidlc-workflows", "CHANGELOG.md", bad)


def test_blob_sha_mismatch_or_missing_sha_fails_closed():
    for sha_resp in (file_resp("CHANGELOG.md", "text\n", sha="0" * 40),):
        with pytest.raises(PIN.PinError):
            PIN.fetch_pinned_file(FakeClient({FILE_EP: sha_resp}), real_files(), "awslabs/aidlc-workflows", "CHANGELOG.md", COMMIT)
    body = json.loads(file_resp("CHANGELOG.md", "text\n").body)
    del body["sha"]
    with pytest.raises(PIN.PinError):
        PIN.fetch_pinned_file(FakeClient({FILE_EP: A.Response(200, json.dumps(body).encode())}), real_files(), "awslabs/aidlc-workflows", "CHANGELOG.md", COMMIT)


def test_no_readme_endpoint_is_registered_or_collected():
    assert real_files()["endpoints"] == [FILE_EP]
    client = FakeClient({FILE_EP: file_resp("CHANGELOG.md", "x\n")})
    A.GitHubAdapter(client).fetch(real_files())
    assert client.calls == [FILE_EP] and not any("README" in c for c in client.calls)


def test_unlisted_or_disabled_source_cannot_be_collected():
    reg = Registry.load()
    from adp import registry as R
    assert R.check_stage(reg.get("aidlc-release-notes"), "collect", NOW) == (False, "SOURCE_DISABLED")
    with pytest.raises(KeyError):
        reg.get("aidlc-readme")
    guard = A.EndpointGuard(FakeClient({}), real_files())
    with pytest.raises(A.AdapterError) as e:
        guard.get("repos/awslabs/aidlc-workflows/contents/README.md?ref=" + COMMIT)
    assert e.value.message_code == "ENDPOINT_NOT_IN_REGISTRY"


def test_release_meta_extracts_only_metadata_fields_and_never_the_body():
    s = Registry.load().get("aidlc-release-meta")
    item = {"tag_name": "v1.0.0", "name": "n", "published_at": "2026-12-01T00:00:00Z", "prerelease": False, "draft": False,
            "html_url": "https://github.com/awslabs/aidlc-workflows/releases/tag/v1.0.0", "body": BODY, "author": {"login": "someone"},
            "assets": [{"name": "a"}]}
    res = A.GitHubAdapter(FakeClient({s["endpoints"][0]: A.Response(200, json.dumps([item]).encode())})).fetch(s)
    dumped = json.dumps([c.__dict__ for c in res.candidates], default=str)
    assert BODY not in dumped and "someone" not in dumped and "assets" not in dumped


@pytest.mark.parametrize("status,headers,expect_source", [(403, {"Retry-After": "90"}, "retry-after"), (429, {"X-RateLimit-Reset": "5000"}, "x-ratelimit-reset")])
def test_guard_stops_at_403_429_records_resume_and_makes_no_further_request(status, headers, expect_source):
    s = real_files()

    class C403(FakeClient):
        def get(self, endpoint):
            self.calls.append(endpoint)
            return A.Response(status, b"", headers)
    c = C403({})
    g = A.EndpointGuard(c, s)
    with pytest.raises(A.AdapterError) as e:
        g.get(FILE_EP + "?ref=" + COMMIT)
    assert e.value.kind == "ACCESS_RESTRICTED" and e.value.resume["source"] == expect_source and e.value.resume["status"] == status
    with pytest.raises(A.AdapterError) as e2:
        g.get(FILE_EP + "?ref=" + COMMIT)
    assert e2.value.message_code == "STOPPED_AFTER_HTTP_%d" % status and len(c.calls) == 1


def test_resume_info_prefers_retry_after_then_reset_and_never_guesses():
    assert A.resume_info({"retry-after": "30"}, 1000) == {"resume_at_epoch": 1030, "source": "retry-after"}
    assert A.resume_info({"Retry-After": "Wed, 21 Oct 2015 07:28:00 GMT"}, 1000)["resume_at_epoch"] == 1445412480
    assert A.resume_info({"x-ratelimit-reset": "2000"}, 1000) == {"resume_at_epoch": 2000, "source": "x-ratelimit-reset"}
    assert A.resume_info({"retry-after": "30", "x-ratelimit-reset": "2000"}, 1000)["source"] == "retry-after"
    assert A.resume_info({"retry-after": "soon"}, 1000) == {"resume_at_epoch": None, "source": "UNKNOWN"}
    assert A.resume_info({}, 1000) == {"resume_at_epoch": None, "source": "UNKNOWN"}


@pytest.mark.parametrize("tz", ["UTC", "Asia/Tokyo", "America/Los_Angeles"])
@pytest.mark.parametrize("zone", ["GMT", "-0000", "+0000", "UTC"])
def test_resume_info_http_date_is_utc_whatever_the_local_zone(monkeypatch, tz, zone):
    """A '-0000' zone (RFC 5322: UTC, local zone unknown) is parsed by the stdlib as a naive datetime. It must be UTC, never local time."""
    import time
    monkeypatch.setenv("TZ", tz)
    time.tzset()
    try:
        got = A.resume_info({"retry-after": "Wed, 21 Oct 2015 07:28:00 %s" % zone}, 1000)
    finally:
        monkeypatch.undo()
        time.tzset()
    assert got == {"resume_at_epoch": 1445412480, "source": "retry-after"}


def test_collection_with_a_403_is_failed_never_no_updates_and_exposes_resume():
    clk = Clock()
    rate = b"HTTP/2.0 403 Forbidden\r\nX-Ratelimit-Reset: 4102444800\r\nX-Ratelimit-Remaining: 0\r\n\r\n{}"

    def runner(args, _c=[]):
        _c.append(1)
        return (0, page(["v1"], 2), b"") if len(_c) == 1 else (1, rate, b"gh: HTTP 403")
    c = A.GhApiClient(runner, include_headers=True, clock=clk.now, sleep=clk.sleep)
    col = C.collect_package(make_registry(src()), "syn", {"syn-tags": A.GitHubAdapter(c)}, NOW)
    o = col.outcomes[0]
    assert o.status == "FAILED" and o.scope == "INCOMPLETE" and col.state != "COMPLETE" and o.failure["http_status"] == 403
    assert P.build_plan(col, "s", NOW, published={})["outcome"] != "NO_UPDATES"


def test_mutating_requests_are_spaced_by_at_least_one_second():
    clk = Clock()
    pacer = A.MutatingPacer(clock=clk.now, sleep=clk.sleep)
    pacer.wait()
    assert clk.slept == []  # the first request does not wait
    clk.t += 0.25
    pacer.wait()
    assert clk.slept == [0.75]
    clk.t += 5
    pacer.wait()
    assert clk.slept == [0.75]  # already more than 1 s apart
    assert A.MUTATING_MIN_INTERVAL_S >= 1
    assert not any("MutatingPacer" in p.read_text(encoding="utf-8")
                                                                   for p in (ROOT / "src" / "adp").glob("*.py") if p.name != "adapters.py")


def test_conditional_get_is_recorded_false_for_the_three_activated_sources():
    reg = Registry.load()
    for sid in ("aidlc-git-files", "aidlc-release-meta", "aidlc-tags"):
        assert reg.get(sid)["rate_limit"]["self_imposed"]["conditional_get"] is False
    assert iso(NOW)  # keep the helper import used
