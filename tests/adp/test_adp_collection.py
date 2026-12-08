import json
import os

import pytest
from adp import adapters as A
from adp import collection as C
from adp.util import is_inside_git_repo, REPO_ROOT
from adp_helpers import NOW, FakeClient, file_resp, make_registry, make_source, tags_resp

TAGS = "repos/example-org/example-repo/tags"


def ok_adapter(*names):
    return A.GitHubAdapter(FakeClient({TAGS: tags_resp(*names)}))


def err_adapter(status):
    return A.GitHubAdapter(FakeClient({TAGS: A.Response(status)}))


def test_complete_state_and_inventory():
    reg = make_registry(make_source())
    r = C.collect_package(reg, "syn", {"syn-tags": ok_adapter("v1", "v2")}, NOW)
    assert r.state == "COMPLETE" and len(r.candidates) == 2
    assert r.inventory["syn-tags"][0]["update_id"] == "syn-tag-v1"
    assert r.collection_block() == {"status": "COMPLETE", "failures": [], "auxiliary_failures": [], "disabled_sources": []}


def test_all_required_fail_is_collection_failed():
    reg = make_registry(make_source())
    r = C.collect_package(reg, "syn", {"syn-tags": err_adapter(500)}, NOW)
    assert r.state == "COLLECTION_FAILED"
    assert r.collection_block()["failures"][0]["http_status"] == 500


def test_one_required_fails_is_partial():
    ep2 = "repos/example-org/example-repo/releases"
    reg = make_registry(make_source(), make_source(sid="syn-rel", endpoints=[ep2]))
    r = C.collect_package(reg, "syn", {"syn-tags": ok_adapter("v1"), "syn-rel": A.GitHubAdapter(FakeClient({ep2: A.Response(404)}))}, NOW)
    assert r.state == "COLLECTION_PARTIAL" and r.collection_block()["status"] == "COLLECTION_PARTIAL"
    assert len(r.candidates) == 1


def test_auxiliary_failure_does_not_change_state():
    ep2 = "repos/example-org/example-repo/contents/CHANGELOG.md"
    reg = make_registry(make_source(), make_source(sid="syn-files", role="AUXILIARY", endpoints=[ep2]))
    bad = A.GitHubAdapter(FakeClient({ep2: A.Response(500)}))
    r = C.collect_package(reg, "syn", {"syn-tags": ok_adapter("v1"), "syn-files": bad}, NOW)
    assert r.state == "COMPLETE"
    b = r.collection_block()
    assert b["failures"] == [] and b["auxiliary_failures"][0]["source_id"] == "syn-files"


def test_disabled_required_source_is_not_enabled_never_complete():
    reg = make_registry(make_source(enabled=False))
    r = C.collect_package(reg, "syn", {"syn-tags": ok_adapter("v1")}, NOW)
    assert r.state == "NOT_ENABLED" and r.candidates == [] and r.disabled() == ["syn-tags"]
    assert r.outcomes[0].reason == "SOURCE_DISABLED"


def test_disabled_source_is_not_fetched():
    c = FakeClient({TAGS: tags_resp("v1")})
    C.collect_package(make_registry(make_source(enabled=False)), "syn", {"syn-tags": A.GitHubAdapter(c)}, NOW)
    assert c.calls == []


def test_one_disabled_one_ok_required_is_not_complete():
    ep2 = "repos/example-org/example-repo/releases"
    reg = make_registry(make_source(), make_source(sid="syn-rel", endpoints=[ep2], enabled=False))
    r = C.collect_package(reg, "syn", {"syn-tags": ok_adapter("v1")}, NOW)
    assert r.state == "NOT_ENABLED"


def test_no_required_sources_is_not_enabled():
    reg = make_registry(make_source(role="AUXILIARY"))
    assert C.collect_package(reg, "syn", {"syn-tags": ok_adapter("v1")}, NOW).state == "NOT_ENABLED"


