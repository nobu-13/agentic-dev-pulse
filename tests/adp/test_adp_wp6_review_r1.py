"""WP6 review round 1: pending analysis keys survive in state, Ctrl-C propagates, acknowledgement rules, and a static write scan
that checks the script audit classification against the scripts themselves."""
import ast
import json
import os
import re
from datetime import timedelta
from pathlib import Path

import pytest
import wp6_script_scan as SCAN
from adp import kiro_backfill as B
from adp import kiro_run_state as RS
from adp_helpers import NOW
from test_adp_wp6_backfill import PAGES, Sim, budget, registry, rss, run, state

REPO = Path(__file__).resolve().parents[2]
AUDIT = REPO / "docs/design/phase-2/wp6/script-audit-r2.md"


def drain(tmp_path, **kw):
    seen = []
    r = run(tmp_path, kw.pop("sim", Sim()), kw.pop("bud", None) or budget(max_analysis_per_session=100), analyze=seen.append, **kw)
    return r, seen


# ------------------------------------------------------------------------------ Major 1: analysis input is not lost

def test_over_cap_keys_stay_pending_and_are_offered_again(tmp_path):
    seen = []
    bud = budget(batch_size=4, max_analysis_per_session=3)
    r = run(tmp_path, Sim(), bud, analyze=seen.append)  # 8 keys, cap 3
    assert r["status"] == "COMPLETE" and len(seen[0]) == 3 and len(r["pending_analysis"]) == 5
    assert state(tmp_path)["pending_analysis"] == r["pending_analysis"]  # recoverable from the state file alone
    r2 = run(tmp_path, Sim(), bud, analyze=seen.append)
    assert r2["outcome"] == "UPDATES_FOUND" and seen[1] == r["pending_analysis"][:3] and len(r2["pending_analysis"]) == 2
    r3 = run(tmp_path, Sim(), bud, analyze=seen.append)
    assert r3["pending_analysis"] == [] and sorted(sum(seen, [])) == sorted(state(tmp_path)["seen"])  # each key exactly once
    assert run(tmp_path, Sim(), bud, analyze=seen.append)["outcome"] == "NO_UPDATES" and len(seen) == 3


@pytest.mark.parametrize("code", [403, 429])
def test_stopped_session_keys_are_analyzed_after_the_block_is_cleared(tmp_path, code):
    seen = []
    sim = Sim({PAGES[1]: [B.Response(code, b"", {"Retry-After": "60"}), B.Response(200, rss(2))]})
    bud = budget(batch_size=4, max_analysis_per_session=100)
    r = run(tmp_path, sim, bud, analyze=seen.append)
    assert r["status"] == "BLOCKED_ACCESS" and seen == [] and r["ai_analysis"] != "REQUESTED"
    assert len(state(tmp_path)["pending_analysis"]) == 2  # page 1 keys were accepted before the stop
    B.acknowledge_block(tmp_path / "kiro-state", "synthetic-human", NOW + timedelta(days=2))
    r2 = run(tmp_path, sim, bud, analyze=seen.append)
    assert r2["status"] == "COMPLETE" and len(seen) == 1 and sorted(seen[0]) == sorted(state(tmp_path)["seen"])
    assert state(tmp_path)["pending_analysis"] == []


def test_failed_stop_and_budget_stop_keep_keys_pending(tmp_path):
    seen = []
    r = run(tmp_path, Sim({PAGES[1]: [B.Response(404)]}), budget(batch_size=4), analyze=seen.append)
    assert r["status"] == "FAILED" and seen == [] and len(state(tmp_path)["pending_analysis"]) == 2
    r = run(tmp_path / "b", Sim(), budget(batch_size=4, max_requests_total=3, max_requests_per_session=3), analyze=seen.append)
    assert r["status"] == "BUDGET_EXHAUSTED" and seen == [] and len(state(tmp_path / "b")["pending_analysis"]) == 6


