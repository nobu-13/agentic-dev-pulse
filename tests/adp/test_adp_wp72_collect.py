"""WP7.2-A/B: synthetic GitHub collection, pagination stops, conditional GET, update detection, versions, trace file.
Fictional fixtures only (owner `example-org`, reserved hosts). No network: sockets are blocked for every test."""
import base64
import copy
import json
import os
import socket

import pytest

from adp import adapters as A
from adp import kiro_collect as KC
from adp import kiro_dedupe as D
from adp import kiro_identity as KI
from adp import kiro_pinning as KP
from adp import kiro_transport as KT
from adp import permission_gate as PG
from adp.kiro_feed import Entry
from adp_helpers import NOW, H
from kiro_synth_registry import ALL_STAGES, synthetic_source

SID = "kiro-syn-gh"
REPO = "repos/example-org/example-repo"
TAGS, REL, FILE = REPO + "/tags", REPO + "/releases", REPO + "/contents/CHANGELOG.md"
API = "https://api.github.com/"
JSON = {"Content-Type": "application/json; charset=utf-8"}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    for n in ("socket", "create_connection", "getaddrinfo"):
        monkeypatch.setattr(socket, n, boom)


def doc(endpoints=(TAGS,), cap=30):
    s = synthetic_source(SID, (PG.STAGE_ACQUIRE,) + ALL_STAGES)
    s["endpoints"] = list(endpoints)
    s["rate_limit"]["self_imposed"]["max_requests_per_run"] = cap
    return {"schema_version": "adp-sources/v1", "sources": [s]}


def tags_page(*names, link=None, extra=None):
    h = dict(JSON)
    if link:
        h["Link"] = '<%s%s>; rel="next"' % (API, link)
    h.update(extra or {})
    body = json.dumps([{"name": n, "commit": {"sha": H("c-" + n)[:40]}} for n in names]).encode()
    return KT_resp(200, body, h)


def KT_resp(status, body=b"", headers=None):
    class R:
        pass
    r = R()
    r.status, r.body, r.headers = status, body, headers or {}
    return r


def pages(n, per=2):
    """n tag pages; page k links to page k+1."""
    out = []
    for k in range(1, n + 1):
        names = ["v1.%d.%d" % (k, i) for i in range(per)]
        out.append(tags_page(*names, link=(TAGS + "?page=%d" % (k + 1)) if k < n else None))
    return out


def tr(fx, **kw):
    return KT.synthetic_transport(fx, label="wp72", **kw)


def fx_pages(plist):
    # page 1 is the bare endpoint; later pages are looked up by the path (query ignored), so use a list consumed in order
    return {TAGS: plist}


def collect(t, d=None, **kw):
    return KC.collect_github(SID, t, d or doc(), NOW, **kw)


# --------------------------------------------------------------------------------------------------- pagination

def test_multi_page_complete_collection():
    t = tr(fx_pages(pages(3)))
    c = collect(t)
    assert c.complete and c.scope == "COMPLETE_HISTORY" and c.pages == 3 and len(c.entries) == 6 and c.stop_code is None
    assert [u for u, _ in t.requests] == [TAGS, TAGS + "?page=2", TAGS + "?page=3"]


@pytest.mark.parametrize("status", [403, 429])
def test_403_429_on_later_page_stops_without_retry_and_is_incomplete(status):
    pl = pages(3)
    pl[1] = KT_resp(status, b"{}", {"Retry-After": "60"})
    t = tr(fx_pages(pl))
    c = collect(t)
    assert not c.complete and c.scope == "INCOMPLETE" and c.stop_code == "HTTP_%d" % status and len(c.entries) == 2
    assert len(t.calls) == 2  # no retry, no third page
    assert c.resume["resume_source"] == "retry-after" and c.resume["restart"] == "FROM_FIRST_PAGE"
    rep = KC.detect_updates({}, c.observations, complete=c.complete)
    assert rep.outcome == KC.COLLECTION_INCOMPLETE and rep.outcome != "NO_UPDATES"


