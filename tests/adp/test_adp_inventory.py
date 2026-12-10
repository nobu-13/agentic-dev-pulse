"""Inventory snapshot (WP6). SYNTHETIC responses only: no network."""
import json

import pytest

from adp import adapters as A
from adp import inventory as INV
from adp.util import parse_iso

NOW = parse_iso("2026-12-01T00:00:00Z")
C = lambda n: ("%040x" % n)
REPO = "o/r"


def page(items, nxt=None, extra=None, name="releases"):
    h = {"link": '<https://api.github.com/repositories/1/%s?per_page=100&page=%d>; rel="next"' % (name, nxt)} if nxt else {}
    h.update(extra or {})
    return A.Response(200, json.dumps(items).encode(), h)


def rel(tag, pre=False, draft=False):
    return {"tag_name": tag, "prerelease": pre, "draft": draft, "published_at": "2026-01-01T00:00:00Z", "html_url": "https://x/" + tag,
            "body": "RELEASE NOTES BODY MUST NOT BE STORED"}


def tg(name, n):
    return {"name": name, "commit": {"sha": C(n)}}


CHANGELOG = "# Changelog\n\n## [1.1.0]\n### Added\n- a\n- b\n- c\n\n## [1.0.0]\n- first\n\n## [0.9.0]\n### BREAKING\n- x\n"


class Fake:
    def __init__(self, routes, changelog=CHANGELOG, fail_on=None):
        self.routes, self.calls, self.cl, self.fail_on = routes, [], changelog, fail_on

    def __call__(self, url):
        self.calls.append(url)
        if self.fail_on and self.fail_on in url:
            raise A.AdapterError("NETWORK", "FETCH_FAILED")
        if "raw.githubusercontent" in url:
            return A.Response(404) if self.cl is None else A.Response(200, self.cl.encode())
        key = ("releases" if "/releases" in url else "tags", "page=2" in url)
        r = self.routes[key]
        return r(url) if callable(r) else r


def routes(rp1, rp2=None, tp1=None, tp2=None):
    return {("releases", False): rp1, ("releases", True): rp2, ("tags", False): tp1, ("tags", True): tp2}


def ok_routes():
    return routes(page([rel("v1.1.0"), rel("v1.1.1-preview.1", pre=True)], nxt=2), page([rel("v1.0.0")]),
                  page([tg("v1.1.0", 1), tg("v1.1.1-preview.1", 2)], nxt=2, name="tags"), page([tg("v1.0.0", 3), tg("v0.9.0", 4), tg("v0.8.0", 5)]))


def by(snap):
    return {v["version"]: v for v in snap["versions"]}


def test_all_pages_are_read_and_complete():
    f = Fake(ok_routes())
    s = INV.build_snapshot(f, NOW, REPO)
    assert s["status"] == "COMPLETE" and s["problems"] == []
    assert s["counts"]["total_releases"] == 3 and s["counts"]["total_tags"] == 5
    assert sum("page=2" in u for u in f.calls) == 2


def test_classification_counts_and_report():
    s = INV.build_snapshot(Fake(ok_routes()), NOW, REPO)
    v = by(s)
    assert v["v1.1.0"]["classification"] == "FORMAL_RELEASE" and v["v1.1.1-preview.1"]["classification"] == "PRERELEASE"
    assert v["v0.9.0"]["classification"] == "TAG_ONLY_FORMAL_CANDIDATE" and v["v0.9.0"]["published_at"] is None
    assert v["v0.9.0"]["published_at_source"] == "UNKNOWN"
    c = s["counts"]
    assert (c["formal"], c["prerelease"], c["tag_only_formal_candidates"]) == (2, 1, 2)
    assert c["latest_formal_version"] == "v1.1.0" and c["oldest_obtainable_version"] == "v0.8.0"
    assert c["analyzable"] == 3 and c["metadata_only"] == 1 and c["without_changelog"] == 1  # v0.8.0 has no section
    rep = INV.render_report(s)
    for label in ("Total releases", "Total tags", "Formal releases", "Prereleases", "Tag-only formal candidates", "Analyzable", "Metadata-only",
                  "Unobtainable", "Latest formal version", "Oldest obtainable version"):
        assert label in rep


