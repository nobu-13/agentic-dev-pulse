"""Collection-first consistency (WP8b Tracks A1-A3). Synthetic data only, no network.

A1  the REAL view and publish_check accept an already published record whose source is COLLECTABLE_PERMISSION_UNCONFIRMED when nothing
    prohibits PUBLISH, and never rewrite the state to GRANTED.
A2  a disabled source is refused for NEW acquire/process/publish; a record published earlier stays displayable.
A3  a stale confirmation (no explicit time-limited grant) stays UNCONFIRMED and collectable but keeps recorded conditions and known prohibitions;
    an expired explicit time-limited grant, revoked evidence and known prohibitions are refused.
"""
import copy
from pathlib import Path

import pytest

from adp import permission_gate as G
from adp import publish_check as PC
from adp import registry as R
from adp_helpers import NOW, make_registry, make_source, KIRO_DEV_ENABLED
from test_adp_collection_first import classification, evidence, zeta
from test_adp_publish_check import codes, write_tree

STAGES = ("ACQUIRE", "PROCESS", "PUBLISH")
CHECK = {"ACQUIRE": "collect", "PROCESS": "process", "PUBLISH": "publish"}


def displayable(prohibitions=(), state="UNCONFIRMED", **over):
    """A source of the published fixture (package syn, id syn-tags) that is ELIGIBLE with no publication permission on record."""
    s = zeta(state, prohibitions=prohibitions, sid="syn-tags", **over)
    s["package_id"] = "syn"
    s["publication_permission"] = dict(s["publication_permission"], state=state, basis=["NONE"])
    return s


# ---- A1 -----------------------------------------------------------------------------------------------------------

def test_published_record_of_unconfirmed_source_is_accepted_and_state_is_not_rewritten(tmp_path):
    src = displayable()
    reg = make_registry(src)
    assert codes(write_tree(tmp_path), reg) == set()
    assert reg.get("syn-tags")["publication_permission"]["state"] == "UNCONFIRMED"  # never rewritten to GRANTED
    d = G.display_allowed(reg.get("syn-tags"), NOW)
    assert d.allowed and d.code == G.COLLECTABLE_CODE and d.state == "UNCONFIRMED"


def test_without_classification_the_granted_requirement_is_kept(tmp_path):
    src = make_source()
    src["publication_permission"] = dict(src["publication_permission"], state="UNCONFIRMED", basis=["NONE"])
    assert "PUBLICATION_NOT_GRANTED" in codes(write_tree(tmp_path), make_registry(src))


@pytest.mark.parametrize("edit,expected", [
    (lambda s: s.update(eligibility_status="PENDING", enabled=False), "SOURCE_NOT_ELIGIBLE"),
    (lambda s: s.update(classification=classification(prohibitions=[("PUBLISH",)])), "PUBLICATION_NOT_GRANTED"),
    (lambda s: s["classification"].update(prohibition_review="OPEN"), "PUBLICATION_NOT_GRANTED"),
    (lambda s: s["classification"].update(scope="OUT_OF_SCOPE"), "PUBLICATION_NOT_GRANTED"),
    (lambda s: s["publication_permission"].update(state="NOT_GRANTED"), "PUBLICATION_NOT_GRANTED"),
    (lambda s: s.update(permission_evidence={"PUBLISH": evidence("PUBLISH", revoked=True, revoked_at="2026-12-02")}), "PUBLICATION_NOT_GRANTED"),
    (lambda s: s["publication_permission"].update(basis=["ROBOTS_TXT"]), "PUBLICATION_NOT_GRANTED"),
])
def test_known_restrictions_still_refuse_the_published_record(tmp_path, edit, expected):
    src = displayable(enabled=True)
    edit(src)
    # the registry rejects some of these shapes at load (forbidden basis); the gate decision is always checked directly
    if not R.validate_registry({"schema_version": "adp-sources/v1", "sources": [src]}, NOW):
        assert expected in codes(write_tree(tmp_path), make_registry(src))
    assert not G.display_allowed(dict(src, classification=src["classification"]), NOW)


def test_prohibition_of_another_stage_does_not_block_publish_display():
    assert G.display_allowed(displayable(prohibitions=[("REDISTRIBUTE",)]), NOW)


# ---- A2 -----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("stage", STAGES)
def test_new_processing_of_a_disabled_source_is_refused_at_every_stage(stage):
    s = zeta(enabled=False)
    d = G.evaluate(s, stage, NOW)
    assert not d and d.code == "SOURCE_DISABLED"
    assert R.check_stage(s, CHECK[stage], NOW) == (False, "SOURCE_DISABLED")


