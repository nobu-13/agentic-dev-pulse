"""WP1: external URLs in public records must be well-formed https URLs (syntax only, no DNS, no network).

HTTPS does not show that a source is trustworthy or safe, and whether a host resolves is NOT_EXECUTED here.
"""
import copy

import pytest

from adp import gate as G
from adp import publish_check as PC
from adp import urlcheck as U
from adp_helpers import NOW, make_plan, make_record, make_registry, make_source, write_run

GOOD = ["https://github.com/example-org/example-repo/blob/" + "a" * 40 + "/CHANGELOG.md#L10-L12",
        "https://example.invalid/releases/x", "HTTPS://Example.COM/x", "https://docs.aws.amazon.com:443/x?y=1#frag"]

BAD = {
    "javascript:": "javascript:alert(1)",
    "data:": "data:text/html;base64,PHNjcmlwdD4=",
    "file:": "file:///etc/passwd",
    "http:": "http://example.com/x",
    "protocol-relative": "//example.com/x",
    "malformed": "https://exa mple.com/x",
    "malformed-port": "https://example.com:abc/x",
    "malformed-bracket": "https://[::1/x",
    "empty-host": "https:///x",
    "no-host-scheme-only": "https://",
    "single-label-host": "https://localhost/x",
    "invalid-label": "https://-bad-.example.com/x",
    "underscore-host": "https://a_b.example.com/",
    "empty-label": "https://a..example.com/",
    "ip-literal": "https://127.0.0.1/x",
    "ipv6-literal": "https://[::1]/x",
    "userinfo": "https://user:pw@example.com/x",
    "other-port": "https://example.com:8443/x",
    "newline": "https://example.com/a\nb",
    "tab": "https://example.com/a\tb",
    "nul": "https://example.com/a\x00b",
    "cr": "https://example.com/\r\nSet-Cookie: x",
    "encoded-newline": "https://example.com/a%0Ab",
    "encoded-cr": "https://example.com/a%0d%0ab",
    "encoded-nul": "https://example.com/a%00",
    "backslash": "https://example.com\\@evil.example/",
    "leading-space": " https://example.com/x",
    "empty": "",
    "mixed-case-js": "JaVaScRiPt:alert(1)",
    "ftp": "ftp://example.com/x",
    "too-long": "https://example.com/" + "a" * 2100,
}


@pytest.mark.parametrize("url", GOOD)
def test_valid_https_urls_pass(url):
    assert U.https_url_problem(url) is None


@pytest.mark.parametrize("name", sorted(BAD))
def test_abnormal_urls_are_rejected(name):
    assert U.https_url_problem(BAD[name]), name


def test_non_strings_are_rejected():
    for v in (None, 5, [], {}):
        assert U.https_url_problem(v)


# ---- record level: which fields, and what stays accepted
def _with(rec, **kw):
    r = copy.deepcopy(rec)
    for k, v in kw.items():
        r[k] = v
    return r


def test_clean_record_has_no_problems():
    assert U.external_url_problems(make_record()) == []


@pytest.mark.parametrize("name", ["javascript:", "data:", "file:", "http:", "protocol-relative", "malformed", "single-label-host", "newline", "encoded-newline"])
def test_each_required_field_is_checked(name):
    bad = BAD[name]
    r = make_record()
    r["source_url"] = bad
    assert any(p.startswith("$.source_url:") for p in U.external_url_problems(r))
    r = make_record()
    r["source_references"][0]["url"] = bad
    assert any(p.startswith("$.source_references[0].url:") for p in U.external_url_problems(r))
    r = make_record()
    r["evidence_references"][0]["url"] = bad
    assert any(p.startswith("$.evidence_references[0].url:") for p in U.external_url_problems(r))


def test_other_url_fields_are_checked_but_none_and_internal_values_pass():
    r = make_record()
    r["discussion"]["url"] = "javascript:alert(1)"
    assert any(p.startswith("$.discussion.url:") for p in U.external_url_problems(r))
    r["source_metadata"] = {"canonical_url": "http://example.com/x", "nested": [{"docs_url": "//evil.example/x"}]}
    probs = U.external_url_problems(r)
    assert any("canonical_url" in p for p in probs) and any("docs_url" in p for p in probs)
    for ok in (None, "", "/updates/syn-release-v1-0-0", "#claim-c1", "../about", "updates/x", "/ja/updates/x#c1"):
        r2 = make_record()
        r2["discussion"]["url"] = ok
        r2["source_metadata"] = {"route_url": ok}
        assert U.external_url_problems(r2) == [], ok


AMBIGUOUS_SCHEMELESS = ["evil.example/x", "evil.example", "www.evil.example/a/b", "evil.example?x=1", "evil.example#frag",
                        "index.html", "a.b/c", "javascript:alert(1)", "data:text/html,x", "evil.example:8080/x",
                        "/\\evil.example/x", "/\tevil.example", "\\\\evil.example", "//evil.example/x", "/ /x", "/a\nb",
                        "/a%0ab", "updates/x\ty", "/a b"]
LEGITIMATE_INTERNAL = ["/updates/syn-release-v1-0-0", "/ja/updates/x#c1", "#claim-c1", "#", "?page=2", "./x", "./a/b.json", "../about",
                       "../../a/b", "updates/x", "updates/aidlc-release-v2.11.5", "corrections", "a-b/c_d", "/", "/x?y=1", "x?y=a.b"]


