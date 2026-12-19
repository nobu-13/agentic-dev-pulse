"""WP8-A final, review round 5 item 1: the package=kiro synthetic E2E ends with the Kiro UI input produced from real shared-code output.

Chain: Kiro collection -> Dedup -> Plan -> Decision -> run-targets-verify -> Agent A/B/Integration contract -> dual-ingest (bilingual record, Quality Gate) ->
Candidate Gate and Delivery Gate (Draft PR on the SimulatedRemote) -> adp.kiro_view_adapter -> adp.kiro_view.build_view (`adp-kiro-view/v1`, validated against
schemas/kiro-view.schema.json). The record that the UI input is built from is the one the common path wrote and delivered; nothing in the view is typed by the test.

Boundary: the view is built in synthetic mode only (kiro_view refuses a real view) and is written only below tmp_path, outside the repository. The default site
build (no ADP_KIRO_VIEW) is not touched: no site file, data/ file or sources.json is changed or read for writing here. NOT verified here: the rendered Kiro page
(site build with ADP_KIRO_VIEW is a manual preview step) and any real Agent, GitHub read or write."""
import copy
import json
import os
from urllib.parse import urlsplit

import pytest
from adp import delivery as D
from adp import kiro_analysis as KA
from adp import permission_gate as PG
from adp import kiro_view as KV
from adp import kiro_view_adapter as VA
from adp.util import REPO_ROOT, read_json
from adp_helpers import NOW
from kiro_flow_fx import ALL_STAGES, World, deliver, kiro_run, synthetic_kiro_registry
from test_adp_kiro_flow_e2e import UID, finish, record_of, start
from wp8a_nonet import no_real_socket  # noqa: F401  (autouse fixture)


def declaration(report=None, w=None):
    """The synthetic approved Crew declaration of the World (built from the shipped package; it names tags, release metadata and files, not the disabled
    kiro-crew-release-notes, which is an AUXILIARY source of the division)."""
    return w.declaration


@pytest.fixture
def chain(tmp_path):
    w = World(tmp_path)  # the shipped packages/kiro definition; only responses, agent outputs and the remote are synthetic
    plan = w.plan()
    assert plan["package_state"] == "COLLECTION_PARTIAL"  # ide, cli, web and powers have no source; the Crew division itself is COMPLETE
    rc, rep, a = kiro_run(tmp_path, w, plan, mode="EXECUTE")
    assert rc == 0
    d = os.path.join(a.out, "analyze")
    finish(w, d)
    remote = D.SimulatedRemote()
    r = deliver(w, d, remote)  # Quality, Candidate and Delivery Gate, Draft PR on the simulated remote
    assert r["state"] == "DELIVERY_OK" and r["delivery"]["overall"] == "DELIVERED" and remote.log == ["write_branch", "create_pr"]
    bundle = read_json(os.path.join(d, "analysis-input", UID + ".json"))
    kplan = read_json(os.path.join(a.out, "kiro-plan.json"))
    cand = next(c for c in kplan["candidates"] if c["update_id"] == UID)
    report = read_json(os.path.join(d, "prepare-summary.json"))["divisions"]
    return w, d, bundle, cand, report


def view_registry():
    """The registry the UI judges the scope with: the synthetic Kiro registry plus ACQUIRE (the declaration names every source of the division, which needs it)."""
    return synthetic_kiro_registry(stages=ALL_STAGES + ("ACQUIRE",), enabled="ALL")


def entry_of(chain, reg=None):
    w, d, bundle, cand, _ = chain
    return VA.build_entry(record_of(d), bundle, w.cfg, cand["source_ids"], reg or view_registry(), NOW)


def test_the_delivered_record_becomes_a_valid_kiro_view_item(chain):
    w, d, bundle, cand, report = chain
    e = entry_of(chain)
    assert KA.validate_analysis(e["analysis"], e["bundle"]) == [] and e["division"] == "crew" and e["update_id"] == UID
    decl, reg = declaration(report, w), view_registry()
    ev = KV.evaluate_scope(decl, report, reg, NOW)
    view = KV.build_view(ev, decl, [e], reg, synthetic=True, now=NOW)
    assert view["schema_version"] == KV.VIEW_SCHEMA and view["data_origin"] == "SYNTHETIC" and view["whole_product_coverage"] is False
    item = view["items"][0]
    rec = record_of(d)
    assert item["update_id"] == UID and item["title"] == rec["title"] and item["source"]["url"] == rec["source_url"] and item["availability"] == "UNKNOWN"
    # every quote shown is a verbatim excerpt of the delivered record's evidence; every statement text is a claim text of the record
    excerpts = {r["excerpt"] for r in rec["evidence_references"]}
    assert item["anchors"] and all(a["quote"] in excerpts for a in item["anchors"])
    claim_texts = [c["text"] for c in rec["claims"]]
    assert all(s["text"] in claim_texts or s["id"].startswith("v-none-") for s in item["statements"])
    assert {s["axis"] for s in item["statements"]} == set(KA.AXIS_IDS)
    assert any(s["type"] == "SOURCE_FACT" for s in item["statements"]) and any(s["type"] == "TECHNICAL_INTERPRETATION" for s in item["statements"])
    # the availability axis is never asserted by the adapter
    assert [s["type"] for s in item["statements"] if s["axis"] == "availability_status"] == ["UNKNOWN"]
    json.dumps(view)  # serialisable as the ADP_KIRO_VIEW file


