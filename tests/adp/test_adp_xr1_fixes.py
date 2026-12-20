"""XR-1 v1 review fixes. Synthetic registries only, no network. Each test fails on the pre-fix code.
Major 1: REDISTRIBUTE guards verbatim quotes. Major 2: PROCESS and PUBLISH guard analysis and view. Minor: Retry-After, budget limits."""
import copy
import socket
from datetime import timedelta

import pytest
from adp import kiro_analysis as K
from adp import kiro_backfill as B
from adp import kiro_scope as KS
from adp import kiro_view as KV
from adp.registry import Registry
from adp_helpers import NOW, KIRO_DEV_ENABLED
from kiro_synth_registry import ALL_STAGES, synthetic_registry
from test_adp_wp4_scope import declaration, permit_all_hook, report  # noqa: F401 (autouse fixture)
from test_adp_wp6_backfill import PAGES, Sim, budget, run
from test_adp_wp7_view import REG, make_entries

TEXT = "Kiro introduces a new spec feature for teams. The release is in preview."


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def deny(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", deny)
    monkeypatch.setattr(socket, "getaddrinfo", deny)


def stages_without(*missing):
    return tuple(s for s in ALL_STAGES if s not in missing)


def view_with(registry, entries=None):
    decl = declaration()
    ev = KS.evaluate_scope(decl, report(), None, NOW)
    return KV.build_view(ev, decl, make_entries() if entries is None else entries, registry)


# ----------------------------------------------------------------------------- Major 1: REDISTRIBUTE
def test_view_with_quotes_is_refused_without_redistribute():
    with pytest.raises(KV.ViewError, match="REDISTRIBUTE_NOT_PERMITTED: syn-tags"):
        view_with(synthetic_registry(["syn-tags"], stages_without("REDISTRIBUTE")))
    assert view_with(REG)["items"]  # all three stages PERMITTED: the view is built


def test_render_with_quotes_is_refused_without_redistribute():
    b = K.build_input("b1", [{"source_id": "syn-tags", "text": TEXT}], REG)
    doc, _ = K.integrate(K.stub_agent("A", b), K.stub_agent("B", b), b)
    assert doc["anchors"]
    no_redis = synthetic_registry(["syn-tags"], stages_without("REDISTRIBUTE"))
    for lang in ("en", "ja"):
        with pytest.raises(K.AnalysisError, match="REDISTRIBUTE_NOT_PERMITTED"):
            K.render(doc, lang, no_redis)
        assert K.render(doc, lang, REG)["anchors"]
    with pytest.raises(K.AnalysisError, match="REDISTRIBUTE_NOT_PERMITTED"):
        K.check_consistency(doc, no_redis)


def test_revoked_redistribute_evidence_is_refused():
    doc = copy.deepcopy(REG.doc)
    doc["sources"][0]["permission_evidence"]["REDISTRIBUTE"].update(revoked=True, revoked_at="2026-12-05")
    with pytest.raises(KV.ViewError, match="REDISTRIBUTE_NOT_PERMITTED"):
        view_with(Registry(doc, now=NOW))


# ----------------------------------------------------------------------------- Major 2: PROCESS and PUBLISH
@pytest.mark.parametrize("missing", ["PROCESS", "PUBLISH"])
def test_view_is_refused_without_process_or_publish(missing):
    with pytest.raises(KV.ViewError, match="%s_NOT_PERMITTED" % missing):
        view_with(synthetic_registry(["syn-tags"], stages_without(missing)))


def test_analysis_input_is_refused_without_process():
    with pytest.raises(K.AnalysisError, match="PROCESS_NOT_PERMITTED: syn-tags"):
        K.build_input("b1", [{"source_id": "syn-tags", "text": TEXT}], synthetic_registry(["syn-tags"], stages_without("PROCESS")))
    with pytest.raises(K.AnalysisError, match="PROCESS_NOT_PERMITTED"):
        K.build_input("b1", [{"source_id": "unregistered-src", "text": TEXT}], REG)


def test_real_kiro_sources_are_refused_by_analysis_and_view():
    real_reg = Registry.load()
    real = [x["source_id"] for x in real_reg.sources() if x["source_id"].startswith("kiro-")]
    assert len(real) == 14  # + the four WP9 kiro.dev .md index sources
    crew = ("kiro-crew-git-files", "kiro-crew-git-tags") + tuple(KIRO_DEV_ENABLED)  # + the WP9 kiro.dev collection targets  # enabled by the owner on 2026-12-19: the PROCESS gate passes, the other refusals below still hold for every other source
    for sid in (r for r in real if r not in crew):
        for reg in (None, real_reg):  # None is the repository sources.json
            with pytest.raises(K.AnalysisError, match="PROCESS_NOT_PERMITTED"):
                K.build_input("b1", [{"source_id": sid, "text": TEXT}], reg)
    with pytest.raises(KV.ViewError, match="PROCESS_NOT_PERMITTED"):
        view_with(None)  # the synthetic id syn-tags is not in the real registry either


def test_view_gate_checks_the_registry_not_the_scope_hook():
    # the scope hook permits everything in these tests; the view must still consult the registry it was given
    with pytest.raises(KV.ViewError):
        view_with(synthetic_registry(["syn-other"]))


# ----------------------------------------------------------------------------- Minor: Retry-After
@pytest.mark.parametrize("header", ["99999999999999999999", "9" * 40, "9" * 5000, "Fri, 31 Dec 9999 23:59:59 GMT"])
def test_huge_retry_after_fails_closed(tmp_path, header):
    run(tmp_path, Sim({PAGES[0]: [B.Response(403, b"", {"Retry-After": header})]}))
    for days in (1, 400):
        with pytest.raises(B.BackfillError) as e:
            B.acknowledge_block(tmp_path / "kiro-state", "synthetic-human", NOW + timedelta(days=days))
        assert e.value.code == "ACK_TOO_EARLY"


# ----------------------------------------------------------------------------- Minor: budget limits
@pytest.mark.parametrize("over", [
    {"min_delay_seconds": 0}, {"min_delay_seconds": 3601}, {"max_requests_total": 1001}, {"max_requests_per_session": 101},
    {"max_pages": 101}, {"batch_size": 51}, {"max_sessions": 101}, {"max_retries": 6}, {"max_analysis_per_session": 101},
    {"approved_on": "2027-01-01"}, {"approved_on": "2026-02-30"}, {"expires_on": "2026-13-01"}])
def test_budget_floors_ceilings_and_date_order(over):
    with pytest.raises(B.BackfillError) as e:
        B.validate_budget(budget(**over))
    assert e.value.code == "BUDGET_INVALID"
    assert B.validate_budget(budget())


def test_budget_approved_in_the_future_does_not_run(tmp_path):
    with pytest.raises(B.BackfillError) as e:
        run(tmp_path, Sim(), budget(approved_on="2026-12-20", expires_on="2026-12-31"))
    assert e.value.code == "BUDGET_NOT_YET_APPROVED" and not Sim().calls