def test_rate_limit_exhaustion_with_next_page_is_incomplete():
    pl = pages(2)
    pl[0] = tags_page("v1.1.0", link=TAGS + "?page=2", extra={"x-ratelimit-remaining": "0"})
    c = collect(tr(fx_pages(pl)))
    assert not c.complete and c.stop_code == "RATE_LIMIT_EXHAUSTED"


@pytest.mark.parametrize("link", ["https://evil.example/repos/example-org/example-repo/tags?page=2",
                                  "http://api.github.com/repos/example-org/example-repo/tags?page=2",
                                  "https://api.github.com/repos/example-org/other-repo/tags?page=2",
                                  "https://api.github.com/repos/example-org/example-repo/releases?page=2"])
def test_invalid_cross_host_or_other_endpoint_link_is_incomplete(link):
    h = dict(JSON, Link='<%s>; rel="next"' % link)
    pl = [KT_resp(200, tags_page("v1.0.0").body, h)]
    t = tr(fx_pages(pl))
    c = collect(t)
    assert not c.complete and c.stop_code in ("BAD_NEXT_LINK", "NEXT_LINK_OUTSIDE_ENDPOINT") and len(t.calls) == 1


def test_cyclic_link_is_detected():
    same = tags_page("v1.0.0", link=TAGS + "?page=2")
    t = tr(fx_pages([same]))  # the last outcome repeats: page 2 links to page 2 again
    c = collect(t)
    assert not c.complete and c.stop_code == "CYCLIC_PAGINATION"


def test_request_cap_stops_and_is_incomplete():
    t = tr(fx_pages(pages(5)))
    c = collect(t, doc(cap=2))
    assert not c.complete and c.stop_code in ("REQUEST_BUDGET_EXCEEDED", "SCOPE_LIMITED") and len(t.calls) == 2


def test_max_pages_limit_is_not_complete():
    c = collect(tr(fx_pages(pages(5))), max_pages=2)
    assert not c.complete and c.scope == "LIMITED" and c.stop_code == "SCOPE_LIMITED"
    assert KC.detect_updates({}, c.observations, complete=c.complete).outcome == KC.COLLECTION_INCOMPLETE


def test_unapproved_endpoint_is_refused_before_the_transport():
    d = doc()
    t = tr({TAGS: tags_page("v1.0.0"), REPO + "/issues": tags_page("v9")})
    plan = KC.KF.plan_acquire(SID, d, NOW)
    with pytest.raises(A.AdapterError) as e:
        KC.KF.request(plan, t, REPO + "/issues", d, NOW, via="get")
    assert e.value.message_code == "TARGET_NOT_IN_ENDPOINTS" and t.calls == []


def test_permission_revoked_between_pages_stops_the_collection():
    d = doc()

    def revoke(url, n):
        if n == 1:
            d["sources"][0]["permission_evidence"] = {}
    t = tr(fx_pages(pages(3)), hook=revoke)
    c = collect(t, d)
    assert not c.complete and (c.stop_code in ("REGISTRY_CHANGED", "REGISTRY_REPLACED") or c.stop_code.startswith("GATE_"))
    assert len(t.calls) == 1 and len(c.entries) == 2


def test_gate_denial_is_a_refusal_not_a_collection():
    d = doc()
    # collection-first: an UNCONFIRMED automation permission is no longer a stop reason (old); a known ACQUIRE prohibition is
    d["sources"][0]["classification"] = {"scope": "IN_SCOPE", "prohibition_review": "RESOLVED", "scope_reason": "synthetic", "confirmed_terms": [], "unconfirmed": [], "collectable_range": "synthetic", "technical_method": "synthetic",
         "known_prohibitions": [{"stages": ["ACQUIRE"], "text": "synthetic known prohibition"}]}
    t = tr(fx_pages(pages(1)))
    with pytest.raises(A.AdapterError) as e:
        collect(t, d)
    assert e.value.kind == "SOURCE_NOT_ALLOWED" and t.calls == []


def test_timeout_is_an_incomplete_stop():
    pl = pages(2)
    pl[1] = TimeoutError("synthetic timeout")
    c = collect(tr(fx_pages(pl)))
    assert not c.complete and c.stop_code == "TRANSPORT_TIMEOUTERROR"


