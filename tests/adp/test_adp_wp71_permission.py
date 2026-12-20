"""WP7.1-B Permission Gate and transport boundary. Synthetic registries and synthetic transports only, no network.

Each refusal is exercised at the real call site (FeedAdapter.fetch, HtmlAdapter.fetch, github_entries, kiro_analysis.build_input,
kiro_analysis.render, kiro_view.build_view), not only at permission_gate. The WP4 permit test hook is NOT imported here, so the
real gate decides every scope evaluation in this module.
"""
import ast
import copy
import functools
import json
import os
import pickle
import socket
import subprocess
import sys
from types import MappingProxyType

import pytest
from adp import adapters as A
from adp import kiro_analysis as KA
from adp import kiro_feed as KF
from adp import kiro_html as KH
from adp import kiro_scope as KS
from adp import kiro_transport as KT
from adp import kiro_view as KV
from adp import permission_gate as PG
from adp.registry import Registry
from adp.util import REPO_ROOT
from adp_helpers import NOW, tags_resp, KIRO_DEV_ENABLED
from kiro_synth_registry import synthetic_source
from test_adp_permission_gate import reg_doc
from test_adp_wp4_scope import declaration, report
from test_adp_wp7_view import make_entries

SRC = os.path.join(str(REPO_ROOT), "src")
FEED_EP = "https://feed.example/kiro-synthetic.xml"
PAGE_EP = "https://docs.example/kiro-synthetic/changelog"
GH_EP = "repos/example-org/example-repo-0/tags"
RSS = (b'<rss version="2.0"><channel><item><title>Synthetic one</title><link>https://feed.example/p/1</link>'
       b'<pubDate>Mon, 02 Mar 2026 00:00:00 GMT</pubDate></item></channel></rss>')
