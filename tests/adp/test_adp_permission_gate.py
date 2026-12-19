"""WP2 permission gate: exhaustive truth table, registry failures, real sources, pinned codes. Synthetic data, no network.

Collection-first (WP8a FEAT-002): these tests keep their assertions unchanged but now exercise the permission-on-record reading of the
gate (`evaluate_strict` / `permit_strict`), which answers "is a valid permission recorded". The operational decision (`evaluate` /
`permit` / `*_allowed`) is collection-first and is covered by tests/adp/test_adp_collection_first.py. Old->new mapping:
docs/design/phase-2/collection-policy.md section 6."""
import copy
import itertools
import os
from datetime import datetime, timezone

import pytest
from adp import permission_gate as G
from adp import registry as R
from adp.registry import Registry, validate_registry
from adp_helpers import NOW, make_source, KIRO_DEV_ENABLED

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TRUTH_TABLE_DOC = os.path.join(REPO, "docs", "design", "phase-2", "wp2", "truth-table.md")
PERM_KEY = G.STAGE_PERMISSION_KEY
STATES = ("GRANTED", "NOT_GRANTED", "CONDITIONAL", "UNCONFIRMED", "NOT_APPLICABLE")


def good_record(stage, **over):
    rec = {"basis": ["WRITTEN_PERMISSION"], "scope": [stage], "confirmed_at": "2026-12-01", "expires_at": "2027-12-01",
           "revoked": False, "revoked_at": None}
    rec.update(over)
    return rec


def synth(stage, state="GRANTED", record="good", conds="none", valid_registry=False, **over):
    """Synthetic enabled, eligible source. Only `stage` is configured; all other stages stay UNCONFIRMED without evidence."""
    s = make_source(**over)
    s["eligibility_status"] = "ELIGIBLE"
    for st in G.STAGES:
        s[PERM_KEY[st]] = {"state": "UNCONFIRMED", "basis": ["NONE"], "evidence": "synthetic"}
    s[PERM_KEY[stage]] = {"state": state, "basis": ["WRITTEN_PERMISSION"] if state in ("GRANTED", "CONDITIONAL") else ["NONE"],
                          "evidence": "synthetic"}
    if conds == "satisfied":
        s["conditions"] = [{"text": "c1", "satisfied": True}, {"text": "c2", "satisfied": True}]
    elif conds == "unsatisfied":
        s["conditions"] = [{"text": "c1", "satisfied": True}, {"text": "c2", "satisfied": False}]
    elif conds in ("empty", "none"):
        s["conditions"] = []
    if valid_registry and stage != "ACQUIRE":  # an enabled entry must carry an automation permission to pass validate_registry
        s["automation_permission"] = {"state": "GRANTED", "basis": ["LICENSE"], "evidence": "synthetic"}
    if record is not None:
        rec = RECORDS[record](stage)
        if rec is not None:
            s["permission_evidence"] = {stage: rec}
    return s


# evidence variant -> (record factory, expected code when registry state is GRANTED)
RECORDS = {
    "good": lambda st: good_record(st),
    "none": lambda st: None,
    "revoked": lambda st: good_record(st, revoked=True, revoked_at="2026-12-05"),
    "revoked_date_only": lambda st: good_record(st, revoked=False, revoked_at="2026-12-05"),
    "out_of_scope": lambda st: good_record(st, scope=[s for s in G.STAGES if s != st]),
    "empty_scope": lambda st: good_record(st, scope=[]),
    "expired": lambda st: good_record(st, expires_at="2026-12-08"),
    "expires_today": lambda st: good_record(st, expires_at="2026-12-09"),
    "no_expiry": lambda st: good_record(st, expires_at=None),
    "future_confirmed": lambda st: good_record(st, confirmed_at="2026-12-10"),
    "no_confirmed": lambda st: good_record(st, confirmed_at=None),
    "bad_date": lambda st: good_record(st, expires_at="2027-13-45"),
    "expires_before_confirmed": lambda st: good_record(st, confirmed_at="2026-12-05", expires_at="2026-12-01"),
    "basis_empty": lambda st: good_record(st, basis=[]),
    "basis_none": lambda st: good_record(st, basis=["NONE"]),
    "basis_human": lambda st: good_record(st, basis=["HUMAN_DECISION"]),
    "basis_no_restriction": lambda st: good_record(st, basis=["NO_RESTRICTION_FOUND"]),
    "basis_human_plus_none": lambda st: good_record(st, basis=["NONE", "HUMAN_DECISION"]),
    "basis_robots": lambda st: good_record(st, basis=["ROBOTS_TXT"]),
    "basis_human_plus_license": lambda st: good_record(st, basis=["HUMAN_DECISION", "LICENSE"]),
    "basis_license": lambda st: good_record(st, basis=["LICENSE"]),
    "basis_service_terms": lambda st: good_record(st, basis=["SERVICE_TERMS"]),
    "malformed": lambda st: "yes",
    "missing_revoked": lambda st: {k: v for k, v in good_record(st).items() if k != "revoked"},
}