def test_resume_after_retry_after_matches_a_single_complete_run():
    full = collect(tr(fx_pages(pages(3))))
    pl = pages(3)
    pl[1] = KT_resp(429, b"{}", {"Retry-After": "60"})
    first = collect(tr(fx_pages(pl)))
    with pytest.raises(KC.CollectError) as e:
        collect(tr(fx_pages(pages(3))), resume=first.resume)  # same instant: too early
    assert e.value.code == "RESUME_TOO_EARLY"
    later = NOW.replace(minute=5)
    second = KC.collect_github(SID, tr(fx_pages(pages(3))), doc(), later, resume=first.resume)
    merged = KC.merge_resumed(first, second)
    assert second.complete and merged.complete
    assert sorted(o["key"] for o in merged.observations) == sorted(o["key"] for o in full.observations)
    assert not first.complete


def test_resume_with_unknown_time_needs_a_human_allowance_and_other_source_is_refused():
    pl = pages(2)
    pl[1] = KT_resp(403, b"{}")
    first = collect(tr(fx_pages(pl)))
    assert first.resume["resume_at_epoch"] is None
    with pytest.raises(KC.CollectError) as e:
        collect(tr(fx_pages(pages(2))), resume=first.resume)
    assert e.value.code == "RESUME_TIME_UNKNOWN"
    with pytest.raises(KC.CollectError) as e:
        collect(tr(fx_pages(pages(2))), resume=dict(first.resume, source_id="other"))
    assert e.value.code == "RESUME_MISMATCH"
    assert collect(tr(fx_pages(pages(2))), resume=dict(first.resume, allow_unknown_time=True)).complete


# ----------------------------------------------------------------------------------------- transport contract

def test_redirect_is_refused_not_followed():
    t = tr({TAGS: KT_resp(302, b"", {"Location": "https://elsewhere.example/x", **JSON})})
    c = collect(t)
    assert not c.complete and c.stop_code == "REDIRECT_REFUSED" and len(t.calls) == 1


@pytest.mark.parametrize("headers,code", [({}, "CONTENT_TYPE_MISSING"), ({"Content-Type": "text/html"}, "CONTENT_TYPE_NOT_ALLOWED")])
def test_content_type_is_enforced(headers, code):
    c = collect(tr({TAGS: KT_resp(200, tags_page("v1.0.0").body, headers)}))
    assert not c.complete and c.stop_code == code and c.entries == []


def test_oversize_response_is_refused():
    c = collect(tr({TAGS: tags_page("v1.0.0")}), max_bytes=10)
    assert not c.complete and c.stop_code == "RESPONSE_TOO_LARGE"


def test_invalid_json_and_wrong_shape_are_incomplete():
    assert collect(tr({TAGS: KT_resp(200, b"{not json", JSON)})).stop_code == "INVALID_JSON"
    assert collect(tr({TAGS: KT_resp(200, b'{"a": 1}', JSON)})).stop_code == "EXPECTED_LIST"


def test_non_reserved_fixture_host_and_real_looking_transports_are_refused():
    with pytest.raises(KT.TransportError):
        KT.synthetic_transport({"https://api.github.com/repos/example-org/x/tags": b"[]"}, label="x")
    with pytest.raises(KT.TransportError):
        KC.collect_github(SID, lambda u: None, doc(), NOW)


def test_release_metadata_only_no_body_text_reaches_entries():
    rel = [{"tag_name": "v2.0.0", "name": "v2.0.0", "published_at": "2026-12-01T00:00:00Z", "prerelease": False, "draft": False,
            "html_url": "https://github.com/example-org/example-repo/releases/tag/v2.0.0", "body": "SECRET NOTES"}]
    d = doc((TAGS, REL))
    t = tr({TAGS: tags_page("v2.0.0"), REL: KT_resp(200, json.dumps(rel).encode(), JSON)})
    c = collect(t, d)
    assert c.complete and {o["kind"] for o in c.observations} == {"tag", "release"}
    assert "SECRET" not in json.dumps([o["fingerprint"] for o in c.observations]) and all(e.text == "" for e in c.entries)
    assert set(KC.D.entry_key(e) for e in c.entries) == {"url:" + D.canonical_key("https://github.com/example-org/example-repo/releases/tag/v2.0.0")}