HTML = b"<article id='a1'><h2>Synthetic entry</h2><time datetime='2026-03-01'></time><p>Body.</p></article>"
TEXT = "Kiro introduces a new spec feature for teams. The release is in preview."
REAL_KIRO = Registry.load().sources(package_id="kiro")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def deny(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", deny)
    monkeypatch.setattr(socket, "create_connection", deny)
    monkeypatch.setattr(socket, "getaddrinfo", deny)


def source(sid, stages=PG.STAGES, endpoints=None):
    # collection-first: leaving ACQUIRE out of `stages` means a known ACQUIRE prohibition here (old: no ACQUIRE evidence record)
    s = synthetic_source(sid, stages, prohibit_acquire=PG.STAGE_ACQUIRE not in stages)
    if endpoints is not None:
        s["endpoints"] = list(endpoints)
    return s


def feed_doc(stages=PG.STAGES, sid="syn-feed", endpoints=(FEED_EP,)):
    return reg_doc(source(sid, stages, endpoints))


def transport(**extra):
    fx = {FEED_EP: RSS, PAGE_EP: HTML, GH_EP: tags_resp("v1.0.0")}
    fx.update(extra)
    return KT.synthetic_transport(fx, label="wp71")


def without(*missing):
    return tuple(s for s in PG.STAGES if s not in missing)


def entries_for(sid):
    """WP7 synthetic entries with every source reference moved to `sid`."""
    out = copy.deepcopy(make_entries())
    for e in out:
        for a in e["analysis"]["anchors"]:
            a["source_id"] = sid
        for s in e["bundle"]["sources"]:
            s["source_id"] = sid
    return out


def view(registry, entries=None):
    reg_for_scope = Registry(reg_doc(source("syn-tags")), now=NOW)  # real gate, synthetic registry: the scope is valid
    decl = declaration()
    ev = KS.evaluate_scope(decl, report(), reg_for_scope, NOW)
    assert ev["scope_state"] == KS.PARTIAL_SCOPE_DECLARED
    return KV.build_view(ev, decl, make_entries() if entries is None else entries, registry, now=NOW)


def refused(exc_info, prefix="GATE_"):
    e = exc_info.value
    assert e.kind == "SOURCE_NOT_ALLOWED" and e.message_code.startswith(prefix), (e.kind, e.message_code)
    return e.message_code


# ------------------------------------------------------------------------------------------------ positive controls
def test_fully_permitted_synthetic_sources_work_at_every_call_site():
    t = transport()
    assert [e.title for e in KF.FeedAdapter(t).fetch("syn-feed", feed_doc(), NOW)] == ["Synthetic one"]
    assert [e.title for e in KH.HtmlAdapter(t).fetch("syn-page", feed_doc(sid="syn-page", endpoints=[PAGE_EP]), NOW)] == ["Synthetic entry"]
    gh = reg_doc(source("syn-tags"))
    assert [e.version for e in KH.github_entries({"source_id": "syn-tags"}, t, gh, NOW)] == ["v1.0.0"]
    assert t.calls[:2] == [FEED_EP, PAGE_EP] and [c.split("?")[0] for c in t.calls[2:]] == [GH_EP]
    reg = Registry(reg_doc(source("syn-tags")), now=NOW)
    b = KA.build_input("b1", [{"source_id": "syn-tags", "text": TEXT}], reg, NOW)
    assert b["sources"][0]["source_id"] == "syn-tags"
    doc = make_entries()[0]["analysis"]
    assert KA.render(doc, "en", reg, NOW)["language"] == "en"
    assert view(reg)["items"]


# ------------------------------------------------------------------------------------------------ each stage un-approved
def test_acquire_unapproved_is_refused_at_all_acquisition_call_sites():
    t = transport()
    stages = without(PG.STAGE_ACQUIRE)
    for call in (lambda: KF.FeedAdapter(t).fetch("syn-feed", feed_doc(stages), NOW),
                 lambda: KH.HtmlAdapter(t).fetch("syn-feed", feed_doc(stages), NOW),
                 lambda: KH.github_entries({"source_id": "syn-tags"}, t, reg_doc(source("syn-tags", stages)), NOW)):
        with pytest.raises(A.AdapterError) as e:
            call()
        assert refused(e) in ("GATE_EVIDENCE_MISSING", "GATE_STATE_UNCONFIRMED", "GATE_KNOWN_PROHIBITION")  # ACQUIRE is a known prohibition (was: no evidence record)
    assert t.calls == []


def test_process_unapproved_is_refused_by_build_input_and_build_view():
    reg = Registry(reg_doc(source("syn-tags", without(PG.STAGE_PROCESS))), now=NOW)
    with pytest.raises(KA.AnalysisError, match="PROCESS_NOT_PERMITTED"):
        KA.build_input("b1", [{"source_id": "syn-tags", "text": TEXT}], reg, NOW)
    with pytest.raises(KV.ViewError, match="PROCESS_NOT_PERMITTED"):
        view(reg)


def test_publish_unapproved_is_refused_by_build_view():
    reg = Registry(reg_doc(source("syn-tags", without(PG.STAGE_PUBLISH))), now=NOW)
    with pytest.raises(KV.ViewError, match="PUBLISH_NOT_PERMITTED"):
        view(reg)


def test_redistribute_unapproved_is_refused_by_render_and_build_view():
    reg = Registry(reg_doc(source("syn-tags", without(PG.STAGE_REDISTRIBUTE))), now=NOW)
    doc = make_entries()[0]["analysis"]
    assert doc["anchors"], "the quote path must be exercised"
    for lang in ("en", "ja"):
        with pytest.raises(KA.AnalysisError, match="REDISTRIBUTE_NOT_PERMITTED"):
            KA.render(doc, lang, reg, NOW)
    with pytest.raises(KV.ViewError, match="REDISTRIBUTE_NOT_PERMITTED"):
        view(reg)


def test_all_ten_real_kiro_sources_are_refused_at_every_stage_and_call_site():
    assert len(REAL_KIRO) == 14  # + the four WP9 kiro.dev .md index sources
    real_reg = Registry.load()
    t = transport()
    for s in REAL_KIRO:
        sid = s["source_id"]
        crew = s["enabled"]  # kiro-crew-git-tags and kiro-crew-git-files, enabled by the owner on 2026-12-19; every other source is disabled
        assert crew is (sid in ("kiro-crew-git-files", "kiro-crew-git-tags") or sid in KIRO_DEV_ENABLED)  # + the WP9 kiro.dev collection targets (allowed, never granted)
        for stage in PG.STAGES:
            for reg in (None, real_reg):
                d = PG.permit(sid, stage, reg)
                if crew and stage != "REDISTRIBUTE":
                    assert d.allowed and d.state == "UNCONFIRMED" and d.code == PG.COLLECTABLE_CODE  # allowed, never a recorded grant
                else:
                    assert not d
        for reg in (None, real_reg):
            if crew:
                with pytest.raises(KA.AnalysisError, match="REDISTRIBUTE_NOT_PERMITTED"):  # redistribution stays unconfirmed
                    KA.render(copy.deepcopy(make_entries()[0]["analysis"]) | {"anchors": [dict(a, source_id=sid) for a in make_entries()[0]["analysis"]["anchors"]]}, "en", reg)
                continue
            for call in (lambda: KF.FeedAdapter(t).fetch(sid, reg), lambda: KH.HtmlAdapter(t).fetch(sid, reg),
                         lambda: KH.github_entries(s, t, reg), lambda: KF.plan_acquire(sid, reg)):
                with pytest.raises(A.AdapterError) as e:
                    call()
                refused(e)
            with pytest.raises(KA.AnalysisError, match="PROCESS_NOT_PERMITTED"):
                KA.build_input("b1", [{"source_id": sid, "text": TEXT}], reg)
            doc = copy.deepcopy(make_entries()[0]["analysis"])
            for a in doc["anchors"]:
                a["source_id"] = sid
            with pytest.raises(KA.AnalysisError, match="REDISTRIBUTE_NOT_PERMITTED"):
                KA.render(doc, "en", reg)
            with pytest.raises(KV.ViewError, match="PROCESS_NOT_PERMITTED"):
                view(reg, entries_for(sid))
    assert t.calls == []


# ------------------------------------------------------------------------------------------------ malformed permission records
def _set(path, value):
    def f(s):
        cur = s
        for k in path[:-1]:
            cur = cur[k]
        cur[path[-1]] = value
    return f


def _del(path):
    def f(s):
        cur = s
        for k in path[:-1]:
            cur = cur[k]
        del cur[path[-1]]
    return f


MALFORMED = {
    "evidence_record_missing_fields": lambda st: _del(("permission_evidence", st, "scope")),
    "evidence_basis_wrong_type": lambda st: _set(("permission_evidence", st, "basis"), "WRITTEN_PERMISSION"),
    "evidence_revoked_wrong_type": lambda st: _set(("permission_evidence", st, "revoked"), "no"),
    "evidence_not_an_object": lambda st: _set(("permission_evidence", st), ["WRITTEN_PERMISSION"]),
    "evidence_missing": lambda st: _del(("permission_evidence", st)),
    "permission_evidence_wrong_type": lambda st: _set(("permission_evidence",), "all good"),
    "unknown_state": lambda st: _set((PG.STAGE_PERMISSION_KEY[st], "state"), "MAYBE"),
    "expired": lambda st: (lambda s: (_set(("permission_evidence", st, "confirmed_at"), "2025-01-01")(s),
                                      _set(("permission_evidence", st, "expires_at"), "2025-12-31")(s))),
    "stale_confirmation": lambda st: (lambda s: (_set(("permission_evidence", st, "confirmed_at"), "2025-01-01")(s),
                                                 _set(("permission_evidence", st, "expires_at"), "2025-12-31")(s),
                                                 _set(("permission_evidence", st, "basis"), ["HUMAN_DECISION"])(s))),
    "expiry_missing": lambda st: _set(("permission_evidence", st, "expires_at"), None),
    "confirmed_in_future": lambda st: _set(("permission_evidence", st, "confirmed_at"), "2099-01-01"),
    "revoked": lambda st: (lambda s: (_set(("permission_evidence", st, "revoked"), True)(s),
                                      _set(("permission_evidence", st, "revoked_at"), "2026-12-05")(s))),
    "out_of_scope": lambda st: _set(("permission_evidence", st, "scope"), [s for s in PG.STAGES if s != st]),
    "human_decision_only": lambda st: _set(("permission_evidence", st, "basis"), ["HUMAN_DECISION"]),
}


def malformed_source(sid, stage, case, endpoints=None):
    s = source(sid, PG.STAGES, endpoints)
    MALFORMED[case](stage)(s)
    return s


def as_registry(s):
    """A Registry object when the record still validates, else the document (the gate then reports REGISTRY_INVALID)."""
    d = reg_doc(s)
    try:
        return Registry(d, now=NOW)
    except ValueError:
        return d


# Collection-first (WP8a). These records only mean that no valid permission is on record. For ACQUIRE, PROCESS and PUBLISH that is not a
# stop reason: the gate answers COLLECTABLE_PERMISSION_UNCONFIRMED (allowed, never a grant). REDISTRIBUTE still refuses them all.
# A3: "expired" (a permitting-basis grant whose period lapsed) was an absence case and is now refused like the other known restrictions
# (old: allowed as UNCONFIRMED -> new: EVIDENCE_EXPIRED, mapping in docs/design/phase-2/integration/test-contract-mapping.md);
# "stale_confirmation" (expired, no permitting basis) takes its place as the absence case.
ABSENCE_CASES = frozenset({"evidence_missing", "stale_confirmation", "expiry_missing", "confirmed_in_future", "human_decision_only"})


@pytest.mark.parametrize("case", sorted(MALFORMED))
def test_malformed_acquire_record_is_refused_by_the_adapters(case):
    t = transport()
    s = malformed_source("syn-feed", PG.STAGE_ACQUIRE, case, [FEED_EP])
    if case in ABSENCE_CASES:  # old: refused; new: allowed without a grant (mapping in docs/design/phase-2/collection-policy.md)
        d = PG.permit("syn-feed", PG.STAGE_ACQUIRE, as_registry(s), NOW)
        assert d.allowed and d.code == PG.COLLECTABLE_CODE and d.state == "UNCONFIRMED"
        assert [e.title for e in KF.FeedAdapter(t).fetch("syn-feed", as_registry(s), NOW)] == ["Synthetic one"]
        return
    for call in (lambda: KF.FeedAdapter(t).fetch("syn-feed", as_registry(s), NOW),
                 lambda: KH.HtmlAdapter(t).fetch("syn-feed", as_registry(s), NOW),
                 lambda: KH.github_entries({"source_id": "syn-feed"}, t, as_registry(s), NOW)):
        with pytest.raises(A.AdapterError) as e:
            call()
        refused(e)
    assert t.calls == []


@pytest.mark.parametrize("case", sorted(MALFORMED))
@pytest.mark.parametrize("stage", [PG.STAGE_PROCESS, PG.STAGE_PUBLISH, PG.STAGE_REDISTRIBUTE])
def test_malformed_later_stage_record_is_refused_by_analysis_and_view(case, stage):
    reg = as_registry(malformed_source("syn-tags", stage, case))
    if case in ABSENCE_CASES and stage != PG.STAGE_REDISTRIBUTE:  # old: refused; new: allowed without a grant
        d = PG.permit("syn-tags", stage, reg, NOW)
        assert d.allowed and d.code == PG.COLLECTABLE_CODE and d.state == "UNCONFIRMED"
        if stage == PG.STAGE_PROCESS:
            assert KA.build_input("b1", [{"source_id": "syn-tags", "text": TEXT}], reg, NOW)["sources"]
        assert view(reg)["items"]
        return
    if stage == PG.STAGE_PROCESS:
        with pytest.raises(KA.AnalysisError, match="PROCESS_NOT_PERMITTED"):
            KA.build_input("b1", [{"source_id": "syn-tags", "text": TEXT}], reg, NOW)
    if stage == PG.STAGE_REDISTRIBUTE:
        with pytest.raises(KA.AnalysisError, match="REDISTRIBUTE_NOT_PERMITTED"):
            KA.render(make_entries()[0]["analysis"], "en", reg, NOW)
    with pytest.raises(KV.ViewError, match="_NOT_PERMITTED"):
        view(reg)


# ------------------------------------------------------------------------------------------------ registry swap / mutation / target change
def test_registry_replaced_after_decision_is_refused():
    t = transport()
    d = feed_doc()
    plan = KF.plan_acquire("syn-feed", d, NOW)
    twin = copy.deepcopy(d)  # identical content, different object
    with pytest.raises(A.AdapterError) as e:
        KF.request(plan, t, FEED_EP, twin, NOW)
    assert refused(e, "") == "REGISTRY_REPLACED"
    with pytest.raises(A.AdapterError) as e:
        KF.request(plan, t, FEED_EP, Registry(d, now=NOW), NOW)
    assert refused(e, "") == "REGISTRY_REPLACED"
    assert t.calls == []
    assert KF.request(plan, t, FEED_EP, d, NOW).status == 200 and t.calls == [FEED_EP]


@pytest.mark.parametrize("kind", ["dict", "registry"])
def test_registry_mutated_after_decision_is_refused(kind):
    t = transport(**{"https://feed.example/added.xml": RSS})
    d = feed_doc()
    reg = d if kind == "dict" else Registry(d, now=NOW)
    plan = KF.plan_acquire("syn-feed", reg, NOW)
    rec = (d["sources"][0] if kind == "dict" else reg.get("syn-feed"))
    rec["endpoints"].append("https://feed.example/added.xml")  # target set changed after the decision
    for url in (FEED_EP, "https://feed.example/added.xml"):
        with pytest.raises(A.AdapterError) as e:
            KF.request(plan, t, url, reg, NOW)
        assert refused(e, "") in ("REGISTRY_CHANGED", "TARGET_NOT_IN_ENDPOINTS")
    rec["endpoints"].pop()
    assert KF.request(plan, t, FEED_EP, reg, NOW).status == 200  # restored record: same fingerprint again
    rec["permission_evidence"]["ACQUIRE"].update(revoked=True, revoked_at="2026-12-08")  # permission withdrawn after the decision
    with pytest.raises(A.AdapterError) as e:
        KF.request(plan, t, FEED_EP, reg, NOW)
    assert refused(e) == "GATE_EVIDENCE_REVOKED"
    assert t.calls == [FEED_EP]


def test_plan_snapshot_does_not_follow_later_registry_edits():
    d = feed_doc()
    plan = KF.plan_acquire("syn-feed", d, NOW)
    d["sources"][0]["endpoints"][0] = "https://feed.example/elsewhere.xml"
    assert plan.endpoints == (FEED_EP,)
    src = plan.source
    src["endpoints"].append("https://feed.example/injected.xml")
    assert plan.source["endpoints"] == [FEED_EP]
    with pytest.raises(AttributeError):
        plan.endpoints = ("https://feed.example/injected.xml",)
    with pytest.raises(TypeError):
        plan._v["endpoints"] = ("https://feed.example/injected.xml",)


def test_target_not_in_registered_endpoints_is_refused_before_the_transport():
    t = transport(**{"https://feed.example/other.xml": RSS})
    d = feed_doc()
    plan = KF.plan_acquire("syn-feed", d, NOW)
    for url in ("https://feed.example/other.xml", FEED_EP + "#x", FEED_EP + "?a=1", None, GH_EP):
        with pytest.raises(A.AdapterError) as e:
            KF.request(plan, t, url, d, NOW)
        assert refused(e, "") == "TARGET_NOT_IN_ENDPOINTS"
    assert t.calls == []


def test_forged_plans_are_refused():
    t = transport()
    d = feed_doc()
    with pytest.raises(A.AdapterError) as e:
        KF.AcquirePlan(object(), source_id="syn-feed", endpoints=(FEED_EP,), registry=d)
    assert e.value.message_code == "PLAN_NOT_ISSUED"
    blank = KF.AcquirePlan.__new__(KF.AcquirePlan)
    fake = type("P", (), {"source_id": "syn-feed", "endpoints": (FEED_EP,), "registry": d, "fingerprint": "x"})()
    for p in (blank, fake, None):
        with pytest.raises(A.AdapterError) as e:
            KF.request(p, t, FEED_EP, d, NOW)
        assert e.value.message_code == "PLAN_NOT_ISSUED"
    plan = KF.plan_acquire("syn-feed", d, NOW)
    for f in (copy.copy, copy.deepcopy, pickle.dumps):
        with pytest.raises(TypeError):
            f(plan)
    assert t.calls == []


def test_github_pagination_cannot_leave_the_registered_endpoints():
    evil = "repos/example-org/evil/tags"
    first = tags_resp("v1.0.0")
    first.headers = {"Link": '<https://api.github.com/%s?page=2>; rel="next"' % evil}
    t = KT.synthetic_transport({GH_EP: first, evil: tags_resp("v9")}, label="gh")
    with pytest.raises(A.AdapterError):
        KH.github_entries({"source_id": "syn-tags"}, t, reg_doc(source("syn-tags")), NOW)
    assert all(c.split("?")[0] == GH_EP for c in t.calls) and t.calls


def test_github_caller_endpoints_never_used():
    t = transport()
    s = source("syn-tags")
    with pytest.raises(A.AdapterError) as e:
        KH.github_entries(dict(s, endpoints=["repos/example-org/other/tags"]), t, reg_doc(s), NOW)
    assert e.value.message_code == "SOURCE_ENDPOINTS_MISMATCH" and t.calls == []


# ------------------------------------------------------------------------------------------------ transport substitution
class FakeSimulated:
    simulated = True

    def __init__(self):
        self.calls = []

    def __call__(self, url):
        self.calls.append(url)
        return A.Response(200, RSS)

    get = __call__


class ClassLiar(FakeSimulated):
    @property
    def __class__(self):
        return KT.SyntheticTransport


class Proxy:
    def __init__(self, inner):
        self._inner = inner

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def __call__(self, url):
        return self._inner(url)


def substitutes():
    good = transport()

    def fn(url):
        return A.Response(200, RSS)

    copied = FakeSimulated()
    copied.__dict__.update({"_fixtures": MappingProxyType({FEED_EP: RSS}), "_label": "x"})
    return {"lambda": lambda url: A.Response(200, RSS), "function": fn, "bound_method": good.get,
            "dunder_call": good.__call__, "partial": functools.partial(good), "fake_simulated_true": FakeSimulated(),
            "copied_attributes": copied, "class_property_liar": ClassLiar(), "proxy": Proxy(good),
            "new_without_factory": KT.SyntheticTransport.__new__(KT.SyntheticTransport), "none": None, "bytes": RSS}


def test_fully_populated_transport_built_without_the_factory_is_refused_by_the_issue_table():
    """XR-2 v1 Minor 4: a SyntheticTransport made with __new__ and every slot filled with object.__setattr__ from an issued one
    (valid-looking fixtures, reserved hosts only) passes the type, module and fixture checks; only the issue table refuses it."""
    good = transport()
    forged = KT.SyntheticTransport.__new__(KT.SyntheticTransport)
    slots = [s for s in KT.SyntheticTransport.__slots__ if s != "__weakref__"]
    assert slots == ["_fixtures", "_cursor", "_calls", "_label"]
    for s in slots:
        v = object.__getattribute__(good, s)
        object.__setattr__(forged, s, MappingProxyType(dict(v)) if isinstance(v, MappingProxyType) else copy.copy(v))
    fx_ = object.__getattribute__(forged, "_fixtures")
    assert type(forged) is KT.SyntheticTransport and isinstance(fx_, MappingProxyType) and fx_
    assert all(KT.reserved_target(u) for u in fx_) and forged.simulated is True and forged.urls == good.urls
    assert KT.require_synthetic(good) is good  # the source of the slots is accepted
    with pytest.raises(KT.TransportError) as e:
        KT.require_synthetic(forged)
    assert e.value.code == KT.TRANSPORT_NOT_SYNTHETIC and "not issued by synthetic_transport()" in str(e.value)
    assert not KT.is_synthetic(forged)
    for make in (KF.FeedAdapter, KH.HtmlAdapter):
        with pytest.raises(KT.TransportError) as e:
            make(forged)
        assert e.value.code == KT.TRANSPORT_NOT_SYNTHETIC
    assert good.calls == [] and forged.calls == []


@pytest.mark.parametrize("name", sorted(substitutes()))
def test_transport_substitution_is_refused_with_stable_code(name):
    sub = substitutes()[name]
    with pytest.raises(KT.TransportError) as e:
        KT.require_synthetic(sub)
    assert e.value.code == KT.TRANSPORT_NOT_SYNTHETIC
    assert not KT.is_synthetic(sub)
    for make in (KF.FeedAdapter, KH.HtmlAdapter):
        with pytest.raises(KT.TransportError) as e:
            make(sub)
        assert e.value.code == KT.TRANSPORT_NOT_SYNTHETIC
    # swapped in after construction: the gate passes, then the transport check refuses before any request
    for make, sid, d in ((KF.FeedAdapter, "syn-feed", feed_doc()),
                         (KH.HtmlAdapter, "syn-page", feed_doc(sid="syn-page", endpoints=[PAGE_EP]))):
        adapter = make(transport())
        adapter.transport = sub
        with pytest.raises(KT.TransportError) as e:
            adapter.fetch(sid, d, NOW)
        assert e.value.code == KT.TRANSPORT_NOT_SYNTHETIC
    with pytest.raises(KT.TransportError) as e:
        KH.github_entries({"source_id": "syn-tags"}, sub, reg_doc(source("syn-tags")), NOW)
    assert e.value.code == KT.TRANSPORT_NOT_SYNTHETIC
    if isinstance(sub, FakeSimulated):
        assert sub.calls == []
    if isinstance(sub, Proxy):
        assert sub._inner.calls == []


def test_subclass_copy_and_pickle_of_synthetic_transport_are_refused():
    with pytest.raises(TypeError, match=KT.TRANSPORT_NOT_SYNTHETIC):
        type("Sub", (KT.SyntheticTransport,), {})
    with pytest.raises(TypeError, match=KT.TRANSPORT_NOT_SYNTHETIC):
        class Sub2(KT.SyntheticTransport):  # noqa: F841
            pass
    t = transport()
    for f in (copy.copy, copy.deepcopy, pickle.dumps):
        with pytest.raises(TypeError):
            f(t)
    with pytest.raises(KT.TransportError) as e:
        KT.SyntheticTransport(object(), MappingProxyType({}), "forged")
    assert e.value.code == KT.TRANSPORT_NOT_SYNTHETIC
    with pytest.raises(AttributeError):
        t._fixtures = MappingProxyType({"https://kiro.dev/": RSS})


@pytest.mark.parametrize("url", [
    "https://kiro.dev/changelog/feed.xml", "http://localhost/feed.xml", "https://localhost./x", "http://127.0.0.1/x",
    "http://[::1]/x", "https://api.github.com/repos/example-org/x/tags", "https://example.com.evil.io/x",
    "https://user@feed.example/x", "https://feed.example:notaport/x", "ftp://feed.example/x", "file:///etc/passwd",
    "https://exampleXcom/x", "https://feed.examples/x", "https://FEED.EXAMPLE/x ", "repos/kirodotdev/Kiro/issues",
    "repos/kirodotdev/KiroCrew/tags", "/repos/example-org/x/tags", "repos/example-org/../../kirodotdev/Kiro", "//kiro.dev/x",
    "https://feed.example\\@kiro.dev/x", ""])
def test_fixture_hosts_outside_reserved_namespaces_are_refused(url):
    assert not KT.reserved_target(url)
    with pytest.raises(KT.TransportError) as e:
        KT.synthetic_transport({url: RSS}, label="bad-host")
    assert e.value.code == KT.TRANSPORT_NOT_SYNTHETIC
    with pytest.raises(KT.TransportError) as e:
        transport()(url)
    assert e.value.code == KT.TRANSPORT_NOT_SYNTHETIC


@pytest.mark.parametrize("url", ["https://feed.example/x", "http://a.b.example:8080/x?y=1", "https://x.invalid/", "https://t.test/a",
                                 "https://example.com/", "https://www.example.org/p", "https://sub.example.net/p",
                                 "repos/example-org/example-repo/tags", "repos/example/x/releases?per_page=100"])
def test_reserved_targets_are_accepted(url):
    assert KT.reserved_target(url)
    assert KT.is_synthetic(KT.synthetic_transport({url: RSS}, label="ok"))


def test_fixture_tampering_after_creation_is_refused():
    t = transport()
    object.__setattr__(t, "_fixtures", MappingProxyType({"https://kiro.dev/changelog/feed.xml": KT.SyntheticResponse(200, RSS)}))
    with pytest.raises(KT.TransportError) as e:
        KT.require_synthetic(t)
    assert e.value.code == KT.TRANSPORT_NOT_SYNTHETIC
    object.__setattr__(t, "_fixtures", {FEED_EP: (KT.SyntheticResponse(200, RSS),)})  # a plain, mutable dict
    with pytest.raises(KT.TransportError):
        KT.require_synthetic(t)


def test_transport_codes_and_backfill_compatible_call_signature():
    assert KT.TRANSPORT_CODES == ("TRANSPORT_NOT_SYNTHETIC", "TRANSPORT_FIXTURE_INVALID", "TRANSPORT_FIXTURE_MISSING")
    from adp import kiro_backfill as B
    t = KT.synthetic_transport({FEED_EP: [B.Response(503), TimeoutError(), B.Response(200, RSS, {"ETag": "x"})],
                                PAGE_EP: B.Response(429, b"", {"Retry-After": "60"})}, label="backfill")
    assert t.simulated is True and KT.require_synthetic(t) is t
    assert t(FEED_EP).status == 503
    with pytest.raises(TimeoutError):
        t(FEED_EP)
    r = t(FEED_EP)
    assert (r.status, r.body, r.headers) == (200, RSS, {"ETag": "x"}) and t(FEED_EP).status == 200  # last outcome repeats
    assert t(PAGE_EP).headers == {"Retry-After": "60"}
    with pytest.raises(KT.TransportError) as e:
        t("https://feed.example/unknown.xml")
    assert e.value.code == KT.TRANSPORT_FIXTURE_MISSING
    assert t.calls == [FEED_EP] * 4 + [PAGE_EP, "https://feed.example/unknown.xml"]
    for bad in ({FEED_EP: object()}, {FEED_EP: []}, {FEED_EP: A.Response("200")}, ["x"]):
        with pytest.raises(KT.TransportError) as e:
            KT.synthetic_transport(bad, label="x")
        assert e.value.code == KT.TRANSPORT_FIXTURE_INVALID
    with pytest.raises(KT.TransportError):
        KT.synthetic_transport({}, label="")


def test_transport_module_imports_no_network_module():
    path = os.path.join(SRC, "adp", "kiro_transport.py")
    tree = ast.parse(open(path, encoding="utf-8").read())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add(("." * node.level) + (node.module or ""))
        elif isinstance(node, ast.Call) and getattr(node.func, "id", None) in ("__import__", "eval", "exec", "compile"):
            raise AssertionError("dynamic import or eval in kiro_transport")
    assert names <= {"json", "re", "sys", "weakref", "types", ".adapters"}, names
    assert not names & KT.NETWORK_MODULES
    code = ("import sys; before = set(sys.modules); import adp.kiro_transport as T; "
            "t = T.synthetic_transport({'https://feed.example/x': b'x'}, label='p'); t('https://feed.example/x'); "
            "new = set(sys.modules) - before; print(sorted(m for m in new if m.split('.')[0] in T.NETWORK_MODULES))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60,
                         env={"PYTHONPATH": SRC, "PATH": os.environ.get("PATH", "")}, cwd=SRC)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "[]"


# ------------------------------------------------------------------------------------------------ the WP4 permit test hook
def permit_all(sid, stage):
    return PG.Decision(True, PG.PERMITTED, "PERMITTED", stage, sid, "")


def _run_outside_pytest(extra_env):
    code = ("import adp.kiro_scope as KS\n"
            "try:\n"
            "    with KS._testing_permit(lambda s, t: None):\n"
            "        print('ENTERED')\n"
            "except KS.TestHookError as e:\n"
            "    print(e.code)\n")
    env = {"PYTHONPATH": SRC, "PATH": os.environ.get("PATH", "")}
    env.update(extra_env)
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60, env=env, cwd=SRC)