def test_release_body_is_never_stored():
    s = INV.build_snapshot(Fake(ok_routes()), NOW, REPO)
    assert "RELEASE NOTES BODY" not in json.dumps(s) and s["release_notes_body_used"] is False


def test_prerelease_changelog_is_not_read():
    f = Fake(ok_routes())
    s = INV.build_snapshot(f, NOW, REPO)
    assert by(s)["v1.1.1-preview.1"]["changelog"]["state"] == "NOT_CHECKED"
    assert len([u for u in f.calls if "raw.githubusercontent" in u]) == 4  # 4 distinct non-prerelease commits


def test_tag_without_name_formality_is_unknown_not_guessed():
    s = INV.build_snapshot(Fake(routes(page([]), tp1=page([tg("nightly", 7)]))), NOW, REPO)
    assert by(s)["nightly"]["classification"] == "TAG_ONLY_UNKNOWN"
    assert s["counts"]["tag_only_formal_candidates"] == 0


def test_release_without_tag_and_draft_are_unobtainable():
    s = INV.build_snapshot(Fake(routes(page([rel("v3.0.0"), rel("v3.1.0", draft=True)]), tp1=page([]))), NOW, REPO)
    v = by(s)
    assert v["v3.0.0"]["access"] == "UNOBTAINABLE" and v["v3.1.0"]["classification"] == "DRAFT"
    assert s["counts"]["unobtainable"] == 2 and s["counts"]["draft"] == 1


def test_duplicate_versions_are_flagged():
    s = INV.build_snapshot(Fake(routes(page([]), tp1=page([tg("v1.0.0", 1), tg("1.0.0", 1)]))), NOW, REPO)
    assert by(s)["v1.0.0"]["duplicate_of"] == ["1.0.0"] and s["counts"]["duplicate_version_groups"] == 1


def test_missing_changelog_is_metadata_only():
    s = INV.build_snapshot(Fake(routes(page([rel("v1.0.0")]), tp1=page([tg("v1.0.0", 1)])), changelog=None), NOW, REPO)
    assert by(s)["v1.0.0"]["changelog"]["state"] == "ABSENT" and s["counts"]["metadata_only"] == 1 and s["status"] == "COMPLETE"


def test_mid_pagination_http_failure_is_incomplete():
    r = ok_routes()
    r[("tags", True)] = A.Response(500)
    s = INV.build_snapshot(Fake(r), NOW, REPO)
    assert s["status"] == "INCOMPLETE" and any("tags" in p and "500" in p for p in s["problems"])


def test_mid_pagination_network_failure_is_incomplete():
    s = INV.build_snapshot(Fake(ok_routes(), fail_on="releases?per_page=100&page=2"), NOW, REPO)
    assert s["status"] == "INCOMPLETE"


def test_page_cap_is_incomplete():
    s = INV.build_snapshot(Fake(ok_routes()), NOW, REPO, max_pages=1)
    assert s["status"] == "INCOMPLETE" and any("page cap" in p for p in s["problems"])


def test_rate_limit_exhaustion_is_incomplete():
    r = ok_routes()
    r[("tags", False)] = page([tg("v1.1.0", 1)], nxt=2, extra={"x-ratelimit-remaining": "0"}, name="tags")
    assert INV.build_snapshot(Fake(r), NOW, REPO)["status"] == "INCOMPLETE"


def test_changelog_fetch_failure_is_incomplete():
    s = INV.build_snapshot(Fake(ok_routes(), fail_on="raw.githubusercontent"), NOW, REPO)
    assert s["status"] == "INCOMPLETE"


def test_foreign_next_link_is_incomplete():
    r = ok_routes()
    r[("releases", False)] = A.Response(200, b"[]", {"link": '<https://evil.example/x?page=2>; rel="next"'})
    assert INV.build_snapshot(Fake(r), NOW, REPO)["status"] == "INCOMPLETE"


def test_fetcher_refuses_other_hosts_and_http():
    for u in ("http://api.github.com/x", "https://example.com/x"):
        with pytest.raises(A.AdapterError):
            INV.UrllibFetch()(u)


def test_section_facts():
    f = INV.section_facts(CHANGELOG, "1.1.0")
    assert f["feature_bullets"] == 3 and not f["breaking_marker"]
    assert INV.section_facts(CHANGELOG, "0.9.0")["breaking_marker"] is True
    assert INV.section_facts(CHANGELOG, "9.9.9") is None
