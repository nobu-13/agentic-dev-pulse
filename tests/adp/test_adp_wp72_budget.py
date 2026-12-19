"""WP7.2 final hardening, Track A: the GitHub Request Budget is enforced BEFORE each request (synthetic only, no network).

Over-budget requests are counted at the transport (`calls`), the only place a request really happens.
"""
import shutil
import socket
import tempfile
import threading
from pathlib import Path

import pytest

from adp import kiro_collect as KC
from adp import kiro_transport as KT
from adp import adapters as A
from kiro_github_fx import FIXTURE, SID as GH_SID, TAGS as GH_TAGS
from test_adp_wp71_e2e import edit, reapprove, run
from test_adp_wp72_collect import FILE, JSON, NOW, REL, SID, TAGS, KT_resp, _pinned, doc, file_resp, pages, tags_page, tr

RELS = KT_resp(200, b"[]", dict(JSON))


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    for n in ("socket", "create_connection", "getaddrinfo"):
        monkeypatch.setattr(socket, n, boom)


def two(cap=30):
    return doc((TAGS, REL), cap)


def test_budget_zero_issues_no_request():
    t = tr({TAGS: pages(2)})
    c = KC.collect_github(SID, t, doc(), NOW, request_budget=0)
    assert t.calls == [] and not c.complete and c.stop_code == KC.BUDGET_EXCEEDED and c.requests == [] and c.requests_issued == 0


def test_budget_one_multi_page_stops_after_one_request_and_is_incomplete():
    t = tr({TAGS: pages(4)})
    c = KC.collect_github(SID, t, doc(), NOW, request_budget=1)
    assert len(t.calls) == 1 and not c.complete and c.scope == "LIMITED" and c.requests_issued == 1


def test_budget_ends_a_second_endpoint_before_its_request_is_made():
    t = tr({TAGS: pages(1), REL: RELS})
    c = KC.collect_github(SID, t, two(), NOW, request_budget=1)
    assert len(t.calls) == 1 and not c.complete and c.stop_code == KC.BUDGET_EXCEEDED
    assert c.requests == [TAGS] and c.resume["requests_issued"] == 1  # the refused request is not recorded as a request


def test_effective_page_cap_is_the_smaller_of_pagination_limit_and_remaining():
    t = tr({TAGS: pages(6)})
    c = KC.collect_github(SID, t, doc(), NOW, max_pages=2, request_budget=5)
    assert len(t.calls) == 2 and not c.complete
    t = tr({TAGS: pages(6)})
    c = KC.collect_github(SID, t, doc(), NOW, max_pages=5, request_budget=2)
    assert len(t.calls) == 2 and not c.complete
    t = tr({TAGS: pages(3)})
    c = KC.collect_github(SID, t, doc(), NOW, max_pages=5, request_budget=3)
    assert len(t.calls) == 3 and c.complete


@pytest.mark.parametrize("status", [403, 429, 500])
def test_blocked_and_failed_requests_are_counted_as_issued(status):
    pl = pages(3)
    pl[1] = KT_resp(status, b"{}", {"Retry-After": "60"})
    t = tr({TAGS: pl})
    c = KC.collect_github(SID, t, doc(), NOW, request_budget=10)
    assert len(t.calls) == 2 and c.requests_issued == 2 and not c.complete


def test_transport_exception_counts_as_issued():
    t = tr({TAGS: [pages(2)[0], OSError("synthetic fault")]})
    b = KC.RequestBudget(5)
    c = KC.collect_github(SID, t, doc(), NOW, request_budget=b)
    assert not c.complete and b.used == len(t.calls) == c.requests_issued == 2


def test_304_is_counted_as_issued():
    d = doc((FILE,))
    f1 = _pinned(d)
    t = tr({FILE: KT_resp(304, b"", {"ETag": '"e1"'})})
    b = KC.RequestBudget(1)
    c = KC.collect_github(SID, t, d, NOW, conditional={FILE: {"pin": f1.pin, "body": f1.body}}, request_budget=b)
    assert c.complete and c.reused_304 == [FILE] and b.used == 1 and len(t.calls) == 1 and c.requests_issued == 1


def test_request_refused_by_the_gate_before_the_transport_is_not_consumed():
    t = tr({TAGS: pages(1)})
    b = KC.RequestBudget(3)
    d = doc()
    # collection-first: no evidence is no longer a stop reason (old: permission_evidence = {}); a known ACQUIRE prohibition refuses and the budget is not touched
    d["sources"][0]["classification"] = {"scope": "IN_SCOPE", "prohibition_review": "RESOLVED", "scope_reason": "synthetic", "confirmed_terms": [], "unconfirmed": [], "collectable_range": "synthetic", "technical_method": "synthetic",
         "known_prohibitions": [{"stages": ["ACQUIRE"], "text": "synthetic known prohibition"}]}
    with pytest.raises(A.AdapterError):
        KC.collect_github(SID, t, d, NOW, request_budget=b)
    assert b.used == 0 and t.calls == []


