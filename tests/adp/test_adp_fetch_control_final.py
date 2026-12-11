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
