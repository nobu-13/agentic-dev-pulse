"""WP6: Kiro run state and Backfill machinery against a simulated transport. No network, synthetic data only."""
import ast
import copy
import json
import os
import socket
import subprocess
from datetime import timedelta
from pathlib import Path

import pytest
from adp import kiro_approval as AP
from adp import kiro_backfill as B
from adp import kiro_feed as KF
from adp import kiro_run_state as RS
from adp import kiro_transport as KT
from adp import permission_gate as G
from adp.registry import Registry
from adp_helpers import NOW, KIRO_DEV_ENABLED
from test_adp_permission_gate import reg_doc, synth

REPO = Path(__file__).resolve().parents[2]
SID = "syn-feed"
PAGES = ["https://feed.example/changelog/p%d.xml" % i for i in (1, 2, 3, 4)]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)


def rss(page, n=2, text="body"):
    items = "".join("<item><title>Entry %d-%d</title><link>https://feed.example/e/%d-%d</link><guid isPermaLink=\"false\">g-%d-%d</guid>"
                    "<pubDate>Sun, 01 Mar 2026 09:00:00 GMT</pubDate><description>%s %d-%d</description></item>"
                    % (page, i, page, i, page, i, text, page, i) for i in range(n))
    return ("<?xml version=\"1.0\"?><rss version=\"2.0\"><channel><title>t</title>%s</channel></rss>" % items).encode()


def registry(pages=PAGES, state="GRANTED"):
    return reg_doc(synth("ACQUIRE", state, "good", sid=SID, endpoints=list(pages)))


def budget(**over):
    b = {"budget_id": "syn-budget-1", "source_id": SID, "pages": list(PAGES), "max_requests_total": 20,
         "max_requests_per_session": 10, "max_pages": 4, "batch_size": 2, "max_sessions": 5, "min_delay_seconds": 1,
         "max_retries": 2, "max_analysis_per_session": 3, "approver": "synthetic-human", "approved_on": "2026-12-01",
         "expires_on": "2026-12-31", "terms_ref": "synthetic-terms"}
    b.update(over)
    return b


def Sim(script=None):
    """Simulated transport (WP7.1-E: an issued kiro_transport.synthetic_transport, which run_backfill now requires).
    script: url -> list of outcomes consumed in order (last repeats). Outcome: Response, exception. A page without a script
    answers rss(<page number>) as before; `.calls` lists the requested URLs in order."""
    script = script or {}
    fixtures = {u: list(script[u]) if u in script else [B.Response(200, rss(i + 1))] for i, u in enumerate(PAGES)}
    fixtures.update({u: list(v) for u, v in script.items() if u not in fixtures})
    return KT.synthetic_transport(fixtures, label="wp6-backfill")


def approval(bud, reg, **over):
    """WP7.1-D: a synthetic approval record bound to this exact budget and registry (run_backfill refuses without one).
    For a registry without ACQUIRE evidence the reference is a placeholder; the gate refuses such a source first.
    XR-2 v1 Minor 3: approved_by ("synthetic-approver") differs from the budget author ("synthetic-human", budget approver)."""
    a = {"schema_version": AP.SCHEMA_VERSION, "approval_id": "syn-approval-1", "budget_id": bud.get("budget_id"),
         "budget_digest": AP.budget_digest(bud), "source_id": bud.get("source_id"), "approved_by": "synthetic-approver",
         "approved_at": "2026-12-01T00:00:00Z", "expires_on": "2026-12-31",
         "permission_evidence_ref": AP.permission_evidence_ref(reg, bud.get("source_id"), NOW) or AP.EVIDENCE_REF_PREFIX + "0" * 64}
    a.update(over)
    return a


def run(tmp_path, sim, bud=None, reg=None, **kw):
    kw.setdefault("sleep", lambda s: None)
    bud, reg = bud or budget(), reg or registry()
    kw.setdefault("approval", approval(bud, reg))
    return B.run_backfill(tmp_path / "kiro-state", bud, reg, sim, NOW, **kw)


def state(tmp_path):
    return RS.load(str(tmp_path / "kiro-state"))


# ---------------------------------------------------------------------------------------------- basics

def test_sockets_blocked_here():
    with pytest.raises(AssertionError):
        socket.socket()