@pytest.mark.parametrize("env", [{}, {"PYTEST_CURRENT_TEST": "forged::test (call)"}])
def test_test_hook_is_refused_outside_pytest(env):
    out = _run_outside_pytest(env)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == KS.TEST_HOOK_OUTSIDE_PYTEST


def test_test_hook_is_refused_without_a_running_test_and_fails_closed_when_left_active(monkeypatch):
    with monkeypatch.context() as m:
        m.delenv("PYTEST_CURRENT_TEST")
        with pytest.raises(KS.TestHookError) as e:
            with KS._testing_permit(permit_all):
                pass
        assert e.value.code == KS.TEST_HOOK_OUTSIDE_PYTEST
    with pytest.raises(KS.TestHookError) as e:
        with KS._testing_permit("not callable"):
            pass
    assert e.value.code == KS.TEST_HOOK_INVALID
    before = KS._testing_permit_uses()
    with KS._testing_permit(permit_all):
        assert KS._testing_permit_uses() == before + 1
        assert KS.validate_declaration(declaration(), report(), None, NOW) == []
        with monkeypatch.context() as m:
            m.delenv("PYTEST_CURRENT_TEST")  # the hook is still on the stack, but no test is running: fail closed, never permit
            with pytest.raises(KS.TestHookError) as e:
                KS.validate_declaration(declaration(), report(), None, NOW)
            assert e.value.code == KS.TEST_HOOK_OUTSIDE_PYTEST
    assert not issubclass(KS.TestHookError, (ValueError, KeyError, TypeError, OSError, AttributeError))