def test_kiro_path_never_uses_the_aidlc_client():
    import inspect
    src = inspect.getsource(KC)
    assert "GhApiClient" not in src.replace("The AI-DLC GhApiClient is never used here", "") and "subprocess" not in src


# --------------------------------------------------------------------------------------------- conditional GET

def file_body(text="one"):
    return json.dumps({"path": "CHANGELOG.md", "html_url": "https://github.com/example-org/example-repo/blob/main/CHANGELOG.md",
                       "encoding": "base64", "content": base64.b64encode(text.encode()).decode(),
                       "sha": H(text)[:40]}).encode()


def file_resp(text="one", etag='"e1"', lm="Wed, 09 Dec 2026 00:00:00 GMT"):
    return KT_resp(200, file_body(text), dict(JSON, ETag=etag, **{"Last-Modified": lm}))


def plan_for(d):
    return KC.KF.plan_acquire(SID, d, NOW)


FD = lambda: doc((FILE,))  # noqa: E731


def first_fetch(d, t, **kw):
    return KC.fetch_conditional(plan_for(d), t, FILE, d, NOW, **kw)


def test_conditional_first_fetch_pins_then_304_reuses_cached_body():
    d = FD()
    t = tr({FILE: [file_resp(), KT_resp(304, b"", {"ETag": '"e1"'})]})
    f1 = first_fetch(d, t)
    assert f1.status == 200 and not f1.reused and f1.pin["etag"] == '"e1"' and KP.verify_body(f1.pin, f1.body)
    f2 = first_fetch(d, t, pin=f1.pin, cached_body=f1.body)
    assert f2.reused and f2.body == f1.body
    assert t.requests[1][1] == {"If-None-Match": '"e1"', "If-Modified-Since": "Wed, 09 Dec 2026 00:00:00 GMT"}


def test_conditional_mock_answers_304_by_validator_and_200_when_changed():
    d = FD()
    t = tr({FILE: [file_resp(), file_resp(), file_resp("two", '"e2"', "Thu, 10 Dec 2026 00:00:00 GMT")]}, conditional=True)
    f1 = first_fetch(d, t)
    assert first_fetch(d, t, pin=f1.pin, cached_body=f1.body).reused
    f3 = first_fetch(d, t, pin=f1.pin, cached_body=f1.body)
    assert f3.status == 200 and not f3.reused and f3.pin["content_sha256"] != f1.pin["content_sha256"]


def test_if_modified_since_only_pin():
    d = FD()
    t = tr({FILE: [KT_resp(200, file_body(), dict(JSON, **{"Last-Modified": "Wed, 09 Dec 2026 00:00:00 GMT"})),
                   KT_resp(304, b"", {})]}, conditional=True)
    f1 = first_fetch(d, t)
    assert f1.pin["etag"] is None and f1.pin["last_modified"]
    assert first_fetch(d, t, pin=f1.pin, cached_body=f1.body).reused
    assert list(t.requests[1][1]) == ["If-Modified-Since"]


def _pinned(d):
    t = tr({FILE: file_resp()})
    return first_fetch(d, t)


@pytest.mark.parametrize("case", ["no_pin", "unverified_pin", "other_url", "no_validators", "body_in_304", "etag_mismatch",
                                  "cache_missing", "cache_tampered", "unknown_validator"])