@pytest.mark.parametrize("exc", [B.Interrupted(), KeyboardInterrupt()])
def test_interrupted_session_keeps_keys_pending(tmp_path, exc):
    seen = []
    sim = Sim({PAGES[1]: [exc, B.Response(200, rss(2))]})
    bud = budget(batch_size=4, max_analysis_per_session=100)
    try:
        r = run(tmp_path, sim, bud, analyze=seen.append)
        assert r["status"] == "INTERRUPTED"
    except KeyboardInterrupt:
        assert isinstance(exc, KeyboardInterrupt)
    assert seen == [] and len(state(tmp_path)["pending_analysis"]) == 2
    r2 = run(tmp_path, sim, bud, analyze=seen.append)
    assert r2["status"] == "COMPLETE" and sorted(seen[0]) == sorted(state(tmp_path)["seen"])


def test_raising_analyze_keeps_keys_pending_and_the_lock_is_released(tmp_path):
    def boom(keys):
        raise RuntimeError("model unavailable")
    bud = budget(batch_size=4, max_analysis_per_session=100)
    r = run(tmp_path, Sim(), bud, analyze=boom)
    assert r["ai_analysis"] == "FAILED" and r["analyze_error"] == "RuntimeError" and r["analyze_called"] is False
    assert r["status"] == "COMPLETE" and len(state(tmp_path)["pending_analysis"]) == 8
    assert not os.path.exists(tmp_path / "kiro-state" / RS.LOCK_FILE)
    seen = []
    sim = Sim()
    r2 = run(tmp_path, sim, bud, analyze=seen.append)
    assert sim.calls == [] and r2["ai_analysis"] == "REQUESTED" and len(seen[0]) == 8 and state(tmp_path)["pending_analysis"] == []


def test_no_analyze_callable_leaves_keys_pending_not_lost(tmp_path):
    r = run(tmp_path, Sim(), budget(batch_size=4))
    assert r["outcome"] == "UPDATES_FOUND" and r["ai_analysis"] == "NOT_REQUESTED" and len(state(tmp_path)["pending_analysis"]) == 8


def test_state_without_pending_field_loads_and_bad_field_is_corrupt(tmp_path):
    run(tmp_path, Sim(), budget(batch_size=1))
    path = tmp_path / "kiro-state" / RS.STATE_FILE
    st = json.loads(path.read_text(encoding="utf-8"))
    del st["pending_analysis"]
    st["state_sha256"] = RS._digest(st)
    path.write_text(json.dumps(st), encoding="utf-8")
    assert RS.load(str(tmp_path / "kiro-state"))["pending_analysis"] == []
    st["pending_analysis"] = [1]
    st["state_sha256"] = RS._digest(st)
    path.write_text(json.dumps(st), encoding="utf-8")
    with pytest.raises(RS.KiroRunStateError) as e:
        RS.load(str(tmp_path / "kiro-state"))
    assert e.value.code == "STATE_CORRUPT"


# ------------------------------------------------------------------------------------- Minor: Ctrl-C, acknowledgement, root

def test_keyboard_interrupt_propagates_after_state_and_lock_are_safe(tmp_path):
    with pytest.raises(KeyboardInterrupt):
        run(tmp_path, Sim({PAGES[0]: [KeyboardInterrupt()]}))
    st = state(tmp_path)
    assert st["status"] == "INTERRUPTED" and st["in_flight"] == PAGES[0]
    assert not os.path.exists(tmp_path / "kiro-state" / RS.LOCK_FILE)


def test_acknowledge_refused_on_the_day_of_a_403_or_429(tmp_path):
    run(tmp_path, Sim({PAGES[0]: [B.Response(429)]}))
    with pytest.raises(B.BackfillError) as e:
        B.acknowledge_block(tmp_path / "kiro-state", "synthetic-human", NOW + timedelta(hours=5))
    assert e.value.code == "ACK_TOO_EARLY" and state(tmp_path)["status"] == "BLOCKED_ACCESS"
    assert not os.path.exists(tmp_path / "kiro-state" / RS.LOCK_FILE)
    B.acknowledge_block(tmp_path / "kiro-state", "synthetic-human", NOW + timedelta(days=1))


