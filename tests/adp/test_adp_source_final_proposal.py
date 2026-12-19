"""Source eligibility final (WP1, WP2, WP4): the committed evidence and the PROPOSED registry. Offline; reads committed files only."""
import json
import pathlib
import re

from adp.registry import Registry, validate_registry

ROOT = pathlib.Path(__file__).resolve().parents[2]
EV = ROOT / "docs" / "evidence" / "phase-1" / "source-eligibility-final"
PROPOSED = json.loads((EV / "sources.proposed.json").read_text(encoding="utf-8"))
CURRENT = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
THREE = ("aidlc-git-files", "aidlc-release-meta", "aidlc-tags")
HEX40 = re.compile(r"^[0-9a-f]{40}$")


TDC_ADDED = "aidlc-pinned-files"
# Enabled by the repository owner on 2026-12-19 (approval comment PR 18 issuecomment-7860922052). Only the enablement record and the permission evidence text changed.
CREW_ENABLED = ("kiro-crew-git-files", "kiro-crew-git-tags")
WP9_CHANGED = ("kiro-changelog-feed", "kiro-blog-feed")  # WP9 (2026-12-19): kiro.dev collection targets (tests/adp/test_adp_wp9_kiro_sources.py)
WP9_ADDED = ("kiro-changelog-md", "kiro-changelog-ide-md", "kiro-changelog-cli-md", "kiro-changelog-web-md")
CREW_CHANGED_FIELDS = {"enabled", "enabled_at", "enabled_by", "verified_at", "verified_by", "automation_permission", "processing_permission", "publication_permission"}


def only_crew_enablement_differs(cur, old):
    assert {k for k in set(cur) | set(old) if cur.get(k) != old.get(k)} <= CREW_CHANGED_FIELDS
    assert cur["enabled"] is True and cur["redistribution_permission"]["state"] == "UNCONFIRMED"

def by(doc):
    return {s["source_id"]: s for s in doc["sources"]}


BASE_COMMIT = "52f4c81"  # the commit of the proposal: sources.json before the formal activation of 2026-12-11


def base_sources_json():
    import subprocess
    r = subprocess.run(["git", "show", "%s:sources.json" % BASE_COMMIT], cwd=str(ROOT), capture_output=True)
    return r.stdout.decode("utf-8") if r.returncode == 0 else None


def test_only_the_three_sources_changed_since_the_proposal_and_they_are_formally_enabled():
    base = base_sources_json()
    if base is None:
        return  # git history not available in this clone
    old = by(json.loads(base))
    cur = by(CURRENT)
    # TDC (2026-12-14) added one entry, aidlc-pinned-files, right after aidlc-git-files (tests/adp/test_pinned_files_source.py checks it)
    assert list(old) == [k for k in cur if k != TDC_ADDED and k not in WP9_ADDED]
    cur = {k: v for k, v in cur.items() if k != TDC_ADDED and k not in WP9_ADDED}
    for sid, s in cur.items():
        if sid in WP9_CHANGED:
            continue
        if sid in CREW_ENABLED:
            only_crew_enablement_differs(s, old[sid])
        elif sid not in THREE:
            assert s == old[sid], sid
            assert s["enabled"] is False
    for sid in THREE:
        s = cur[sid]
        assert s["enabled"] is True and s["eligibility_status"] == "ELIGIBLE" and s["reeval_due"] == "2027-03-11"
        assert s["final_eligibility"]["proposal_status"] == "HUMAN_REVIEWED"
        assert s["rate_limit"]["self_imposed"] == {"max_requests_per_run": 30, "min_interval_s": 1, "conditional_get": False}
        for p in ("automation_permission", "processing_permission", "publication_permission"):
            assert s[p]["state"] == "GRANTED" and set(s[p]["basis"]) != {"NO_RESTRICTION_FOUND"} and "WRITTEN_PERMISSION" not in s[p]["basis"]
        assert "No individual permission was requested from or received from GitHub or AWS" in json.dumps(s)
    assert cur["aidlc-git-files"]["endpoints"] == ["repos/awslabs/aidlc-workflows/contents/CHANGELOG.md"]
    assert cur["aidlc-git-files"]["final_eligibility"]["use_scope_paths"] == ["CHANGELOG.md"]
    for sid in ("aidlc-release-meta", "aidlc-tags"):
        assert "HUMAN_DECISION" in cur[sid]["processing_permission"]["basis"] and cur[sid]["license"]["spdx"] == "UNKNOWN"


def test_proposed_registry_is_valid_and_changes_only_the_three_entries():
    assert validate_registry(PROPOSED) == []
    Registry(PROPOSED)
    cur, new = by(CURRENT), by(PROPOSED)
    cur = {k: v for k, v in cur.items() if k != TDC_ADDED and k not in WP9_ADDED}  # the TDC and WP9 additions are not part of the 2026-12-11 proposal
    assert list(cur) == list(new)
    for sid in cur:
        if sid in WP9_CHANGED:
            continue
        if sid in CREW_ENABLED:
            only_crew_enablement_differs(cur[sid], new[sid])
        elif sid not in THREE:
            assert cur[sid] == new[sid], sid


def test_proposed_entries_enable_nothing_and_carry_no_human_name():
    for sid in THREE:
        s = by(PROPOSED)[sid]
        assert s["enabled"] is False
        for k in ("verified_by", "verified_at", "enabled_by", "enabled_at"):
            assert s[k] is None, (sid, k)
        assert s["final_eligibility"]["proposal_status"] == "AGENT_PROPOSAL_NOT_APPROVED"
        assert s["reeval_due"] == "2027-03-11"
        assert "HUMAN_APPROVED" not in json.dumps(s)