def test_304_is_rejected_unless_consistent_with_a_verified_pin(case):
    d = FD()
    f1 = _pinned(d)
    pin, cache, resp = f1.pin, f1.body, KT_resp(304, b"", {"ETag": '"e1"'})
    code = None
    if case == "no_pin":
        pin, cache, code = None, None, "UNSOLICITED_304"
    elif case == "unverified_pin":
        pin, code = dict(pin, content_sha256="zz"), "PIN_INVALID"
    elif case == "other_url":
        pin, code = dict(pin, url="https://github-api.example/repos/example-org/example-repo/contents/OTHER.md"), "PIN_MISMATCH"
    elif case == "no_validators":
        pin, code = dict(pin, etag=None, last_modified=None), "UNSOLICITED_304"
    elif case == "body_in_304":
        resp, code = KT_resp(304, b"{}", {"ETag": '"e1"'}), "NOT_MODIFIED_WITH_BODY"
    elif case == "etag_mismatch":
        resp, code = KT_resp(304, b"", {"ETag": '"zzz"'}), "PIN_MISMATCH_ON_304"
    elif case == "cache_missing":
        cache, code = None, "CACHED_BODY_MISMATCH"
    elif case == "cache_tampered":
        cache, code = cache + b" ", "CACHED_BODY_MISMATCH"
    elif case == "unknown_validator":
        pin, resp, code = dict(pin, etag=None), KT_resp(304, b"", {"ETag": '"e1"'}), "PIN_MISMATCH_ON_304"
    t = tr({FILE: resp})
    with pytest.raises(KC.CollectError) as e:
        first_fetch(d, t, pin=pin, cached_body=cache)
    assert e.value.code == code


def test_304_through_collect_github_single_document_reuses_cache_and_pagination_is_never_cached():
    d = FD()
    f1 = _pinned(d)
    t = tr({FILE: KT_resp(304, b"", {"ETag": '"e1"'})})
    c = collect(t, d, conditional={FILE: {"pin": f1.pin, "body": f1.body}})
    assert c.complete and c.reused_304 == [FILE] and len(c.entries) == 1 and c.pins[FILE] == f1.pin
    # a mismatched cache does not produce an entry and the collection is not complete
    bad = collect(tr({FILE: KT_resp(304, b"", {"ETag": '"e1"'})}), d, conditional={FILE: {"pin": f1.pin, "body": b"x"}})
    assert not bad.complete and bad.entries == []


def test_collect_fetches_no_conditional_headers_for_paginated_endpoints():
    t = tr(fx_pages(pages(2)))
    collect(t, conditional={TAGS: {"pin": {}, "body": b""}})
    assert all(h == {} for _, h in t.requests)


# ------------------------------------------------------------------------------------------ update detection

def obs_of(*names, commit=None, kind="tag", title=None):
    out = []
    for n in names:
        url = "https://github.com/example-org/example-repo/releases/tag/%s" % n
        e = Entry(SID, "github", title or n, url, url_scope="entry", version=n, text="", has_body=False)
        out.append({"key": D.entry_key(e), "ref": e.ref, "kind": kind, "fingerprint": H("%s|%s" % (n, commit or "c")),
                    "fingerprint_class": "CONTENT" if kind in KC.CONTENT_KINDS else "METADATA",
                    "title_sha256": e.content_sha256, "entry": e})
    return out


def test_new_then_unchanged_means_no_agent_run():
    r1 = KC.detect_updates({}, obs_of("v1.0.0", "v1.1.0"), complete=True)
    assert r1.outcome == "UPDATES" and r1.agents_required and r1.counts[KC.NEW] == 2
    r2 = KC.detect_updates(r1.next_prior, obs_of("v1.0.0", "v1.1.0"), complete=True)
    assert r2.outcome == "NO_UPDATES" and not r2.agents_required and r2.counts[KC.UNCHANGED] == 2


def test_moved_tag_is_content_update_and_release_flag_change_is_metadata_only():
    r1 = KC.detect_updates({}, obs_of("v1.0.0") + obs_of("v1.0.0", kind="release"), complete=True)
    moved = KC.detect_updates(r1.next_prior, obs_of("v1.0.0", commit="other") + obs_of("v1.0.0", kind="release"), complete=True)
    assert [i["status"] for i in moved.items] == [KC.CONTENT_UPDATE] and moved.agents_required
    meta = KC.detect_updates(r1.next_prior, obs_of("v1.0.0") + obs_of("v1.0.0", kind="release", commit="pre"), complete=True)
    assert [i["status"] for i in meta.items] == [KC.METADATA_CHANGED] and meta.outcome == KC.METADATA_CHANGED and not meta.agents_required