# (state, record) -> expected code, for registry state GRANTED
GRANTED_EXPECT = {
    "good": "PERMITTED", "none": "EVIDENCE_MISSING", "revoked": "EVIDENCE_REVOKED", "revoked_date_only": "EVIDENCE_REVOKED",
    "out_of_scope": "EVIDENCE_OUT_OF_SCOPE", "empty_scope": "EVIDENCE_OUT_OF_SCOPE", "expired": "EVIDENCE_EXPIRED",
    "expires_today": "PERMITTED", "no_expiry": "EVIDENCE_EXPIRY_MISSING", "future_confirmed": "EVIDENCE_DATE_INVALID",
    "no_confirmed": "EVIDENCE_DATE_INVALID", "bad_date": "EVIDENCE_DATE_INVALID", "expires_before_confirmed": "EVIDENCE_DATE_INVALID",
    "basis_empty": "BASIS_MISSING", "basis_none": "BASIS_MISSING", "basis_human": "BASIS_HUMAN_DECISION_ONLY",
    "basis_no_restriction": "BASIS_INSUFFICIENT", "basis_human_plus_none": "BASIS_HUMAN_DECISION_ONLY",
    "basis_robots": "FORBIDDEN_BASIS", "basis_human_plus_license": "PERMITTED", "basis_license": "PERMITTED",
    "basis_service_terms": "PERMITTED", "malformed": "EVIDENCE_MALFORMED", "missing_revoked": "EVIDENCE_MALFORMED",
}
STATE_EXPECT = {"NOT_GRANTED": "STATE_NOT_GRANTED", "UNCONFIRMED": "STATE_UNCONFIRMED", "NOT_APPLICABLE": "STATE_NOT_APPLICABLE"}
COND_EXPECT = {"none": "CONDITIONS_UNSATISFIED", "empty": "CONDITIONS_UNSATISFIED", "unsatisfied": "CONDITIONS_UNSATISFIED"}


def expected(state, record, conds="none"):
    if state in STATE_EXPECT:
        return STATE_EXPECT[state]
    if state == "CONDITIONAL" and conds != "satisfied":
        return COND_EXPECT[conds]
    return GRANTED_EXPECT[record]


def decide(s, stage):
    return G.evaluate_strict(s, stage, NOW)  # was G.evaluate(...): the permission-on-record reading


# ---- truth table -------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("stage", G.STAGES)
def test_truth_table_registry_state_x_evidence_x_stage(stage):
    n = 0
    for state, record, conds in itertools.product(STATES, RECORDS, ("none", "satisfied", "unsatisfied", "empty")):
        s = synth(stage, state, record, conds)
        d = decide(s, stage)
        want = expected(state, record, conds)
        assert d.code == want, (stage, state, record, conds, d)
        assert d.allowed is (want == "PERMITTED")
        assert d.state == G.CODE_STATE[want]
        assert d.stage == stage and d.source_id == s["source_id"]
        n += 1
    assert n == 5 * len(RECORDS) * 4


def test_only_permitted_state_ever_allows_and_not_applicable_never_allows():
    for stage in G.STAGES:
        for state, record in itertools.product(STATES, RECORDS):
            d = decide(synth(stage, state, record, "satisfied"), stage)
            assert d.allowed == (d.state == "PERMITTED")
            if state == "NOT_APPLICABLE":
                assert not d.allowed and d.state == "NOT_APPLICABLE"
        # even with a perfect evidence record
        assert not decide(synth(stage, "NOT_APPLICABLE", "good"), stage).allowed


