"""Inventory snapshot (WP6). SYNTHETIC responses only: no network."""
import json

import pytest

from adp import adapters as A
from adp import inventory as INV
from adp.util import parse_iso
from adp_helpers import file_resp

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
        if "/contents/" in url:
            return A.Response(404) if self.cl is None else file_resp("CHANGELOG.md", self.cl)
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
    assert len([u for u in f.calls if "/contents/CHANGELOG.md?ref=" in u]) == 4  # 4 distinct non-prerelease commits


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
    s = INV.build_snapshot(Fake(ok_routes(), fail_on="/contents/"), NOW, REPO)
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


# ---------------------------------------------------------------- API-only CHANGELOG path (source registry activation WP3)
def test_changelog_is_read_through_the_contents_api_at_the_pinned_commit_and_nothing_else():
    f = Fake(ok_routes())
    INV.build_snapshot(f, NOW, REPO)
    reads = [u for u in f.calls if "/contents/" in u]
    assert reads and all(u.startswith("https://api.github.com/repos/o/r/contents/CHANGELOG.md?ref=" + "0" * 39) for u in reads)
    assert not any("raw.githubusercontent" in u or "README" in u for u in f.calls)
    assert INV.ALLOWED_HOSTS == ("api.github.com",) and not hasattr(INV, "RAW")


def test_fetcher_refuses_raw_githubusercontent():
    with pytest.raises(A.AdapterError):
        INV.UrllibFetch()("https://raw.githubusercontent.com/o/r/%s/CHANGELOG.md" % C(1))


def test_blob_sha_mismatch_fails_closed_and_is_incomplete():
    class Bad(Fake):
        def __call__(self, url):
            if "/contents/" in url:
                self.calls.append(url)
                return file_resp("CHANGELOG.md", self.cl, sha="f" * 40)
            return super().__call__(url)
    s = INV.build_snapshot(Bad(ok_routes()), NOW, REPO)
    assert s["status"] == "INCOMPLETE" and any("blob SHA" in p for p in s["problems"])
    assert all(v["changelog"]["state"] != "SECTION_FOUND" for v in s["versions"])
    assert s["counts"]["analyzable"] == 0


def test_response_for_another_path_or_without_sha_is_rejected():
    for mutate in (lambda d: d.update(path="README.md"), lambda d: d.pop("sha"), lambda d: d.update(encoding="none")):
        class Odd(Fake):
            def __call__(self, url, _m=mutate):
                if "/contents/" in url:
                    r = file_resp("CHANGELOG.md", self.cl)
                    d = json.loads(r.body)
                    _m(d)
                    return A.Response(200, json.dumps(d).encode())
                return super().__call__(url)
        s = INV.build_snapshot(Odd(ok_routes()), NOW, REPO)
        assert s["status"] == "INCOMPLETE" and s["counts"]["analyzable"] == 0


def test_http_403_stops_all_further_requests_and_records_the_resume_time():
    r = ok_routes()
    r[("tags", True)] = A.Response(403, b"", {"retry-after": "120"})
    f = Fake(r)
    s = INV.build_snapshot(f, NOW, REPO)
    n403 = f.calls.index(next(u for u in f.calls if "tags" in u and "page=2" in u))
    assert len(f.calls) == n403 + 1  # nothing was requested after the 403 (no CHANGELOG read either)
    assert s["status"] == "INCOMPLETE" and s["rate_limit_stop"]["status"] == 403
    assert s["rate_limit_stop"]["resume_at"] == "2026-12-01T00:02:00Z" and s["rate_limit_stop"]["resume_source"] == "retry-after"
    assert any("resume at 2026-12-01T00:02:00Z" in p for p in s["problems"])


def test_http_429_during_changelog_reads_stops_with_x_ratelimit_reset():
    reset = int(NOW.timestamp()) + 900

    class Limited(Fake):
        def __call__(self, url):
            if "/contents/" in url:
                self.calls.append(url)
                return A.Response(429, b"", {"x-ratelimit-reset": str(reset)})
            return super().__call__(url)
    f = Limited(ok_routes())
    s = INV.build_snapshot(f, NOW, REPO)
    assert len([u for u in f.calls if "/contents/" in u]) == 1  # the first 429 ends the run's requests
    assert s["status"] == "INCOMPLETE" and s["rate_limit_stop"]["resume_source"] == "x-ratelimit-reset"
    assert s["rate_limit_stop"]["resume_at"] == "2026-12-01T00:15:00Z"
    assert s["counts"]["analyzable"] == 0  # incomplete is never read as "no changes"


def test_unknown_resume_time_is_recorded_as_unknown_not_guessed():
    r = ok_routes()
    r[("releases", False)] = A.Response(429, b"", {})
    s = INV.build_snapshot(Fake(r), NOW, REPO)
    assert s["rate_limit_stop"]["resume_at"] is None and s["rate_limit_stop"]["resume_source"] == "UNKNOWN" and s["status"] == "INCOMPLETE"


def test_snapshot_reports_no_readme_and_no_body_use_and_no_stop_when_clean():
    s = INV.build_snapshot(Fake(ok_routes()), NOW, REPO)
    assert s["readme_used"] is False and s["release_notes_body_used"] is False and s["rate_limit_stop"] is None and s["status"] == "COMPLETE"