def test_duplicate_and_ambiguous_identity():
    o = obs_of("v1.0.0")[0]
    r = KC.detect_updates({}, [o, dict(o)], complete=True)
    assert r.items[0]["status"] == KC.NEW and r.items[0]["duplicate_copies"]
    r2 = KC.detect_updates(r.next_prior, [o, dict(o)], complete=True)
    assert r2.items[0]["status"] == KC.UNCHANGED or r2.items[0]["status"] == KC.DUPLICATE
    clash = dict(o, fingerprint=H("other"))
    r3 = KC.detect_updates(r.next_prior, [o, clash], complete=True)
    assert r3.items[0]["status"] == KC.IDENTITY_AMBIGUOUS and r3.outcome == KC.IDENTITY_AMBIGUOUS and not r3.agents_required
    assert r3.next_prior == r.next_prior  # nothing is learned from an ambiguous key
    r4 = KC.detect_updates({}, [o], complete=True, blocked_refs={o["ref"]})
    assert r4.items[0]["status"] == KC.IDENTITY_AMBIGUOUS and "kiro" not in "".join(r4.next_prior)


def test_incomplete_collection_never_reports_no_updates_and_never_drops_prior_records():
    r1 = KC.detect_updates({}, obs_of("v1.0.0", "v1.1.0"), complete=True)
    r2 = KC.detect_updates(r1.next_prior, obs_of("v1.0.0"), complete=False)
    assert r2.outcome == KC.COLLECTION_INCOMPLETE and not r2.agents_required and set(r2.next_prior) == set(r1.next_prior)
    r3 = KC.detect_updates(r1.next_prior, obs_of("v1.0.0", "v1.1.0", "v1.2.0"), complete=False)
    assert r3.outcome == KC.COLLECTION_INCOMPLETE and r3.agents_required
    with pytest.raises(KC.CollectError):
        KC.detect_updates({}, [], complete="yes")


def test_arrival_order_does_not_change_the_report():
    a, b = obs_of("v1.0.0", "v1.1.0", "v1.2.0"), list(reversed(obs_of("v1.0.0", "v1.1.0", "v1.2.0")))
    ra, rb = KC.detect_updates({}, a, complete=True), KC.detect_updates({}, b, complete=True)
    assert ra.items == rb.items and ra.next_prior == rb.next_prior


def test_end_to_end_collect_detect_rerun():
    t = tr(fx_pages(pages(2)))
    c = collect(t)
    r = KC.detect_updates({}, c.observations, complete=c.complete)
    again = collect(tr(fx_pages(pages(2))))
    r2 = KC.detect_updates(r.next_prior, again.observations, complete=again.complete)
    assert r.outcome == "UPDATES" and r2.outcome == "NO_UPDATES" and not r2.agents_required


# --------------------------------------------------------------------------------------------------- versions

@pytest.mark.parametrize("a,b,exp", [("v1.9.0", "v1.10.0", -1), ("2.0", "2.0.0", 0), ("1.2.3", "1.2.3-rc.1", 1), ("1.2.3-rc.1", "1.2.3", -1),
                                     ("1.2.3-rc.1", "1.2.3-rc.1", 0), ("1.2.3-rc.1", "1.2.3-beta.2", None), ("main", "1.0.0", None),
                                     ("1.0.0", None, None), ("10.0.0", "9.99.99", 1)])
def test_compare_versions_without_string_comparison(a, b, exp):
    assert KC.compare_versions(a, b) == exp


def test_latest_version_keeps_unknown():
    assert KC.latest_version(["v1.9.0", "v1.10.0", "v1.2.0"]) == "v1.10.0"
    assert KC.latest_version(["v1.0.0", "weekly"]) is None
    assert KC.latest_version(["1.0.0-rc.1", "1.0.0-beta.1"]) is None
    assert "v1.9.0" > "v1.10.0"  # a string comparison would get this wrong, which is why it is not used


# ---------------------------------------------------------------------------------------------- identity stability

def gh_entries(names, guid=None, base="https://github.com/example-org/example-repo/releases/tag/"):
    return [Entry(SID, "github", n, base + n, guid=guid and guid + n, url_scope="entry", version=n, text="", has_body=False) for n in names]


def ids(entries, m=None, run="run-aaa", at="2026-12-09"):
    res, recs, new, rep = KI.resolve_and_assign(entries, m, run_id=run, at=at)
    return {(r.members[0].url): r.record_id for r in recs}, new


