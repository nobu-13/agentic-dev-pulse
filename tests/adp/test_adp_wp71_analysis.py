"""WP7.1-C analysis quality: positive-evidence (allowlist) availability, scope, lifecycle, Fact / Inference boundaries, JA/EN parity.
Synthetic data only (tests/adp/fixtures/kiro_synthetic/analysis/), no model calls, no network."""
import copy
import json
import os
import socket

import pytest
from adp import kiro_analysis as K
from adp import kiro_scope as KS
from adp import kiro_view as KV
from adp import schema
from adp.util import REPO_ROOT
from kiro_synth_registry import synthetic_registry
from test_adp_wp4_scope import NOW, declaration, permit_all_hook, report  # noqa: F401 (autouse fixture)
from test_adp_wp5_analysis import GOOD

FIX = os.path.join(os.path.dirname(__file__), "fixtures", "kiro_synthetic", "analysis", "availability_cases.json")
with open(FIX, encoding="utf-8") as _f:
    CASES = json.load(_f)["cases"]
BY_ID = {c["id"]: c for c in CASES}
REG = synthetic_registry(["syn-src-1", "syn-tags"])
SCOPED_GA = [c for c in CASES if c["expected"][1] == "GA" and c["expected"][2] != "NONE"]
NOT_GA = [c for c in CASES if c["expected"][0] != "GA"]
NOT_PREVIEW = [c for c in CASES if c["expected"][0] != "PREVIEW"]


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def deny(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", deny)
    monkeypatch.setattr(socket, "getaddrinfo", deny)


def bundle(text, sid="syn-src-1"):
    return K.build_input("syn-wp71", [{"source_id": sid, "locator": "synthetic#1", "text": text}], REG)


def pipeline(text):
    b = bundle(text)
    a, bb = K.stub_agent("A", b), K.stub_agent("B", b)
    f, _ = K.integrate(a, bb, b)
    return b, a, bb, f


def codes(d, b):
    return {c for c, _ in K.validate_analysis(d, b)}


def triple(doc):
    av = doc["availability"]
    return [av["status"], av["claim"], av["scope"]]


def avail_stmt(d):
    return next(s for s in d["statements"] if s["axis"] == "availability_status")


def forced(text, quote, status, claim=None, scope=None, stype="SOURCE_FACT"):
    """A hand made (possibly hostile) agent output whose availability statement is forced onto `quote` with `status`."""
    b = bundle(text)
    d = K.stub_agent("A", b)
    st = avail_stmt(d)
    st.pop("unknown_reason", None)
    st.update({"type": stype, "anchor_ids": [], "text": {"en": "The source has a statement on: GA.", "ja": "出典に記載があります。"}})
    if stype in K.NEEDS_BASIS:
        st["basis"] = "agent reading"
    if quote is not None:
        same = next((a["anchor_id"] for a in d["anchors"] if K._norm(a["quote"]) == K._norm(quote)), None)
        if same is None:
            d["anchors"].append({"anchor_id": "x-1", "source_id": "syn-src-1", "locator": "synthetic#1", "quote": quote})
            same = "x-1"
        st["anchor_ids"] = [same]
    used = {r for s in d["statements"] for r in s["anchor_ids"]}
    d["anchors"] = [a for a in d["anchors"] if a["anchor_id"] in used]
    d["availability"] = {"status": status, "statement_id": st["id"]}
    if claim is not None:
        d["availability"]["claim"] = claim
    if scope is not None:
        d["availability"]["scope"] = scope
    return d, b


# ------------------------------------------------------------------ decision table (fixture)
def test_fixture_covers_every_required_case():
    need = {"scoped_audience_ga_abbrev", "atlanta_ga", "preview_plain", "pre_ga", "deprecated", "retired", "availability_unknown",
            "availability_not_confirmed", "region_limited", "plan_limited", "version_limited", "cross_does_not_apply", "cross_not_true",
            "cross_will_be_ga_not_yet", "future", "quoted_user_comment", "quoted_other_product", "insufficient_evidence"}
    assert need <= set(BY_ID)
    assert {c["id"] for c in CASES if c.get("regression")} >= {"ga_plain", "preview_plain", "ga_ja", "conflict_preview_ended"}
    for c in CASES:
        st, cl, sc = c["expected"]
        assert st in K.AVAILABILITY and cl in K.AVAILABILITY_CLAIMS and sc in K.AVAILABILITY_SCOPES


XR2_SCOPED = {  # XR-2 v1 Major 1: in-sentence qualifiers without a SCOPE_PATTERNS cue word (trailing and leading)
    "tail_for_pro_users", "tail_to_pro_customers", "tail_in_tokyo", "tail_in_germany", "ja_tokyo", "tail_on_macos", "tail_to_early_adopters",
    "tail_for_students", "tail_for_paying_customers", "tail_to_qualifying_startups", "tail_if_beta_channel", "lead_for_pro_users",
    "lead_in_tokyo", "lead_on_macos", "lead_if_beta_channel", "lead_inner_for_students", "lead_ja_tokyo", "ja_students",
    "gap_announced_for_pro_users", "tail_announced_of_name_for_students", "tail_starting_today", "tail_preview_for_pro_users",
    "lead_preview_in_tokyo"}
XR2_STAY_GA = {"ga_plain", "ga_now_all_users", "ga_today", "ga_ja", "ga_plain_kiro_ja", "ga_announced", "ga_announced_of_name",
               "ga_as_of_date", "ga_worldwide", "ga_in_all_regions", "ga_for_everyone"}


def test_xr2_in_sentence_qualifiers_are_in_the_table_and_never_product_wide():
    assert XR2_SCOPED | XR2_STAY_GA <= set(BY_ID)
    for cid in XR2_SCOPED:
        r = K.assess_availability(BY_ID[cid]["text"])
        assert r["status"] == "UNKNOWN" and r["claim"] in ("GA", "PREVIEW") and r["scope"] != "NONE", cid
        assert "SCOPED_" + r["claim"] in r["reasons"], cid
    for cid in XR2_STAY_GA:
        assert BY_ID[cid].get("regression") is True, cid
        assert K.assess_availability(BY_ID[cid]["text"])["status"] == "GA", cid


@pytest.mark.parametrize("text", ["Kiro is generally available for Pro users.", "For Pro users, Kiro is generally available.",
                                  "Kiro is generally available in Tokyo.", "In Tokyo, Kiro is generally available.",
                                  "Kiroは東京で一般提供されています。"])
def test_qualified_claim_in_the_anchor_scopes_the_item_and_cannot_be_forced_to_ga(text):
    d, b = forced(text, text, "GA", "GA", "NONE")
    assert "AVAILABILITY_SCOPED_NOT_PRODUCT_WIDE" in codes(d, b)
    b, a, bb, f = pipeline(text)
    assert f["availability"]["status"] == "UNKNOWN"


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_assess_availability_decision_table(case):
    r = K.assess_availability(case["text"])
    assert [r["status"], r["claim"], r["scope"]] == case["expected"]
    marks = K.availability_marks(case["text"])
    assert marks == ({"GA", "PREVIEW"} if r["conflict"] else ({r["status"]} if r["status"] != "UNKNOWN" else set()))


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_stub_agents_and_integration_follow_the_decision_table(case):
    b, a, bb, f = pipeline(case["text"])
    for d in (a, bb, f):
        assert K.validate_analysis(d, b) == []
        assert schema.validate(d, K.SCHEMA_FILE) == []
        assert d["availability"]["status"] != "GA" or case["expected"][0] == "GA"
    assert triple(f) == case["expected"]


# ------------------------------------------------------------------ scoped availability is never product-wide GA
@pytest.mark.parametrize("case", SCOPED_GA, ids=[c["id"] for c in SCOPED_GA])
def test_scoped_ga_cannot_be_written_as_product_wide_ga(case):
    t = case["text"]
    for claim, scope in ((None, None), ("GA", "NONE"), ("GA", case["expected"][2])):
        d, b = forced(t, t, "GA", claim, scope)
        assert "AVAILABILITY_SCOPED_NOT_PRODUCT_WIDE" in codes(d, b)
    d, b = forced(t, t, "GA", "GA", case["expected"][2])
    assert schema.validate(d, K.SCHEMA_FILE)  # the schema also refuses status GA with a scope
    d, b = forced(t, t, "UNKNOWN", "GA", case["expected"][2])
    assert K.validate_analysis(d, b) == []  # the honest form: status UNKNOWN, claim GA, scope recorded


@pytest.mark.parametrize("case", NOT_GA, ids=[c["id"] for c in NOT_GA])
def test_handwritten_ga_over_a_non_ga_source_is_refused(case):
    d, b = forced(case["text"], case["text"], "GA")
    assert {c for c in codes(d, b) if c.startswith("AVAILABILITY_")} & {
        "AVAILABILITY_NOT_SUPPORTED", "AVAILABILITY_SCOPED_NOT_PRODUCT_WIDE", "AVAILABILITY_CONFLICT"}


@pytest.mark.parametrize("case", NOT_PREVIEW, ids=[c["id"] for c in NOT_PREVIEW])
def test_handwritten_preview_over_a_non_preview_source_is_refused(case):
    d, b = forced(case["text"], case["text"], "PREVIEW")
    assert {c for c in codes(d, b) if c.startswith("AVAILABILITY_")} & {
        "AVAILABILITY_NOT_SUPPORTED", "AVAILABILITY_SCOPED_NOT_PRODUCT_WIDE", "AVAILABILITY_CONFLICT"}


def test_scoped_item_renders_as_unknown_in_the_site_view():
    entries = []
    for uid, cid in (("syn-wp71-scoped", "plan_limited"), ("syn-wp71-ga", "ga_plain")):
        b = K.build_input(uid, [{"source_id": "syn-tags", "locator": "synthetic#" + uid, "text": BY_ID[cid]["text"]}], REG)
        f, _ = K.integrate(K.stub_agent("A", b), K.stub_agent("B", b), b)
        entries.append({"update_id": uid, "division": "crew", "published_date": "2026-03-01",
                        "title": {"en": "Synthetic", "ja": "合成データ"}, "source": {"label": "Synthetic", "url": "https://example.invalid/" + uid},
                        "analysis": f, "bundle": b})
    decl = declaration()
    v = KV.build_view(KS.evaluate_scope(decl, report(), None, NOW), decl, entries, REG)
    assert {i["update_id"]: i["availability"] for i in v["items"]} == {"syn-wp71-scoped": "UNKNOWN", "syn-wp71-ga": "GA"}


# ------------------------------------------------------------------ bare GA, cross sentence, quotes, evidence
@pytest.mark.parametrize("text", ["Atlanta, GA.", "The office is in Atlanta, GA.", "Kiro exports to GA4.", "GA", "GA support.",
                                  "mark this as GA", "Kiro is ga."])
def test_bare_ga_token_is_never_sufficient(text):
    assert K.availability_marks(text) == set()
    assert K.assess_availability(text)["claim"] == "NONE"


@pytest.mark.parametrize("cid", ["cross_does_not_apply", "cross_not_true", "cross_is_ga_not_yet", "cross_cli_will_become_ga"])
def test_cross_sentence_contradiction_is_found_in_the_whole_item_not_the_anchor(cid):
    text = BY_ID[cid]["text"]
    first = "Kiro is generally available."
    assert K.assess_availability(first)["status"] == "GA"  # the anchor alone looks like GA
    assert K.assess_availability(first, text)["status"] == "UNKNOWN"  # the item retracts it
    d, b = forced(text, first, "GA", "GA", "NONE")
    assert "AVAILABILITY_NOT_SUPPORTED" in codes(d, b)


def test_item_wide_future_ga_cue_vetoes_a_present_tense_anchor():
    """XR-2 v1 Minor 5: the anchor alone is a clean GA claim; another sentence of the item says "will become GA" (no time word after
    it, so only the item-wide future veto in GA_VETO_RE can catch it)."""
    anchor, item = "Kiro is generally available.", BY_ID["cross_cli_will_become_ga"]["text"]
    assert K.assess_availability(anchor)["status"] == "GA"
    r = K.assess_availability(anchor, item)
    assert r["status"] == "UNKNOWN" and r["claim"] == "NONE" and "GA_CONTRADICTED_IN_ITEM" in r["reasons"]
    assert not K.FUTURE_RE.search(anchor) and K.GA_VETO_RE.search("The CLI will become GA.")
    b, a, bb, f = pipeline(item)
    assert f["availability"]["status"] == "UNKNOWN"


def test_scope_cue_in_another_availability_sentence_of_the_item_scopes_the_claim():
    text = "Kiro is generally available. Availability is limited to the Pro plan."
    assert K.assess_availability("Kiro is generally available.", text)["scope"] == "PLAN"
    d, b = forced(text, "Kiro is generally available.", "GA")
    assert "AVAILABILITY_SCOPED_NOT_PRODUCT_WIDE" in codes(d, b)


def test_ga_claim_without_evidence_anchor_is_refused():
    t = BY_ID["ga_plain"]["text"]
    d, b = forced(t, None, "GA", "GA", "NONE")
    assert {"UNANCHORED_FACT", "AVAILABILITY_NOT_SUPPORTED"} <= codes(d, b)


def test_anchor_text_not_in_the_source_is_refused_and_supports_nothing():
    d, b = forced(BY_ID["insufficient_evidence"]["text"], "Kiro is generally available.", "GA", "GA", "NONE")
    assert {"QUOTE_NOT_IN_SOURCE", "AVAILABILITY_NOT_SUPPORTED"} <= codes(d, b)
    d, b = forced("The release is in preview.", "The release is in preview!", "PREVIEW")
    assert {"QUOTE_NOT_IN_SOURCE", "AVAILABILITY_NOT_SUPPORTED"} <= codes(d, b)


def test_insufficient_evidence_stays_unknown():
    t = BY_ID["insufficient_evidence"]["text"]
    d, b = forced(t, t, "GA")
    assert "AVAILABILITY_NOT_SUPPORTED" in codes(d, b)
    b, a, bb, f = pipeline(t)
    assert triple(f) == ["UNKNOWN", "NONE", "NONE"] and avail_stmt(f)["type"] == "UNKNOWN"


# ------------------------------------------------------------------ claim and scope consistency
@pytest.mark.parametrize("edit,code", [
    (lambda av: av.update(scope="PLAN"), "AVAILABILITY_SCOPE_MISMATCH"),
    (lambda av: av.update(claim="PREVIEW"), "AVAILABILITY_CLAIM_NOT_SUPPORTED"),
    (lambda av: av.update(claim="RETIRED"), "AVAILABILITY_CLAIM_NOT_SUPPORTED"),
    (lambda av: av.update(status="GA"), "AVAILABILITY_SCOPED_NOT_PRODUCT_WIDE"),
    (lambda av: av.update(scope="NONE"), "AVAILABILITY_UNKNOWN_NEEDS_UNKNOWN_STATEMENT"),
    (lambda av: av.update(scope="WORLD"), "AVAILABILITY_INVALID"),
    (lambda av: av.update(claim="GA_SCOPED"), "AVAILABILITY_INVALID"),
    (lambda av: av.update(note="trust me"), "UNKNOWN_KEY"),
    (lambda av: (av.pop("claim"), av.pop("scope")), "AVAILABILITY_UNKNOWN_NEEDS_UNKNOWN_STATEMENT"),
])
def test_tampered_claim_or_scope_is_rejected(edit, code):
    b, a, bb, f = pipeline(BY_ID["region_limited"]["text"])
    assert triple(f) == ["UNKNOWN", "GA", "REGION"]
    edit(f["availability"])
    assert code in codes(f, b)


def test_unknown_statement_cannot_carry_a_claim():
    b, a, bb, f = pipeline(BY_ID["atlanta_ga"]["text"])
    f["availability"].update(claim="GA")
    assert "AVAILABILITY_CLAIM_NOT_SUPPORTED" in codes(f, b)


@pytest.mark.parametrize("cid,status", [("deprecated", "GA"), ("retired", "GA"), ("deprecated", "PREVIEW"), ("retired", "PREVIEW")])
def test_deprecated_and_retired_are_never_ga_or_preview(cid, status):
    b, a, bb, f = pipeline(BY_ID[cid]["text"])
    assert f["availability"]["status"] == "UNKNOWN" and f["availability"]["claim"] == cid.upper()
    f["availability"]["status"] = status
    assert codes(f, b) & {"AVAILABILITY_CLAIM_MISMATCH", "AVAILABILITY_NOT_SUPPORTED"}
    assert schema.validate(f, K.SCHEMA_FILE)


@pytest.mark.parametrize("cid", ["ga_plain", "preview_plain", "ga_ja"])
def test_documents_without_claim_and_scope_still_validate(cid):
    """Backward compatible: a pre WP7.1 document (status and statement_id only) is still accepted when the evidence holds."""
    b, a, bb, f = pipeline(BY_ID[cid]["text"])
    for d in (a, bb, f):
        d["availability"].pop("claim")
        d["availability"].pop("scope")
        assert K.validate_analysis(d, b) == [] and schema.validate(d, K.SCHEMA_FILE) == []
        assert K.availability_detail(d) == {"status": BY_ID[cid]["expected"][0], "claim": BY_ID[cid]["expected"][1], "scope": "NONE"}


def test_integration_treats_a_different_scope_as_a_contradiction():
    b1 = bundle(BY_ID["ga_plain"]["text"])
    a = K.stub_agent("A", b1)
    b2 = bundle(BY_ID["plan_limited"]["text"])
    bb = K.stub_agent("B", b2)
    bb["bundle_sha256"], bb["bundle_id"] = a["bundle_sha256"], a["bundle_id"]
    f, comp = K.integrate(a, bb, b1)
    assert next(c for c in comp if c["axis"] == "availability_status")["classification"] == "CONTRADICTION"
    assert triple(f) == ["UNKNOWN", "NONE", "NONE"]


# ------------------------------------------------------------------ Fact / Interpretation / Insight / Unknown boundaries
@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_every_fact_without_an_evidence_anchor_is_rejected(case):
    b, a, bb, f = pipeline(case["text"] + " " + GOOD)
    n = 0
    for d in (a, bb, f):
        for i, s in enumerate(d["statements"]):
            if s["type"] != "SOURCE_FACT":
                continue
            bad = copy.deepcopy(d)
            bad["statements"][i]["anchor_ids"] = []
            assert "UNANCHORED_FACT" in codes(bad, b)
            n += 1
    assert n >= 3


def _with_inference(stype, en, ja, basis="agent reading", text="Kiro introduces a new feature in us-east-1 with 40% faster builds on v1.2.3. "
                                                                "A new agent hook runs on save. Kiro is generally available."):
    b = bundle(text)
    d = K.stub_agent("A", b)
    base = next(s for s in d["statements"] if s["type"] == "SOURCE_FACT" and s["axis"] == "feature_overview")
    d["statements"].append({"id": "x-inf", "axis": "technical_change", "type": stype, "anchor_ids": list(base["anchor_ids"]),
                            "basis": basis, "text": {"en": en, "ja": ja}})
    return d, b


@pytest.mark.parametrize("stype", ["TECHNICAL_INTERPRETATION", "ORIGINAL_INSIGHT"])
@pytest.mark.parametrize("en,ja,code", [
    ("This suggests the feature is generally available.", "一般提供と考えられます。", "INFERENCE_ASSERTS_AVAILABILITY"),
    ("Likely still in preview.", "まだプレビューと思われます。", "INFERENCE_ASSERTS_AVAILABILITY"),
    ("Probably GA soon.", "近く提供されそうです。", "INFERENCE_ASSERTS_AVAILABILITY"),
    ("The old mode looks deprecated.", "旧モードは非推奨のようです。", "INFERENCE_ASSERTS_AVAILABILITY"),
    ("Builds look 40% faster.", "ビルドが 40% 速いようです。", "INFERENCE_ASSERTS_SPECIFIC"),
    ("It seems to target us-east-1.", "us-east-1 向けのようです。", "INFERENCE_ASSERTS_SPECIFIC"),
    ("It seems to need v1.2.3.", "v1.2.3 が必要なようです。", "INFERENCE_ASSERTS_SPECIFIC"),
])
def test_interpretation_and_insight_cannot_assert_availability_version_region_or_performance(stype, en, ja, code):
    d, b = _with_inference(stype, en, ja)
    assert code in codes(d, b)  # even though the cited anchor contains the figure: inference may not restate facts


def test_basis_of_an_inference_is_checked_too_and_a_clean_inference_passes():
    d, b = _with_inference("TECHNICAL_INTERPRETATION", "Teams may adopt it.", "チームでの採用が考えられます。", basis="It is generally available.")
    assert "INFERENCE_ASSERTS_AVAILABILITY" in codes(d, b)
    d, b = _with_inference("TECHNICAL_INTERPRETATION", "Teams may adopt it.", "チームでの採用が考えられます。")
    assert K.validate_analysis(d, b) == []


def test_ga_mentioned_only_in_an_insight_does_not_make_the_item_ga():
    text = "Kiro introduces a new spec feature for teams. A new agent hook runs on save."
    b, a, bb, f = pipeline(text)
    ins = next(s for s in bb["statements"] if s["type"] == "ORIGINAL_INSIGHT")
    ins["text"] = {"en": "Kiro is generally available.", "ja": "Kiro は一般提供されています。"}
    assert "INFERENCE_ASSERTS_AVAILABILITY" in codes(bb, b)
    f, _ = K.integrate(a, bb, b)
    assert triple(f) == ["UNKNOWN", "NONE", "NONE"]
    bb["availability"]["status"] = "GA"
    assert {"AVAILABILITY_NOT_SUPPORTED", "INFERENCE_ASSERTS_AVAILABILITY"} <= codes(bb, b)


def test_availability_statement_typed_as_interpretation_is_refused():
    t = BY_ID["ga_plain"]["text"]
    d, b = forced(t, t, "GA", stype="TECHNICAL_INTERPRETATION")
    assert {"TYPE_NOT_ALLOWED_ON_AXIS", "AVAILABILITY_NOT_SUPPORTED"} <= codes(d, b)


# ------------------------------------------------------------------ JA / EN share one availability result
@pytest.mark.parametrize("cid", ["ga_plain", "preview_plain", "scoped_audience", "region_limited", "deprecated", "atlanta_ga", "ga_ja"])
def test_ja_and_en_views_show_the_same_availability_status_and_scope(cid):
    b, a, bb, f = pipeline(BY_ID[cid]["text"])
    en, ja = K.render(f, "en", REG), K.render(f, "ja", REG)
    exp = dict(zip(("status", "claim", "scope"), BY_ID[cid]["expected"]))
    assert en["availability"] == ja["availability"] == exp["status"]
    assert en["availability_detail"] == ja["availability_detail"] == exp
    assert K.check_rendered_pair(en, ja) == []


@pytest.mark.parametrize("edit,code", [
    (lambda ja: ja["availability_detail"].update(scope="NONE"), ("AVAILABILITY_DIFFERS", "")),
    (lambda ja: ja["availability_detail"].update(claim="NONE"), ("AVAILABILITY_DIFFERS", "")),
    (lambda ja: ja.pop("availability_detail"), ("MALFORMED_VIEW", "availability missing")),
])
def test_language_views_that_disagree_on_scope_fail(edit, code):
    b, a, bb, f = pipeline(BY_ID["scoped_audience"]["text"])
    en, ja = K.render(f, "en", REG), K.render(f, "ja", REG)
    edit(ja)
    assert code in K.check_rendered_pair(en, ja)


# ------------------------------------------------------------------ schema and module tables
def test_schema_availability_is_additive_and_matches_module_tables():
    sc = json.load(open(os.path.join(str(REPO_ROOT), "schemas", K.SCHEMA_FILE), encoding="utf-8"))
    av = sc["properties"]["availability"]
    assert tuple(av["properties"]["status"]["enum"]) == K.AVAILABILITY == ("GA", "PREVIEW", "UNKNOWN")
    assert tuple(av["properties"]["claim"]["enum"]) == K.AVAILABILITY_CLAIMS
    assert tuple(av["properties"]["scope"]["enum"]) == K.AVAILABILITY_SCOPES
    assert av["required"] == ["status", "statement_id"] and set(av["properties"]) == K.AVAILABILITY_KEYS


def test_regression_wp5_positive_sentences_and_good_text_keep_their_status():
    for sentence, status in (("It is generally available.", "GA"), ("Generally available since today.", "GA"),
                             ("General availability was announced.", "GA"), ("The release is in preview.", "PREVIEW"),
                             ("機能は一般提供されています。", "GA")):
        text = GOOD.replace("The release is in preview.", sentence)
        assert K.assess_availability(sentence, text)["status"] == status
    b, a, bb, f = pipeline(GOOD)
    assert triple(f) == ["PREVIEW", "PREVIEW", "NONE"] and K.validate_analysis(f, b) == []
