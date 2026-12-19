"""Kiro package foundations. Everything is disabled; the Crew adapter path is tested on SYNTHETIC data only."""
import json

import pytest

from adp import adapters as A
from adp import collection as C
from adp import plan as P
from adp.package import load_package
from adp.registry import Registry
from adp.util import REPO_ROOT
from adp_helpers import NOW, FakeClient, all_kiro_disabled_registry, jresp, make_registry, make_source, tags_resp, KIRO_DEV_ENABLED

CREW = [s for s in Registry.load().sources("kiro") if s["source_id"].startswith("kiro-crew-")]
CREW_ENABLED = {"kiro-crew-git-files", "kiro-crew-git-tags"} | KIRO_DEV_ENABLED  # enabled by the owner (approval comment PR 18 issuecomment-7860922052)


def test_kiro_loads_with_only_the_two_crew_sources_enabled_and_official_site_sources_not_eligible():
    reg = Registry.load()
    cfg, _ = load_package("kiro", reg)
    srcs = reg.sources("kiro")
    assert len(srcs) == len(cfg["source_ids"]) and all(s["enabled"] is (s["source_id"] in CREW_ENABLED) for s in srcs)
    for s in srcs:
        if "kiro.dev" in "".join(s["endpoints"]):
            # WP9: the feeds and .md indexes are ELIGIBLE collection targets; no kiro.dev permission is ever recorded as granted
            assert (s["eligibility_status"] == "ELIGIBLE") is (s["source_id"] in KIRO_DEV_ENABLED) and s["automation_permission"]["state"] != "GRANTED"
    assert cfg["whole_product_coverage"] is False


def test_kiro_collection_is_not_enabled_and_never_no_updates():
    reg = all_kiro_disabled_registry()
    col = C.collect_package(reg, "kiro", {}, NOW)
    assert col.state == "NOT_ENABLED"
    plan = P.build_plan(col, "s", NOW)
    assert plan["outcome"] == "COLLECTION_FAILED" and plan["outcome"] != "NO_UPDATES"
    assert len(col.disabled()) == len(reg.sources("kiro"))


def test_kiro_manual_path_adds_candidate_but_required_source_stays_disabled():
    reg = all_kiro_disabled_registry()
    man = A.ManualAdapter([{"url": "https://example.invalid/kiro/changelog/1", "title": "Manual entry", "text": "synthetic text",
                            "version": "1.0", "published": "2026-12-01"}])
    col = C.collect_package(reg, "kiro", {}, NOW, manual={"kiro-changelog-feed": man})
    assert col.state == "NOT_ENABLED" and [m.candidate.origin for m in col.candidates] == ["MANUAL"]
    plan = P.build_plan(col, "s", NOW)
    assert plan["outcome"] == "UPDATES" and plan["package_state"] == "NOT_ENABLED"


def test_feed_adapter_refuses_the_real_kiro_feeds():
    s = Registry.load().get("kiro-changelog-feed")
    with pytest.raises(A.AdapterError) as e:
        A.FeedAdapter(FakeClient({})).fetch(s)
    assert e.value.message_code == "FEED_ADAPTER_SYNTHETIC_ONLY"


def test_crew_shaped_synthetic_source_plans_rc_tags_as_pending_when_undecided():
    # SYNTHETIC: a Crew-like repository under example-org. The real Crew sources stay disabled in sources.json.
    src = make_source("syn-crew-tags", package="syn", endpoints=["repos/example-org/crew/tags"])
    rel = make_source("syn-crew-rel", package="syn", endpoints=["repos/example-org/crew/releases"])
    reg = make_registry(src, rel)
    rels = jresp([{"tag_name": "v0.14.3", "name": "v0.14.3", "published_at": "2026-11-01T00:00:00Z", "prerelease": False,
                   "draft": False, "html_url": "https://github.com/example-org/crew/releases/tag/v0.14.3", "body": "SECRET"},
                  {"tag_name": "v0.15.0-rc.6", "name": "rc", "published_at": "2026-12-01T00:00:00Z", "prerelease": True,
                   "draft": False, "html_url": "https://github.com/example-org/crew/releases/tag/v0.15.0-rc.6", "body": "SECRET"}])
    client = FakeClient({"repos/example-org/crew/tags": tags_resp("v0.15.0-rc.6", "v0.14.3"), "repos/example-org/crew/releases": rels})
    col = C.collect_package(reg, "syn", {"syn-crew-tags": A.GitHubAdapter(client), "syn-crew-rel": A.GitHubAdapter(client)}, NOW)
    by = {d["update_id"]: d for d in P.build_plan(col, "s", NOW, prerelease_policy="UNDECIDED")["candidates"]}
    assert by["syn-release-v0.15.0-rc.6"]["reason_code"] == "PRERELEASE_POLICY_UNDECIDED"
    assert by["syn-release-v0.14.3"]["decision"] == "NEW"
    assert by["syn-tag-v0.15.0-rc.6"]["reason_code"] == "TAG_COVERED_BY_RELEASE"


def test_crew_registry_entries_use_only_tags_release_metadata_and_files():
    kinds = {s["source_id"]: s["content_types"] for s in CREW}
    assert kinds["kiro-crew-git-tags"] == ["metadata"] and kinds["kiro-crew-release-meta"] == ["metadata"]
    assert kinds["kiro-crew-git-files"] == ["files"]
    assert kinds["kiro-crew-release-notes"] == ["body"]
    assert {s["source_id"] for s in CREW if s["enabled"]} == CREW_ENABLED - KIRO_DEV_ENABLED  # release-meta and release-notes (Releases) stay disabled
    assert all(s["license"]["spdx"] == "Apache-2.0" for s in CREW if s["source_id"] != "kiro-crew-release-notes")


def test_eligibility_doc_exists_and_states_scope():
    t = (REPO_ROOT / "docs" / "design" / "phase-1" / "m3" / "kiro-crew-eligibility.md").read_text(encoding="utf-8")
    assert "Apache-2.0" in t and "Kiro official site" in t and "disabled" in t and "—" not in t