def test_batches_complete_and_are_idempotent(tmp_path):
    sim = Sim()
    r1 = run(tmp_path, sim, budget(max_analysis_per_session=10), analyze=lambda k: None)
    assert r1["status"] == "BATCH_DONE" and r1["pages_done"] == 2 and r1["requests_session"] == 2 and len(r1["new_entry_keys"]) == 4
    r2 = run(tmp_path, sim, budget(max_analysis_per_session=10), analyze=lambda k: None)
    assert r2["status"] == "COMPLETE" and r2["pages_done"] == 4 and sim.calls == PAGES
    r3 = run(tmp_path, sim)  # complete: no request at all
    assert r3["status"] == "COMPLETE" and sim.calls == PAGES and r3["outcome"] == "NO_UPDATES" and r3["ai_analysis"] == "SKIPPED"
    assert r3["completeness"] == "NOT_ASSERTED"
    assert state(tmp_path)["sessions"] == 2


def test_state_files_are_only_kiro_files(tmp_path):
    run(tmp_path, Sim())
    names = sorted(os.listdir(tmp_path / "kiro-state"))
    assert names == [RS.STATE_FILE]  # the lock is released
    assert not set(names) & set(RS.FOREIGN_STATE_NAMES)


# ------------------------------------------------------------------------------------ interrupt, resume

@pytest.mark.parametrize("exc", [B.Interrupted(), KeyboardInterrupt()])
def test_interrupt_and_resume(tmp_path, exc):
    sim = Sim({PAGES[1]: [exc, B.Response(200, rss(2))]})
    if isinstance(exc, KeyboardInterrupt):  # Ctrl-C is saved and then propagates so a calling loop stops
        with pytest.raises(KeyboardInterrupt):
            run(tmp_path, sim)
        r = {"status": state(tmp_path)["status"], "pages_done": 1}
    else:
        r = run(tmp_path, sim)
    assert r["status"] == "INTERRUPTED" and r["pages_done"] == 1
    st = state(tmp_path)
    assert st["in_flight"] == PAGES[1] and st["pages"][PAGES[0]]["status"] == "DONE"
    assert not os.path.exists(tmp_path / "kiro-state" / RS.LOCK_FILE)
    r2 = run(tmp_path, sim)
    assert r2["status"] == "BATCH_DONE" and r2["pages_done"] == 3
    # page 1 was not requested again; the interrupted page 2 was requested again and counted again
    assert sim.calls == [PAGES[0], PAGES[1], PAGES[1], PAGES[2]]
    assert state(tmp_path)["requests_total"] == 4 and state(tmp_path)["in_flight"] is None
    assert run(tmp_path, sim)["status"] == "COMPLETE"
    assert sim.calls.count(PAGES[0]) == 1


