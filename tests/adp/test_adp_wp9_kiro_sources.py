"""WP9 (2026-12-19): kiro.dev collection targets, the Kiro package mapping and the configurable tag page cap. Offline: the shipped files only."""
import os

import pytest
from adp import kiro_cli as KC
from adp import net_transport as NT
from adp import permission_gate as PG
from adp.package import load_package
from adp.registry import Registry, validate_registry
from adp.util import REPO_ROOT, read_json
from adp_helpers import NOW, FakeClient, KIRO_DEV_ENABLED, KIRO_DEV_NEW

ROBOTS_DISALLOWED_PREFIXES = ("/2026/university/submit/thank-you", "/ambassadors/apply/thank-you", "/birthday/2026/challenge/thank-you",
                              "/contact/thank-you", "/events/submit/thank-you", "/fr/", "/index", "/launch/mcp/add", "/launch/powers/add",
                              "/mobile/store", "/payment/", "/redeem", "/registry/submit/thank-you", "/showcase/submit/thank-you",
                              "/startups/thank-you")  # kiro.dev/robots.txt read 2026-12-19 (/fr/* entries folded into /fr/)
PERMS = ("automation_permission", "processing_permission", "publication_permission")


@pytest.fixture(scope="module")
def raw():
    return read_json(str(REPO_ROOT / "sources.json"))


def test_the_shipped_registry_is_valid_with_the_wp9_collection_targets(raw):
    assert validate_registry(raw, NOW) == []
    kiro = {s["source_id"]: s for s in raw["sources"] if s["package_id"] == "kiro"}
    assert set(KIRO_DEV_NEW) <= set(kiro) and len(kiro) == 14
    assert {sid for sid, s in kiro.items() if s["enabled"] and any("kiro.dev" in e for e in s["endpoints"])} == KIRO_DEV_ENABLED


def test_each_collection_target_records_no_explicit_prohibition_found_and_never_a_grant(raw):
    by = {s["source_id"]: s for s in raw["sources"]}
    for sid in sorted(KIRO_DEV_ENABLED):
        s, c = by[sid], raw["classifications"][sid]
        assert s["enabled"] is True and s["eligibility_status"] == "ELIGIBLE" and s["robots_status"] == "ALLOWED" and s["conditions"] == []
        assert c["scope"] == "IN_SCOPE" and c["prohibition_review"] == "RESOLVED" and c["known_prohibitions"] == []
        for p in PERMS:
            assert s[p]["state"] == "UNCONFIRMED" and s[p]["basis"] == ["NO_RESTRICTION_FOUND"], (sid, p)
            assert "No explicit prohibition found" in s[p]["evidence"] and "NOT recorded as granted" in s[p]["evidence"], (sid, p)
        assert s["redistribution_permission"]["state"] == "UNCONFIRMED"
        assert "WP9 task instruction" in s["enabled_by"] and "not formal permission from AWS" in s["enabled_by"] and s["verified_by"] == s["enabled_by"]
        assert any("data mining, robots, or similar data gathering and extraction tools" in t for t in c["confirmed_terms"])  # the clause is quoted
        assert any("whether the AWS Site Terms govern kiro.dev" in t for t in c["unconfirmed"])  # and stays an open question
        assert s["content_types"] == ["metadata"] and s["project_policy"]["quote_limit_chars"] == 200
        assert s["rate_limit"]["self_imposed"]["max_requests_per_run"] == len(s["endpoints"])


def test_endpoints_are_feeds_or_markdown_indexes_that_robots_allows(raw):
    by = {s["source_id"]: s for s in raw["sources"]}
    for sid in sorted(KIRO_DEV_ENABLED):
        for e in by[sid]["endpoints"]:
            assert e.startswith("https://kiro.dev/") and e.endswith((".rss", ".atom", ".md")), e
            path = e[len("https://kiro.dev"):]
            assert not path.startswith(ROBOTS_DISALLOWED_PREFIXES), e
    assert by["kiro-changelog-feed"]["endpoints"] == ["https://kiro.dev/changelog/feed.rss", "https://kiro.dev/changelog/feed.atom"]
    assert by["kiro-blog-feed"]["endpoints"] == ["https://kiro.dev/blog/feed.rss", "https://kiro.dev/blog/feed.atom"]
    assert not any(e.endswith("feed.xml") for s in raw["sources"] for e in s["endpoints"])  # the guessed feed.xml was HTTP 404


def test_html_scraping_and_docs_stay_disabled_with_the_question_open(raw):
    by = {s["source_id"]: s for s in raw["sources"]}
    for sid in ("kiro-changelog-page", "kiro-docs"):
        assert by[sid]["enabled"] is False and raw["classifications"][sid]["prohibition_review"] == "OPEN"
    for sid in ("kiro-crew-release-meta", "kiro-crew-release-notes", "kiro-github-issues", "kiro-github-other"):
        assert by[sid]["enabled"] is False


def test_the_gate_allows_the_targets_as_unconfirmed_and_refuses_redistribution():
    reg = Registry.load()
    for sid in sorted(KIRO_DEV_ENABLED):
        for stage in ("ACQUIRE", "PROCESS", "PUBLISH"):
            d = PG.permit(sid, stage, reg, NOW)
            assert d.allowed and d.state == "UNCONFIRMED" and d.code == PG.COLLECTABLE_CODE, (sid, stage)
        assert not PG.permit(sid, "REDISTRIBUTE", reg, NOW).allowed