def test_missing_adapter_is_a_failure_not_silence():
    r = C.collect_package(make_registry(make_source()), "syn", {}, NOW)
    assert r.state == "COLLECTION_FAILED" and r.collection_block()["failures"][0]["kind"] == "NO_ADAPTER"


def test_403_stops_source_and_is_recorded_without_retry():
    c = FakeClient({TAGS: A.Response(403)})
    r = C.collect_package(make_registry(make_source()), "syn", {"syn-tags": A.GitHubAdapter(c)}, NOW)
    assert r.stopped_sources == ["syn-tags"] and c.calls == [TAGS]
    assert r.collection_block()["failures"][0]["message_code"] == "HTTP_403"


def test_unknown_package():
    with pytest.raises(KeyError):
        C.collect_package(make_registry(make_source()), "nope", {}, NOW)


def test_same_update_in_two_sources_merges_and_flags_unstable_hash():
    a1 = ok_adapter("v1")
    c2 = FakeClient({TAGS: tags_resp("v1")})
    reg2 = make_registry(make_source(), make_source(sid="syn-tags2"))
    r = C.collect_package(reg2, "syn", {"syn-tags": a1, "syn-tags2": A.GitHubAdapter(c2)}, NOW)
    assert len(r.candidates) == 1 and r.candidates[0].source_ids == ["syn-tags", "syn-tags2"] and not r.candidates[0].unstable
    other = A.GitHubAdapter(FakeClient({TAGS: A.Response(200, json.dumps([{"name": "v1", "commit": {"sha": "f" * 40}}]).encode())}))
    r = C.collect_package(reg2, "syn", {"syn-tags": a1, "syn-tags2": other}, NOW)
    assert r.candidates[0].unstable


def test_manual_input_adds_candidates_but_does_not_make_package_complete():
    s = make_source(enabled=False)
    reg = make_registry(s)
    man = A.ManualAdapter([{"url": "https://example.invalid/p", "title": "T", "text": "x", "key": "p"}])
    r = C.collect_package(reg, "syn", {}, NOW, manual={"syn-tags": man})
    assert r.state == "NOT_ENABLED" and r.candidates[0].candidate.origin == "MANUAL"


def test_manual_not_allowed_is_failure():
    s = make_source(enabled=False)
    s["manual_registration"]["allowed"] = False
    r = C.collect_package(make_registry(s), "syn", {}, NOW, manual={"syn-tags": A.ManualAdapter([])})
    assert r.state == "COLLECTION_FAILED"


def test_private_store_outside_repo_and_text_only_there(tmp_path):
    ep = "repos/example-org/example-repo/contents/CHANGELOG.md"
    reg = make_registry(make_source(sid="syn-files", endpoints=[ep]))
    store = C.PrivateStore(str(tmp_path / "private"))
    assert not is_inside_git_repo(store.root)
    r = C.collect_package(reg, "syn", {"syn-files": A.GitHubAdapter(FakeClient({ep: file_resp("CHANGELOG.md", "PRIVATE-BODY-TEXT")}))}, NOW, store=store)
    written = [os.path.join(d, f) for d, _, fs in os.walk(store.root) for f in fs]
    assert len(written) == 1 and open(written[0]).read() == "PRIVATE-BODY-TEXT"
    public = json.dumps([m.candidate.public() for m in r.candidates]) + json.dumps(r.inventory) + json.dumps(r.collection_block())
    assert "PRIVATE-BODY-TEXT" not in public


def test_private_store_refuses_path_inside_repo():
    with pytest.raises(ValueError):
        C.PrivateStore(str(REPO_ROOT / "tmp-private-should-not-exist"))
    assert not (REPO_ROOT / "tmp-private-should-not-exist").exists()


def test_default_private_store_is_temp_and_cleanup():
    st = C.PrivateStore()
    assert not is_inside_git_repo(st.root) and os.path.isdir(st.root)
    st.cleanup()
    assert not os.path.exists(st.root)