def test_assigning_a_module_global_does_not_replace_the_gate(monkeypatch):
    for name in ("_TEST_PERMIT_HOOK", "_permit_hook", "TEST_PERMIT_HOOK"):
        monkeypatch.setattr(KS, name, permit_all, raising=False)
    codes = {c for c, _ in KS.validate_declaration(declaration(), report(), None, NOW)}
    assert "SOURCE_PERMISSION_NOT_PERMITTED" in codes  # the real gate ran: the repository registry knows no syn-tags


# ------------------------------------------------------------------------------------------------ exception swallowing
def test_a_caller_that_swallows_refusals_gets_no_data_and_no_request(tmp_path):
    t = transport()
    results = []
    for call in (lambda: KF.FeedAdapter(t).fetch("syn-feed", feed_doc(without(PG.STAGE_ACQUIRE)), NOW),
                 lambda: KH.HtmlAdapter(t).fetch("kiro-changelog-page", None),
                 lambda: KH.github_entries({"source_id": "kiro-crew-git-tags"}, t, None),
                 lambda: KF.FeedAdapter(lambda u: A.Response(200, RSS))):
        try:
            results.append(call())
        except Exception:  # a careless caller
            pass
    reg = Registry(reg_doc(source("syn-tags", without(PG.STAGE_PROCESS, PG.STAGE_REDISTRIBUTE))), now=NOW)
    for call in (lambda: KA.build_input("b1", [{"source_id": "syn-tags", "text": TEXT}], reg, NOW),
                 lambda: KA.render(make_entries()[0]["analysis"], "en", reg, NOW),
                 lambda: view(reg)):
        try:
            results.append(call())
        except ValueError:  # AnalysisError and ViewError are ValueError subclasses: catching them still yields nothing
            pass
    assert results == [] and t.calls == [] and os.listdir(str(tmp_path)) == []
    for cls in (KT.TransportError, A.AdapterError, KS.TestHookError):
        assert not issubclass(cls, (ValueError, KeyError, TypeError, OSError, AttributeError, LookupError)), cls