@pytest.mark.parametrize("header,days,ok", [("3", 1, True), ("172800", 1, False), ("172800", 3, True),
                                            ("Fri, 11 Dec 2026 00:00:00 GMT", 1, False), ("Fri, 11 Dec 2026 00:00:00 GMT", 3, True),
                                            ("garbage", 1, False), ("garbage", 400, False)])  # WP7.1-D: invalid fails closed
def test_acknowledge_honors_retry_after(tmp_path, header, days, ok):
    run(tmp_path, Sim({PAGES[0]: [B.Response(403, b"", {"Retry-After": header})]}))
    when = NOW + timedelta(days=days)
    if ok:
        B.acknowledge_block(tmp_path / "kiro-state", "synthetic-human", when)
    else:
        with pytest.raises(B.BackfillError) as e:
            B.acknowledge_block(tmp_path / "kiro-state", "synthetic-human", when)
        assert e.value.code == "ACK_TOO_EARLY"


def test_failed_state_can_be_acknowledged_the_same_day(tmp_path):
    run(tmp_path, Sim({PAGES[0]: [B.Response(404)]}))
    assert state(tmp_path)["status"] == "FAILED"
    B.acknowledge_block(tmp_path / "kiro-state", "synthetic-human", NOW)


def test_foreign_state_files_make_a_root_invalid(tmp_path):
    for name in RS.FOREIGN_STATE_NAMES:
        root = tmp_path / ("kiro-" + name.split(".")[0])
        root.mkdir()
        (root / name).write_text("{}", encoding="utf-8")
        with pytest.raises(RS.KiroRunStateError) as e:
            RS.check_root(str(root))
        assert e.value.code == "STATE_ROOT_FOREIGN"


# ------------------------------------------------------------------------------------- Major 2: script audit vs. the scripts

def audit_blocks():
    blocks = re.findall(r"```json\n(.*?)\n```", AUDIT.read_text(encoding="utf-8"), re.S)
    return json.loads(blocks[0]), json.loads(blocks[1])


@pytest.fixture(scope="module")
def scan():
    return SCAN.scan_dir(REPO / "scripts")


def computed(r):
    if r["fixed"]:
        return "A"
    if r["via_option"]:
        return "B"
    if r["option_only"]:
        return "C"
    return "D" if r["sinks"] else "N"


def test_scanner_detects_writes_to_frozen_evidence_and_ignores_reads():
    src = '''
import os
ROOT = "."
EV = os.path.join(ROOT, "docs", "evidence", "phase-1", "x")
def f():
    with open(os.path.join(EV, "out.json"), "w") as h:
        h.write("x")
def g():
    with open(os.path.join(EV, "in.json")) as h:
        return h.read()
def h(args):
    open(args.out + "/a", "w").close()
'''
    r = SCAN.scan_source(src)
    assert [x[1] for x in r["fixed"]] == ["phase-1"] and r["sinks"] == 2 and r["via_option"] == []
    r = SCAN.scan_source("import os\nEV = os.path.join('docs', 'evidence', 'phase-0', 'a')\nopen(EV, 'w')\n")
    assert r["fixed"]
    r = SCAN.scan_source("import argparse, os\np = argparse.ArgumentParser()\np.add_argument('--out', default='docs/evidence/phase-1/z')\n"
                         "a = p.parse_args()\nopen(os.path.join(a.out, 'k'), 'w')\n")
    assert r["via_option"] and not r["fixed"]
    r = SCAN.scan_source("import argparse, os\np = argparse.ArgumentParser()\np.add_argument('--out', required=True)\n"
                         "a = p.parse_args()\nopen(os.path.join(a.out, 'k'), 'w')\n")
    assert r["option_only"] and not r["fixed"] and not r["via_option"]
    assert SCAN.scan_source("x = 'a'.replace('b', 'c')\nprint(x)\n")["sinks"] == 0