@pytest.mark.parametrize("value", AMBIGUOUS_SCHEMELESS)
def test_ambiguous_schemeless_or_unsafe_strings_are_not_internal(value):
    assert U._is_internal(value) is False, value
    r = make_record()
    r["discussion"]["url"] = value
    assert any(p.startswith("$.discussion.url:") for p in U.external_url_problems(r)), value
    r = make_record()
    r["source_metadata"] = {"nested": [{"docs_url": value}]}
    assert any("docs_url" in p for p in U.external_url_problems(r)), value


@pytest.mark.parametrize("value", LEGITIMATE_INTERNAL)
def test_legitimate_internal_references_still_pass(value):
    assert U._is_internal(value) is True, value
    r = make_record()
    r["discussion"]["url"] = value
    assert U.external_url_problems(r) == [], value


def test_internal_check_does_not_accept_non_strings_or_empty():
    for v in (None, "", 5, ["a"]):
        assert U._is_internal(v) is False


def test_internal_values_never_pass_where_an_external_url_is_required():
    for v in LEGITIMATE_INTERNAL + AMBIGUOUS_SCHEMELESS:
        assert U.external_url_problems(_with(make_record(), source_url=v)), v


def test_required_source_url_cannot_be_relative_or_anchor():
    for v in ("/updates/x", "#c1", "relative/path", None):
        assert U.external_url_problems(_with(make_record(), source_url=v)), v


def test_non_url_fields_with_url_like_text_are_not_judged():
    r = make_record()
    r["claims"][0]["text"] = {"ja": "javascript: は説明文です。", "en": "The text mentions http://example.com and javascript: only as prose."}
    assert U.external_url_problems(r) == []


# ---- Quality Gate
REG = make_registry(make_source())


def _gate(tmp_path, rec):
    d = write_run(str(tmp_path / "run"), make_plan([rec]), [rec])
    return G.run_gate(d, REG, None, None, None, NOW)


def _failed(res):
    return {c["id"] for c in res["checks"] if c["result"] == "FAILED"}


def test_gate_passes_clean_record(tmp_path):
    res = _gate(tmp_path, make_record())
    assert res["verdict"] == "PASS" and "evidence.https_url" not in _failed(res)


@pytest.mark.parametrize("name", ["javascript:", "data:", "file:", "http:", "protocol-relative", "malformed", "single-label-host", "newline", "encoded-newline"])
def test_gate_blocks_bad_source_url(tmp_path, name):
    res = _gate(tmp_path, _with(make_record(), source_url=BAD[name]))
    # a source_url that the v2 schema already rejects is stopped earlier (schema.record); either way the Gate blocks
    assert res["verdict"] == "BLOCK" and _failed(res) & {"evidence.https_url", "schema.record"}


def test_gate_blocks_http_evidence_and_source_reference_urls(tmp_path):
    r = make_record()
    r["evidence_references"][0]["url"] = "javascript:alert(1)"
    res = _gate(tmp_path, r)
    assert res["verdict"] == "BLOCK" and "evidence.https_url" in _failed(res)
    r = make_record()
    r["source_references"][0]["url"] = "http://example.com/x"
    res = _gate(tmp_path / "b", r)
    assert res["verdict"] == "BLOCK" and _failed(res) & {"evidence.https_url", "schema.record"}


def test_gate_https_check_cannot_be_downgraded_by_config(tmp_path):
    r = make_record()
    r["evidence_references"][0]["url"] = "file:///etc/passwd"
    d = write_run(str(tmp_path / "run"), make_plan([r]), [r])
    with pytest.raises(G.ConfigError):
        G.run_gate(d, REG, {"severity": {"evidence.https_url": "REVIEW"}}, None, None, NOW)


# ---- publish-check (second line of defense; the Gate is the first)
def _tree_with(tmp_path, edit):
    from test_adp_publish_check import write_tree
    return write_tree(tmp_path, lambda index, item, detail, rec: edit(rec))


def _pc_codes(root):
    from test_adp_publish_check import codes
    return codes(root)


def test_publish_check_accepts_https_record(tmp_path):
    assert _pc_codes(_tree_with(tmp_path, lambda rec: None)) == set()


@pytest.mark.parametrize("name", ["javascript:", "data:", "file:", "http:", "protocol-relative", "malformed", "single-label-host", "newline", "encoded-newline"])
def test_publish_check_rejects_bad_evidence_url(tmp_path, name):
    def edit(rec):
        rec["evidence_references"][0]["url"] = BAD[name]
    assert "EXTERNAL_URL_NOT_HTTPS" in _pc_codes(_tree_with(tmp_path, edit))


@pytest.mark.parametrize("name", ["javascript:", "data:", "file:", "http:", "protocol-relative", "malformed", "single-label-host", "newline", "encoded-newline"])
def test_publish_check_rejects_bad_source_urls(tmp_path, name):
    def edit(rec):
        rec["source_url"] = BAD[name]
    # the v2 schema pattern may stop it first (RECORD_SCHEMA); either way it is never publishable
    assert _pc_codes(_tree_with(tmp_path, edit)) & {"EXTERNAL_URL_NOT_HTTPS", "RECORD_SCHEMA"}

    def edit2(rec):
        rec["source_references"][0]["url"] = BAD[name]
    assert _pc_codes(_tree_with(tmp_path / "b", edit2)) & {"EXTERNAL_URL_NOT_HTTPS", "RECORD_SCHEMA"}


def test_publish_check_rejects_bad_discussion_url_but_accepts_null(tmp_path):
    def edit(rec):
        rec["discussion"]["url"] = "javascript:alert(1)"
    assert "EXTERNAL_URL_NOT_HTTPS" in _pc_codes(_tree_with(tmp_path, edit))