def test_no_implicit_inheritance_between_stages():
    for grant, other in itertools.permutations(G.STAGES, 2):
        s = synth(grant, "GRANTED", "good")
        assert decide(s, grant).allowed
        assert not decide(s, other).allowed
        assert decide(s, other).code == "STATE_UNCONFIRMED"
        # other stage marked GRANTED but evidence only recorded for `grant`
        s[PERM_KEY[other]] = {"state": "GRANTED", "basis": ["LICENSE"], "evidence": "synthetic"}
        d = decide(s, other)
        assert d.code == "EVIDENCE_MISSING" and not d.allowed
        # evidence for `grant` whose scope lists `other` still does not serve `other`
        s["permission_evidence"][grant]["scope"] = list(G.STAGES)
        assert decide(s, other).code == "EVIDENCE_MISSING"


def test_all_stage_combinations_are_independent():
    for mask in itertools.product((False, True), repeat=4):
        s = synth("ACQUIRE", "UNCONFIRMED", None)
        s["permission_evidence"] = {}
        for st, on in zip(G.STAGES, mask):
            if on:
                s[PERM_KEY[st]] = {"state": "GRANTED", "basis": ["LICENSE"], "evidence": "synthetic"}
                s["permission_evidence"][st] = good_record(st)
        assert tuple(decide(s, st).allowed for st in G.STAGES) == mask


def test_robots_and_endpoint_alone_never_permit():
    for stage in G.STAGES:
        for robots, ep, record in itertools.product(("ALLOWED", "UNCHECKED"), (True, False, None), ("none", "basis_empty", "basis_none")):
            s = synth(stage, "GRANTED", record, robots_status=robots)
            if ep is not None:
                s["endpoint_verified"] = ep
            d = decide(s, stage)
            assert not d.allowed
            if record != "none" and (robots == "ALLOWED" or ep is True):
                assert d.code == "BASIS_ROBOTS_OR_ENDPOINT_ONLY"
        # a real basis is not strengthened or weakened by robots/endpoint flags
        s = synth(stage, "GRANTED", "good", robots_status="UNCHECKED")
        s["endpoint_verified"] = False
        assert decide(s, stage).allowed
        # registry state UNCONFIRMED plus robots ALLOWED and endpoint verified stays denied
        s = synth(stage, "UNCONFIRMED", "good", robots_status="ALLOWED")
        s["endpoint_verified"] = True
        assert decide(s, stage).code == "STATE_UNCONFIRMED"


def test_robots_disallowed_denies_acquire_only():
    s = synth("ACQUIRE", "GRANTED", "good", robots_status="DISALLOWED")
    assert decide(s, "ACQUIRE").code == "ROBOTS_DISALLOWED"
    for stage in ("PROCESS", "PUBLISH", "REDISTRIBUTE"):
        assert decide(synth(stage, "GRANTED", "good", robots_status="DISALLOWED"), stage).allowed


def test_human_risk_acceptance_alone_never_permits():
    for stage in G.STAGES:
        s = synth(stage, "GRANTED", "basis_human")
        s["permission_evidence"][stage]["basis"] = ["HUMAN_DECISION"]
        s[PERM_KEY[stage]]["basis"] = ["HUMAN_DECISION"]
        s["final_eligibility_approval_note"] = "human approved risk"  # extra data is ignored
        d = decide(s, stage)
        assert d.code == "BASIS_HUMAN_DECISION_ONLY" and not d.allowed
        # a human approval record in final_eligibility does not turn a missing evidence record into a permission
        s2 = synth(stage, "GRANTED", "none")
        s2["final_eligibility"] = {"proposal_status": "HUMAN_REVIEWED", "approval": {"scope": "SOURCE_USE_POLICY_ONLY"}}
        assert decide(s2, stage).code == "EVIDENCE_MISSING"


def test_source_level_denials_apply_to_every_stage():
    for stage in G.STAGES:
        assert decide(synth(stage, enabled=False), stage).code == "SOURCE_DISABLED"
        assert decide(synth(stage, enabled=None), stage).code == "SOURCE_DISABLED"
        for el in ("CONDITIONAL", "PENDING", "EXCLUDED"):
            s = synth(stage)
            s["eligibility_status"] = el
            assert decide(s, stage).code == "SOURCE_NOT_ELIGIBLE"
        for due in ("2026-12-08", None, "garbage"):
            s = synth(stage, reeval_due=due)
            assert decide(s, stage).code == "REEVAL_OVERDUE"
        assert decide(synth(stage, reeval_due="2026-12-09"), stage).allowed
        s = synth(stage)
        s[PERM_KEY[stage]]["basis"] = ["ROBOTS_TXT"]
        assert decide(s, stage).code == "FORBIDDEN_BASIS"


