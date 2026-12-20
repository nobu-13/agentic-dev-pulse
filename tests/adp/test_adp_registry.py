import copy

import pytest
from adp import registry as R
from adp.registry import Registry, RegistryError, validate_registry
from adp_helpers import NOW, make_source, KIRO_DEV_ENABLED


def doc(*sources):
    return {"schema_version": "adp-sources/v1", "sources": list(sources)}


def codes(d, now=NOW):
    return {c for c, _ in validate_registry(d, now)}


def test_real_registry_loads_and_only_the_three_activated_sources_are_enabled():
    reg = Registry.load()
    assert len(reg.sources()) == 22  # + aidlc-pinned-files (TDC 2026-12-14); + four kiro.dev changelog .md index sources (WP9 2026-12-19)
    on = {s["source_id"] for s in reg.sources() if s["enabled"]}
    assert on == {"aidlc-git-files", "aidlc-pinned-files", "aidlc-release-meta", "aidlc-tags", "kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # + aidlc-pinned-files: pinned README/implementation files only (TDC 2026-12-14, decisions 6 and 7)
    assert all(s["enabled_by"] is None and s["verified_by"] is None for s in reg.sources() if s["source_id"] not in on)
    for sid in on:  # a role label, never an invented person; the approval is a chat approval, not GitHub-verified
        s = reg.get(sid)
        if sid.startswith("kiro-crew-"):  # owner enablement (approval comment PR 18 issuecomment-7860922052, 2026-12-19); named owner reference, no final_eligibility record
            assert s["enabled_by"].startswith("nobu-13 (repository owner)") and s["verified_by"] == s["enabled_by"]
            assert s["verified_at"] == s["enabled_at"] == "2026-12-19" and "final_eligibility" not in s
            assert s["redistribution_permission"]["state"] == "UNCONFIRMED"
            continue
        if sid in KIRO_DEV_ENABLED:  # WP9 owner instruction: collection target, no explicit prohibition found, never recorded as granted
            assert s["enabled_by"].startswith("nobu-13 (repository owner), WP9") and "not formal permission" in s["enabled_by"] and s["verified_by"] == s["enabled_by"]
            assert s["verified_at"] == s["enabled_at"] == "2026-12-19" and "final_eligibility" not in s
            assert all(s[p]["state"] == "UNCONFIRMED" for p in R.PERMISSIONS)
            continue
        day, n_items = ("2026-12-14", 4) if sid == "aidlc-pinned-files" else ("2026-12-11", 8)
        assert s["enabled_by"].startswith("ROLE:project-lead") and s["verified_at"] == s["enabled_at"] == day
        assert s["final_eligibility"]["approval"]["github_verified"] is False and len(s["final_eligibility"]["approval"]["items"]) == n_items
    assert reg.packages() == ["aidlc", "kiro"]


def test_each_source_belongs_to_one_package_and_ids_unique():
    ids = [s["source_id"] for s in Registry.load().sources()]
    assert len(ids) == len(set(ids))


def test_kiro_official_site_sources_not_eligible():
    reg = Registry.load()
    for sid in ("kiro-changelog-page",):  # WP9: the HTML page stays CONDITIONAL and disabled; the feeds and .md indexes are collection targets
        s = reg.get(sid)
        assert s["enabled"] is False and s["eligibility_status"] == "CONDITIONAL"
        assert s["automation_permission"]["state"] == "UNCONFIRMED"
    for sid in ("kiro-changelog-feed", "kiro-blog-feed"):
        assert reg.get(sid)["automation_permission"]["state"] == "UNCONFIRMED"  # enabled, never recorded as granted


def test_valid_enabled_source():
    assert codes(doc(make_source())) == set()


def test_enabled_requires_eligible():
    for st in ("CONDITIONAL", "PENDING", "EXCLUDED"):
        assert "ENABLED_NOT_ELIGIBLE" in codes(doc(make_source(eligibility_status=st)))


def test_enabled_requires_automation_permission():
    s = make_source()
    s["automation_permission"]["state"] = "UNCONFIRMED"
    assert "ENABLED_WITHOUT_AUTOMATION_PERMISSION" in codes(doc(s))


def test_unverified_permission_means_disabled():
    s = make_source(verified_by=None)
    assert "ENABLED_UNVERIFIED" in codes(doc(s))
    s = make_source(enabled_by=None)
    assert "ENABLED_WITHOUT_HUMAN_RECORD" in codes(doc(s))
    with pytest.raises(RegistryError):
        Registry(doc(make_source(verified_by=None)), NOW)


@pytest.mark.parametrize("kind", ["ROBOTS_TXT", "FEED_EXISTS", "NON_COMMERCIAL", "ACCESS_SUCCEEDED"])
def test_forbidden_basis_kinds_rejected(kind):
    s = make_source()
    s["automation_permission"]["basis"] = [kind]
    assert "SCHEMA" in codes(doc(s))  # rejected by the schema enum
    with pytest.raises(RegistryError):
        Registry(doc(s))


def test_forbidden_basis_also_checked_semantically():
    s = make_source()
    s["processing_permission"]["basis"] = ["LICENSE"]
    s["processing_permission"]["basis"].append("ROBOTS_TXT")
    assert codes(doc(s))


def test_granted_needs_basis():
    s = make_source()
    s["publication_permission"]["basis"] = ["NONE"]
    assert "GRANTED_WITHOUT_BASIS" in codes(doc(s))


def test_email_in_evidence_rejected():
    s = make_source()
    s["automation_permission"]["evidence"] = "reply from someone@example.org"
    assert "EMAIL_IN_EVIDENCE" in codes(doc(s))


def test_duplicate_source_id_rejected():
    assert "DUPLICATE_SOURCE_ID" in codes(doc(make_source(), make_source()))


def test_missing_field_and_wrong_version_rejected():
    s = make_source()
    del s["project_policy"]
    assert "SCHEMA" in codes(doc(s))
    d = doc(make_source())
    d["schema_version"] = "adp-sources/v0"
    assert "SCHEMA" in codes(d)


def test_quote_limit_cannot_exceed_200():
    s = make_source()
    s["project_policy"]["quote_limit_chars"] = 201
    assert "SCHEMA" in codes(doc(s))


def test_non_manual_needs_endpoints():
    assert "NO_ENDPOINTS" in codes(doc(make_source(endpoints=[])))


def test_stage_collect_conditions():
    s = make_source()
    assert R.check_stage(s, "collect", NOW) == (True, None)
    assert R.check_stage(make_source(enabled=False), "collect", NOW) == (False, "SOURCE_DISABLED")
    assert R.check_stage(make_source(reeval_due="2026-12-01"), "collect", NOW) == (False, "REEVAL_OVERDUE")
    c = make_source()
    c["eligibility_status"] = "CONDITIONAL"
    assert R.check_stage(c, "collect", NOW) == (False, "NOT_ELIGIBLE")
    a = make_source()
    a["automation_permission"]["state"] = "CONDITIONAL"
    assert R.check_stage(a, "collect", NOW) == (False, "AUTOMATION_PERMISSION_MISSING")


def test_stage_permissions_are_independent():
    s = make_source()
    s["processing_permission"]["state"] = "UNCONFIRMED"
    assert R.check_stage(s, "collect", NOW)[0] is True
    assert R.check_stage(s, "process", NOW) == (False, "PROCESS_NOT_GRANTED")
    assert R.check_stage(s, "publish", NOW)[0] is True
    s["publication_permission"]["state"] = "NOT_GRANTED"
    assert R.check_stage(s, "publish", NOW) == (False, "PUBLISH_NOT_GRANTED")


def test_redistribution_not_required():
    s = make_source()
    s["redistribution_permission"]["state"] = "NOT_GRANTED"
    assert R.check_stage(s, "publish", NOW)[0] is True


def test_unknown_stage_and_unknown_source():
    with pytest.raises(ValueError):
        R.check_stage(make_source(), "deploy")
    with pytest.raises(KeyError):
        Registry.load().get("nope")


def test_manual_registration_flag():
    s = make_source()
    assert R.check_manual(s)[0] is True
    s["manual_registration"]["allowed"] = False
    assert R.check_manual(s) == (False, "MANUAL_NOT_ALLOWED")


# ---------------------------------------------------------------- formal activation of the three AI-DLC sources (2026-12-11)
THREE = ("aidlc-git-files", "aidlc-release-meta", "aidlc-tags")


def test_granted_on_no_restriction_only_is_refused_for_entries_with_a_final_eligibility_record():
    s = copy.deepcopy(Registry.load().get("aidlc-tags"))
    s["publication_permission"]["basis"] = ["NO_RESTRICTION_FOUND"]
    assert "GRANTED_ON_NO_RESTRICTION_ONLY" in codes(doc(s))
    s["publication_permission"]["basis"] = ["NO_RESTRICTION_FOUND", "HUMAN_DECISION"]
    assert "GRANTED_ON_NO_RESTRICTION_ONLY" not in codes(doc(s))


def test_enabled_entry_needs_a_reviewed_final_eligibility_with_an_approval_record():
    s = copy.deepcopy(Registry.load().get("aidlc-tags"))
    s["final_eligibility"]["proposal_status"] = "AGENT_PROPOSAL_NOT_APPROVED"
    assert "FINAL_ELIGIBILITY_UNREVIEWED_ENABLED" in codes(doc(s))
    s = copy.deepcopy(Registry.load().get("aidlc-tags"))
    del s["final_eligibility"]["approval"]
    assert "ENABLED_WITHOUT_APPROVAL_RECORD" in codes(doc(s))


def test_existing_invariants_still_apply_to_the_activated_entries():
    s = copy.deepcopy(Registry.load().get("aidlc-git-files"))
    s["verified_by"] = None
    assert "ENABLED_UNVERIFIED" in codes(doc(s))
    s = copy.deepcopy(Registry.load().get("aidlc-git-files"))
    s["enabled_at"] = None
    assert "ENABLED_WITHOUT_HUMAN_RECORD" in codes(doc(s))
    s = copy.deepcopy(Registry.load().get("aidlc-git-files"))
    s["eligibility_status"] = "CONDITIONAL"
    assert "ENABLED_NOT_ELIGIBLE" in codes(doc(s))


def test_a_readme_endpoint_is_outside_the_use_scope_of_aidlc_git_files():
    s = copy.deepcopy(Registry.load().get("aidlc-git-files"))
    s["endpoints"].append("repos/awslabs/aidlc-workflows/contents/README.md")
    assert "ENDPOINT_OUTSIDE_USE_SCOPE" in codes(doc(s))


def test_activated_entries_use_the_agreed_basis_and_never_claim_written_permission():
    reg = Registry.load()
    g = reg.get("aidlc-git-files")
    assert g["automation_permission"]["basis"] == ["SERVICE_TERMS"] and g["processing_permission"]["basis"] == ["LICENSE"]
    assert g["publication_permission"]["basis"] == ["LICENSE"] and g["license"]["spdx"] == "MIT-0"
    for sid in ("aidlc-release-meta", "aidlc-tags"):
        s = reg.get(sid)
        assert s["license"]["spdx"] != "MIT-0"
        for p in ("processing_permission", "publication_permission"):
            assert s[p]["state"] == "GRANTED" and "HUMAN_DECISION" in s[p]["basis"] and "LICENSE" not in s[p]["basis"]
    for sid in THREE:
        s = reg.get(sid)
        assert s["rate_limit"]["self_imposed"]["conditional_get"] is False
        assert all("WRITTEN_PERMISSION" not in s[p]["basis"] for p in R.PERMISSIONS)
        assert s["final_eligibility"]["approval"]["scope"] == "SOURCE_USE_POLICY_ONLY"
        assert "HUMAN_APPROVED" not in str(s["final_eligibility"]["approval"]["items"])


def test_other_sources_stay_disabled_and_release_notes_stay_out():
    reg = Registry.load()
    for s in reg.sources():
        if s["source_id"] not in THREE + ("aidlc-pinned-files", "kiro-crew-git-files", "kiro-crew-git-tags") + tuple(KIRO_DEV_ENABLED):  # pinned files (TDC 2026-12-14); the two Crew sources were enabled by the owner (2026-12-19)
            assert s["enabled"] is False, s["source_id"]
    assert reg.get("aidlc-release-notes")["eligibility_status"] == "CONDITIONAL"
    assert R.check_stage(reg.get("aidlc-release-notes"), "collect", NOW) == (False, "SOURCE_DISABLED")
    for sid in THREE:
        assert R.check_stage(reg.get(sid), "collect", NOW) == (True, None)


def test_enabled_official_site_source_with_open_or_missing_prohibition_review_is_refused():
    # Replaces the removed OFFICIAL_SITE_ENABLED package check: registry validation is the barrier for enabled kiro.dev sources.
    # Classifications live in the top-level `classifications` map of sources.json.
    from adp.util import REPO_ROOT, read_json
    import os
    raw = read_json(os.path.join(str(REPO_ROOT), "sources.json"))
    kiro = [s["source_id"] for s in raw["sources"] if s["enabled"] and any("kiro.dev" in e for e in s["endpoints"])]
    assert kiro and not validate_registry(raw, NOW)
    for sid in kiro:
        assert raw["classifications"][sid]["prohibition_review"] == "RESOLVED"
        d = copy.deepcopy(raw)
        d["classifications"][sid]["prohibition_review"] = "OPEN"
        assert ("ENABLED_WITH_OPEN_PROHIBITION_QUESTION", sid) in validate_registry(d, NOW)