def test_scanner_reports_phase11_write_sinks_without_calling_them_frozen():
    src = "import os\nEV = os.path.join('docs', 'evidence', 'phase-1.1', 'x')\nopen(os.path.join(EV, 'o.json'), 'w')\nopen(os.path.join(EV, 'i.json')).read()\n"
    r = SCAN.scan_source(src)
    assert r["phase11"] == [3] and r["fixed"] == [] and r["via_option"] == []
    r = SCAN.scan_source("import argparse, os\np = argparse.ArgumentParser()\np.add_argument('--out', default='docs/evidence/phase-1.1/z')\n"
                         "a = p.parse_args()\nopen(os.path.join(a.out, 'k'), 'w')\n")
    assert r["phase11"] == [5] and not r["fixed"] and not r["via_option"]
    r = SCAN.scan_source("open('docs/evidence/phase-1.1x/a', 'w')\nopen('docs/evidence/phase-1/a', 'w')\n")
    assert r["phase11"] == [] and [x[1] for x in r["fixed"]] == ["docs/evidence/phase-1/a"]


def test_real_scripts_phase11_sinks_never_overlap_the_frozen_roots(scan):
    for name, r in scan.items():
        assert "phase11" in r, name
        assert not set(r["phase11"]) & {line for line, _ in r["fixed"] + r["via_option"]}, name


def test_every_script_is_classified_once_and_matches_the_static_scan(scan):
    classes, meta = audit_blocks()
    listed = [n for v in classes.values() for n in v]
    assert sorted(listed) == sorted(scan) and len(set(listed)) == len(listed) == meta["counts"]["scripts"]
    flag_guarded, indirect = meta["flag_guarded"], meta["indirect_via_caller"]
    for n in classes["A_fixed_frozen_destination"]:
        if n in indirect:
            assert computed(scan[n]) == "D", n  # no frozen path of its own; written only through its caller
        else:
            assert computed(scan[n]) == "A", (n, scan[n])
    for n in classes["B_frozen_default_overridable"]:
        assert computed(scan[n]) == "B" or n in flag_guarded or n in meta.get("argv_override", {}), (n, scan[n])
    assert computed(scan["recovery_batch"]) == "B" and classes["B2_frozen_default_confined"] == ["recovery_batch"]
    for n in classes["C_caller_chosen_destination"]:
        assert computed(scan[n]) == "C", (n, scan[n])
    for n in classes["D_no_frozen_write"]:
        assert computed(scan[n]) == "D", (n, scan[n])
    for n in classes["N_no_write"]:
        assert computed(scan[n]) == "N" and scan[n]["sinks"] == 0
    # the reverse direction: whatever the scan finds as a frozen write is never filed under a class that denies it
    for n, r in scan.items():
        if r["fixed"] or r["via_option"]:
            assert any(n in classes[k] for k in ("A_fixed_frozen_destination", "B_frozen_default_overridable", "B2_frozen_default_confined")), n


def test_review_findings_are_classified_correctly(scan):
    classes, meta = audit_blocks()
    assert "approved_content_build_verify" in classes["A_fixed_frozen_destination"]
    assert scan["approved_content_build_verify"]["fixed"][0][1].startswith("docs/evidence/phase-1/approved-content-registration")
    assert "backfill_batch" in classes["B_frozen_default_overridable"] and "backfill_batch" in meta["flag_guarded"]
    assert computed(scan["backfill_batch"]) == "A"  # the scan sees the PROGRESS.md write that a flag can switch off
    assert "approved_content_delta" in classes["B_frozen_default_overridable"] and "approved_content_delta" in meta["argv_override"]
    assert "recovery_batch" in classes["B2_frozen_default_confined"]


def test_flag_guard_and_indirect_claims_hold_in_the_source():
    classes, meta = audit_blocks()
    for n, flag in meta["flag_guarded"].items():
        src = (REPO / "scripts" / (n + ".py")).read_text(encoding="utf-8")
        assert 'add_argument("%s"' % flag in src and "if not a.%s" % flag.lstrip("-").replace("-", "_") in src, n
    for n, caller in meta["indirect_via_caller"].items():
        src = (REPO / "scripts" / (caller + ".py")).read_text(encoding="utf-8")
        assert re.search(r"\b%s\.\w+\(" % n, src) and caller in classes["A_fixed_frozen_destination"], n
    src = (REPO / "scripts/recovery_batch.py").read_text(encoding="utf-8")
    assert "refused: --evidence-dir must be below" in src