def test_ids_are_stable_over_arrival_order_and_batches():
    names = ["v1.0.0", "v1.1.0", "v1.2.0"]
    a, ma = ids(gh_entries(names))
    b, _ = ids(gh_entries(list(reversed(names))))
    assert a == b
    s1, m1 = ids(gh_entries(names[:1]))
    s2, m2 = ids(gh_entries(names[:2]), m1, run="run-bbb", at="2026-12-10")
    s3, m3 = ids(gh_entries(names), m2, run="run-ccc", at="2026-12-11")
    assert {k: v for k, v in a.items()} == s3 and all(s2[k] == v for k, v in s1.items()) and all(s3[k] == v for k, v in s2.items())


def test_url_change_with_same_guid_across_batches_is_not_auto_merged_and_the_first_id_is_kept():
    """Existing behaviour (kiro_dedupe REVIEW URL_CHANGED_MISMATCH): the changed URL gets a PROVISIONAL id and a review pair.
    The first published id stays in the map and is never reassigned. Linking the two needs a human SAME decision (stated limit)."""
    base = "https://github.com/example-org/example-repo/releases/tag/"
    first, m1 = ids([Entry(SID, "github", "v1.0.0", base + "v1.0.0", guid="g-1", url_scope="entry", version="v1.0.0", text="")])
    moved = Entry(SID, "github", "v1.0.0", "https://github.com/example-org/renamed-repo/releases/tag/v1.0.0", guid="g-1",
                  url_scope="entry", version="v1.0.0", text="")
    res, recs, m2, rep = KI.resolve_and_assign([moved], m1, run_id="run-bbb", at="2026-12-10")
    (old_id,) = first.values()
    assert old_id in m2["records"] and m2["records"][old_id]["status"] == m1["records"][old_id]["status"]
    assert recs[0].record_id != old_id and rep["review_pairs"] and rep["records"][0]["ambiguous_ids"] == [old_id]
    assert KI.check_transition(m1, m2) == []


def test_guid_added_later_keeps_the_url_identity():
    base = "https://github.com/example-org/example-repo/releases/tag/"
    first, m1 = ids([Entry(SID, "github", "v1.0.0", base + "v1.0.0", url_scope="entry", version="v1.0.0", text="")])
    second, m2 = ids([Entry(SID, "github", "v1.0.0", base + "v1.0.0", guid="g-late", url_scope="entry", version="v1.0.0", text="")],
                     m1, run="run-bbb", at="2026-12-10")
    assert list(first.values()) == list(second.values())


def test_ambiguous_pair_is_queued_not_merged_and_map_corruption_is_refused(tmp_path):
    a = Entry(SID, "github", "Kiro 1.0", "https://example.test/a", guid="g-a", url_scope="entry", version="1.0.0", text="x")
    b = Entry(SID, "github", "Kiro 1.0", "https://example.test/b", guid="g-b", url_scope="entry", version="1.0.0", text="y")
    res, recs, m, rep = KI.resolve_and_assign([a, b], run_id="run-aaa", at="2026-12-09")
    assert len({r.record_id for r in recs}) == 2 or res.queue.blocked_refs()  # never auto merged
    p = tmp_path / "kiro-wp72" / "kiro-identity-map.json"
    KI.save_map(str(p), m)
    p.write_text(p.read_text().replace('"records"', '"recordz"', 1))
    with pytest.raises(KI.IdentityMapError) as e:
        KI.load_map(str(p))
    assert e.value.code.startswith("MAP_")
    tampered = copy.deepcopy(m)
    for r in tampered["records"].values():
        r["first_seen"] = "1999-01-01"
    assert KI.validate_map(tampered)  # the map hash no longer matches


def test_resume_batch_reuses_ids_of_the_stopped_batch():
    pl = pages(2)
    pl[1] = KT_resp(429, b"{}", {"Retry-After": "1"})
    first = collect(tr(fx_pages(pl)))
    s1, m1 = ids(first.entries)
    second = KC.collect_github(SID, tr(fx_pages(pages(2))), doc(), NOW.replace(minute=1), resume=first.resume)
    s2, _ = ids(second.entries, m1, run="run-bbb", at="2026-12-10")
    assert all(s2[k] == v for k, v in s1.items()) and len(s2) == 4


