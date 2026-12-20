"""WP7.1-D Backfill and operations hardening. Synthetic registries and in-file fake transports only, no network.

1. Retry-After per RFC 9110, invalid values fail closed. 2. Approval record bound to budget digest, evidence and gate.
3. Run state seen / analysed consistency and safe recovery. 4. Inventory schema. 5. Read-only audit of the Kiro Scheduled
Task definition (it is never edited or registered here)."""
import ast
import copy
import hashlib
import json
import os
import re
import socket
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from adp import kiro_approval as AP
from adp import kiro_backfill as B
from adp import kiro_division as KD
from adp import kiro_pinning as KP
from adp import kiro_run_state as RS
from adp import kiro_transport as KT
from adp import permission_gate as PG
from adp import schema as SC
from adp.registry import Registry
from adp_helpers import NOW
from kiro_synth_registry import synthetic_registry
from test_adp_permission_gate import reg_doc, synth
from test_adp_wp4_division import make_entries
from test_adp_wp6_backfill import PAGES, SID, approval, budget, registry, rss

REPO = Path(__file__).resolve().parents[2]
FAR = datetime(9999, 12, 31, 23, 59, 59, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", boom)
    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket, "getaddrinfo", boom)


def FakeTransport(outcomes=None):
    """WP7.1-E: an issued kiro_transport.synthetic_transport (run_backfill now requires one). outcomes: url -> list consumed in
    order (last repeats); a page without outcomes answers rss(<page number>) as before; `.calls` lists the requested URLs."""
    outcomes = outcomes or {}
    fixtures = {u: list(outcomes[u]) if outcomes.get(u) else [B.Response(200, rss(i + 1))] for i, u in enumerate(PAGES)}
    fixtures.update({u: list(v) for u, v in outcomes.items() if u not in fixtures and v})
    return KT.synthetic_transport(fixtures, label="wp71-ops")


def root_of(tmp_path):
    return tmp_path / "kiro-state"


def go(tmp_path, t, bud=None, reg=None, **kw):
    bud, reg = bud or budget(), reg or registry()
    kw.setdefault("sleep", lambda s: None)
    kw.setdefault("approval", approval(bud, reg))
    return B.run_backfill(root_of(tmp_path), bud, reg, t, NOW, **kw)


def load(tmp_path):
    return RS.load(str(root_of(tmp_path)))


# =============================================================================================== 1. Retry-After

REF = NOW  # 2026-12-09T00:00:00Z, a Wednesday

PARSE_TABLE = [
    # (header, kind, until)
    (None, "ABSENT", None),
    ("120", "DELAY_SECONDS", REF + timedelta(seconds=120)),
    (" 120\t", "DELAY_SECONDS", REF + timedelta(seconds=120)),
    ("0", "DELAY_SECONDS", REF),
    ("00042", "DELAY_SECONDS", REF + timedelta(seconds=42)),
    ("99999999999", "DELAY_SECONDS", REF + timedelta(seconds=99999999999)),
    ("999999999999", "DELAY_SECONDS", FAR),
    ("9" * 5000, "DELAY_SECONDS", FAR),
    ("Fri, 11 Dec 2026 00:00:00 GMT", "IMF_FIXDATE", datetime(2026, 12, 11, tzinfo=timezone.utc)),
    ("Fri, 31 Dec 9999 23:59:59 GMT", "IMF_FIXDATE", FAR),
    ("Wed, 31 Dec 2025 23:59:60 GMT", "IMF_FIXDATE", datetime(2026, 1, 1, tzinfo=timezone.utc)),
    ("Sun, 06 Nov 1994 08:49:37 GMT", "IMF_FIXDATE", datetime(1994, 11, 6, 8, 49, 37, tzinfo=timezone.utc)),
    ("Friday, 11-Dec-26 00:00:00 GMT", "RFC850_DATE", datetime(2026, 12, 11, tzinfo=timezone.utc)),
    ("Sunday, 06-Nov-94 08:49:37 GMT", "RFC850_DATE", datetime(1994, 11, 6, 8, 49, 37, tzinfo=timezone.utc)),
    ("Fri Dec 11 00:00:00 2026", "ASCTIME_DATE", datetime(2026, 12, 11, tzinfo=timezone.utc)),
    ("Fri Dec  4 00:00:00 2026", "ASCTIME_DATE", datetime(2026, 12, 4, tzinfo=timezone.utc)),
]
INVALID = ["soon", "", " ", "\t", "-5", "-0", "+5", "1.5", "1e3", "0x10", "12 0", "\u0663", "\u00b2", "\uff11\uff12\uff10",
           "\n120", "120\r", "\u00a0120", "120\u3000", "Fri, 11 Dec 2026 00:00:00 UTC", "fri, 11 Dec 2026 00:00:00 GMT",
           "Mon, 11 Dec 2026 00:00:00 GMT", "Fri, 31 Feb 2026 00:00:00 GMT", "Fri, 11 Dec 2026 25:00:00 GMT",
           "Fri, 11 Dec 2026 00:00 GMT", "Fri,  11 Dec 2026 00:00:00 GMT", "Fri, 11 Dec 26 00:00:00 GMT", "2026-12-11T00:00:00Z",
           "Monday, 11-Dec-26 00:00:00 GMT", "Fri Dec 11 00:00:00 2026 GMT", "120, 60", 120, 1.5, b"120", ["120"]]


@pytest.mark.parametrize("header,kind,until", PARSE_TABLE)
def test_parse_retry_after_valid_forms(header, kind, until):
    assert B.parse_retry_after(header, REF) == (kind, until)