def test_no_script_writes_to_phase_0_and_data_writers_are_known(scan):
    classes, meta = audit_blocks()
    for n, r in scan.items():
        assert not [x for x in r["fixed"] + r["via_option"] if "phase-0" in x[1]], n
    flagged = sorted(n for n, r in scan.items() if r["data"])
    assert flagged == sorted(meta["data_scan_hits"])
    # the writers of the repository data/ (read from the code, see section 4 of the audit): the registration script and, since main, the
    # script that applies the canonical candidates as merge-gated content updates. The other scan hits only read or copy from data/.
    assert meta["data_writers_verified"] == ["apply_candidates_to_data", "approved_content_register"]
    src = (REPO / "scripts" / "apply_candidates_to_data.py").read_text(encoding="utf-8")
    assert "--check" in src and "DR.build_files" in src and src.count("write_bytes") == 1
    assert set(meta["data_writers_verified"]) <= set(flagged)


def test_audit_counts_follow_the_stated_rule(scan):
    classes, meta = audit_blocks()
    with_sink = [n for n, r in scan.items() if r["sinks"]]
    direct = [n for n, r in scan.items() if r["fixed"] or r["via_option"]]
    # frozen_destination_direct (31) and _total (33) stay pinned: a new script that writes Phase 0/1 evidence must be a reviewed audit revision.
    # The other counts follow the scan (main and later work add scripts that write nothing frozen).
    n_ind = len(meta["indirect_via_caller"])
    assert (len(direct), n_ind) == (31, 2)
    assert meta["counts"] == {"scripts": len(scan), "with_write_construct": len(with_sink), "frozen_destination_direct": 31,
                              "frozen_destination_indirect": 2, "frozen_destination_total": 33, "not_frozen": len(scan) - 33}
    assert sum(len(v) for k, v in classes.items() if k[0] in "AB") == 33
    text = AUDIT.read_text(encoding="utf-8")
    assert "\u2014" not in text and "Changed: nothing under `scripts/`." in text


@pytest.mark.parametrize("header", ["\u00b2", "\u0663", "-5"])
def test_acknowledge_with_unparsable_retry_after_does_not_raise_non_backfill_errors(tmp_path, header):
    """Review v2 Minor: huge or non ASCII digits raised OverflowError or ValueError. Now such a header is treated as unparsable.
    WP7.1-D: an unparsable header is no longer ignored; it fails closed with ACK_TOO_EARLY (still a BackfillError, never another
    exception type)."""
    run(tmp_path, Sim({PAGES[0]: [B.Response(403, b"", {"Retry-After": header})]}))
    with pytest.raises(B.BackfillError) as e:
        B.acknowledge_block(tmp_path / "kiro-state", "synthetic-human", NOW + timedelta(days=1))
    assert e.value.code == "ACK_TOO_EARLY"


def test_argv_option_lookups_are_filed_as_overridable():
    """Review v2 Minor: the scan sees argparse only. A script that reads an option from sys.argv must not be filed as class A
    unless it is listed in `argv_override` and named in the source."""
    classes, meta = audit_blocks()
    for n, opt in meta["argv_override"].items():
        src = (REPO / "scripts" / (n + ".py")).read_text(encoding="utf-8")
        assert '"%s"' % opt in src and "sys.argv" in src and n in classes["B_frozen_default_overridable"], n
    for n in classes["A_fixed_frozen_destination"]:
        tree = ast.parse((REPO / "scripts" / (n + ".py")).read_text(encoding="utf-8"))
        uses = [x for x in ast.walk(tree) if isinstance(x, ast.Attribute) and x.attr == "argv"
                and isinstance(x.value, ast.Name) and x.value.id == "sys"]
        assert not uses or n in ("approved_content_approval", "integrated_wp7_verify"), n  # flag-only reads and an inline code string
