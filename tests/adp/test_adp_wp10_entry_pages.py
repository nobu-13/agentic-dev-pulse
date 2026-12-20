"""WP10 (a): the per-entry Markdown page of a kiro.dev entry is fetchable as evidence (registry field entry_pages) and becomes an Input Bundle. Fake opener only, no network."""
import pytest

from adp import adapters as A
from adp import agentic as AG
from adp import collection as C
from adp import kiro_cli as KC
from adp import kiro_web as KW
from adp import net_transport as NT
from adp.package import load_package
from adp.registry import Registry
from adp_helpers import NOW, FakeClient
import kiro_web_fx as FX

PAGE = """> ## Documentation Index
> Fetch the complete documentation index at: https://kiro.dev/llms.txt

# Approve for Me Limits

Product: CLI
Version: 3.13.0
Released: 2026-12-18 (UTC)
Canonical URL: https://kiro.dev/changelog/cli/3-13/

Kiro CLI 3.13.0 lets you cap what Approve for Me may run.

## Limits

- Approve for Me asks again after 25 commands.
- Set `approve.max_commands` to change the limit.
"""
ENTRY = "https://kiro.dev/changelog/cli/3-13.md"


def _opener(pages, seen=None):
    def op(method, url, headers, timeout, max_bytes):
        if seen is not None:
            seen.append(url)
        body = pages.get(url)
        if body is None:
            return 404, {"content-type": "text/markdown"}, b""
        return 200, {"content-type": "text/markdown; charset=utf-8"}, body.encode("utf-8")
    return op


def _client(pages, budget=20, seen=None):
    reg = Registry.load()
    ids = ["kiro-changelog-md", "kiro-changelog-cli-md", "kiro-blog-feed"]
    return KC.TransportClient(reg, ids, NT.Budget(budget), NOW, opener=_opener(pages, seen)), reg


def test_the_registry_lists_entry_pages_for_the_six_kiro_dev_sources():
    reg = Registry.load()
    got = {s["source_id"]: s["entry_pages"]["url_prefix"] for s in reg.sources("kiro") if s.get("entry_pages")}
    assert got == {"kiro-changelog-md": "https://kiro.dev/changelog/", "kiro-changelog-ide-md": "https://kiro.dev/changelog/",
                   "kiro-changelog-cli-md": "https://kiro.dev/changelog/", "kiro-changelog-web-md": "https://kiro.dev/changelog/",
                   "kiro-changelog-feed": "https://kiro.dev/changelog/", "kiro-blog-feed": "https://kiro.dev/blog/"}
    assert all(s["entry_pages"]["max_per_run"] == KW.ENTRY_MAX_PER_PROCESS for s in reg.sources("kiro") if s.get("entry_pages"))


def test_an_entry_page_passes_the_transport_and_counts_against_the_budget():
    seen = []
    c, _ = _client({ENTRY: PAGE}, budget=3, seen=seen)
    page = KW.KiroWebAdapter(c).fetch_entry(ENTRY)
    assert seen == [ENTRY] and c.budget.used == 1
    assert page.status == 200 and page.text.split("\n")[page.first_line] == "# Approve for Me Limits" and len(page.content_sha256) == 64


@pytest.mark.parametrize("url", ["https://kiro.dev/changelog/cli/3-13.md?x=1", "https://kiro.dev/changelog/cli/3-13", "https://kiro.dev/docs/cli.md",
                                 "https://kiro.dev/changelog/../docs/x.md", "https://example.com/changelog/cli/3-13.md", "http://kiro.dev/changelog/cli/3-13.md",
                                 "https://kiro.dev/changelog/cli/3-13.md#a", "https://kiro.dev/changelog/.md"])
def test_any_other_url_is_refused_before_a_request(url):
    seen = []
    c, _ = _client({ENTRY: PAGE}, seen=seen)
    with pytest.raises((A.AdapterError, NT.NetError)):
        KW.KiroWebAdapter(c).fetch_entry(url)
    assert seen == [] and c.budget.used == 0


def test_the_transport_itself_refuses_a_page_outside_the_prefix_and_a_redirect_out_of_it():
    seen = []
    c, _ = _client({}, seen=seen)
    t = c.transports[0]
    with pytest.raises(NT.NetError):
        t("https://kiro.dev/docs/cli.md")
    assert t.is_entry_url("https://kiro.dev/changelog/cli/3-13.md") and not t.is_entry_url("https://kiro.dev/changelog/cli/3-13.md?a=1")
    assert not t.is_entry_url("https://kiro.dev/blog/x.md")  # the changelog transport does not cover the blog prefix
    assert seen == []


def test_the_request_budget_stops_an_entry_read():
    c, _ = _client({ENTRY: PAGE}, budget=0)
    with pytest.raises(A.AdapterError) as e:
        KW.KiroWebAdapter(c).fetch_entry(ENTRY)
    assert e.value.message_code == "REQUEST_BUDGET_EXHAUSTED"