def test_malformed_entries_and_inputs_fail_closed():
    s = synth("ACQUIRE")
    del s["processing_permission"]
    assert decide(s, "PROCESS").code == "EVIDENCE_MALFORMED"
    assert G.evaluate_strict(None, "ACQUIRE", NOW).code == "SOURCE_UNREGISTERED"
    assert G.evaluate_strict("x", "ACQUIRE", NOW).code == "SOURCE_UNREGISTERED"
    for bad in ("collect", "acquire", "", None, 3, ("ACQUIRE",)):
        d = G.evaluate_strict(synth("ACQUIRE"), bad, NOW)
        assert not d.allowed and d.code == "UNKNOWN_STAGE"
    s = synth("ACQUIRE")
    s["permission_evidence"] = []
    assert decide(s, "ACQUIRE").code == "EVIDENCE_MISSING"
    s["permission_evidence"] = None
    assert decide(s, "ACQUIRE").code == "EVIDENCE_MISSING"


def test_evaluate_does_not_mutate_source():
    s = synth("PUBLISH")
    before = copy.deepcopy(s)
    decide(s, "PUBLISH")
    assert s == before


# ---- entry function and registry failures ------------------------------------------------------------------------

def reg_doc(*sources):
    return {"schema_version": "adp-sources/v1", "sources": list(sources)}


def test_entry_function_allows_only_the_granted_stage():
    s = synth("PROCESS", "GRANTED", "good", valid_registry=True)
    doc = reg_doc(s)
    # was process_allowed / acquire_allowed / ...; the permission-on-record reading is permit_strict
    assert G.permit_strict(s["source_id"], "PROCESS", doc, NOW).allowed
    assert G.permit_strict(s["source_id"], "PROCESS", Registry(doc, NOW), NOW)
    for stage, code in (("ACQUIRE", "EVIDENCE_MISSING"), ("PUBLISH", "STATE_UNCONFIRMED"), ("REDISTRIBUTE", "STATE_UNCONFIRMED")):
        d = G.permit_strict(s["source_id"], stage, doc, NOW)
        assert not d and not d.allowed and d.code == code
    assert G.permit_strict(s["source_id"], "PROCESS", doc, NOW).allowed


def test_unregistered_source_denied():
    doc = reg_doc(synth("PROCESS", "GRANTED", "good", valid_registry=True))
    for sid in ("nope-nope", "", None, 5):
        d = G.permit(sid, "PROCESS", doc, NOW)
        assert d.code == "SOURCE_UNREGISTERED" and not d.allowed


def test_invalid_registry_denied_for_every_stage():
    good = synth("PROCESS", "GRANTED", "good", valid_registry=True)
    bad_docs = [
        {"schema_version": "adp-sources/v2", "sources": [good]},
        {"sources": [good]},
        reg_doc(good, copy.deepcopy(good)),  # duplicate id
        reg_doc({"source_id": "syn-tags"}),
    ]
    forbidden = copy.deepcopy(good)
    forbidden["processing_permission"]["basis"] = ["ROBOTS_TXT"]
    bad_docs.append(reg_doc(forbidden))
    bad_ev = copy.deepcopy(good)
    bad_ev["permission_evidence"]["PROCESS"]["scope"] = ["PUBLISH"]
    bad_docs.append(reg_doc(bad_ev))
    for doc in bad_docs:
        for stage in G.STAGES:
            d = G.permit(good["source_id"], stage, doc, NOW)
            assert d.code == "REGISTRY_INVALID" and not d.allowed, (doc, stage)


def test_missing_registry_file_denied(tmp_path):
    d = G.permit("kiro-docs", "ACQUIRE", str(tmp_path / "missing.json"), NOW)
    assert d.code == "REGISTRY_INVALID"


def test_unknown_stage_through_entry_function():
    assert G.permit("kiro-docs", "collect").code == "UNKNOWN_STAGE"


# ---- schema and validate_registry (additive) --------------------------------------------------------------------