def test_no_grant_rests_on_no_restriction_found_and_no_individual_permission_is_claimed():
    for sid in THREE:
        s = by(PROPOSED)[sid]
        for p in ("automation_permission", "processing_permission", "publication_permission", "redistribution_permission"):
            assert "NO_RESTRICTION_FOUND" not in s[p]["basis"], (sid, p)
            assert "WRITTEN_PERMISSION" not in s[p]["basis"]
            assert "HUMAN_DECISION" not in s[p]["basis"]  # a human has not decided
        text = json.dumps(s).lower()
        assert "no individual permission was requested" in text


def test_metadata_sources_do_not_apply_the_repository_license():
    for sid in ("aidlc-release-meta", "aidlc-tags"):
        s = by(PROPOSED)[sid]
        assert s["license"]["spdx"] != "MIT-0"
        assert s["eligibility_status"] == "CONDITIONAL" and s["processing_permission"]["state"] == "CONDITIONAL"
        assert s["publication_permission"]["state"] == "CONDITIONAL" and s["conditions"][0]["satisfied"] is False
        assert "body" in " ".join(s["final_eligibility"]["exclusions"]).lower()
    g = by(PROPOSED)["aidlc-git-files"]
    assert g["license"]["spdx"] == "MIT-0" and g["processing_permission"]["basis"] == ["LICENSE"] and g["publication_permission"]["basis"] == ["LICENSE"]


def test_redistribution_keeps_license_scope_and_project_policy_apart():
    g = by(PROPOSED)["aidlc-git-files"]
    assert g["redistribution_permission"]["state"] == "CONDITIONAL"
    assert set(g["final_eligibility"]["redistribution"]) == {"license_scope", "project_policy"}
    assert g["project_policy"]["no_full_reproduction"] is True and g["project_policy"]["quote_limit_chars"] == 200


def test_limits_are_split_and_conditional_get_is_not_claimed():
    for sid in THREE:
        s = by(PROPOSED)[sid]
        assert s["rate_limit"]["self_imposed"] == {"max_requests_per_run": 30, "min_interval_s": 1, "conditional_get": False}
        lim = s["final_eligibility"]["limits"]
        assert set(lim) == {"scheduled_run", "historical_backfill"} and lim["historical_backfill"]["min_interval_enforced"] is True


def test_diff_file_matches_the_two_json_files():
    import difflib
    base = base_sources_json()
    if base is None:
        return
    a = base.splitlines(True)
    b = (EV / "sources.proposed.json").read_text(encoding="utf-8").splitlines(True)
    want = "".join(difflib.unified_diff(a, b, "a/sources.json", "b/docs/evidence/phase-1/source-eligibility-final/sources.proposed.json", n=2))
    assert (EV / "sources.proposed.diff").read_text(encoding="utf-8") == want


# ---------------------------------------------------------------- WP1 / WP2 evidence
LIC = json.loads((EV / "license-audit" / "license-results.json").read_text(encoding="utf-8"))
USED = json.loads((EV / "used-files" / "used-files-results.json").read_text(encoding="utf-8"))
INV = json.loads((ROOT.parent / "adp-backfill-work" / "inventory" / "aidlc-inventory-snapshot.json").read_text(encoding="utf-8")) \
    if (ROOT.parent / "adp-backfill-work" / "inventory" / "aidlc-inventory-snapshot.json").exists() else None


def test_license_results_cover_34_versions_with_valid_classes():
    vs = LIC["versions"]
    assert len(vs) == 34 and len({v["version"] for v in vs}) == 34
    assert {v["result"] for v in vs} <= {"MIT_0_CONFIRMED", "DIFFERENT_LICENSE", "LICENSE_NOT_FOUND", "SCOPE_UNCLEAR", "RETRIEVAL_FAILED"}
    assert LIC["snapshot_sha256"].startswith("4bb07d97") and LIC["snapshot_sha256"].endswith("283b")
    for v in vs:
        assert HEX40.match(v["commit_sha"]) and v["tree_truncated"] is False
        if v["result"] == "MIT_0_CONFIRMED":
            assert v["license_type"] == "MIT-0_TEXT_IDENTICAL" and not v["additional_license_files"] and not v["notice_like_root_files"]
    assert sorted(v["version"] for v in vs if v["result"] == "SCOPE_UNCLEAR") == ["v1.0.0", "v1.0.1"]
    meta_only = [v for v in vs if v.get("metadata_only")]
    assert len(meta_only) == 7
    for v in meta_only:
        assert v["metadata_usability"]["license_result_is_not_the_deciding_input"] is True


def test_license_evidence_stores_no_license_text():
    raw = (EV / "license-audit" / "license-results.json").read_text(encoding="utf-8")
    assert "Permission is hereby granted" not in raw and "WITHOUT WARRANTY" not in raw.upper()


def test_inventory_commits_match_the_license_audit_when_the_snapshot_is_available():
    if INV is None:
        return
    pins = {v["version"]: v["commit_sha"] for v in INV["versions"]}
    for v in LIC["versions"]:
        assert pins[v["version"]] == v["commit_sha"]


def test_used_files_are_changelog_only_with_matching_pins_and_blobs():
    s = USED["summary"]
    assert s["versions"] == 27 and s["paths"] == ["CHANGELOG.md"] and not s["readme_used"] and not s["supplements_used"]
    assert s["commit_mismatch"] == [] and s["blob_hash_mismatch"] == [] and s["retrieval_failed"] == [] and s["release_notes_body_used_any"] is False
    assert s["under_additional_license_scope"] == [] and s["max_excerpt_chars_overall"] <= s["quote_limit_chars"]