def test_http_403_stops_the_run_and_is_not_swallowed_by_the_bundle_builder():
    def op(method, url, headers, timeout, max_bytes):
        return 403, {}, b"{}"
    reg = Registry.load()
    c = KC.TransportClient(reg, ["kiro-changelog-md"], NT.Budget(5), NOW, opener=op)
    with pytest.raises(A.AdapterError) as e:
        KW.KiroWebAdapter(c).fetch_entry(ENTRY)
    assert e.value.kind == "ACCESS_RESTRICTED" and c.stopped


def test_the_process_reads_at_most_the_documented_number_of_pages():
    client = FakeClient({"https://kiro.dev/changelog/cli/%d.md" % i: A.Response(200, PAGE.encode(), {"content-type": "text/markdown"}) for i in range(KW.ENTRY_MAX_PER_PROCESS + 2)})
    ad = KW.KiroWebAdapter(client)
    for i in range(KW.ENTRY_MAX_PER_PROCESS):
        ad.fetch_entry("https://kiro.dev/changelog/cli/%d.md" % i)
    with pytest.raises(A.AdapterError) as e:
        ad.fetch_entry("https://kiro.dev/changelog/cli/%d.md" % KW.ENTRY_MAX_PER_PROCESS)
    assert e.value.message_code == "ENTRY_PAGE_LIMIT"


def _prepare(tmp_path, pages):
    reg = Registry.load()
    cfg, gate_cfg = load_package("kiro", reg)
    missing = {} if pages else {ENTRY: A.Response(404, b"", {})}
    client = FakeClient({**FX.routes(), **missing, **{u: A.Response(200, t.encode(), {"content-type": "text/markdown"}) for u, t in pages.items()}})
    ads = {s["source_id"]: KW.KiroWebAdapter(client) for s in reg.sources("kiro") if s["method"] in KC.WEB_METHODS and s["enabled"]}
    AG.prepare(reg, cfg, gate_cfg, ads, NOW, str(tmp_path), select=["kiro-changelog-cli-3-13"], session_cap=3)
    import json
    with open(str(tmp_path / "analysis-input" / "kiro-changelog-cli-3-13.json"), encoding="utf-8") as f:
        return json.load(f), client


def test_prepare_builds_a_bundle_from_the_entry_page(tmp_path):
    b, client = _prepare(tmp_path, {ENTRY: PAGE})
    assert ENTRY in client.calls
    sec = b["changelog_section"]
    assert (b["schema_version"], b["prompt_version"]) == (AG.INPUT_SCHEMA, AG.PROMPT_VERSION)
    assert sec["found"] and sec["source_kind"] == "WEB" and sec["commit_sha"] is None and sec["url"] == "https://kiro.dev/changelog/cli/3-13"
    texts = [ln["text"] for ch in sec["chunks"] for ln in ch["lines"]]
    assert texts[0] == "# Approve for Me Limits" and "- Set `approve.max_commands` to change the limit." in texts
    assert not any("Documentation Index" in t for t in texts)  # the navigation preface is not evidence
    assert all(ln["locator"].startswith("ENTRY.md:") for ch in sec["chunks"] for ln in ch["lines"])
    assert b["provenance"]["pin_status"] == "WEB_PAGE" and b["record_seed"]["source_type"] == "changelog_page"
    e2 = next(e for e in b["evidence_candidates"] if e["ref_id"] == "e2")
    assert e2["locator"].endswith(":status-and-date") and e2["source_kind"] == "WEB" and "not a text of the entry" in e2["excerpt"]
    assert any(r["url"] == ENTRY and r["http_status"] == 200 for r in b["record_seed"]["source_references"])


def test_an_unreadable_page_gives_a_bundle_without_a_section(tmp_path):
    b, _ = _prepare(tmp_path, {})
    assert b["changelog_section"]["found"] is False and b["provenance"]["pin_status"] == "UNPINNED"


def test_the_pipeline_status_line_of_a_web_entry_cannot_be_a_quote():
    from adp import quality as Q
    rec = {"evidence_references": [{"ref_id": "e2", "reference_type": "QUOTE", "excerpt": "x", "source_kind": "WEB", "locator": "web-entry-metadata:status-and-date"}]}
    assert [p[0] for p in Q.quote_problems(rec)] == ["QUOTE_NOT_VERBATIM"]