def codes(doc):
    return {c for c, _ in validate_registry(doc, NOW)}


def test_legacy_entries_without_new_fields_remain_valid():
    s = make_source()
    assert "permission_evidence" not in s and "endpoint_verified" not in s
    assert codes(reg_doc(s)) == set()


def test_valid_evidence_and_endpoint_flag_accepted():
    s = synth("ACQUIRE", "GRANTED", "good")
    s["endpoint_verified"] = True
    assert codes(reg_doc(s)) == set()


@pytest.mark.parametrize("mutate,code", [
    (lambda e: e["ACQUIRE"].update(scope=["PROCESS"]), "PERMISSION_EVIDENCE_SCOPE_STAGE_MISSING"),
    (lambda e: e["ACQUIRE"].update(confirmed_at="2026-12-05", expires_at="2026-12-01"), "PERMISSION_EVIDENCE_EXPIRES_BEFORE_CONFIRMED"),
    (lambda e: e["ACQUIRE"].update(revoked=True, revoked_at=None), "PERMISSION_EVIDENCE_REVOKED_WITHOUT_DATE"),
    (lambda e: e["ACQUIRE"].update(expires_at="2027-13-45"), "PERMISSION_EVIDENCE_BAD_DATE"),
    (lambda e: e["ACQUIRE"].update(basis=["ROBOTS_TXT"]), "SCHEMA"),
    (lambda e: e["ACQUIRE"].update(scope=["COLLECT"]), "SCHEMA"),
    (lambda e: e.update(COLLECT=good_record("ACQUIRE")), "SCHEMA"),
    (lambda e: e["ACQUIRE"].pop("revoked"), "SCHEMA"),
])
def test_new_registry_error_codes(mutate, code):
    s = synth("ACQUIRE", "GRANTED", "good")
    mutate(s["permission_evidence"])
    assert code in codes(reg_doc(s))


@pytest.mark.parametrize("evidence", [
    {"ACQUIRE": {}}, {"ACQUIRE": None}, {"ACQUIRE": []}, {"ACQUIRE": "x"}, {"BOGUS": good_record("ACQUIRE")}, [], "x",
])
def test_malformed_permission_evidence_returns_errors_and_never_raises(evidence):
    s = synth("ACQUIRE", "GRANTED", "good")
    s["permission_evidence"] = evidence
    assert "SCHEMA" in codes(reg_doc(s))


@pytest.mark.parametrize("record,code", [
    ({}, "PERMISSION_EVIDENCE_SCOPE_STAGE_MISSING"),
    ({"scope": "ACQUIRE"}, "PERMISSION_EVIDENCE_MALFORMED"),
    ({"scope": ["ACQUIRE"], "expires_at": 5}, "PERMISSION_EVIDENCE_BAD_DATE"),
    (None, "PERMISSION_EVIDENCE_MALFORMED"),
    ([], "PERMISSION_EVIDENCE_MALFORMED"),
])
def test_permission_evidence_block_is_total_even_if_the_schema_pass_is_bypassed(monkeypatch, record, code):
    """The semantic block runs after the schema check. Bypass the schema check to prove it reports, not raises, on a missing field or a non-object."""
    s = synth("ACQUIRE", "GRANTED", "good")
    s["permission_evidence"] = {"ACQUIRE": record}
    monkeypatch.setattr(R.schema, "validate", lambda doc, name: [])
    assert code in [c for c, _ in validate_registry(reg_doc(s), NOW)]


def test_endpoint_verified_must_be_boolean():
    s = synth("ACQUIRE")
    s["endpoint_verified"] = "yes"
    assert "SCHEMA" in codes(reg_doc(s))


def test_check_stage_behaviour_unchanged_by_evidence():
    s = synth("PROCESS", "GRANTED", "good")
    assert R.check_stage(s, "process", NOW) == (True, None)
    s["permission_evidence"] = {}
    assert R.check_stage(s, "process", NOW) == (True, None)  # old gate ignores the new field
    assert not G.evaluate_strict(s, "PROCESS", NOW).allowed  # new gate requires it


# ---- real registry -----------------------------------------------------------------------------------------------

CREW_ENABLED = ("kiro-crew-git-files", "kiro-crew-git-tags") + tuple(sorted(KIRO_DEV_ENABLED))  # Crew: enabled by the owner (approval comment PR 18 issuecomment-7860922052); kiro.dev: WP9 collection targets


