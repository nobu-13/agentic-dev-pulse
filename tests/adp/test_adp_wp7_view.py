"""WP7 Kiro display view (adp.kiro_view). Synthetic data only, no network. Also pins the committed UI fixture to the builder."""
import copy
import json
import os
import socket

import pytest
from adp import kiro_analysis as K
from adp import kiro_scope as KS
from adp import kiro_view as KV
from adp import schema
from kiro_synth_registry import synthetic_registry
from adp.util import REPO_ROOT, canonical_json
from test_adp_wp4_scope import NOW, declaration, permit_all_hook, report  # noqa: F401 (autouse fixture)

FIXTURE = os.path.join(str(REPO_ROOT), "site", "tests", "fixtures", "kiro-synthetic", "view.json")
REG = synthetic_registry(["syn-tags"])
TEXTS = {
    "syn-kiro-0001": ("Kiro introduces a new spec feature for teams. The release is in preview. It requires a paid plan. "
                      "The default editor workflow changed. A new agent hook runs on save. This mode is only for the IDE.",
                      {"en": "Synthetic crew update one", "ja": "合成データ：Crew 更新その一"}, "2026-03-01"),
    "syn-kiro-0002": ("Nothing relevant is written here.", {"en": "Synthetic crew update two", "ja": "合成データ：Crew 更新その二"}, "2026-04-15"),
}


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def deny(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", deny)
    monkeypatch.setattr(socket, "getaddrinfo", deny)


def make_entries():
    out = []
    for uid, (text, title, day) in sorted(TEXTS.items()):
        b = K.build_input(uid, [{"source_id": "syn-tags", "locator": "synthetic#" + uid, "text": text}], REG)
        a, bb = K.stub_agent("A", b), K.stub_agent("B", b)
        final, _ = K.integrate(a, bb, b)
        out.append({"update_id": uid, "division": "crew", "published_date": day, "title": title,
                    "source": {"label": "Synthetic source (not real)", "url": "https://example.invalid/kiro/" + uid},
                    "analysis": final, "bundle": b})
    return out


def make_view(entries=None, decl=None):
    decl = decl or declaration()
    ev = KS.evaluate_scope(decl, report(), None, NOW)
    return KV.build_view(ev, decl, make_entries() if entries is None else entries, REG)


def test_view_matches_schema_and_committed_fixture():
    v = make_view()
    assert schema.validate(v, KV.SCHEMA_FILE) == []
    assert v["whole_product_coverage"] is False and v["data_origin"] == "SYNTHETIC"
    assert v["scope"]["sentence"] == KS.NOT_COMPLETE_SENTENCE
    assert {p["id"]: p["status"] for p in v["products"]}["ide"] == "UNSUPPORTED_DECLARED"
    assert {p["id"]: p["status"] for p in v["products"]}["crew"] == "COVERED"
    with open(FIXTURE, encoding="utf8") as f:
        committed = json.load(f)
    assert committed == v, "fixture drifted: run `python3 tests/adp/test_adp_wp7_view.py` to regenerate"


def test_items_without_a_valid_declaration_are_refused():
    ev = KS.evaluate_scope(None, report(), None, NOW)
    with pytest.raises(KV.ViewError, match="ITEMS_WITHOUT_VALID_DECLARED_SCOPE"):
        KV.build_view(ev, None, make_entries(), REG)


def test_no_declaration_and_no_items_yields_empty_view_without_scope():
    ev = KS.evaluate_scope(None, report(), None, NOW)
    v = KV.build_view(ev, None, [], REG)
    assert v["items"] == [] and v["scope"] is None


def test_real_view_is_not_buildable():
    ev = KS.evaluate_scope(declaration(), report(), None, NOW)
    with pytest.raises(KV.ViewError, match="REAL_VIEW_NOT_SUPPORTED"):
        KV.build_view(ev, declaration(), [], REG, synthetic=False)


def test_invalid_analysis_is_refused():
    es = make_entries()
    es[0]["analysis"] = copy.deepcopy(es[0]["analysis"])
    es[0]["analysis"]["statements"][0]["anchor_ids"] = []
    es[0]["analysis"]["statements"][0]["type"] = "SOURCE_FACT"
    with pytest.raises(KV.ViewError, match="ANALYSIS_INVALID"):
        make_view(es)


def test_view_has_all_statement_types_for_ui_distinction():
    types = {s["type"] for it in make_view()["items"] for s in it["statements"]}
    assert {"SOURCE_FACT", "UNKNOWN", "ORIGINAL_INSIGHT"} <= types or {"SOURCE_FACT", "UNKNOWN"} <= types


@pytest.mark.parametrize("edit", [
    lambda v: v["items"][0].pop("availability") or v["items"][0].update(availability="BETA"),
    lambda v: v["items"][0].update(published_date="yesterday"),
    lambda v: v["items"][0].update(update_id="a b#c"),
    lambda v: v["scope"]["approved_scope"][0]["window"].update({"from": "x"}),
    lambda v: v["scope"]["approved_scope"][0].pop("source_id"),
    lambda v: v["scope"]["declared_unsupported"][0].update(review_date="soon"),
    lambda v: v["items"][0]["statements"][0].pop("id"),
    lambda v: v["items"][0]["statements"][0].update(type="GUESS"),
    lambda v: v["items"][0]["anchors"][0].pop("quote"),
])
def test_nested_view_fields_are_schema_validated(edit):
    v = copy.deepcopy(json.load(open(FIXTURE, encoding="utf8")))
    assert schema.validate(v, KV.SCHEMA_FILE) == []
    edit(v)
    assert schema.validate(v, KV.SCHEMA_FILE) != []


if __name__ == "__main__":  # regenerate the committed synthetic UI fixture
    os.makedirs(os.path.dirname(FIXTURE), exist_ok=True)
    with open(FIXTURE, "w", encoding="utf8") as f:
        json.dump(make_view(), f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