def test_the_view_is_written_only_outside_the_repository_and_is_always_synthetic(chain, tmp_path):
    w, d, bundle, cand, report = chain
    decl, reg = declaration(report, w), view_registry()
    ev = KV.evaluate_scope(decl, report, reg, NOW)
    with pytest.raises(KV.ViewError, match="REAL_VIEW_NOT_SUPPORTED"):
        KV.build_view(ev, decl, [entry_of(chain)], reg, synthetic=False, now=NOW)
    view = KV.build_view(ev, decl, [entry_of(chain)], reg, now=NOW)
    out = tmp_path / "preview" / "kiro-view.json"
    out.parent.mkdir()
    out.write_text(json.dumps(view, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    assert not str(out.resolve()).startswith(str(REPO_ROOT) + os.sep) and json.loads(out.read_text(encoding="utf-8"))["data_origin"] == "SYNTHETIC"


def test_the_view_still_demands_a_valid_declared_scope_and_the_permissions(chain):
    w, d, bundle, cand, report = chain
    e = entry_of(chain)
    reg = view_registry()
    ev = KV.evaluate_scope(None, report, reg, NOW)  # no declaration: the UI refuses items
    with pytest.raises(KV.ViewError, match="ITEMS_WITHOUT_VALID_DECLARED_SCOPE"):
        KV.build_view(ev, None, [e], reg, now=NOW)
    noreg = synthetic_kiro_registry(stages=(PG.STAGE_PROCESS, PG.STAGE_PUBLISH, "ACQUIRE"), enabled="ALL")  # no REDISTRIBUTE: quotes cannot be republished
    decl = declaration(report, w)
    with pytest.raises(KV.ViewError, match="REDISTRIBUTE_NOT_PERMITTED"):
        KV.build_view(KV.evaluate_scope(decl, report, noreg, NOW), decl, [e], noreg, now=NOW)


def test_the_adapter_invents_nothing_a_tampered_record_is_refused(chain):
    w, d, bundle, cand, report = chain
    rec = record_of(d)
    bad = copy.deepcopy(rec)
    bad["evidence_references"][0]["excerpt"] = "A quote that is not in the pinned source."
    with pytest.raises(VA.ViewAdapterError, match="ANALYSIS_INVALID"):
        VA.build_entry(bad, bundle, w.cfg, cand["source_ids"], w.reg, NOW)
    unmapped = copy.deepcopy(rec)
    unmapped["source_metadata"]["analysis"]["sections"]["new_section"] = ["x"]
    with pytest.raises(VA.ViewAdapterError, match="SECTION_NOT_MAPPED"):
        VA.build_entry(unmapped, bundle, w.cfg, cand["source_ids"], w.reg, NOW)
    other = copy.deepcopy(rec)
    other["package"] = "aidlc"
    with pytest.raises(VA.ViewAdapterError, match="RECORD_NOT_KIRO_ANALYZED"):
        VA.build_entry(other, bundle, w.cfg, cand["source_ids"], w.reg, NOW)
    with pytest.raises(VA.ViewAdapterError, match="DIVISION_NOT_UNIQUE"):
        VA.build_entry(rec, bundle, w.cfg, ["no-such-source"], w.reg, NOW)


def test_the_default_build_inputs_are_untouched_by_the_chain(chain):
    before = {p: open(os.path.join(REPO_ROOT, p), "rb").read() for p in ("sources.json", "site/package.json")}
    entry_of(chain)
    after = {p: open(os.path.join(REPO_ROOT, p), "rb").read() for p in before}
    assert before == after




# Mirror of the site acceptance rules for a SYNTHETIC Kiro view (site/src/lib/product-view.ts: syntheticHostOk ~lines 114-121 and kiroSyntheticProblems
# ~lines 142-156). The site code is not changed; this test only keeps the generated view inside what it accepts.
SITE_PUBLICATION_MARKERS = {"human_review", "review_status", "published", "approved", "approved_by", "publication_approved"}


def site_marker_paths(v, prefix="", depth=0):
    if depth > 12 or not isinstance(v, (dict, list)):
        return []
    out = []
    if isinstance(v, list):
        for i, x in enumerate(v):
            out += site_marker_paths(x, "%s[%d]" % (prefix, i), depth + 1)
        return out
    for k, x in v.items():
        here = prefix + "." + k if prefix else k
        if k.lower() in SITE_PUBLICATION_MARKERS:
            out.append(here)
        out += site_marker_paths(x, here, depth + 1)
    return out


def site_synthetic_problems(view):
    p = ["KIRO_SYNTHETIC_PUBLICATION_MARKER:" + k for k in site_marker_paths({k: v for k, v in view.items() if k != "items"})]
    for it in view.get("items", []):
        p += ["KIRO_SYNTHETIC_PUBLICATION_MARKER:%s:%s" % (it.get("update_id"), k) for k in site_marker_paths(it)]
        src = it.get("source")
        if not isinstance(src, dict) or urlsplit(str(src.get("url"))).hostname != "example.invalid":
            p.append("KIRO_SYNTHETIC_SOURCE_HOST_NOT_SYNTHETIC:%s" % it.get("update_id"))
    return p


def test_the_generated_view_satisfies_the_site_synthetic_host_and_marker_rules(chain):
    w, d, bundle, cand, report = chain
    decl, reg = declaration(report, w), view_registry()
    view = KV.build_view(KV.evaluate_scope(decl, report, reg, NOW), decl, [entry_of(chain)], reg, now=NOW)
    assert view["items"] and view["data_origin"] == "SYNTHETIC"
    assert site_synthetic_problems(view) == []
    assert all(urlsplit(it["source"]["url"]).hostname == "example.invalid" for it in view["items"])
    # the checker itself rejects what the site rejects
    bad = copy.deepcopy(view)
    bad["items"][0]["source"]["url"] = "https://github.com/example-org/example-repo/releases/tag/v1.1.0"
    assert site_synthetic_problems(bad) == ["KIRO_SYNTHETIC_SOURCE_HOST_NOT_SYNTHETIC:" + bad["items"][0]["update_id"]]


def test_the_adapter_refuses_a_record_whose_source_host_is_not_synthetic(chain):
    w, d, bundle, cand, report = chain
    for url in ("https://github.com/example-org/example-repo/releases/tag/v1.1.0", "https://example.invalid.evil.net/x", "not a url", ""):
        rec = copy.deepcopy(record_of(d))
        rec["source_url"] = url
        with pytest.raises(VA.ViewAdapterError, match="SOURCE_HOST_NOT_SYNTHETIC"):
            VA.build_entry(rec, bundle, w.cfg, cand["source_ids"], view_registry(), NOW)


# The REAL site rules for this view: the generated view is committed as site/tests/fixtures/kiro-synthetic/view-shipped-chain.json and the site job runs
# site/tests/kiro-shipped-chain-view.test.ts, which loads it with site/src/lib/product-view.ts kiroViewProblems and kiroSyntheticProblems (both must be
# empty). The mirror above stays as a fast check in the python job (no Node there). This test keeps the fixture equal to what the shipped-config chain
# produces, so the vitest check always judges the current output. Regenerate with ADP_WRITE_KIRO_CHAIN_FIXTURE=1 (writes only that fixture file).
CHAIN_FIXTURE = os.path.join(str(REPO_ROOT), "site", "tests", "fixtures", "kiro-synthetic", "view-shipped-chain.json")


def chain_view_text(chain):
    w, d, bundle, cand, report = chain
    decl, reg = declaration(report, w), view_registry()
    view = KV.build_view(KV.evaluate_scope(decl, report, reg, NOW), decl, [entry_of(chain)], reg, now=NOW)
    return json.dumps(view, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


def test_the_generated_view_is_the_committed_site_fixture_that_the_site_rules_validate(chain):
    text = chain_view_text(chain)
    if os.environ.get("ADP_WRITE_KIRO_CHAIN_FIXTURE") == "1":
        with open(CHAIN_FIXTURE, "w", encoding="utf-8") as f:
            f.write(text)
    with open(CHAIN_FIXTURE, encoding="utf-8") as f:
        assert f.read() == text, "regenerate with ADP_WRITE_KIRO_CHAIN_FIXTURE=1 python3 -m pytest tests/adp/test_adp_wp8a_kiro_view.py"
    view = json.loads(text)
    assert view["items"] and site_synthetic_problems(view) == [] and view["whole_product_coverage"] is False