# ------------------------------------------------------------------------------------------------ trace and evidence

def make_trace(complete=True):
    c = collect(tr(fx_pages(pages(1 if complete else 3) if complete else [pages(3)[0], KT_resp(429, b"{}", {"Retry-After": "5"})])))
    rep = KC.detect_updates({}, c.observations, complete=c.complete)
    return KC.build_trace(c, run_id="run-aaa", generated_at=NOW, manifest_sha256="a" * 64, identity_map_sha256="b" * 64, report=rep), c


def test_trace_roundtrip_rerun_and_fields(tmp_path):
    t, c = make_trace()
    p = str(tmp_path / "out" / "trace.json")
    KC.save_trace(p, t)
    assert KC.load_trace(p) == t and KC.save_trace(p, t) == p  # rerun with the same content is accepted
    for k in ("source_id", "requests", "pages", "scope", "complete", "stop_code", "pins", "manifest_sha256", "identity_map_sha256",
              "outcome", "agents_required", "run_id", "data_origin"):
        assert k in t
    other, _ = make_trace(False)
    with pytest.raises(KC.CollectError) as e:
        KC.save_trace(p, dict(other))
    assert e.value.code == "TRACE_EXISTS_DIFFERENT" and KC.load_trace(p) == t


def test_trace_tamper_symlink_and_partial_write_are_refused(tmp_path):
    t, _ = make_trace()
    p = tmp_path / "trace.json"
    KC.save_trace(str(p), t)
    p.write_text(p.read_text().replace('"complete": true', '"complete": false'))
    with pytest.raises(KC.CollectError) as e:
        KC.load_trace(str(p))
    assert e.value.code == "TRACE_SHA256"
    p.write_text(p.read_text()[:40])  # partial write
    with pytest.raises(KC.CollectError) as e:
        KC.load_trace(str(p))
    assert e.value.code == "TRACE_CORRUPT"
    real = tmp_path / "real"
    real.mkdir()
    (tmp_path / "link").symlink_to(real)
    with pytest.raises(KC.CollectError) as e:
        KC.save_trace(str(tmp_path / "link" / "t.json"), t)
    assert e.value.code == "TRACE_PATH_SYMLINK"
    (tmp_path / "flink.json").symlink_to(real / "x.json")
    with pytest.raises(KC.CollectError):
        KC.save_trace(str(tmp_path / "flink.json"), t)
    assert not (real / "x.json").exists()


def test_trace_contradictions_are_refused():
    t, _ = make_trace()
    bad = dict(t, complete=True, stop_code="HTTP_429")
    bad["trace_sha256"] = KC.sha256_text(KC.canonical_json({k: v for k, v in bad.items() if k != "trace_sha256"}))
    assert ("TRACE_COMPLETE_CONTRADICTION", "complete with a stop, a limited scope or a resume record") in KC.verify_trace(bad)
    inc, _ = make_trace(False)
    assert inc["complete"] is False and inc["resume"] and inc["outcome"] == KC.COLLECTION_INCOMPLETE and KC.verify_trace(inc) == []
    liar = dict(inc, outcome="NO_UPDATES")
    liar["trace_sha256"] = KC.sha256_text(KC.canonical_json({k: v for k, v in liar.items() if k != "trace_sha256"}))
    assert ("TRACE_INCOMPLETE_NO_UPDATES", "outcome") in KC.verify_trace(liar)


def test_transport_header_validation_and_hook_are_additive():
    t = tr({TAGS: tags_page("v1")})
    assert t(TAGS).status == 200 and t.requests == [(TAGS, {})]
    with pytest.raises(KT.TransportError):
        t(TAGS, {"If-None-Match": 1})
    with pytest.raises(KT.TransportError):
        KT.synthetic_transport({TAGS: b"[]"}, label="x", hook="no")
    assert KT.SyntheticTransport.__slots__ == ("_fixtures", "_cursor", "_calls", "_label", "__weakref__")