@pytest.mark.parametrize("header", INVALID)
def test_parse_retry_after_invalid_is_far_future(header):
    assert B.parse_retry_after(header, REF) == ("INVALID", FAR)


def test_parse_retry_after_never_raises_and_kinds_are_pinned():
    assert B.RETRY_AFTER_KINDS == ("ABSENT", "DELAY_SECONDS", "IMF_FIXDATE", "RFC850_DATE", "ASCTIME_DATE", "INVALID")
    for h in INVALID + [p[0] for p in PARSE_TABLE]:
        r = B.parse_retry_after(h, REF)
        assert r.kind in B.RETRY_AFTER_KINDS and (r.until is None) == (r.kind == "ABSENT")
    assert B.parse_retry_after("120", "not a datetime") == ("INVALID", FAR)


def test_retry_after_present_without_block_time_fails_closed():
    assert B._retry_after_until({"retry_after": "1"}) == FAR
    assert B._retry_after_until({"retry_after": "1", "blocked_at": "yesterday"}) == FAR
    assert B._retry_after_until({"retry_after": None, "blocked_at": "2026-12-09T00:00:00Z"}) is None


# (case, header, acknowledgement offsets that must succeed, offsets that must be refused). The block is at NOW.
ACK_TABLE = [
    ("seconds", "120", [timedelta(days=1)], [timedelta(hours=1)]),
    ("seconds_two_days", "172800", [timedelta(days=2)], [timedelta(days=1)]),
    ("http_date", "Fri, 11 Dec 2026 00:00:00 GMT", [timedelta(days=2)], [timedelta(days=1)]),
    ("rfc850", "Friday, 11-Dec-26 00:00:00 GMT", [timedelta(days=2)], [timedelta(days=1)]),
    ("asctime", "Fri Dec 11 00:00:00 2026", [timedelta(days=2)], [timedelta(days=1)]),
    ("invalid", "soon", [], [timedelta(days=1), timedelta(days=400)]),
    ("empty", "", [], [timedelta(days=1)]),
    ("negative", "-5", [], [timedelta(days=1), timedelta(days=400)]),
    ("decimal", "1.5", [], [timedelta(days=1)]),
    ("non_ascii_digit", "\u0663", [], [timedelta(days=1)]),
    ("huge", "9" * 40, [], [timedelta(days=1), timedelta(days=400)]),
    ("expired", "Sun, 06 Nov 1994 08:49:37 GMT", [timedelta(days=1)], [timedelta(hours=1)]),  # same-day rule still applies
    ("absent", None, [timedelta(days=1)], [timedelta(hours=23)]),
]


@pytest.mark.parametrize("status", [403, 429])
@pytest.mark.parametrize("case,header,ok,refused", ACK_TABLE, ids=[c[0] for c in ACK_TABLE])
def test_acknowledge_decision_table(tmp_path, status, case, header, ok, refused):
    headers = {} if header is None else {"Retry-After": header}
    t = FakeTransport({PAGES[0]: [B.Response(status, b"", headers)]})
    r = go(tmp_path, t)
    assert r["status"] == "BLOCKED_ACCESS" and r["stop_code"] == "HTTP_%d" % status and t.calls == PAGES[:1]
    for off in refused:
        with pytest.raises(B.BackfillError) as e:
            B.acknowledge_block(root_of(tmp_path), "synthetic-human", NOW + off)
        assert e.value.code == "ACK_TOO_EARLY", (case, off)
        assert load(tmp_path)["status"] == "BLOCKED_ACCESS"
    for off in ok:
        assert B.acknowledge_block(root_of(tmp_path), "synthetic-human", NOW + off)["status"] == "INTERRUPTED"
    assert not os.path.exists(root_of(tmp_path) / RS.LOCK_FILE)


def test_mixed_case_header_name_is_recorded(tmp_path):
    go(tmp_path, FakeTransport({PAGES[0]: [B.Response(429, b"", {"rEtRy-AfTeR": "soon"})]}))
    assert load(tmp_path)["block"]["retry_after"] == "soon"
    with pytest.raises(B.BackfillError):
        B.acknowledge_block(root_of(tmp_path), "synthetic-human", NOW + timedelta(days=30))


@pytest.mark.parametrize("status", [403, 429])
def test_403_and_429_stop_the_run_without_retry(tmp_path, status):
    t = FakeTransport({PAGES[1]: [B.Response(status, b"", {"Retry-After": "60"}), B.Response(200, rss(2))]})
    r = go(tmp_path, t, budget(batch_size=4, max_retries=5))
    assert r["status"] == "BLOCKED_ACCESS" and t.calls == PAGES[:2] and r["requests_total"] == 2
    with pytest.raises(B.BackfillError) as e:
        go(tmp_path, t, budget(batch_size=4, max_retries=5))
    assert e.value.code == "HUMAN_DECISION_REQUIRED" and t.calls == PAGES[:2]


def test_timeout_follows_retry_policy_then_stops(tmp_path):
    t = FakeTransport({PAGES[0]: [TimeoutError()]})
    r = go(tmp_path, t, budget(max_retries=2))
    assert r["status"] == "FAILED" and r["stop_code"] == "TIMEOUT" and t.calls == [PAGES[0]] * 3
    assert load(tmp_path)["block"]["attempts"] == 3
    t = FakeTransport({PAGES[0]: [TimeoutError(), B.Response(200, rss(1))]})
    r = go(tmp_path / "ok", t, budget(max_retries=1))
    assert r["status"] == "BATCH_DONE" and t.calls == [PAGES[0], PAGES[0], PAGES[1]]
    t = FakeTransport({PAGES[0]: [TimeoutError()]})
    r = go(tmp_path / "zero", t, budget(max_retries=0))
    assert r["stop_code"] == "TIMEOUT" and t.calls == [PAGES[0]]