@pytest.mark.parametrize("stage", STAGES)
def test_an_enabled_source_is_still_allowed_at_every_stage(stage):
    assert G.evaluate(zeta(), stage, NOW).allowed
    assert R.check_stage(zeta(), CHECK[stage], NOW) == (True, None)


def test_published_record_of_a_since_disabled_source_is_still_displayed(tmp_path):
    src = displayable(enabled=False)
    assert not G.publish_allowed("syn-tags", make_registry(src), NOW)  # new publication: refused
    assert codes(write_tree(tmp_path), make_registry(src)) == set()  # existing record: shown
    assert G.display_allowed(src, NOW)


def test_display_also_survives_an_overdue_reevaluation_date_but_not_a_prohibition():
    src = displayable(enabled=False, reeval_due="2020-01-01")
    assert not G.publish_allowed("syn-tags", make_registry(src), NOW)
    assert G.display_allowed(src, NOW)
    src["classification"] = classification(prohibitions=[("PUBLISH",)])
    assert not G.display_allowed(src, NOW)


def test_disabled_source_in_the_real_view_builder_keeps_existing_items_but_not_new_synthetic_ones():
    reg = make_registry(displayable(enabled=False))
    assert G.display_decision("syn-tags", reg, "PROCESS", NOW).allowed
    assert G.display_decision("syn-tags", reg, "PUBLISH", NOW).allowed
    assert not G.process_allowed("syn-tags", reg, NOW)
    assert G.display_decision("nope", reg, "PUBLISH", NOW).code == "SOURCE_UNREGISTERED"


# ---- A3 -----------------------------------------------------------------------------------------------------------

LAPSED = dict(confirmed_at="2025-01-01", expires_at="2026-01-01")
UNMET = [{"text": "attribute the source", "satisfied": False}]
MET = [{"text": "attribute the source", "satisfied": True}]
GRANT_BASES = (["LICENSE"], ["SERVICE_TERMS"], ["WRITTEN_PERMISSION"], ["HUMAN_DECISION", "LICENSE"])
STALE_BASES = (["HUMAN_DECISION"], ["NO_RESTRICTION_FOUND"], ["NONE"], [])


@pytest.mark.parametrize("stage", STAGES + ("REDISTRIBUTE",))
@pytest.mark.parametrize("basis", GRANT_BASES)
@pytest.mark.parametrize("state", ("GRANTED", "UNCONFIRMED"))
@pytest.mark.parametrize("conds", ([], MET, UNMET))
def test_expired_explicit_time_limited_grant_is_refused_at_every_stage(stage, basis, state, conds):
    """Property: a permitting-basis record whose confirmed_at..expires_at period has lapsed is refused whatever the state and conditions."""
    s = zeta(state, permission_evidence={stage: evidence(stage, basis=basis, **LAPSED)})
    s["conditions"] = copy.deepcopy(conds)
    d = G.evaluate(s, stage, NOW)
    assert not d and d.state == "PROHIBITED" and d.code == "EVIDENCE_EXPIRED"
    if stage != "REDISTRIBUTE":
        assert R.check_stage(s, CHECK[stage], NOW) == (False, "EVIDENCE_EXPIRED")
    if state == "UNCONFIRMED":  # a registry document with GRANTED states needs per-stage grant bases; the entry point is covered by the UNCONFIRMED rows
        assert G.permit("zeta-releases", stage, make_registry(s), NOW).code == "EVIDENCE_EXPIRED"


def test_expired_explicit_time_limited_grant_is_refused_in_the_display_rule():
    for basis in GRANT_BASES:
        for conds in ([], MET, UNMET):
            s = displayable(permission_evidence={"PUBLISH": evidence("PUBLISH", basis=basis, **LAPSED)})
            s["conditions"] = copy.deepcopy(conds)
            d = G.display_allowed(s, NOW)
            assert not d and d.code == "EVIDENCE_EXPIRED"
    s = displayable(permission_evidence={"PUBLISH": evidence("PUBLISH", **LAPSED)})
    s["publication_permission"]["state"] = "GRANTED"
    assert not G.display_allowed(s, NOW)


def test_a_grant_still_inside_its_period_is_not_expired():
    for expires in (NOW.date().isoformat(), "2099-12-31"):
        s = zeta("GRANTED", permission_evidence={"PUBLISH": evidence("PUBLISH", expires_at=expires)})
        assert G.evaluate(s, "PUBLISH", NOW).code == "PERMITTED"


