"""WP4 non-Git pinning and Kiro input manifest. Synthetic bytes only, no network."""
import copy
import socket
from datetime import datetime, timezone

import pytest
from adp import kiro_pinning as KP
from adp import pinning as P
from adp.util import sha256_bytes

T = datetime(2026, 12, 12, 1, 2, 3, tzinfo=timezone.utc)
LM = "Sat, 12 Dec 2026 00:00:00 GMT"
URL = "https://docs.example/changelog"


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)


def pin(body=b"body-1", etag='"v1"', lm=LM, url=URL, sid="syn-page", at=T):
    return KP.pin_response(sid, url, body, at, etag, lm)


def test_pin_fields_and_hash_basis():
    p = pin()
    assert p["content_sha256"] == sha256_bytes(b"body-1") and p["hash_basis"] == "RAW_BODY_BYTES"
    assert p["fetched_at"] == "2026-12-12T01:02:03Z" and p["etag"] == '"v1"' and p["last_modified"] == LM
    assert p["byte_length"] == 6 and KP.verify_pin(p) == []
    assert "body" not in " ".join(p)  # no text field
    assert KP.verify_body(p, b"body-1") and not KP.verify_body(p, b"body-2") and KP.verify_body(p, "body-1")


def test_validators_are_optional_and_pin_compatible_with_existing_non_git_contract():
    p = pin(etag=None, lm=None)
    assert p["etag"] is None and p["last_modified"] is None and KP.conditional_headers(p) == {}
    assert set(KP.to_web_pin(p)) == set(P.NON_GIT_REQUIRED)


@pytest.mark.parametrize("kw", [
    {"url": "http://docs.example/x"}, {"url": "https://u:p@docs.example/x"}, {"url": "https://docs.example/x#frag"},
    {"url": "ftp://docs.example/x"}, {"url": "https://"}, {"at": "2026-12-12"}, {"at": "not a date"},
    {"etag": ""}, {"etag": "a\nb"}, {"etag": "x" * 300}, {"lm": "yesterday"}, {"lm": 5},
])
def test_bad_inputs_refused(kw):
    with pytest.raises(KP.KiroPinError):
        pin(**kw)


def test_only_2xx_and_bytes():
    for status in (304, 404, 500, True):
        with pytest.raises(KP.KiroPinError):
            KP.pin_response("s", URL, b"x", T, http_status=status)
    with pytest.raises(KP.KiroPinError):
        KP.pin_response("s", URL, 5, T)
    with pytest.raises(KP.KiroPinError):
        KP.pin_response("", URL, b"x", T)


def test_conditional_headers():
    assert KP.conditional_headers(pin()) == {"If-None-Match": '"v1"', "If-Modified-Since": LM}
    assert KP.conditional_headers(pin(lm=None)) == {"If-None-Match": '"v1"'}


def test_compare_uses_hash_not_validators():
    a = pin()
    assert KP.compare(a, pin()) == KP.UNCHANGED
    assert KP.compare(a, pin(etag='"v2"')) == KP.VALIDATORS_CHANGED_CONTENT_SAME  # new ETag, same body: not an update
    assert KP.compare(a, pin(body=b"body-2")) == KP.CONTENT_CHANGED_VALIDATORS_SAME  # same ETag, new body: server lies
    assert KP.compare(a, pin(body=b"body-2", etag='"v2"')) == KP.CONTENT_CHANGED
    assert KP.compare(pin(etag=None, lm=None), pin(body=b"other", etag=None, lm=None)) == KP.CONTENT_CHANGED
    with pytest.raises(KP.KiroPinError):
        KP.compare(a, pin(url="https://docs.example/other"))


def test_verify_pin_detects_tampering():
    p = pin()
    for k, v, code in (("content_sha256", "abc", "PIN_HASH"), ("hash_basis", "TEXT", "PIN_HASH_BASIS"), ("url", "http://x/y", "PIN_URL"),
                       ("fetched_at", "2026", "PIN_FETCHED_AT"), ("last_modified", "bogus", "PIN_VALIDATOR")):
        q = copy.deepcopy(p)
        q[k] = v
        assert code in {c for c, _ in KP.verify_pin(q)}
    q = dict(p)
    del q["fetched_at"]
    assert KP.verify_pin(q)[0][0] == "PIN_FIELD_MISSING"
    assert KP.verify_pin({"schema_version": "x"}) and KP.verify_pin("x")


def test_manifest_sorted_hashed_and_verified():
    pins = [pin(sid="b-src"), pin(sid="a-src", url="https://docs.example/z"), pin(sid="a-src")]
    m = KP.build_manifest("kiro", pins, T)
    assert [(p["source_id"], p["url"]) for p in m["inputs"]] == sorted((p["source_id"], p["url"]) for p in pins)
    assert KP.verify_manifest(m) == []
    assert KP.build_manifest("kiro", list(reversed(pins)), T) == m  # order independent


def test_manifest_tamper_and_duplicates():
    m = KP.build_manifest("kiro", [pin(sid="a"), pin(sid="b")], T)
    bad = copy.deepcopy(m)
    bad["inputs"][0]["content_sha256"] = "0" * 64
    codes = {c for c, _ in KP.verify_manifest(bad)}
    assert {"MANIFEST_INPUTS_HASH", "MANIFEST_HASH"} <= codes
    bad = copy.deepcopy(m)
    bad["inputs"].reverse()
    assert "MANIFEST_ORDER" in {c for c, _ in KP.verify_manifest(bad)}
    bad = copy.deepcopy(m)
    bad["extra"] = 1
    assert KP.verify_manifest(bad)[0][0] == "MANIFEST_SCHEMA"
    with pytest.raises(KP.KiroPinError):
        KP.build_manifest("kiro", [pin(), pin(body=b"other")], T)
    with pytest.raises(KP.KiroPinError):
        KP.build_manifest("kiro", [{"schema_version": "x"}], T)


def test_manifest_holds_no_text_or_credentials():
    m = KP.build_manifest("kiro", [pin()], "2026-12-12T00:00:00Z")
    assert set(m) == {"schema_version", "package", "generated_at", "inputs", "inputs_sha256", "manifest_sha256"}
    assert "body" not in repr(m)