# ============================================================================================ 2. approval record

def permitted_registry(ids=(SID,)):
    return synthetic_registry(list(ids), stages=PG.STAGES)


def test_codes_and_schema_are_pinned():
    assert AP.CODES == ("APPROVAL_MISSING", "APPROVAL_MALFORMED", "APPROVAL_SOURCE_MISMATCH", "APPROVAL_DIGEST_MISMATCH",
                        "APPROVAL_NOT_YET_VALID", "APPROVAL_EXPIRED", "APPROVAL_GATE_DENIED", "APPROVAL_EVIDENCE_MISMATCH",
                        "APPROVAL_SELF_ATTESTED")
    sch = SC.load_schema(AP.SCHEMA_FILE)
    assert sch["properties"]["schema_version"]["const"] == AP.SCHEMA_VERSION == "adp-kiro-backfill-approval/v1"
    assert tuple(sch["required"]) == AP.FIELDS and sch["additionalProperties"] is False
    v = SC._lite().Validator(sch)
    assert v.validate(approval(budget(), registry())) == [] and not v.unsupported


def test_valid_approval_verifies_against_both_synthetic_registries():
    for reg in (registry(), permitted_registry()):
        out = AP.verify_budget_approval(budget(), approval(budget(), reg), reg, NOW)
        assert out["gate_code"] == "PERMITTED" and out["budget_digest"] == AP.budget_digest(budget())


def test_self_attested_budget_alone_is_not_sufficient(tmp_path):
    t = FakeTransport()
    with pytest.raises(B.BackfillError) as e:
        B.run_backfill(root_of(tmp_path), budget(), registry(), t, NOW, sleep=lambda s: None)
    assert e.value.code == "APPROVAL_MISSING" and t.calls == [] and not root_of(tmp_path).exists()


@pytest.mark.parametrize("change", [{"pages": PAGES[:3]}, {"max_requests_total": 21}, {"batch_size": 3}, {"terms_ref": "other"},
                                    {"max_analysis_per_session": 4}, {"min_delay_seconds": 2}, {"max_pages": 3, "pages": PAGES[:3]}])
def test_any_budget_change_invalidates_the_approval(tmp_path, change):
    reg = registry()
    a = approval(budget(), reg)
    t = FakeTransport()
    with pytest.raises(B.BackfillError) as e:
        go(tmp_path, t, budget(**change), reg, approval=a)
    assert e.value.code == "APPROVAL_DIGEST_MISMATCH" and t.calls == [] and not root_of(tmp_path).exists()


def test_self_attested_fields_are_outside_the_digest_and_the_approval_window_governs():
    assert AP.BUDGET_APPROVAL_FIELDS == ("approver", "approved_on", "expires_on")
    assert AP.budget_digest(budget()) == AP.budget_digest(budget(approver="someone-else"))
    reg = registry()
    with pytest.raises(AP.ApprovalError) as e:  # extending the budget expiry does not extend the approval
        AP.verify_budget_approval(budget(expires_on="2027-06-30"), approval(budget(), reg, expires_on="2026-12-08"), reg, NOW)
    assert e.value.code == "APPROVAL_EXPIRED"


@pytest.mark.parametrize("approved_by", ["synthetic-human", " synthetic-human ", "Synthetic-Human", "SYNTHETIC-HUMAN\t"])
def test_approval_by_the_budget_author_is_refused(tmp_path, approved_by):
    """XR-2 v1 Minor 3: approved_by equal to the budget approver (trimmed, case-insensitive) is a self-attested approval."""
    reg = registry()
    assert budget()["approver"] == "synthetic-human"
    a = approval(budget(), reg, approved_by=approved_by)
    with pytest.raises(AP.ApprovalError) as e:
        AP.verify_budget_approval(budget(), a, reg, NOW)
    assert e.value.code == "APPROVAL_SELF_ATTESTED"
    t = FakeTransport()
    with pytest.raises(B.BackfillError) as e:
        go(tmp_path, t, reg=reg, approval=a)
    assert e.value.code == "APPROVAL_SELF_ATTESTED" and t.calls == [] and not root_of(tmp_path).exists()


@pytest.mark.parametrize("author", [None, "", "   ", 7])
def test_budget_without_a_named_author_cannot_be_approved(author):
    reg = registry()
    bud = budget()
    if author is None:
        bud.pop("approver")
    else:
        bud["approver"] = author
    with pytest.raises(AP.ApprovalError) as e:
        AP.verify_budget_approval(bud, approval(bud, reg), reg, NOW)
    assert e.value.code == "APPROVAL_SELF_ATTESTED"


def test_a_different_approver_passes_the_separation_check():
    reg = registry()
    out = AP.verify_budget_approval(budget(approver="synthetic-human"), approval(budget(), reg, approved_by="synthetic-human-2"), reg, NOW)
    assert out["approved_by"] == "synthetic-human-2"


def test_budget_id_and_source_mismatch(tmp_path):
    reg = registry()
    with pytest.raises(AP.ApprovalError) as e:
        AP.verify_budget_approval(budget(budget_id="syn-budget-2"), approval(budget(), reg), reg, NOW)
    assert e.value.code == "APPROVAL_DIGEST_MISMATCH"
    with pytest.raises(AP.ApprovalError) as e:
        AP.verify_budget_approval(budget(), approval(budget(), reg, source_id="syn-other"), reg, NOW)
    assert e.value.code == "APPROVAL_SOURCE_MISMATCH"