def test_every_kiro_source_denied_at_every_stage_except_the_two_enabled_crew_sources():
    reg = Registry.load()
    kiro = reg.sources(package_id="kiro")
    assert len(kiro) == 14
    for s in kiro:
        assert "permission_evidence" not in s
        for stage in G.STAGES:
            d = G.permit(s["source_id"], stage, reg)
            assert d.state != "PERMITTED", (s["source_id"], stage, d)  # no Kiro source holds a valid per-stage permission record
            if s["source_id"] in CREW_ENABLED and stage != "REDISTRIBUTE":
                assert s["enabled"] is True and d.allowed and d.code == G.COLLECTABLE_CODE and d.state == "UNCONFIRMED"
            else:
                assert s["enabled"] is (s["source_id"] in CREW_ENABLED)
                assert not d.allowed and d.code in G.DENIAL_CODES
                if s["source_id"] not in CREW_ENABLED:
                    assert d.code == "SOURCE_DISABLED"


def test_every_real_source_is_denied_by_default_registry_load_with_real_clock():
    for s in Registry.load().sources():
        for stage in G.STAGES:
            if s["package_id"] == "kiro" and not (s["source_id"] in CREW_ENABLED and stage != "REDISTRIBUTE"):
                assert not G.permit(s["source_id"], stage).allowed


def test_real_kiro_permission_states_are_not_granted():
    for s in Registry.load().sources(package_id="kiro"):
        assert s["enabled"] is (s["source_id"] in CREW_ENABLED)  # kiro-crew-* entries record GRANTED states without evidence; only the two owner-enabled ones run
        assert s["redistribution_permission"]["state"] in ("UNCONFIRMED", "NOT_GRANTED")


def test_aidlc_sources_check_stage_unchanged():
    reg = Registry.load()
    aid = {s["source_id"]: s for s in reg.sources(package_id="aidlc")}
    now = datetime(2026, 12, 12, tzinfo=timezone.utc)
    for sid in ("aidlc-git-files", "aidlc-tags", "aidlc-release-meta"):
        assert R.check_stage(aid[sid], "collect", now) == (True, None)
        assert "permission_evidence" not in aid[sid]
        # the stricter new gate has no evidence records for the legacy contract, so it denies (fail closed)
        assert G.evaluate_strict(aid[sid], "ACQUIRE", now).code == "EVIDENCE_MISSING"
    for sid in ("aidlc-pages", "aidlc-github-atom", "aidlc-third-party", "aidlc-release-notes"):
        assert R.check_stage(aid[sid], "collect", now) == (False, "SOURCE_DISABLED")
        assert G.evaluate_strict(aid[sid], "ACQUIRE", now).code == "SOURCE_DISABLED"


# ---- pinned codes ------------------------------------------------------------------------------------------------

# Codes added by collection-first (WP8a). Appended after the original list; none of the original codes changed meaning.
NEW_CODES = ["SOURCE_OUT_OF_SCOPE", "KNOWN_PROHIBITION", "COLLECTABLE_PERMISSION_UNCONFIRMED"]
PINNED_CODES = [
    "PERMITTED", "UNKNOWN_STAGE", "REGISTRY_INVALID", "SOURCE_UNREGISTERED", "SOURCE_DISABLED", "SOURCE_NOT_ELIGIBLE",
    "REEVAL_OVERDUE", "STATE_NOT_APPLICABLE", "STATE_NOT_GRANTED", "STATE_UNCONFIRMED", "CONDITIONS_UNSATISFIED",
    "ROBOTS_DISALLOWED", "FORBIDDEN_BASIS", "EVIDENCE_MISSING", "EVIDENCE_MALFORMED", "EVIDENCE_REVOKED",
    "EVIDENCE_OUT_OF_SCOPE", "BASIS_MISSING", "BASIS_ROBOTS_OR_ENDPOINT_ONLY", "BASIS_HUMAN_DECISION_ONLY",
    "BASIS_INSUFFICIENT", "EVIDENCE_DATE_INVALID", "EVIDENCE_EXPIRY_MISSING", "EVIDENCE_EXPIRED",
]