def test_resume_keeps_cumulative_consumption_and_replays_cost_nothing():
    first_t = tr({TAGS: pages(1), REL: RELS})
    c1 = KC.collect_github(SID, first_t, two(), NOW, request_budget=1)
    assert not c1.complete and c1.resume["requests_issued"] == 1
    replay = {r["url"]: (r["status"], r["body"], r["headers"]) for r in c1.responses}
    resume = dict(c1.resume, allow_unknown_time=True)
    # the total cap of 1 is already spent by the first run: the resume issues nothing, and the replayed page is free
    t2 = tr({TAGS: pages(1), REL: RELS})
    c2 = KC.collect_github(SID, t2, two(), NOW, resume=resume, replay=replay, request_budget=1)
    assert t2.calls == [] and not c2.complete and c2.requests_issued == 1 and c2.replayed == [TAGS]
    # a total cap of 2 leaves exactly one request: the releases page. The tags page is not requested again.
    t3 = tr({TAGS: pages(1), REL: RELS})
    c3 = KC.collect_github(SID, t3, two(), NOW, resume=resume, replay=replay, request_budget=2)
    assert [u for u, _ in t3.requests] == [REL] and c3.complete and c3.requests_issued == 2


def test_invalid_budget_is_refused():
    for bad in (-1, True, 1.5, "3"):
        with pytest.raises(KC.CollectError):
            KC.collect_github(SID, tr({TAGS: pages(1)}), doc(), NOW, request_budget=bad)


def test_concurrent_collections_sharing_one_budget_never_overrun_it():
    limit, n = 7, 8
    b = KC.RequestBudget(limit)
    transports = [tr({TAGS: pages(5)}) for _ in range(n)]
    start = threading.Barrier(n)
    out = []

    def work(t):
        start.wait()
        out.append(KC.collect_github(SID, t, doc(), NOW, request_budget=b))

    ths = [threading.Thread(target=work, args=(t,)) for t in transports]
    [x.start() for x in ths]
    [x.join() for x in ths]
    assert sum(len(t.calls) for t in transports) == b.used == limit
    assert sum(c.requests_issued for c in out) == limit and sum(c.complete for c in out) <= 1  # at most one 5-page read fits in 7


def test_budget_reserve_is_atomic_under_threads():
    b, got = KC.RequestBudget(50), []
    ths = [threading.Thread(target=lambda: got.extend(b.reserve() for _ in range(20))) for _ in range(10)]
    [x.start() for x in ths]
    [x.join() for x in ths]
    assert got.count(True) == 50 and got.count(False) == 150 and b.remaining() == 0


# ------------------------------------------------------------------------------------------ end to end through run_dry

def _e2e(tmp_path, **budget):
    d = tmp_path / "fx"
    shutil.copytree(FIXTURE, d)
    edit(d, "budgets.json", lambda doc_: doc_["budgets"][0].update(**budget))
    reapprove(d)
    return d, tmp_path / "out"


@pytest.mark.parametrize("budget", [dict(max_requests_per_session=1), dict(max_requests_total=1)])
def test_e2e_budget_one_with_multi_page_fixture_has_zero_over_budget_requests(tmp_path, budget):
    d, out = _e2e(tmp_path, **budget)
    res = run(d, out)
    assert res["transport_calls"] == [GH_TAGS]  # one request: the allowed one. Over-budget requests: 0
    assert len(res["transport_calls"]) - 1 == 0
    assert res["outcome"] == "REFUSED" and res["stop"]["step"] == 4 and res["stop"]["state_status"] == "BUDGET_EXHAUSTED"
    assert res["preview"] is None and not (Path(out) / "preview").exists()  # incomplete: no preview, no partial pass


def test_e2e_every_budget_size_never_exceeds_itself(tmp_path):
    for n in (1, 2, 3, 4):
        with tempfile.TemporaryDirectory(prefix="wp72-bud-") as td:
            d, out = _e2e(Path(td), max_requests_per_session=n)
            res = run(d, out)
            assert len(res["transport_calls"]) <= n, (n, res["transport_calls"])
            assert res["outcome"] == "REFUSED" and res["preview"] is None


def test_e2e_consumption_is_persisted_so_a_second_session_cannot_overrun_the_total(tmp_path):
    from adp import kiro_run_state as RS
    d, out = _e2e(tmp_path, max_requests_total=3, max_requests_per_session=3)
    r1 = run(d, out, "run-001")
    assert len(r1["transport_calls"]) == 3 and r1["preview"] is None
    st = RS.load(str(out / "kiro-run"))
    assert next(iter(st["dryrun"]["budgets"].values()))["requests_total"] == 3
    r2 = run(d, out, "run-002")
    assert r2["transport_calls"] == [] and r2["preview"] is None and r2["stop"]["state_status"] == "BUDGET_EXHAUSTED"