@pytest.mark.parametrize("over,now,code", [
    ({"expires_on": "2026-12-08"}, NOW, "APPROVAL_EXPIRED"),
    ({"expires_on": "2026-12-09"}, NOW + timedelta(hours=23, minutes=59), None),  # valid through the whole UTC day
    ({"expires_on": "2026-12-09"}, NOW + timedelta(days=1), "APPROVAL_EXPIRED"),
    ({"approved_at": "2026-12-09T00:00:01Z"}, NOW, "APPROVAL_NOT_YET_VALID"),
    ({"approved_at": "2026-12-09T00:00:00Z"}, NOW, None)])
def test_approval_dates(over, now, code):
    reg = registry()
    a = approval(budget(), reg, **over)
    if code is None:
        assert AP.verify_budget_approval(budget(), a, reg, now)
    else:
        with pytest.raises(AP.ApprovalError) as e:
            AP.verify_budget_approval(budget(), a, reg, now)
        assert e.value.code == code


def test_approval_expiring_between_sessions_stops_the_next_session(tmp_path):
    reg = registry()
    a = approval(budget(), reg, expires_on="2026-12-09")
    t = FakeTransport()
    assert go(tmp_path, t, reg=reg, approval=a)["status"] == "BATCH_DONE"
    with pytest.raises(B.BackfillError) as e:
        B.run_backfill(root_of(tmp_path), budget(), reg, t, NOW + timedelta(days=1), sleep=lambda s: None, approval=a)
    assert e.value.code == "APPROVAL_EXPIRED" and len(t.calls) == 2


def _evidence_doc(**rec):
    doc = copy.deepcopy(registry())
    doc["sources"][0]["permission_evidence"]["ACQUIRE"].update(rec)
    return doc


def test_evidence_change_invalidates_the_approval(tmp_path):
    a = approval(budget(), registry())
    renewed = _evidence_doc(confirmed_at="2026-12-02")  # still PERMITTED, but not the evidence that was approved
    assert PG.acquire_allowed(SID, renewed, NOW)
    t = FakeTransport()
    with pytest.raises(B.BackfillError) as e:
        go(tmp_path, t, reg=renewed, approval=a)
    assert e.value.code == "APPROVAL_EVIDENCE_MISMATCH" and t.calls == []
    with pytest.raises(AP.ApprovalError) as e:
        AP.verify_budget_approval(budget(), approval(budget(), registry(), permission_evidence_ref=AP.EVIDENCE_REF_PREFIX + "1" * 64),
                                  registry(), NOW)
    assert e.value.code == "APPROVAL_EVIDENCE_MISMATCH"


GATE_DENIALS = {
    "expired": lambda: _evidence_doc(expires_at="2026-12-08"),  # an expired explicit time-limited grant (restored A3; the WP8a collection-first change had dropped it)
    "revoked": lambda: _evidence_doc(revoked=True, revoked_at="2026-12-05"),
    "unconfirmed": lambda: reg_doc(synth("ACQUIRE", "UNCONFIRMED", "good", sid=SID, endpoints=list(PAGES))),
    "acquire_prohibited": lambda: synthetic_registry([SID], prohibit_acquire=True),  # was no_acquire_evidence; absence alone no longer refuses
    "gate_says_no": registry,  # a permitted registry, but the gate entry point is patched to deny
}


@pytest.mark.parametrize("case", sorted(GATE_DENIALS))
def test_gate_denial_refuses_the_approval(tmp_path, monkeypatch, case):
    r = GATE_DENIALS[case]()
    a = approval(budget(), registry())
    if case == "gate_says_no":
        monkeypatch.setattr(PG, "acquire_allowed", lambda *x, **k: PG._deny("SOURCE_DISABLED", "ACQUIRE", SID))
    t = FakeTransport()
    with pytest.raises(B.BackfillError) as e:
        go(tmp_path, t, reg=r, approval=a)
    assert e.value.code == "APPROVAL_GATE_DENIED" and t.calls == [] and not root_of(tmp_path).exists()


def test_absent_or_stale_acquire_evidence_is_not_a_gate_denial_but_an_expired_grant_is():
    """Old test_expired_or_absent_acquire_evidence_is_not_a_gate_denial (WP8a): any expired or absent evidence was allowed as UNCONFIRMED.
    New contract (A3): absent evidence and a stale confirmation (no permitting basis) are allowed as COLLECTABLE_PERMISSION_UNCONFIRMED, never PERMITTED;
    an expired explicit time-limited grant (permitting basis, lapsed period) is refused with EVIDENCE_EXPIRED, with or without conditions."""
    stale = _evidence_doc(expires_at="2026-12-08", basis=["HUMAN_DECISION"])
    for r in (stale, synthetic_registry([SID])):
        d = PG.acquire_allowed(SID, r, NOW)
        assert d.allowed and d.code == "COLLECTABLE_PERMISSION_UNCONFIRMED" and d.state == "UNCONFIRMED"
    d = PG.acquire_allowed(SID, _evidence_doc(expires_at="2026-12-08"), NOW)
    assert not d.allowed and d.code == "EVIDENCE_EXPIRED" and d.state == "PROHIBITED"


def test_approval_uses_the_real_gate_entry_point(monkeypatch):
    calls = []
    real = PG.acquire_allowed
    monkeypatch.setattr(PG, "acquire_allowed", lambda *a, **k: (calls.append(a[0]), real(*a, **k))[1])
    AP.verify_budget_approval(budget(), approval(budget(), registry()), registry(), NOW)
    assert calls == [SID]
    src = (REPO / "src/adp/kiro_approval.py").read_text(encoding="utf-8")
    assert "PG.acquire_allowed(" in src and "evaluate(" not in src and "_evaluate" not in src