def test_the_transport_accepts_the_markdown_index_content_type():
    assert "text/markdown" in NT.DEFAULT_TYPES


def test_the_package_maps_the_divisions_and_requires_the_kiro_dev_sources_that_the_adapter_reads():
    reg = Registry.load()
    cfg, _ = load_package("kiro", reg)
    assert {d: cfg["divisions"][d]["source_ids"] for d in ("ide", "cli", "web")} == {d: ["kiro-changelog-%s-md" % d] for d in ("ide", "cli", "web")}
    assert cfg["divisions"]["powers"]["source_ids"] == [] and cfg["divisions"]["models"]["source_ids"] == ["kiro-changelog-md"] and "kiro-changelog-md" not in cfg["package_wide_source_ids"]
    assert all(cfg["source_role_overrides"][s] == ("AUXILIARY" if s == "kiro-blog-feed" else "REQUIRED") for s in KIRO_DEV_ENABLED)  # blog is context only
    assert all(not v["verified_in_phase1"] for k, v in cfg["divisions"].items() if k != "crew")
    assert cfg["whole_product_coverage"] is False


def test_the_committed_declaration_validates_for_a_run_that_reads_the_crew_and_the_kiro_dev_sources():
    """The package snapshot must equal the division report of a real-shaped run (PACKAGE_CHANGED otherwise); ide, cli and web are approved on the Markdown indexes."""
    from datetime import datetime, timezone
    from adp import collection as C
    from adp import division as DV
    from adp import kiro_cli as KC
    from adp import kiro_scope as KS
    from adp_helpers import file_resp, releases_resp, tags_resp
    import kiro_web_fx as FX
    reg = Registry.load()
    cfg, _ = load_package("kiro", reg)
    routes = {"repos/kirodotdev/KiroCrew/tags": tags_resp("v0.14.3"), "repos/kirodotdev/KiroCrew/contents/CHANGELOG.md": file_resp("CHANGELOG.md", "# Changelog\n\n## [0.14.3] - 2026-12-01\n\nx\n"),
              "repos/kirodotdev/KiroCrew/contents/README.md": file_resp("README.md", "readme"), **FX.routes()}
    ads = KC._adapters(reg, FakeClient(routes), cfg["initial_tag_pages"])
    col = C.collect_package(reg, "kiro", ads, NOW, role_overrides=cfg["source_role_overrides"], source_order=cfg["source_order"])
    rep = DV.apply(cfg, col, reg)
    assert KS.validate_declaration(KS.committed_declaration("kiro"), rep, reg, datetime(2026, 12, 19, tzinfo=timezone.utc)) == []
    assert {d: rep["divisions"][d]["collection_state"] for d in ("crew", "ide", "cli", "web")} == {d: "COMPLETE" for d in ("crew", "ide", "cli", "web")}
    assert rep["divisions"]["powers"]["collection_state"] == "NOT_COVERED" and rep["package_complete"] is False


def test_the_tag_page_cap_is_configurable_and_defaults_to_the_latest_page():
    reg = Registry.load()
    client = FakeClient({})
    tags = [s["source_id"] for s in reg.sources("kiro") if s["method"] == "GITHUB_API" and s["endpoints"][0].endswith("/tags")]
    assert tags == ["kiro-crew-git-tags"]
    assert KC._adapters(reg, client)["kiro-crew-git-tags"].tag_pages == 1
    assert KC._adapters(reg, client, 3)["kiro-crew-git-tags"].tag_pages == 3
    with pytest.raises(ValueError):
        KC._adapters(reg, client, 0)


def test_the_bundle_builder_takes_the_cap_from_the_package_config(monkeypatch, tmp_path):
    seen = []

    class Stop(Exception):
        pass

    def fake(registry, client, tag_pages=1):
        seen.append(tag_pages)
        raise Stop()

    monkeypatch.setattr(KC, "_adapters", fake)
    for cfg, want in (({"initial_tag_pages": 3}, 3), ({}, 1)):
        with pytest.raises(Stop):
            KC.build_bundles({"candidates": []}, {"items": []}, str(tmp_path), "g", None, NOW, str(tmp_path / "kiro-state"), None,
                             lambda pkg, reg, c=cfg: (c, {}), 1)
        assert seen[-1] == want


def test_the_wp9_documents_record_the_terms_and_the_fetch_results():
    terms = (REPO_ROOT / "docs" / "ops" / "wp9-kiro-terms-check.md").read_text(encoding="utf-8")
    sources = (REPO_ROOT / "docs" / "design" / "phase-2" / "kiro-official-sources-wp9.md").read_text(encoding="utf-8")
    assert "or any use of data mining, robots, or similar data gathering and extraction tools" in terms
    assert "No explicit prohibition found" in terms and "not permission" in terms
    for url in ("https://kiro.dev/changelog/feed.rss", "https://kiro.dev/changelog.md", "https://github.com/kirodotdev/powers"):
        assert url in sources
    for text in (terms, sources):
        assert "\u2014" not in text
    assert os.path.exists(str(REPO_ROOT / "docs" / "ops" / "wp8b-pilot1-terms-check.md"))