def test_resume_gives_same_keys_as_uninterrupted_run(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    sim = Sim({PAGES[2]: [B.Interrupted(), B.Response(200, rss(3))]})
    for _ in range(4):
        r = B.run_backfill(a / "kiro-s", budget(), registry(), sim, NOW, sleep=lambda s: None, approval=approval(budget(), registry()))
        if r["status"] == "COMPLETE":
            break
    B.run_backfill(b / "kiro-s", budget(batch_size=4), registry(), Sim(), NOW, sleep=lambda s: None,
                   approval=approval(budget(batch_size=4), registry()))
    sa, sb = RS.load(str(a / "kiro-s")), RS.load(str(b / "kiro-s"))
    assert sa["seen"] == sb["seen"] and {u: p["body_sha256"] for u, p in sa["pages"].items()} == {u: p["body_sha256"] for u, p in sb["pages"].items()}


# ------------------------------------------------------------------------------------------ budget

def test_over_budget_request_refused(tmp_path):
    sim = Sim()
    r = run(tmp_path, sim, budget(max_requests_total=3, batch_size=4, max_requests_per_session=10))
    assert r["status"] == "BUDGET_EXHAUSTED" and r["stop_code"] == "REQUEST_LIMIT_TOTAL" and len(sim.calls) == 3
    assert r["pages_done"] == 3 and r["ai_analysis"] != "REQUESTED"


def test_session_request_limit_and_retries_count(tmp_path):
    sim = Sim({PAGES[0]: [TimeoutError()]})
    r = run(tmp_path, sim, budget(max_requests_per_session=2, max_retries=5))
    assert r["stop_code"] == "REQUEST_LIMIT_SESSION" and len(sim.calls) == 2 and r["requests_session"] == 2


def test_total_budget_never_exceeded_across_sessions(tmp_path):
    sim = Sim()
    b = budget(max_requests_total=3)
    for _ in range(4):
        try:
            run(tmp_path, sim, b)
        except B.BackfillError:
            break
    assert len(sim.calls) <= 3 and state(tmp_path)["requests_total"] <= 3


def test_expired_budget_and_max_sessions(tmp_path):
    sim = Sim()
    r = run(tmp_path, sim, budget(expires_on="2026-12-08"))
    assert r["stop_code"] == "BUDGET_EXPIRED" and sim.calls == []
    r = run(tmp_path / "x", sim, budget(max_sessions=1))
    assert r["status"] == "BATCH_DONE"
    r = run(tmp_path / "x", sim, budget(max_sessions=1))
    assert r["stop_code"] == "MAX_SESSIONS" and len(sim.calls) == 2


def test_batch_size_bounds_pages_per_session(tmp_path):
    sim = Sim()
    r = run(tmp_path, sim, budget(batch_size=1))
    assert r["pages_done"] == 1 and sim.calls == PAGES[:1]


@pytest.mark.parametrize("bad", [{"unknown": 1}, {"max_requests_total": 0}, {"max_requests_total": True}, {"pages": []},
                                 {"pages": ["http://feed.example/p"]}, {"pages": PAGES + ["https://feed.example/p5"]},
                                 {"expires_on": "tomorrow"}, {"approver": " "}, {"pages": PAGES[:1] * 2}])
def test_invalid_budget_refused_before_any_state(tmp_path, bad):
    sim = Sim()
    with pytest.raises(B.BackfillError) as e:
        run(tmp_path, sim, budget(**bad))
    assert e.value.code == "BUDGET_INVALID" and sim.calls == [] and not (tmp_path / "kiro-state").exists()


def test_missing_budget_field_refused(tmp_path):
    b = budget()
    del b["terms_ref"]
    with pytest.raises(B.BackfillError):
        run(tmp_path, Sim(), b)


def test_min_delay_uses_injected_sleep(tmp_path):
    slept = []
    ticks = iter(range(100))
    run(tmp_path, Sim(), budget(min_delay_seconds=30, batch_size=3), clock=lambda: NOW + timedelta(seconds=next(ticks)),
        sleep=slept.append)
    assert slept and all(0 < s <= 30 for s in slept)


# ------------------------------------------------------------------------- 403, 429, timeout, retries

@pytest.mark.parametrize("code", [403, 429])
def test_403_and_429_stop_everything_without_retry(tmp_path, code):
    sim = Sim({PAGES[1]: [B.Response(code, b"", {"Retry-After": "120"})]})
    r = run(tmp_path, sim, budget(batch_size=4))
    assert r["status"] == "BLOCKED_ACCESS" and r["stop_code"] == "HTTP_%d" % code
    assert sim.calls == PAGES[:2] and r["ai_analysis"] != "REQUESTED"  # no retry, later pages untouched
    st = state(tmp_path)
    assert st["block"]["retry_after"] == "120" and st["block"]["status"] == code
    with pytest.raises(B.BackfillError) as e:  # a new session needs a human decision
        run(tmp_path, sim, budget(batch_size=4))
    assert e.value.code == "HUMAN_DECISION_REQUIRED" and sim.calls == PAGES[:2]


def test_403_and_429_stop_2_of_2(tmp_path):
    stops = 0
    for i, code in enumerate((403, 429)):
        sim = Sim({PAGES[0]: [B.Response(code)]})
        r = run(tmp_path / str(i), sim)
        stops += r["status"] == "BLOCKED_ACCESS" and len(sim.calls) == 1
    assert stops == 2


def test_acknowledged_block_resumes(tmp_path):
    sim = Sim({PAGES[0]: [B.Response(429), B.Response(200, rss(1))]})
    run(tmp_path, sim)
    with pytest.raises(B.BackfillError):
        B.acknowledge_block(tmp_path / "kiro-state", " ", NOW)
    st = B.acknowledge_block(tmp_path / "kiro-state", "synthetic-human", NOW + timedelta(days=1))
    assert st["block_history"][0]["code"] == "HTTP_429"
    assert run(tmp_path, sim)["pages_done"] >= 1


def test_timeout_retries_then_succeeds_or_fails(tmp_path):
    sim = Sim({PAGES[0]: [TimeoutError(), TimeoutError(), B.Response(200, rss(1))]})
    r = run(tmp_path, sim)
    assert r["pages_done"] == 2 and sim.calls.count(PAGES[0]) == 3 and r["requests_session"] == 4
    sim = Sim({PAGES[0]: [TimeoutError()]})
    r = run(tmp_path / "f", sim)
    assert r["status"] == "FAILED" and r["stop_code"] == "TIMEOUT" and sim.calls == [PAGES[0]] * 3


def test_5xx_retried_other_status_not(tmp_path):
    sim = Sim({PAGES[0]: [B.Response(503), B.Response(200, rss(1))]})
    assert run(tmp_path, sim)["pages_done"] == 2 and sim.calls[:2] == [PAGES[0]] * 2
    sim = Sim({PAGES[0]: [B.Response(404)]})
    r = run(tmp_path / "n", sim)
    assert r["stop_code"] == "HTTP_404" and sim.calls == [PAGES[0]]


def test_transport_fault_and_parse_error_stop(tmp_path):
    r = run(tmp_path, Sim({PAGES[0]: [RuntimeError("boom")]}))
    assert r["stop_code"] == "TRANSPORT_ERROR"
    r = run(tmp_path / "p", Sim({PAGES[0]: [B.Response(200, b"<!DOCTYPE x><rss/>")]}))
    assert r["status"] == "FAILED" and r["stop_code"] == "PARSE_ERROR"


def test_changed_entry_content_stops(tmp_path):
    sim = Sim({PAGES[1]: [B.Response(200, rss(1, text="changed"))]})
    r = run(tmp_path, sim)
    assert r["stop_code"] == "HASH_MISMATCH" and r["status"] == "FAILED"


def test_entry_shift_between_pages_is_not_new(tmp_path):
    sim = Sim({PAGES[1]: [B.Response(200, rss(1))]})  # same entries as page 1
    r = run(tmp_path, sim)
    assert r["status"] == "BATCH_DONE" and len(r["new_entry_keys"]) == 2


# ------------------------------------------------------------------------------------------- gate

def test_gate_called_for_every_request_and_denial_blocks(tmp_path, monkeypatch):
    seen = []
    real = G.acquire_allowed
    monkeypatch.setattr(G, "acquire_allowed", lambda *a, **k: (seen.append(a[0]), real(*a, **k))[1])
    sim = Sim({PAGES[0]: [TimeoutError(), B.Response(200, rss(1))]})
    run(tmp_path, sim, budget(batch_size=4))
    # WP7.1-D: one more gate call per session, made by the approval check before the first request
    assert len(sim.calls) == 5 and len(seen) == len(sim.calls) + 1
    # a later permission change stops before the next request
    flip = {"n": 0}

    def deny_after(*a, **k):
        flip["n"] += 1  # call 1 is the approval check, call 2 the first request, call 3 the second request
        return real(*a, **k) if flip["n"] < 3 else real(a[0], registry(state="UNCONFIRMED"), NOW)
    monkeypatch.setattr(G, "acquire_allowed", deny_after)
    sim = Sim()
    r = run(tmp_path / "d", sim)
    assert r["status"] == "BLOCKED_GATE" and r["stop_code"].startswith("GATE_") and len(sim.calls) == 1


@pytest.mark.parametrize("state_", ["UNCONFIRMED", "NOT_GRANTED", "NOT_APPLICABLE"])
def test_denied_gate_never_touches_transport(tmp_path, state_):
    sim = Sim()
    # WP7.1-D: the approval check runs the ACQUIRE gate first, so a denied gate now refuses before any state is written
    with pytest.raises(B.BackfillError) as e:
        run(tmp_path, sim, reg=registry(state=state_))
    assert e.value.code == "APPROVAL_GATE_DENIED" and sim.calls == [] and not (tmp_path / "kiro-state").exists()


def test_url_outside_registry_endpoints_refused(tmp_path):
    sim = Sim()
    r = run(tmp_path, sim, reg=registry(PAGES[1:]))
    assert r["stop_code"] == "URL_NOT_IN_REGISTRY" and sim.calls == []


def test_every_real_kiro_source_is_refused(tmp_path):
    reg = Registry.load()
    kiro = reg.sources(package_id="kiro")
    assert kiro
    for s in kiro:
        sim = Sim()
        eps = [e for e in s["endpoints"] if e.startswith("https://")]
        if not eps:
            continue
        b = budget(source_id=s["source_id"], pages=eps[:1], max_pages=1, budget_id="syn-%s" % s["source_id"])
        # WP7.1-D: even with an approval record the ACQUIRE gate refuses every real source before any request or state. A WP9 kiro.dev collection
        # target passes the Gate; the synthetic approval record does not match its real registry record, so it is still refused before any request
        with pytest.raises(B.BackfillError) as e:
            B.run_backfill(tmp_path / ("kiro-" + s["source_id"]), b, reg, sim, NOW, sleep=lambda x: None, approval=approval(b, reg))
        assert e.value.code == ("APPROVAL_EVIDENCE_MISMATCH" if s["source_id"] in KIRO_DEV_ENABLED else "APPROVAL_GATE_DENIED") and sim.calls == []
        assert not (tmp_path / ("kiro-" + s["source_id"])).exists()
        with pytest.raises(B.BackfillError) as e:  # and without one nothing starts either
            B.run_backfill(tmp_path / ("kiro-" + s["source_id"]), b, reg, sim, NOW, sleep=lambda x: None)
        assert e.value.code == "APPROVAL_MISSING" and sim.calls == []


def test_non_simulated_transport_refused(tmp_path):
    for t in (lambda url: B.Response(200, rss(1)), type("T", (), {"simulated": 1, "__call__": lambda s, u: None})()):
        with pytest.raises(B.BackfillError) as e:
            run(tmp_path, t)
        assert e.value.code == "TRANSPORT_NOT_SIMULATED"
    assert not (tmp_path / "kiro-state").exists()


def test_no_network_library_imported_by_new_modules():
    for name in ("kiro_backfill.py", "kiro_run_state.py"):
        tree = ast.parse((REPO / "src" / "adp" / name).read_text(encoding="utf-8"))
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and n.level == 0:
                mods.add((n.module or "").split(".")[0])
        assert not mods & {"socket", "urllib", "http", "requests", "ssl", "subprocess", "httpx", "aiohttp"}, (name, mods)


# --------------------------------------------------------------------------- no update, no AI analysis

def test_no_update_skips_ai_analysis_and_updates_are_capped(tmp_path):
    calls = []
    r = run(tmp_path, Sim(), analyze=calls.append)  # 4 new keys, cap 3
    assert r["ai_analysis"] == "REQUESTED" and len(calls) == 1 and len(calls[0]) == 3 and len(r["pending_analysis"]) == 1
    # the capped key is not lost: the next session offers it again (see test_adp_wp6_review_r1.py)
    r = run(tmp_path, Sim({PAGES[2]: [B.Response(200, rss(1))], PAGES[3]: [B.Response(200, rss(2))]}), analyze=calls.append)
    assert r["outcome"] == "UPDATES_FOUND" and len(calls) == 2 and len(calls[1]) == 1 and r["pending_analysis"] == []
    r = run(tmp_path, Sim(), analyze=calls.append)
    assert r["outcome"] == "NO_UPDATES" and r["ai_analysis"] == "SKIPPED" and r["analyze_called"] is False and len(calls) == 2


# ------------------------------------------------------------------------- duplicates, corruption

def test_duplicate_run_refused_and_stale_lock_fails_closed(tmp_path):
    root = str(tmp_path / "kiro-state")
    RS.acquire_lock(root, "kiro-run-a", NOW)
    sim = Sim()
    with pytest.raises(RS.KiroRunStateError) as e:
        run(tmp_path, sim)
    assert e.value.code == "DUPLICATE_RUN" and sim.calls == []
    with pytest.raises(RS.KiroRunStateError) as e:
        RS.acquire_lock(root, "kiro-run-b", NOW + timedelta(days=2))
    assert e.value.code == "STALE_LOCK"
    assert RS.release_lock(root, "kiro-run-other") is False and RS.release_lock(root, "kiro-run-a") is True
    assert run(tmp_path, sim)["pages_done"] == 2


def test_lock_released_after_exception_in_session(tmp_path):
    def bad_parse(*a):
        raise KeyError("x")
    run(tmp_path, Sim(), parse=bad_parse)
    assert not os.path.exists(tmp_path / "kiro-state" / RS.LOCK_FILE)


def test_corrupt_or_foreign_state_stops(tmp_path):
    run(tmp_path, Sim())
    p = tmp_path / "kiro-state" / RS.STATE_FILE
    d = json.loads(p.read_text())
    d["requests_total"] = 0  # tamper: digest no longer matches
    p.write_text(json.dumps(d))
    sim = Sim()
    with pytest.raises(RS.KiroRunStateError) as e:
        run(tmp_path, sim)
    assert e.value.code == "STATE_CORRUPT" and sim.calls == []
    p.write_text("{not json")
    with pytest.raises(RS.KiroRunStateError):
        run(tmp_path, sim)
    p.write_text(json.dumps({"schema": "adp-run-state/v1", "package": "aidlc"}))
    with pytest.raises(RS.KiroRunStateError):
        run(tmp_path, sim)
    assert sim.calls == []


def test_state_for_other_budget_refused(tmp_path):
    run(tmp_path, Sim())
    with pytest.raises(B.BackfillError) as e:
        run(tmp_path, Sim(), budget(budget_id="syn-budget-2"))
    assert e.value.code == "STATE_BUDGET_MISMATCH"


def test_atomic_write_leaves_no_temp_files(tmp_path):
    run(tmp_path, Sim(), budget(batch_size=4))
    assert not [n for n in os.listdir(tmp_path / "kiro-state") if n.startswith(".tmp-")]


# ----------------------------------------------------------------------- separation from AI-DLC

@pytest.mark.parametrize("rel", ["data/x/kiro-s", "docs/evidence/phase-1/kiro-s", "docs/evidence/phase-0/kiro-s", "data/kiro-s"])
def test_state_root_inside_data_or_frozen_evidence_refused(rel):
    with pytest.raises(RS.KiroRunStateError) as e:
        RS.check_root(str(REPO / rel))
    assert e.value.code == "STATE_ROOT_FORBIDDEN"


@pytest.mark.parametrize("name", ["state", "runs", "evidence-runs", "data"])
def test_state_root_must_be_kiro_prefixed(tmp_path, name):
    with pytest.raises(RS.KiroRunStateError) as e:
        RS.check_root(str(tmp_path / name))
    assert e.value.code == "STATE_ROOT_NOT_KIRO"


def test_kiro_modules_do_not_import_aidlc_state_modules():
    for name in ("kiro_backfill.py", "kiro_run_state.py"):
        tree = ast.parse((REPO / "src" / "adp" / name).read_text(encoding="utf-8"))
        names = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.ImportFrom):
                names |= {a.name for a in n.names} | {(n.module or "")}
            elif isinstance(n, ast.Import):
                names |= {a.name for a in n.names}
        assert not names & {"run_state", "backfill", "scheduled", "delivery_run", "oplog", "urlcheck", "agentic"}, name