def test_every_real_kiro_source_is_denied_by_the_approval_check():
    reg = Registry.load()
    for s in reg.sources(package_id="kiro"):
        b = budget(source_id=s["source_id"], budget_id="syn-" + s["source_id"])
        with pytest.raises(AP.ApprovalError) as e:
            AP.verify_budget_approval(b, approval(b, reg), reg, NOW)
        # a disabled source is stopped by the Gate. The two Crew sources enabled by the owner (2026-12-19) pass the collection-first Gate but hold no
        # recorded permission evidence, so no backfill approval can be matched to one: still refused, never a grant.
        assert e.value.code == ("APPROVAL_EVIDENCE_MISMATCH" if s["enabled"] else "APPROVAL_GATE_DENIED"), s["source_id"]


@pytest.mark.parametrize("mutate", [
    lambda a: a.update(extra="x"), lambda a: a.pop("approved_by"), lambda a: a.update(schema_version="adp-kiro-backfill-approval/v0"),
    lambda a: a.update(budget_digest="ABC"), lambda a: a.update(approved_at="2026-12-01"), lambda a: a.update(expires_on="31.12.2026"),
    lambda a: a.update(expires_on="2026-02-30"), lambda a: a.update(approved_at="2026-12-31T00:00:00Z", expires_on="2026-12-30"),
    lambda a: a.update(approved_by="   "), lambda a: a.update(approval_id="X"), lambda a: a.update(permission_evidence_ref="synthetic"),
    lambda a: a.update(budget_id=7)])
def test_malformed_approval(mutate):
    a = approval(budget(), registry())
    mutate(a)
    with pytest.raises(AP.ApprovalError) as e:
        AP.verify_budget_approval(budget(), a, registry(), NOW)
    assert e.value.code == "APPROVAL_MALFORMED"


@pytest.mark.parametrize("bad", ["not a record", 7, ["x"]])
def test_non_object_approval_or_bad_now(bad):
    with pytest.raises(AP.ApprovalError) as e:
        AP.verify_budget_approval(budget(), bad, registry(), NOW)
    assert e.value.code in ("APPROVAL_MALFORMED", "APPROVAL_MISSING")
    with pytest.raises(AP.ApprovalError) as e:
        AP.verify_budget_approval(budget(), approval(budget(), registry()), registry(), "2026-12-09")
    assert e.value.code == "APPROVAL_MALFORMED"


def test_approval_from_a_file(tmp_path):
    p = tmp_path / "approval.json"
    p.write_text(json.dumps(approval(budget(), registry())), encoding="utf-8")
    assert go(tmp_path, FakeTransport(), approval=str(p))["status"] == "BATCH_DONE"
    assert load(tmp_path)["approval"]["approval_id"] == "syn-approval-1"
    for path, code in ((tmp_path / "missing.json", "APPROVAL_MISSING"), (tmp_path / "bad.json", "APPROVAL_MALFORMED")):
        if code == "APPROVAL_MALFORMED":
            path.write_text("{not json", encoding="utf-8")
        with pytest.raises(B.BackfillError) as e:
            go(tmp_path / "x", FakeTransport(), approval=str(path))
        assert e.value.code == code


def test_new_module_imports_no_network_library():
    tree = ast.parse((REPO / "src/adp/kiro_approval.py").read_text(encoding="utf-8"))
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0:
            mods.add((n.module or "").split(".")[0])
    assert not mods & {"socket", "urllib", "http", "requests", "ssl", "subprocess", "httpx", "aiohttp"}


# ================================================================================ 3. run state consistency, recovery

def prefix_state(tmp_path, keys=("guid:syn-a", "guid:syn-b", "guid:syn-c"), status="COMPLETE", **extra):
    """Synthetic state in the pre review round 1 style: keys in `seen`, never analysed, no pending_analysis, no analysed."""
    st = RS.new_state("syn-budget-1", SID, NOW)
    del st["pending_analysis"]
    st["status"], st["sessions"], st["requests_total"] = status, 1, len(PAGES)
    st["seen"] = {k: "%064x" % i for i, k in enumerate(keys)}
    for u in PAGES:
        st["pages"][u] = {"status": "DONE", "body_sha256": "0" * 64, "entry_keys": [], "idempotency_key": RS.idempotency_key(SID, u, "syn-budget-1")}
    st["pages"][PAGES[0]]["entry_keys"] = sorted(keys)
    st.update(extra)
    RS.save(str(root_of(tmp_path)), st, NOW)
    return RS.load(str(root_of(tmp_path)))


def codes(findings):
    return [f.code for f in findings]