def test_a_valid_analysis_of_a_web_bundle_validates_and_builds_a_record(tmp_path):
    """The Input Bundle of an entry page goes through the same validator and record builder as a tag bundle (no commit pin needed: pin_status WEB_PAGE)."""
    b, _ = _prepare(tmp_path, {ENTRY: PAGE})
    needle = "Approve for Me asks again after 25 commands."
    idx = AG.evidence_index(b)
    ref = next(r for r, v in idx.items() if needle in v["text"])
    t = lambda en, ja: {"en": en, "ja": ja}  # noqa: E731
    unk = {"kind": "UNKNOWN", "unknown_reason": "NOT_DETERMINABLE_FROM_PRIMARY_SOURCES", "checked_sources": ["entry"]}
    rest = [u for u in AG._units_of(b) if u != idx[ref]["unit_id"]]
    out = {"schema_version": AG.OUTPUT_SCHEMA, "update_id": b["update_id"], "input_sha256": AG.input_sha256(b), "status": "ANALYZED",
           "model": {"name": "UNKNOWN", "produced_by": "kiro-agent", "ai_generated": True, "prompt_version": AG.PROMPT_VERSION},
           "summary": t("Approve for Me asks again after 25 commands.", "Approve for Me は 25 コマンドの後に再度確認します。"),
           "evidence": [{"ref_id": ref, "quote": needle}],
           "fields": {"specific_changes": [{"kind": "FACT", "text": t("It asks again after 25 commands.", "25 コマンドの後に再度確認します。"), "evidence_refs": [ref]}],
                      **{f: [{**unk, "text": t("Not stated.", "記載なし。")}] for f in ("aws_developer_impact", "use_cases", "how_to_use", "applicability", "constraints",
                                                                                      "compatibility", "security_considerations", "unknowns")}},
           "sources": [b["allowed_source_ids"][0]],
           "coverage": {"chunks": [{"chunk_id": c["chunk_id"], "status": "ANALYZED"} for c in b["changelog_section"]["chunks"]]}}
    out["fields"]["aws_developer_impact"][0]["classification"] = "UNKNOWN"
    if rest:
        out["change_coverage"] = [{"unit_ids": rest, "disposition": "MINOR", "reason": t("Heading and metadata.", "見出しとメタデータ。")}]
    assert AG.validate_analysis_output(out, b) == []
    rec = AG.build_record_from_output(out, b, NOW)
    ev = rec["evidence_references"][0]
    assert (rec["source_type"], ev["source_kind"], ev["reference_type"]) == ("changelog_page", "WEB", "QUOTE") and ev["retrieved_at"]
    assert rec["published_date"]["source"] == "web.entry_date" and "source_commit_sha" not in ev


# --- WP10 batch 1: Input Manifest of an entry page bundle (manifest-build, run-state-persist need one) ---

def test_an_entry_page_bundle_gets_a_text_free_manifest_that_verifies(tmp_path):
    import copy
    from adp import input_manifest as IM
    from adp import schema
    b, _ = _prepare(tmp_path, {ENTRY: PAGE})
    m = IM.build_manifest(b, None, None, None, None)
    ch = m["analysis_target"]["changelog"]
    assert IM.verify_manifest(m) == [] and schema.validate(m, IM.SCHEMA_FILE) == []
    assert (ch["source_kind"], ch["url"], ch["repo"], ch["commit_sha"], ch["blob_sha"]) == ("WEB", ENTRY, "kiro.dev", None, None)
    assert ch["content_sha256"] == b["changelog_section"]["source_content_sha256"] and m["input_bundle_sha256"] == AG.input_sha256(b)
    import inspect
    assert IM._module_function_source(IM.WEB_GENERATOR_FILE, "build_entry_input") == inspect.getsource(KW.build_entry_input).rstrip("\n")
    assert m["generator"]["id"] == IM.WEB_GENERATOR_ID and m["analysis_target"]["release_metadata"]["kind"] == "changelog"
    texts = [ln["text"] for c in b["changelog_section"]["chunks"] for ln in c["lines"]]
    assert not any(t in IM.canonical_json(m) for t in texts if len(t) > 20)  # no page text in the manifest
    with pytest.raises(IM.ManifestError) as e:
        IM.rebuild_bundle(m, None, None, None, None)
    assert e.value.code == "REBUILD_NOT_SUPPORTED"
    bad = copy.deepcopy(m)
    bad["analysis_target"]["changelog"]["commit_sha"] = "0" * 40
    assert "MANIFEST_SCHEMA" in [c for c, _ in IM.verify_manifest(IM.seal(bad))]
    bad = copy.deepcopy(m)
    bad["generator"] = IM.generator_info()
    assert "GENERATOR_VERSION_MISMATCH" in [c for c, _ in IM.verify_manifest(IM.seal(bad))]


def test_a_truncated_or_unread_entry_page_gets_no_manifest(tmp_path):
    from adp import input_manifest as IM
    b, _ = _prepare(tmp_path, {ENTRY: PAGE})
    b["changelog_section"]["truncated"] = True
    with pytest.raises(IM.ManifestError) as e:
        IM.build_manifest(b, None, None, None, None)
    assert e.value.code == "UNPINNED_BUNDLE"
    b2, _ = _prepare(tmp_path / "x", {})
    with pytest.raises(IM.ManifestError):
        IM.build_manifest(b2, None, None, None, None)


def test_the_entry_page_manifest_is_accepted_by_run_state_persist(tmp_path):
    from adp import input_manifest as IM
    from adp import run_state as RS
    from adp.util import write_json
    b, _ = _prepare(tmp_path, {ENTRY: PAGE})
    p = str(tmp_path / "m.json")
    write_json(p, IM.build_manifest(b, None, None, None, None))
    st = RS.persist(str(tmp_path / "state"), "kiro", b["update_id"], b["candidate"]["content_sha256"], {"manifest": p}, NOW)
    assert st["stage"] == "PREPARED"
    assert RS.verify_item(RS.item_dir(str(tmp_path / "state"), "kiro", b["update_id"], b["candidate"]["content_sha256"])) == []