def _git_status():
    return subprocess.run(["git", "status", "--porcelain", "--", "data", "docs/evidence", "evidence", "docs/ops"],
                          cwd=REPO, capture_output=True, text=True, check=True).stdout


def test_kiro_run_writes_zero_ai_dlc_state_files(tmp_path):
    before = _git_status()
    snap = {str(p): p.stat().st_mtime_ns for sub in ("data", "evidence") for p in (REPO / sub).rglob("*") if p.is_file()}
    run(tmp_path, Sim({PAGES[1]: [B.Response(429)]}))
    run(tmp_path / "ok", Sim(), budget(batch_size=4))
    after = {str(p): p.stat().st_mtime_ns for sub in ("data", "evidence") for p in (REPO / sub).rglob("*") if p.is_file()}
    assert before == _git_status() and snap == after
    written = [p for d in ("kiro-state", "ok/kiro-state") for p in (tmp_path / d).rglob("*") if p.is_file()]
    assert written and all(p.name == RS.STATE_FILE for p in written)


# ------------------------------------------------------------------- scheduled task stays unregistered

def test_kiro_scheduled_task_definition_unregistered_and_disabled():
    d = json.loads((REPO / "docs/ops/scheduled-tasks/kiro.json").read_text(encoding="utf-8"))
    assert d["status"] == "NOT_REGISTERED" and d["enabled"] is False and d["package"] == "kiro"
    a = json.loads((REPO / "docs/ops/scheduled-tasks/aidlc.json").read_text(encoding="utf-8"))
    assert a["package"] == "aidlc"
    # nothing in the Phase 2 modules or the workflows registers or enables a scheduled task for kiro
    for wf in (REPO / ".github" / "workflows").glob("*.yml"):
        assert "kiro" not in wf.read_text(encoding="utf-8").lower() or "schedule" not in wf.read_text(encoding="utf-8").lower()