def test_pre_fix_state_is_detected_and_recovered_then_analysed_once(tmp_path):
    st = prefix_state(tmp_path)
    f = RS.check_consistency(st)
    assert codes(f) == ["SEEN_NOT_ANALYSED"] * 3 and all("legacy" in x.detail for x in f)
    assert RS.plan_recovery(st) == sorted(st["seen"])
    before = copy.deepcopy(st)
    st2, keys = RS.apply_recovery(root_of(tmp_path), st, NOW + timedelta(hours=1))
    assert keys == sorted(before["seen"]) and st2["pending_analysis"] == keys
    saved = load(tmp_path)
    assert saved["seen"] == before["seen"] and saved["pages"] == before["pages"]  # evidence kept, nothing deleted
    assert [e["action"] for e in saved["recovery_log"]] == ["REQUEUE_FOR_ANALYSIS"]
    assert saved["recovery_log"][0]["state_sha256_before"] == before["state_sha256"]
    assert RS.check_consistency(saved) == []
    assert sorted(os.listdir(root_of(tmp_path))) == [RS.STATE_FILE]  # atomic write, lock released, no temp file
    # idempotent: a second recovery finds nothing and writes nothing
    raw = (root_of(tmp_path) / RS.STATE_FILE).read_bytes()
    assert RS.apply_recovery(root_of(tmp_path), None, NOW + timedelta(hours=2))[1] == []
    assert (root_of(tmp_path) / RS.STATE_FILE).read_bytes() == raw
    # the next session requests nothing (COMPLETE) and analyses the re-queued keys, then the state is consistent
    calls, t = [], FakeTransport()
    r = go(tmp_path, t, analyze=calls.append)
    assert t.calls == [] and r["ai_analysis"] == "REQUESTED" and calls == [keys] and r["pending_analysis"] == []
    assert RS.check_consistency(load(tmp_path)) == [] and sorted(load(tmp_path)["analysed"]) == keys
    # a no-update run after that still suppresses analysis
    r = go(tmp_path, t, analyze=calls.append)
    assert r["outcome"] == "NO_UPDATES" and r["ai_analysis"] == "SKIPPED" and r["analyze_called"] is False and len(calls) == 1


def test_normal_runs_stay_consistent(tmp_path):
    calls = []
    bud = budget(batch_size=4, max_analysis_per_session=3)
    for _ in range(4):
        go(tmp_path, FakeTransport(), bud, analyze=calls.append)
        assert RS.check_consistency(load(tmp_path)) == []
    st = load(tmp_path)
    assert st["pending_analysis"] == [] and sorted(st["analysed"]) == sorted(st["seen"]) == sorted(sum(calls, []))
    assert RS.plan_recovery(st) == []


def test_digest_mismatch_between_analysed_and_seen_is_requeued(tmp_path):
    st = prefix_state(tmp_path, pending_analysis=[], analysed={"guid:syn-a": "f" * 64, "guid:syn-b": "%064x" % 1,
                                                                "guid:syn-c": "%064x" % 2})
    assert codes(RS.check_consistency(st)) == ["DIGEST_MISMATCH"]
    assert RS.apply_recovery(root_of(tmp_path), st, NOW)[1] == ["guid:syn-a"]


@pytest.mark.parametrize("extra,code", [
    ({"pending_analysis": ["guid:ghost"], "analysed": {}}, "PENDING_NOT_SEEN"),
    ({"pending_analysis": [], "analysed": {"guid:ghost": "0" * 64, "guid:syn-a": "%064x" % 0, "guid:syn-b": "%064x" % 1,
                                           "guid:syn-c": "%064x" % 2}}, "ANALYSED_NOT_SEEN"),
    ({"pending_analysis": ["guid:syn-a", "guid:syn-a", "guid:syn-b", "guid:syn-c"], "analysed": {}}, "PENDING_DUPLICATE")])
def test_findings_that_need_a_human_refuse_auto_recovery(tmp_path, extra, code):
    st = prefix_state(tmp_path, **extra)
    assert code in codes(RS.check_consistency(st))
    raw = (root_of(tmp_path) / RS.STATE_FILE).read_bytes()
    with pytest.raises(RS.KiroRunStateError) as e:
        RS.plan_recovery(st)
    assert e.value.code == "RECOVERY_REQUIRES_HUMAN" and code in str(e.value)
    with pytest.raises(RS.KiroRunStateError):
        RS.apply_recovery(root_of(tmp_path), st, NOW)
    assert (root_of(tmp_path) / RS.STATE_FILE).read_bytes() == raw and not os.path.exists(root_of(tmp_path) / RS.LOCK_FILE)


def test_page_key_missing_from_seen_needs_a_human(tmp_path):
    st = prefix_state(tmp_path, pending_analysis=[], analysed={})
    st["pages"][PAGES[1]]["entry_keys"] = ["guid:never-seen"]
    st["state_sha256"] = RS._digest(st)
    assert "PAGE_KEY_NOT_SEEN" in codes(RS.check_consistency(st))
    with pytest.raises(RS.KiroRunStateError) as e:
        RS.plan_recovery(st)
    assert e.value.code == "RECOVERY_REQUIRES_HUMAN"


def test_invalid_state_digest_refuses_recovery(tmp_path):
    prefix_state(tmp_path)
    path = root_of(tmp_path) / RS.STATE_FILE
    d = json.loads(path.read_text(encoding="utf-8"))
    d["seen"]["guid:injected"] = "0" * 64  # tampered: the digest no longer matches
    path.write_text(json.dumps(d), encoding="utf-8")
    raw = path.read_bytes()
    assert codes(RS.check_consistency(d)) == ["STATE_DIGEST_INVALID"]
    for call in (lambda: RS.plan_recovery(d), lambda: RS.apply_recovery(root_of(tmp_path), d, NOW),
                 lambda: RS.apply_recovery(root_of(tmp_path), None, NOW)):
        with pytest.raises(RS.KiroRunStateError) as e:
            call()
        assert e.value.code == "RECOVERY_REQUIRES_HUMAN"
    assert path.read_bytes() == raw and not os.path.exists(root_of(tmp_path) / RS.LOCK_FILE)