@pytest.mark.parametrize("stage", STAGES)
@pytest.mark.parametrize("basis", STALE_BASES)
def test_stale_confirmation_without_a_time_limited_grant_stays_unconfirmed_and_collectable(stage, basis):
    s = zeta("UNCONFIRMED", permission_evidence={stage: evidence(stage, basis=basis, **LAPSED)})
    d = G.evaluate(s, stage, NOW)
    assert d.allowed and d.code == G.COLLECTABLE_CODE and d.state == "UNCONFIRMED"
    assert R.check_stage(s, CHECK[stage], NOW)[0] is True
    if stage == "PUBLISH":
        assert G.display_allowed(displayable(permission_evidence={stage: evidence(stage, basis=basis, **LAPSED)}), NOW)


@pytest.mark.parametrize("stage", STAGES)
@pytest.mark.parametrize("basis", STALE_BASES)
def test_stale_confirmation_keeps_its_unsatisfied_conditions(stage, basis):
    s = zeta("UNCONFIRMED", permission_evidence={stage: evidence(stage, basis=basis, **LAPSED)})
    s["conditions"] = copy.deepcopy(UNMET)
    d = G.evaluate(s, stage, NOW)
    assert not d and d.code == "CONDITIONS_UNSATISFIED"
    assert R.check_stage(s, CHECK[stage], NOW) == (False, "CONDITIONS_UNSATISFIED")
    s["conditions"] = copy.deepcopy(MET)
    assert G.evaluate(s, stage, NOW).allowed
    if stage == "PUBLISH":
        s = displayable(permission_evidence={stage: evidence(stage, basis=basis, **LAPSED)})
        s["conditions"] = copy.deepcopy(UNMET)
        assert not G.display_allowed(s, NOW)


@pytest.mark.parametrize("stage", STAGES)
@pytest.mark.parametrize("basis", GRANT_BASES + STALE_BASES)
def test_known_prohibitions_survive_expired_evidence_of_either_kind(stage, basis):
    s = zeta("GRANTED", prohibitions=[(stage,)], permission_evidence={stage: evidence(stage, basis=basis, **LAPSED)})
    d = G.evaluate(s, stage, NOW)
    assert not d and d.code == "KNOWN_PROHIBITION"
    assert R.check_stage(s, CHECK[stage], NOW) == (False, "KNOWN_PROHIBITION")


def test_expired_evidence_never_becomes_a_redistribution_permission():
    for basis in GRANT_BASES + STALE_BASES:
        s = zeta("GRANTED", permission_evidence={"REDISTRIBUTE": evidence("REDISTRIBUTE", basis=basis, **LAPSED)})
        assert not G.evaluate(s, "REDISTRIBUTE", NOW)


@pytest.mark.parametrize("stage", STAGES)
def test_revoked_evidence_is_refused_by_gate_registry_and_display(stage):
    s = zeta("GRANTED", permission_evidence={stage: evidence(stage, revoked=True, revoked_at="2026-12-02")})
    assert G.evaluate(s, stage, NOW).code == "EVIDENCE_REVOKED"
    assert R.check_stage(s, CHECK[stage], NOW) == (False, "EVIDENCE_REVOKED")
    if stage == "PUBLISH":
        assert not G.display_allowed(s, NOW)


@pytest.mark.parametrize("stage", STAGES)
def test_not_granted_and_known_prohibition_are_refused_by_the_registry_check_too(stage):
    assert R.check_stage(zeta("NOT_GRANTED"), CHECK[stage], NOW)[0] is False
    assert R.check_stage(zeta(prohibitions=[(stage,)]), CHECK[stage], NOW) == (False, "KNOWN_PROHIBITION")


def test_shipped_sources_are_unchanged_by_the_consistency_fix():
    reg = R.Registry.load()
    assert {s["source_id"] for s in reg.sources() if s["enabled"]} == {"aidlc-git-files", "aidlc-pinned-files", "aidlc-tags", "aidlc-release-meta", "kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED
    crew = {"kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # enabled by the owner (approval comment PR 18 issuecomment-7860922052); every other Kiro source stays disabled
    for s in reg.sources(package_id="kiro"):
        assert s["enabled"] is (s["source_id"] in crew)
        for st in STAGES:
            if s["source_id"] in crew and st != "REDISTRIBUTE":
                assert G.permit(s["source_id"], st, reg, NOW).code == G.COLLECTABLE_CODE
            else:
                assert not G.permit(s["source_id"], st, reg, NOW)


def test_an_expired_grant_code_is_a_known_restriction_and_a_refusal_code():
    assert "EVIDENCE_EXPIRED" in G.KNOWN_RESTRICTION_CODES and G.CODE_STATE["EVIDENCE_EXPIRED"] == "PROHIBITED"
    assert "EVIDENCE_EXPIRED" in G.DENIAL_CODES and "EVIDENCE_EXPIRED" not in G.ALLOWED_CODES
