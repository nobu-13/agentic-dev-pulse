"""Collection-first policy (WP8a FEAT-002). Property tests over the permission gate, check_stage, the registry and sources.json.

The policy is product-neutral: a synthetic third package ("zeta") is used throughout, and the same properties are then run on every
source of the shipped sources.json. Synthetic data only, no network. Old->new mapping: docs/design/phase-2/collection-policy.md.
"""
import copy
import hashlib
import itertools
import json
import os

import pytest
from adp import permission_gate as G
from adp import registry as R
from adp.registry import Registry, RegistryError, source_scope, validate_registry
from adp.util import REPO_ROOT, read_json
from adp_helpers import NOW, make_source, KIRO_DEV_ENABLED

DOC_DIR = os.path.join(str(REPO_ROOT), "docs", "design", "phase-2")
FIRST = ("ACQUIRE", "PROCESS", "PUBLISH")
SOURCES_ARRAY_SHA256 = "f8f48a980e07a1caf810011c2f9eeeea7bf2e88f3370cccd6990d2951bf773a3"  # canonical JSON of sources.json "sources" after the raw-text-only-in-private-repo wording of the six kiro.dev redistribution notes (was ff13b49b... after the review fix (redistribution notes of the six kiro.dev sources state the restore-archive content; was b536f2e7... after the WP10 entry_pages field of the six kiro.dev sources (was 6b26acb8... after the WP9 kiro.dev collection targets, before that 166c221a... after the owner enablement of the two Crew sources, 9bffcd79... at 9877d24))
AIDLC_ENABLED = {"aidlc-git-files", "aidlc-pinned-files", "aidlc-tags", "aidlc-release-meta"}
CREW_ENABLED = {"kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # Crew: enabled by the owner; KIRO_DEV_ENABLED: WP9 collection targets. Enabled by the owner (approval comment PR 18 issuecomment-7860922052)


def classification(scope="IN_SCOPE", prohibitions=()):
    return {"scope": scope, "prohibition_review": "RESOLVED", "scope_reason": "synthetic", "confirmed_terms": [], "unconfirmed": ["synthetic"],
            "collectable_range": "synthetic", "technical_method": "synthetic",
            "known_prohibitions": [{"stages": list(st), "text": "synthetic known prohibition"} for st in prohibitions]}


def zeta(state="UNCONFIRMED", scope="IN_SCOPE", prohibitions=(), sid="zeta-releases", **over):
    """An enabled source of a hypothetical third product. No permission is recorded for any stage unless `state` says so."""
    s = make_source(sid=sid, package="zeta", **over)
    s.pop("classification", None)
    s["eligibility_status"] = "ELIGIBLE"
    for key in G.STAGE_PERMISSION_KEY.values():
        s[key] = {"state": state, "basis": ["NONE"], "evidence": "synthetic"}
    s["conditions"] = []
    s["classification"] = classification(scope, prohibitions)
    return s


def evidence(stage, **over):
    rec = {"basis": ["WRITTEN_PERMISSION"], "scope": [stage], "confirmed_at": "2026-12-01", "expires_at": "2099-12-31",
           "revoked": False, "revoked_at": None}
    rec.update(over)
    return rec


def doc(*sources):
    return {"schema_version": "adp-sources/v1", "sources": list(sources)}


# ---- absence of permission is not a stop reason, and is never a grant ---------------------------------------------

@pytest.mark.parametrize("stage", FIRST)
@pytest.mark.parametrize("state", ["UNCONFIRMED", "CONDITIONAL", "GRANTED"])
def test_absent_permission_does_not_block_and_is_never_recorded_as_granted(stage, state):
    s = zeta(state)
    if state == "CONDITIONAL":
        s["conditions"] = [{"text": "c", "satisfied": True}]
    d = G.evaluate(s, stage, NOW)
    assert d.allowed and bool(d)
    assert d.code == G.COLLECTABLE_CODE and d.state == "UNCONFIRMED" and d.state != G.PERMITTED
    assert d.code not in (G.ALLOWED_CODE,) and G.COLLECTABLE_CODE in G.ALLOWED_CODES
    assert d.detail  # names the strict reason that no permission is on record


@pytest.mark.parametrize("stage", FIRST)
def test_a_valid_permission_record_is_still_reported_as_permitted(stage):
    s = zeta("GRANTED")
    for key in G.STAGE_PERMISSION_KEY.values():
        s[key]["basis"] = ["WRITTEN_PERMISSION"]
    s["permission_evidence"] = {stage: evidence(stage)}
    d = G.evaluate(s, stage, NOW)
    assert d.allowed and d.code == "PERMITTED" and d.state == "PERMITTED"


def test_the_gate_never_writes_a_grant():
    for stage, state in itertools.product(G.STAGES, ("UNCONFIRMED", "CONDITIONAL", "NOT_GRANTED")):
        s = zeta(state)
        before = copy.deepcopy(s)
        G.evaluate(s, stage, NOW)
        G.evaluate_strict(s, stage, NOW)
        assert s == before and "permission_evidence" not in s


# ---- known restrictions still stop -------------------------------------------------------------------------------

@pytest.mark.parametrize("stage", G.STAGES)
def test_a_known_prohibition_blocks_only_its_stage(stage):
    s = zeta(prohibitions=[(stage,)])
    d = G.evaluate(s, stage, NOW)
    assert not d.allowed and d.code == "KNOWN_PROHIBITION" and d.state == "PROHIBITED"
    for other in set(FIRST) - {stage}:
        assert G.evaluate(s, other, NOW).allowed  # stages are decided independently


@pytest.mark.parametrize("stage", FIRST)
def test_other_known_restrictions_block(stage):
    cases = {
        "STATE_NOT_GRANTED": zeta("NOT_GRANTED"),
        "STATE_NOT_APPLICABLE": zeta("NOT_APPLICABLE"),
        "SOURCE_DISABLED": zeta(enabled=False),
        "SOURCE_OUT_OF_SCOPE": zeta(scope="OUT_OF_SCOPE"),
        "SOURCE_NOT_ELIGIBLE": dict(zeta(), eligibility_status="EXCLUDED"),
        "REEVAL_OVERDUE": zeta(reeval_due="2026-12-08"),
        "CONDITIONS_UNSATISFIED": dict(zeta("CONDITIONAL"), conditions=[{"text": "c", "satisfied": False}]),
        "FORBIDDEN_BASIS": dict(zeta(), processing_permission={"state": "UNCONFIRMED", "basis": ["ROBOTS_TXT"], "evidence": "x"},
                                automation_permission={"state": "UNCONFIRMED", "basis": ["ROBOTS_TXT"], "evidence": "x"},
                                publication_permission={"state": "UNCONFIRMED", "basis": ["ROBOTS_TXT"], "evidence": "x"}),
        "EVIDENCE_REVOKED": dict(zeta(), permission_evidence={stage: evidence(stage, revoked=True, revoked_at="2026-12-05")}),
        "EVIDENCE_MALFORMED": dict(zeta(), permission_evidence={stage: "yes"}),
    }
    if stage == "ACQUIRE":
        cases["ROBOTS_DISALLOWED"] = zeta(robots_status="DISALLOWED")
    for code, s in cases.items():
        d = G.evaluate(s, stage, NOW)
        assert not d.allowed and d.code == code, (stage, code, d)


def test_robots_disallowed_stops_acquire_even_when_the_registry_state_is_unconfirmed():
    s = zeta(robots_status="DISALLOWED")
    assert G.evaluate(s, "ACQUIRE", NOW).code == "ROBOTS_DISALLOWED"
    assert G.evaluate(s, "PROCESS", NOW).allowed


def test_unregistered_unknown_stage_and_invalid_registry_still_fail_closed():
    reg = doc(zeta())
    assert G.permit("nope-nope", "ACQUIRE", reg, NOW).code == "SOURCE_UNREGISTERED"
    assert G.permit("zeta-releases", "collect", reg, NOW).code == "UNKNOWN_STAGE"
    assert G.permit("zeta-releases", "ACQUIRE", {"sources": []}, NOW).code == "REGISTRY_INVALID"
    assert G.permit("zeta-releases", "ACQUIRE", reg, NOW).code == G.COLLECTABLE_CODE


def test_a_disabled_source_is_refused_at_runtime_by_every_entry_point():
    reg = doc(zeta(enabled=False, enabled_at=None, enabled_by=None))
    for fn in (G.acquire_allowed, G.process_allowed, G.publish_allowed, G.redistribute_allowed):
        d = fn("zeta-releases", reg, NOW)
        assert not d and d.code == "SOURCE_DISABLED"
    assert R.check_stage(reg["sources"][0], "collect", NOW) == (False, "SOURCE_DISABLED")


def test_scope_is_separate_from_enabled():
    s = zeta(scope="OUT_OF_SCOPE")
    assert s["enabled"] is True and source_scope(s) == "OUT_OF_SCOPE"
    assert Registry(doc(s), now=NOW).get("zeta-releases")["enabled"] is True  # valid registry: scope does not change `enabled`
    assert G.permit("zeta-releases", "ACQUIRE", doc(s), NOW).code == "SOURCE_OUT_OF_SCOPE"
    assert R.check_stage(s, "collect", NOW) == (False, "OUT_OF_SCOPE")
    off = zeta(enabled=False, enabled_at=None, enabled_by=None)
    assert off["classification"]["scope"] == "IN_SCOPE" and off["enabled"] is False  # in scope does not enable


def test_scope_is_derived_for_an_entry_without_a_classification():
    s = make_source()
    s.pop("classification", None)
    assert source_scope(s) == "IN_SCOPE"
    assert source_scope(dict(s, eligibility_status="EXCLUDED")) == "OUT_OF_SCOPE"
    assert source_scope(dict(s, mvp_adoption="OUT_OF_SCOPE")) == "OUT_OF_SCOPE"
    assert source_scope(dict(s, classification=classification("OUT_OF_SCOPE"))) == "OUT_OF_SCOPE"


# ---- the four stages stay distinct -------------------------------------------------------------------------------

@pytest.mark.parametrize("state", ["UNCONFIRMED", "CONDITIONAL"])
def test_acquirable_does_not_imply_redistributable(state):
    s = zeta(state)
    if state == "CONDITIONAL":
        s["conditions"] = [{"text": "c", "satisfied": True}]
    for stage in FIRST:
        assert G.evaluate(s, stage, NOW).allowed
    d = G.evaluate(s, "REDISTRIBUTE", NOW)
    assert not d.allowed and d.code in ("STATE_UNCONFIRMED", "EVIDENCE_MISSING") and d.state == "UNCONFIRMED"


def test_redistribution_needs_its_own_permission_and_evidence_whatever_the_other_stages_hold():
    s = zeta("GRANTED")
    for key in G.STAGE_PERMISSION_KEY.values():
        s[key]["basis"] = ["WRITTEN_PERMISSION"]
    s["permission_evidence"] = {st: evidence(st) for st in FIRST}
    for st in FIRST:
        assert G.evaluate(s, st, NOW).code == "PERMITTED"
    assert G.evaluate(s, "REDISTRIBUTE", NOW).code == "EVIDENCE_MISSING"  # granted state, no REDISTRIBUTE record: still refused
    s["permission_evidence"]["REDISTRIBUTE"] = evidence("REDISTRIBUTE")
    assert G.evaluate(s, "REDISTRIBUTE", NOW).code == "PERMITTED"


def test_strict_reading_is_unchanged_for_every_stage():
    s = zeta()
    for st in G.STAGES:
        d = G.evaluate_strict(s, st, NOW)
        assert not d.allowed and d.code == "STATE_UNCONFIRMED"


# ---- registry and check_stage ------------------------------------------------------------------------------------

def test_an_enabled_classified_entry_may_carry_an_unconfirmed_automation_permission():
    s = zeta()
    assert not validate_registry(doc(s), NOW)
    legacy = copy.deepcopy(s)
    del legacy["classification"]
    assert "ENABLED_WITHOUT_AUTOMATION_PERMISSION" in {c for c, _ in validate_registry(doc(legacy), NOW)}
    prohibited = zeta("NOT_GRANTED")
    assert "ENABLED_WITHOUT_AUTOMATION_PERMISSION" in {c for c, _ in validate_registry(doc(prohibited), NOW)}


def test_granted_still_needs_a_basis_and_no_restriction_found_alone_is_not_a_grant():
    s = zeta()
    s["processing_permission"] = {"state": "GRANTED", "basis": ["NONE"], "evidence": "x"}
    assert "GRANTED_WITHOUT_BASIS" in {c for c, _ in validate_registry(doc(s), NOW)}


def test_classification_is_validated():
    for mutate in (lambda c: c.pop("scope"), lambda c: c.update(scope="MAYBE"), lambda c: c.update(scope_reason=""), lambda c: c.pop("prohibition_review"),
                   lambda c: c.update(prohibition_review="MAYBE"),
                   lambda c: c.update(known_prohibitions=[{"stages": [], "text": "x"}]),
                   lambda c: c.update(known_prohibitions=[{"stages": ["NOPE"], "text": "x"}]), lambda c: c.pop("unconfirmed")):
        s = zeta()
        mutate(s["classification"])
        with pytest.raises(RegistryError):
            Registry(doc(s), now=NOW)
    d = doc(zeta())
    d["classifications"] = {"ghost-source": classification()}
    assert "CLASSIFICATION_UNKNOWN_SOURCE" in {c for c, _ in validate_registry(d, NOW)}


def test_check_stage_follows_the_same_policy_for_a_classified_entry():
    s = zeta()
    for st in ("collect", "process", "publish"):
        assert R.check_stage(s, st, NOW) == (True, None)
    assert R.check_stage(zeta(prohibitions=[("ACQUIRE",)]), "collect", NOW) == (False, "KNOWN_PROHIBITION")
    assert R.check_stage(zeta(prohibitions=[("PROCESS",)]), "process", NOW) == (False, "KNOWN_PROHIBITION")
    assert R.check_stage(zeta("NOT_GRANTED", enabled=True), "process", NOW) == (False, "PROCESS_NOT_GRANTED")
    assert R.check_stage(zeta(reeval_due="2026-12-08"), "collect", NOW) == (False, "REEVAL_OVERDUE")


@pytest.mark.parametrize("stage", ("process", "publish"))
def test_check_stage_refuses_an_out_of_scope_entry_at_every_stage_and_a_not_applicable_state_after_collect(stage):
    assert R.check_stage(zeta(scope="OUT_OF_SCOPE"), stage, NOW) == (False, "OUT_OF_SCOPE")
    assert R.check_stage(zeta("NOT_APPLICABLE"), stage, NOW) == (False, "%s_NOT_GRANTED" % stage.upper())


def test_check_stage_is_unchanged_for_an_entry_without_a_classification():
    s = zeta()
    del s["classification"]
    s["automation_permission"] = {"state": "UNCONFIRMED", "basis": ["NONE"], "evidence": "x"}
    assert R.check_stage(s, "collect", NOW) == (False, "AUTOMATION_PERMISSION_MISSING")
    assert R.check_stage(s, "process", NOW) == (False, "PROCESS_NOT_GRANTED")


# ---- the shipped sources.json ------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def raw():
    return read_json(os.path.join(str(REPO_ROOT), "sources.json"))


def test_every_source_is_classified_with_a_scope_and_a_reason(raw):
    ids = [s["source_id"] for s in raw["sources"]]
    assert sorted(raw["classifications"]) == sorted(ids) and len(ids) == 22  # WP9 added the four kiro.dev changelog .md index sources
    reg = Registry.load()
    for s in reg.sources():
        c = s["classification"]
        assert c["scope"] in ("IN_SCOPE", "OUT_OF_SCOPE") and c["scope_reason"].strip()
        assert c["collectable_range"].strip() and c["technical_method"].strip()
        assert isinstance(c["confirmed_terms"], list) and isinstance(c["unconfirmed"], list) and c["known_prohibitions"] == []
        assert "\u2014" not in json.dumps(c, ensure_ascii=False)


def test_enabled_states_are_unchanged_and_independent_of_scope(raw):
    enabled = {s["source_id"] for s in raw["sources"] if s["enabled"]}
    assert enabled == AIDLC_ENABLED | CREW_ENABLED
    kiro = [s for s in raw["sources"] if s["package_id"] == "kiro"]
    assert len(kiro) == 14 and all(s["enabled"] is (s["source_id"] in CREW_ENABLED) for s in kiro)
    assert all(raw["classifications"][i]["scope"] == "IN_SCOPE" for i in AIDLC_ENABLED)
    in_scope_disabled = [s["source_id"] for s in kiro if raw["classifications"][s["source_id"]]["scope"] == "IN_SCOPE"]
    assert "kiro-changelog-page" in in_scope_disabled  # in scope and still disabled: scope never enables
    assert {s["source_id"] for s in kiro if raw["classifications"][s["source_id"]]["scope"] == "OUT_OF_SCOPE"} == {
        "kiro-docs", "kiro-github-issues", "kiro-github-other"}


def test_the_registry_entries_and_permission_evidence_are_not_modified(raw):
    canon = json.dumps(raw["sources"], sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    assert hashlib.sha256(canon.encode("utf-8")).hexdigest() == SOURCES_ARRAY_SHA256
    assert all("permission_evidence" not in s and "classification" not in s for s in raw["sources"])


def test_the_collection_first_properties_hold_for_every_shipped_source():
    reg = Registry.load()
    for s in reg.sources():
        for stage in G.STAGES:
            d = G.permit(s["source_id"], stage, reg, NOW)
            if not s["enabled"]:
                assert d.code in ("SOURCE_DISABLED",) and not d.allowed
            elif stage == "REDISTRIBUTE":
                assert not d.allowed  # nothing shipped records REDISTRIBUTE evidence
            else:
                assert d.allowed and d.state != "PERMITTED" and d.code == G.COLLECTABLE_CODE  # no evidence is recorded: allowed, not granted
        assert G.evaluate_strict(s, "ACQUIRE", NOW).code != "PERMITTED"


def test_kiro_stays_refused_at_runtime_except_the_two_enabled_crew_sources():
    reg = Registry.load()
    for s in reg.sources(package_id="kiro"):
        for stage in G.STAGES:
            d = G.permit(s["source_id"], stage, reg, NOW)
            if s["source_id"] in CREW_ENABLED and stage != "REDISTRIBUTE":  # CREW_ENABLED includes the WP9 kiro.dev collection targets
                assert d.allowed and d.code == G.COLLECTABLE_CODE and d.state == "UNCONFIRMED"  # allowed, never recorded as a grant
            elif s["source_id"] in CREW_ENABLED:
                assert not d.allowed  # redistribution stays unconfirmed
            else:
                assert d.code == "SOURCE_DISABLED"


# ---- documents ---------------------------------------------------------------------------------------------------

def _read(name):
    with open(os.path.join(DOC_DIR, name), encoding="utf-8") as f:
        return f.read()


def test_the_classification_table_lists_every_source_with_the_registry_scope_and_enabled(raw):
    text = _read("source-classification.md")
    rows = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 8 and cells[0].startswith("`"):
            rows[cells[0].strip("`")] = cells
    assert sorted(rows) == sorted(s["source_id"] for s in raw["sources"])
    for s in raw["sources"]:
        c = rows[s["source_id"]]
        assert c[1] == raw["classifications"][s["source_id"]]["scope"] and c[7] == str(s["enabled"]).lower()
    assert "\u2014" not in text
    for col in ("Source ID", "Scope", "Reason", "Confirmed terms", "Unconfirmed", "Collectable range", "Method", "Enabled"):
        assert col in text


def test_the_policy_doc_exists_and_maps_the_retired_tests():
    text = _read("collection-policy.md")
    assert "\u2014" not in text
    for word in ("COLLECTABLE_PERMISSION_UNCONFIRMED", "REDISTRIBUTE", "evaluate_strict", "old", "known prohibition"):
        assert word in text


# ---- an open prohibition question blocks enabling (review 2026-12-17-064542, issue 5) ------------------------------

def test_an_enabled_source_cannot_keep_an_open_prohibition_question():
    s = zeta()
    assert not validate_registry(doc(s), NOW)
    s["classification"]["prohibition_review"] = "OPEN"
    assert "ENABLED_WITH_OPEN_PROHIBITION_QUESTION" in {c for c, _ in validate_registry(doc(s), NOW)}
    off = copy.deepcopy(s)
    off.update(enabled=False, enabled_at=None, enabled_by=None)
    assert "ENABLED_WITH_OPEN_PROHIBITION_QUESTION" not in {c for c, _ in validate_registry(doc(off), NOW)}  # disabled is fine
    s["classification"]["prohibition_review"] = "RESOLVED"  # answered and recorded by a human
    assert not validate_registry(doc(s), NOW)


def test_rewording_the_free_text_does_not_bypass_the_open_prohibition_guard():
    s = zeta()
    s["classification"]["prohibition_review"] = "OPEN"
    for text in ("the clause may or may not apply", "known_prohibitions", "nothing is pending", "a human confirmed the clause does not apply (recorded)"):
        s["classification"]["unconfirmed"] = [text]
        assert "ENABLED_WITH_OPEN_PROHIBITION_QUESTION" in {c for c, _ in validate_registry(doc(s), NOW)}
    s["classification"]["unconfirmed"] = ["whether the clause applies; add it to known_prohibitions before enabling"]
    s["classification"]["prohibition_review"] = "RESOLVED"  # only the structured field decides
    assert "ENABLED_WITH_OPEN_PROHIBITION_QUESTION" not in {c for c, _ in validate_registry(doc(s), NOW)}


def test_the_shipped_kiro_official_site_sources_stay_disabled_while_the_question_is_open():
    from adp.util import REPO_ROOT, read_json
    d = read_json(str(REPO_ROOT / "sources.json"))
    for sid in ("kiro-changelog-page", "kiro-docs"):  # WP9: the feeds and .md indexes were RESOLVED (no explicit prohibition found) and enabled
        src = next(x for x in d["sources"] if x["source_id"] == sid)
        assert d["classifications"][sid]["prohibition_review"] == "OPEN" and src["enabled"] is False
        on = dict(src, enabled=True, eligibility_status="ELIGIBLE", enabled_by="h", enabled_at="2026-12-01", verified_by="h", verified_at="2026-12-01",
                  reeval_due="2027-12-01")
        assert "ENABLED_WITH_OPEN_PROHIBITION_QUESTION" in {c for c, _ in validate_registry(dict(d, sources=[on]), NOW)}
        reworded = copy.deepcopy(d)
        reworded["classifications"][sid]["unconfirmed"] = ["reworded"]  # free text carries no weight
        assert "ENABLED_WITH_OPEN_PROHIBITION_QUESTION" in {c for c, _ in validate_registry(dict(reworded, sources=[on]), NOW)}


def test_every_shipped_kiro_dev_source_is_open_and_every_enabled_source_is_resolved():
    from adp.util import REPO_ROOT, read_json
    d = read_json(str(REPO_ROOT / "sources.json"))
    for s in d["sources"]:
        c = d["classifications"][s["source_id"]]
        if any("kiro.dev" in e for e in s["endpoints"]) and not s["enabled"]:
            assert c["prohibition_review"] == "OPEN", s["source_id"]
        if any("kiro.dev" in e for e in s["endpoints"]) and s["enabled"]:
            # WP9: RESOLVED records "no explicit prohibition found" on the owner instruction; no permission is recorded as granted
            assert all(s[p]["state"] == "UNCONFIRMED" for p in ("automation_permission", "processing_permission", "publication_permission")), s["source_id"]
            assert s["robots_status"] == "ALLOWED" and "WP9" in s["enabled_by"] and "not formal permission" in s["enabled_by"], s["source_id"]
        if s["enabled"]:
            assert c["prohibition_review"] == "RESOLVED", s["source_id"]