def test_recovery_refuses_a_stale_review_and_a_missing_state(tmp_path):
    st = prefix_state(tmp_path)
    RS.apply_recovery(root_of(tmp_path), st, NOW)
    with pytest.raises(RS.KiroRunStateError) as e:  # `st` is the state before the first recovery
        RS.apply_recovery(root_of(tmp_path), st, NOW)
    assert e.value.code == "RECOVERY_STATE_CHANGED"
    with pytest.raises(RS.KiroRunStateError) as e:
        RS.apply_recovery(tmp_path / "kiro-empty", None, NOW)
    assert e.value.code == "RECOVERY_NO_STATE"
    with pytest.raises(RS.KiroRunStateError) as e:
        RS.apply_recovery(tmp_path / "not-kiro", None, NOW)
    assert e.value.code == "STATE_ROOT_NOT_KIRO"


def test_duplicate_run_is_refused_for_recovery_and_backfill(tmp_path):
    st = prefix_state(tmp_path)
    RS.acquire_lock(str(root_of(tmp_path)), "kiro-run-other", NOW)
    with pytest.raises(RS.KiroRunStateError) as e:
        RS.apply_recovery(root_of(tmp_path), st, NOW)
    assert e.value.code == "DUPLICATE_RUN"
    t = FakeTransport()
    with pytest.raises(RS.KiroRunStateError) as e:
        go(tmp_path, t)
    assert e.value.code == "DUPLICATE_RUN" and t.calls == []
    assert load(tmp_path)["pending_analysis"] == []  # nothing changed while the other run holds the lock
    assert RS.release_lock(str(root_of(tmp_path)), "kiro-run-other")


def test_bad_analysed_field_is_corrupt(tmp_path):
    with pytest.raises(RS.KiroRunStateError) as e:  # prefix_state saves, then load refuses it
        prefix_state(tmp_path, analysed=["guid:syn-a"])
    assert e.value.code == "STATE_CORRUPT"


# ============================================================================================ 4. inventory schema

INV_SCHEMA = "kiro-inventory.schema.json"
PIN_AT = datetime(2026, 12, 1, 9, 0, 0, tzinfo=timezone.utc)
ROW = {"label": "IDE", "ui_category": "ide", "approved_by": "reviewer", "approved_at": "2026-12-01"}


def inventories():
    pin = KP.pin_response("syn-page", "https://docs.example/c", b"x", PIN_AT, '"e"', None)
    pin2 = KP.pin_response("syn-feed", "https://feed.example/changelog/p1.xml", rss(1), PIN_AT)
    return [KD.build_inventory("kiro", make_entries())[0], KD.build_inventory("kiro", make_entries(), [pin], [ROW])[0],
            KD.build_inventory("kiro", make_entries(), [pin2, pin])[0], KD.build_inventory("kiro", [])[0]]


def test_inventories_of_the_synthetic_tests_match_the_schema():
    v = SC._lite().Validator(SC.load_schema(INV_SCHEMA))
    for inv in inventories():
        assert v.validate(inv) == [] and KD.verify_inventory(inv) == []
    assert not v.unsupported and v.ignored == set()
    sch = SC.load_schema(INV_SCHEMA)
    assert sch["properties"]["schema_version"]["const"] == KD.INVENTORY_SCHEMA
    assert sorted(sch["definitions"]["division"]["enum"]) == sorted(KD.PACKAGE_DIVISIONS + (KD.UNCLASSIFIED,))


@pytest.mark.parametrize("mutate", [
    lambda i: i.pop("pins"), lambda i: i.update(extra=1), lambda i: i["records"][0].update(division="models"),
    lambda i: i["records"][0].update(content_sha256="x"), lambda i: i["records"][0].update(functional_classification="product"),
    lambda i: i["records"][0].pop("publishable"), lambda i: i["records"][0].update(text="body"),
    lambda i: i["pins"][0].update(etag='"e"'), lambda i: i["pins"][0].update(url="http://docs.example/c"),
    lambda i: i["counts"]["by_division"].update(models=1), lambda i: i.update(schema_version="adp-kiro-inventory/v2"),
    lambda i: i["records"][0].update(source_refs=[["syn-page", "html"]])])
def test_schema_rejects_malformed_inventories(mutate):
    inv = copy.deepcopy(inventories()[1])
    mutate(inv)
    assert SC.validate(inv, INV_SCHEMA)


def test_inventory_schema_is_consistent_with_the_input_manifest_schema():
    inv, man = SC.load_schema(INV_SCHEMA), SC.load_schema("kiro-input-manifest.schema.json")
    ipin, mpin = inv["definitions"]["pin"], man["definitions"]["pin"]
    shared = set(ipin["properties"])
    assert shared <= set(mpin["properties"]) and set(ipin["required"]) <= set(mpin["required"])
    for k in shared:
        assert ipin["properties"][k] == mpin["properties"][k], k
    assert inv["properties"]["package"] == man["properties"]["package"]
    assert inv["definitions"]["record"]["properties"]["content_sha256"] == mpin["properties"]["content_sha256"]
    # a real pin of the manifest, projected the way build_inventory projects it, is a valid inventory pin
    pin = KP.pin_response("syn-page", "https://docs.example/c", b"x", PIN_AT, '"e"', None)
    assert SC._lite().Validator(man).validate({"schema_version": "adp-kiro-input-manifest/v1", "package": "kiro",
                                               "generated_at": "2026-12-01T09:00:00Z", "inputs": [pin],
                                               "inputs_sha256": "0" * 64, "manifest_sha256": "0" * 64}) == []
    projected = {k: pin[k] for k in shared}
    assert KD.build_inventory("kiro", [], [pin])[0]["pins"] == [projected]
    assert SC._lite().Validator(inv).validate(KD.build_inventory("kiro", [], [pin])[0]) == []