def test_machine_readable_codes_are_pinned():
    assert list(G.CODE_STATE) == PINNED_CODES + NEW_CODES
    assert G.ALLOWED_CODES == ("PERMITTED", "COLLECTABLE_PERMISSION_UNCONFIRMED")
    assert G.STAGES == ("ACQUIRE", "PROCESS", "PUBLISH", "REDISTRIBUTE")
    assert G.STATES == ("PERMITTED", "PROHIBITED", "UNCONFIRMED", "NOT_APPLICABLE")
    assert set(G.CODE_STATE.values()) == set(G.STATES)
    assert G.REGISTRY_STATE_MAP == {"GRANTED": "PERMITTED", "NOT_GRANTED": "PROHIBITED", "CONDITIONAL": "UNCONFIRMED",
                                    "UNCONFIRMED": "UNCONFIRMED", "NOT_APPLICABLE": "NOT_APPLICABLE"}
    assert G.PERMITTING_BASIS == {"LICENSE", "SERVICE_TERMS", "WRITTEN_PERMISSION"}
    assert [c for c, st in G.CODE_STATE.items() if st == "PERMITTED"] == ["PERMITTED"]


def test_every_pinned_code_is_reachable():
    seen = set()
    for stage in G.STAGES:
        for state, record, conds in itertools.product(STATES, RECORDS, ("none", "satisfied")):
            seen.add(decide(synth(stage, state, record, conds), stage).code)
    seen.add(decide(synth("ACQUIRE", enabled=False), "ACQUIRE").code)
    seen.add(G.evaluate_strict(synth("ACQUIRE"), "x", NOW).code)
    seen.add(G.evaluate_strict(None, "ACQUIRE", NOW).code)
    s = synth("ACQUIRE")
    s["eligibility_status"] = "PENDING"
    seen.add(decide(s, "ACQUIRE").code)
    seen.add(decide(synth("ACQUIRE", reeval_due="2020-01-01"), "ACQUIRE").code)
    seen.add(decide(synth("ACQUIRE", "GRANTED", "good", robots_status="DISALLOWED"), "ACQUIRE").code)
    seen.add(G.permit("kiro-docs", "ACQUIRE", reg_doc()).code)  # empty registry: unknown source
    seen.add(G.permit("kiro-docs", "ACQUIRE", {"sources": []}).code)  # invalid registry
    seen.add(decide(synth("ACQUIRE", "GRANTED", "basis_none", robots_status="ALLOWED"), "ACQUIRE").code)
    assert seen == set(PINNED_CODES)  # NEW_CODES are reached in test_adp_collection_first.py


def test_no_network_modules_imported_by_gate():
    import inspect
    src = inspect.getsource(G)
    for word in ("urllib", "socket", "requests", "http.client"):
        assert word not in src


# ---- truth table document ---------------------------------------------------------------------------------------

def render_truth_table():
    lines = []
    lines.append("| # | Registry state | Conditions | Evidence record | Code | Result state | Allowed |")
    lines.append("|---|---|---|---|---|---|---|")
    n = 0
    for state in STATES:
        for record in RECORDS:
            conds_list = ("satisfied",) if state == "CONDITIONAL" else ("n/a",)
            for conds in conds_list:
                n += 1
                c = "satisfied" if conds == "satisfied" else "-"
                code = expected(state, record, "satisfied" if conds == "satisfied" else "none")
                lines.append("| %d | %s | %s | %s | %s | %s | %s |" % (
                    n, state, c, record, code, G.CODE_STATE[code], "yes" if code == "PERMITTED" else "no"))
    for conds in ("none", "empty", "unsatisfied"):
        n += 1
        lines.append("| %d | CONDITIONAL | %s | (any) | %s | %s | no |" % (n, conds, "CONDITIONS_UNSATISFIED", "UNCONFIRMED"))
    return "\n".join(lines)


def test_truth_table_rows_hold_for_every_stage():
    for stage in G.STAGES:
        for state in STATES:
            for record in RECORDS:
                conds = "satisfied" if state == "CONDITIONAL" else "none"
                assert decide(synth(stage, state, record, conds), stage).code == expected(state, record, conds)


def test_truth_table_doc_matches_generated_table():
    text = open(TRUTH_TABLE_DOC, encoding="utf-8").read()
    assert render_truth_table() in text
    assert "\u2014" not in text
    for code in PINNED_CODES:
        assert "`%s`" % code in text
