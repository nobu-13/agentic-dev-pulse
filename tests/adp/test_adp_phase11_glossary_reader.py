"""Phase 1.1 WP6: glossary (source or UNVERIFIED) and the reader view model with its migration test."""
import copy
import json

from adp import glossary as G
from adp import reader_view as R
from adp.util import REPO_ROOT, sha256_text


def _recs():
    for f in sorted((REPO_ROOT / "data/site-data/updates").glob("*.json")):
        yield f.stem, json.loads(f.read_text(encoding="utf-8"))["record"]


def test_P_shipped_glossary_is_valid_and_every_entry_has_a_source():
    d = G.load("aidlc")
    assert G.validate(d) == []
    assert {e["term"] for e in d["entries"]} >= set(G.REQUIRED_TERMS)
    for e in d["entries"]:
        if e["term"] == "Construction":
            continue
        assert e["status"] == G.VERIFIED and e["source"]["url"].startswith("https://github.com/awslabs/aidlc-workflows/blob/")
        assert e["definition_ja_status"] == "TRANSLATION_OF_OFFICIAL_UNREVIEWED"


def test_R5_construction_has_no_official_entry_and_phase_quotes_only_its_own_definition():
    """Round 5 (JA C-M3): the Phase definition was shown as the quoted definition of Construction. Each entry quotes only the term it defines."""
    d = G.load("aidlc")
    by = {e["term"]: e for e in d["entries"]}
    assert by["Construction"]["status"] == G.UNVERIFIED and "definition_en" not in by["Construction"] and "definition_ja" not in by["Construction"]
    assert "Construction" not in {e["term"] for e in G.renderable(d)}
    assert by["Phase"]["status"] == G.VERIFIED and by["Phase"]["definition_en"].startswith("One of the 5 major divisions of the lifecycle:")
    assert [e["term"] for e in d["entries"] if (e.get("definition_en") or "").startswith("One of the 5 major divisions")] == ["Phase"]
    assert by["Harness"]["definition_en"].endswith("is rendered onto.")


def test_N_verified_entry_without_source_or_with_wrong_hash_is_rejected():
    d = copy.deepcopy(G.load("aidlc"))
    d["entries"][0]["source"] = {}
    assert any("needs source" in p for p in G.validate(d))
    d = copy.deepcopy(G.load("aidlc"))
    d["entries"][1]["definition_en"] += " extra"
    assert any("sha256" in p for p in G.validate(d))


def test_N_unverified_term_cannot_carry_a_definition_and_is_not_rendered():
    d = copy.deepcopy(G.load("aidlc"))
    d["entries"].append({"term": "Plane", "status": G.UNVERIFIED})
    assert G.validate(d) == []
    assert "Plane" not in {e["term"] for e in G.renderable(d)}
    d["entries"][-1]["definition_en"] = "An invented definition."
    assert any("must not carry" in p for p in G.validate(d))


def test_B_required_term_missing_duplicate_and_bad_status():
    d = copy.deepcopy(G.load("aidlc"))
    d["entries"] = [e for e in d["entries"] if e["term"] != "Bolt"]
    assert "Bolt: required term missing" in G.validate(d)
    d = copy.deepcopy(G.load("aidlc"))
    d["entries"].append(copy.deepcopy(d["entries"][0]))
    assert any("duplicate" in p for p in G.validate(d))
    d["entries"][-1]["status"] = "MAYBE"
    assert any("status must be" in p for p in G.validate(d))


def test_R_unverified_with_hash_only_stays_hidden():
    e = {"term": "X", "status": G.VERIFIED, "definition_en": "def", "definition_en_sha256": sha256_text("def"), "source": {}}
    assert G.renderable({"entries": [e]}) == []


def test_P_migration_every_stored_claim_is_placed_for_all_analyzed_records():
    g = G.load("aidlc")
    n = 0
    for name, rec in _recs():
        if not rec.get("claims"):
            continue
        n += 1
        v = R.build_view(rec, g)
        assert v["migration_gaps"] == [], name
        assert set(v["sections"]) == set(R.READER_SECTIONS)
        if rec.get("package") == "aidlc":
            assert v["product_overview"]["term"] == "AI-DLC" and v["product_overview"]["ja_status"]
        else:
            assert v["product_overview"] is None  # the AI-DLC glossary is never applied to another package
        placed = {c for k, ids in v["sections"].items() if k not in ("evidence",) for c in ids}
        stored = {c for ids in rec["source_metadata"]["analysis"]["sections"].values() for c in ids}
        assert stored <= placed, name
    assert n >= 27


def test_B_unknown_stored_section_is_reported_not_dropped():
    rec = copy.deepcopy(next(r for _, r in _recs() if r.get("claims")))
    rec["source_metadata"]["analysis"]["sections"]["brand_new_section"] = ["zz-1"]
    assert R.build_view(rec)["migration_gaps"] == ["zz-1"]


def test_N_metadata_only_has_no_claims_and_shows_the_reason_in_both_languages():
    recs = [r for n, r in _recs() if "metadata-only" in n]
    assert len(recs) == 7
    for r in recs:
        v = R.build_view(r, G.load("aidlc"), reason_code="NO_CHANGELOG_SECTION")
        assert all(not ids for k, ids in v["sections"].items())
        assert v["unanalysed"]["text"]["en"] and v["unanalysed"]["text"]["ja"] and "human policy decision" in v["unanalysed"]["policy_note"]["en"]


def test_B_unknown_reason_code_falls_back_to_other():
    assert R.unanalysed_reason("???")["code"] == "OTHER"


def test_R_view_is_read_only():
    rec = next(r for _, r in _recs() if r.get("claims"))
    before = json.dumps(rec, sort_keys=True)
    R.build_view(rec, G.load("aidlc"))
    assert json.dumps(rec, sort_keys=True) == before


def test_N_package_without_a_glossary_loads_as_none_and_the_view_still_builds():
    assert G.load("kiro") is None
    assert G.load("no-such-package") is None
    rec = next(r for _, r in _recs() if r.get("claims"))
    assert R.build_view(rec, G.load("kiro"))["product_overview"] is None


def test_N_aidlc_glossary_is_not_applied_to_another_package():
    rec = copy.deepcopy(next(r for _, r in _recs() if r.get("claims")))
    rec["package"] = "kiro"
    assert R.build_view(rec, G.load("aidlc"))["product_overview"] is None