BROAD = {"Exception", "BaseException", "ValueError"}
GATE_CALLS = {"_require_permitted", "_require_stage", "acquire", "plan_acquire", "check_plan", "request", "require_synthetic",
              "permit", "acquire_allowed", "process_allowed", "publish_allowed", "redistribute_allowed", "_permit_fn"}


def _handler_names(h):
    if h.type is None:
        return {"BaseException"}
    nodes = h.type.elts if isinstance(h.type, ast.Tuple) else [h.type]
    return {getattr(n, "id", getattr(n, "attr", "?")) for n in nodes}


def test_no_broad_except_wraps_a_gate_call_in_kiro_modules():
    """Static pin: in src/adp/kiro_*.py and permission_gate.py no gate or transport check runs inside a try whose handler catches
    Exception, BaseException, ValueError or everything (bare except). Gate refusals therefore propagate to the caller."""
    found = []
    adp = os.path.join(SRC, "adp")
    for f in sorted(os.listdir(adp)):
        if not (f.startswith("kiro_") and f.endswith(".py")):
            continue
        tree = ast.parse(open(os.path.join(adp, f), encoding="utf-8").read())
        for node in ast.walk(tree):
            if not isinstance(node, ast.Try) or not any(_handler_names(h) & BROAD for h in node.handlers):
                continue
            for sub in (n for stmt in node.body for n in ast.walk(stmt)):
                if isinstance(sub, ast.Call):
                    name = getattr(sub.func, "id", getattr(sub.func, "attr", None))
                    if name in GATE_CALLS:
                        found.append((f, sub.lineno, name))
    assert found == [], found