# ================================================================== 5. Kiro Scheduled Task definition (read only)

KIRO_JSON = REPO / "docs/ops/scheduled-tasks/kiro.json"
# Every place of kiro.json that refers to the AI-DLC run state, its state tree or its documents (audit of WP7.1-D).
AIDLC_REF = re.compile(r"evidence/runs|run-state-(verify|decide|persist|restore)|adp-run-state/v1|scheduled-run-state\.md|"
                       r"manifest-(build|rebuild|bind)|--state-dir|AI-DLC")
AUDITED = {
    "$.steps[3].action": {"evidence/runs", "run-state-verify"},
    "$.session.cap_rule": {"run-state-decide"},
    "$.steps[5].action": {"run-state-decide"},
    "$.steps[6].action": {"run-state-decide", "run-state-persist", "run-state-restore", "manifest-bind", "manifest-build", "manifest-rebuild"},
    "$.steps[7].action": {"run-state-persist"},
    "$.steps[8].action": {"run-state-persist"},
    "$.steps[10].action": {"run-state-persist", "manifest-bind"},
    "$.steps[11].action": {"run-state-persist"},
    "$.steps[13].action": {"--state-dir"},
    "$.run_state.schema_version": {"adp-run-state/v1"},
    "$.run_state.state_root": {"evidence/runs"},
    "$.run_state.decision_command": {"run-state-decide"},
    "$.run_state.rules[4]": {"--state-dir"},
    "$.run_state.work_state_note": {"evidence/runs"},
    "$.run_state.doc": {"scheduled-run-state.md"},
    "$.dual_agent.role_prompts.agent": {"AI-DLC"},
}


def _refs(o, p="$"):
    out = {}
    if isinstance(o, dict):
        for k, v in o.items():
            out.update(_refs(v, "%s.%s" % (p, k)))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            out.update(_refs(v, "%s[%d]" % (p, i)))
    elif isinstance(o, str):
        hits = {m.group(0) for m in AIDLC_REF.finditer(o)}
        if hits:
            out[p] = hits
    return out


# docs/ops/scheduled-tasks/kiro.json changed on main after the Phase 2 baseline (OPS hotfix, receipt retirement, handoff flow, Delivery Gate;
# the baseline bytes e16d429f... stay readable as a legacy pin in src/adp/scheduled_definition_pins.json, verified against git). A byte pin of the
# current file would block every legitimate definition edit, so the contract is checked by property: the definition stays unregistered and
# disabled, and carries the same Scheduled Task contract as aidlc.json (test-contract-mapping.md).
def test_kiro_task_stays_not_registered_disabled_and_unchanged():
    raw = KIRO_JSON.read_bytes()
    d = json.loads(raw.decode("utf-8"))
    assert d["status"] == "NOT_REGISTERED" and d["enabled"] is False and d["package"] == "kiro"
    a = json.loads((KIRO_JSON.parent / "aidlc.json").read_text(encoding="utf-8"))
    assert a["package"] == "aidlc" and d.keys() == a.keys()
    # the contract of the Scheduled Task is the same for both packages: dual agent flow, cap 3, NO_UPDATES, no single agent or template fallback
    assert d["session"]["session_cap"] == a["session"]["session_cap"] == 3
    assert d["session"]["no_updates_rule"] == a["session"]["no_updates_rule"] and "NO_UPDATES" in d["session"]["no_updates_rule"]
    assert d["analysis_path"] == a["analysis_path"] and d["analysis_path"]["forbidden_command"] == "python3 -m adp.cli run"
    assert d["analysis_path"]["required_method"] == "DUAL_AGENT_INTEGRATED"
    assert [s["id"] for s in d["steps"]] == [s["id"] for s in a["steps"]]
    assert d["dual_agent"]["flow"] == a["dual_agent"]["flow"] and set(d["dual_agent"]["skipped_on_no_updates"]) == set(a["dual_agent"]["skipped_on_no_updates"])
    flat = json.dumps(d)
    for word in ("Runtime Gate", "Delivery Gate", "run-targets-verify", "carried_over", "independent", "Draft PR", "FAILED_SUBAGENT_UNAVAILABLE"):
        assert word in flat, word
    assert "one Draft PR" in flat and "limits.carried_over" in d["session"]["cap_rule"]
    diff = subprocess.run(["git", "status", "--porcelain", "--", str(KIRO_JSON.relative_to(REPO))], cwd=REPO,
                          capture_output=True, text=True, check=True).stdout
    assert diff.strip() == ""


def test_kiro_json_is_not_in_the_registered_scheduled_task_list():
    # Static repository definitions only: a definition counts as registered when its status is not NOT_REGISTERED or it is enabled.
    # This cannot prove that nothing is registered in Kiro Web (external state this repository cannot read); it only stops the repository
    # from declaring kiro.json registered or enabled.
    registered = sorted(p.name for p in KIRO_JSON.parent.glob("*.json")
                        if (lambda d: d.get("status") != "NOT_REGISTERED" or d.get("enabled") is not False)(json.loads(p.read_text(encoding="utf-8"))))
    assert "kiro.json" in {p.name for p in KIRO_JSON.parent.glob("*.json")}
    assert "kiro.json" not in registered, registered


def test_kiro_task_aidlc_run_state_references_match_the_audit():
    d = json.loads(KIRO_JSON.read_text(encoding="utf-8"))
    assert _refs(d) == AUDITED
    book = (REPO / "docs/ops/kiro-operations-runbook.md").read_text(encoding="utf-8")
    for path in AUDITED:
        assert "`%s`" % path in book, path
